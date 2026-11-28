"""GTK4 / libadwaita user interface for TitanJack."""

from __future__ import annotations

import shutil
import subprocess
import threading
import time
from pathlib import Path
from typing import Callable

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, Gdk, Gio, GLib, Gtk, Pango  # noqa: E402

from . import backend  # noqa: E402
from .backend import GameInfo  # noqa: E402
from . import desktop, i18n  # noqa: E402
from .i18n import _  # noqa: E402

APP_NAME = "TitanJack"
REPO_URL = "https://github.com/danielnop/TitanJack"
ICON_FILE = Path(__file__).resolve().parents[1] / "data" / "io.github.titanjack.Launcher.svg"
APP_ID = "io.github.titanjack.Launcher"
VERSION = "0.1.1"

CSS = b"""
.hero {
  border-radius: 18px;
  min-height: 250px;
  background-image:
    radial-gradient(circle at 85% 20%, alpha(#ffd166, 0.55), transparent 45%),
    linear-gradient(135deg, #f7931e 0%, #d4402b 48%, #3a1446 100%);
}
.hero.mom {
  background-image:
    radial-gradient(circle at 85% 20%, alpha(#7bdff2, 0.45), transparent 45%),
    linear-gradient(135deg, #3a86ff 0%, #5a189a 55%, #10002b 100%);
}
.hero-shade {
  border-radius: 18px;
  background-image: linear-gradient(to top, alpha(black, 0.55), transparent 60%);
}
.hero-badge {
  border-radius: 999px;
  padding: 3px 12px;
  font-weight: bold;
  font-size: 0.8em;
  color: white;
  background-color: alpha(black, 0.45);
}
.play-button {
  font-size: 1.25em;
  font-weight: 800;
  padding: 10px 46px;
  min-height: 44px;
}
.stat-card {
  border-radius: 12px;
  padding: 12px 16px;
}
.stat-value { font-weight: bold; font-size: 1.1em; }
.log-view { font-family: monospace; font-size: 0.85em; }
.sidebar-icon { border-radius: 8px; }
"""

DISPLAY_MODES = [("windowed", "Windowed"), ("fullscreen", "Fullscreen")]
ASPECTS = [("16:9", "16:9 (native)"), ("16:10", "16:10"), ("21:9", "21:9 Ultrawide"),
           ("32:9", "32:9 Super ultrawide"), ("4:3", "4:3")]
SCALES = [(1, "Native 720p (1x)"), (2, "1440p (2x)"), (3, "2160p (3x)")]
AA_MODES = [("off", "Off"), ("fxaa", "FXAA"), ("fxaa_extreme", "FXAA Extreme")]
FILTERING = [("default", "Game default"), ("1x", "1x"), ("2x", "2x"), ("4x", "4x"),
             ("8x", "8x"), ("16x", "16x")]
FRAME_RATES = [("30", "30 FPS (original)"), ("60", "30+ FPS (experimental)")]


def idle(fn: Callable, *args) -> None:
    GLib.idle_add(lambda: (fn(*args), False)[1])


def make_combo(title: str, options: list[tuple], current, on_change, subtitle: str = "") -> Adw.ComboRow:
    row = Adw.ComboRow(title=_(title), subtitle=_(subtitle) if subtitle else "")
    row.set_model(Gtk.StringList.new([_(label) for _v, label in options]))
    values = [value for value, _l in options]
    row.set_selected(values.index(current) if current in values else 0)
    row.connect("notify::selected", lambda r, _p: on_change(values[r.get_selected()]))
    return row


class GamePage(Gtk.Box):
    """Content area for one game: overview, game settings and launch options."""

    def __init__(self, window: "LauncherWindow", game: GameInfo):
        super().__init__(orientation=Gtk.Orientation.VERTICAL)
        self.window = window
        self.game = game
        self.state = window.state.game(game.id)
        self.settings = backend.load_settings(game.id)
        self.job: backend.Job | None = None
        self.session: backend.GameSession | None = None

        self.stack = Adw.ViewStack()
        self.stack.add_titled_with_icon(self._build_overview(), "overview", _("Overview"),
                                        "applications-games-symbolic")
        if game.playable:
            self.stack.add_titled_with_icon(self._build_settings(), "settings", _("Game Settings"),
                                            "preferences-system-symbolic")
            self.stack.add_titled_with_icon(self._build_languages(), "languages",
                                            _("Languages"), "preferences-desktop-locale-symbolic")
            self.stack.add_titled_with_icon(self._build_launch_options(), "launch",
                                            _("Launch Options"), "system-run-symbolic")
        self.append(self.stack)
        self.refresh()

    # ------------------------------------------------------------------ overview
    def _build_overview(self) -> Gtk.Widget:
        clamp = Adw.Clamp(maximum_size=980, tightening_threshold=700)
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=18,
                      margin_top=18, margin_bottom=24, margin_start=18, margin_end=18)
        clamp.set_child(box)

        # Hero banner: gradient + game logo, in the style of Heroic/Steam.
        hero = Gtk.Overlay()
        hero_bg = Gtk.Box(css_classes=["hero"] + (["mom"] if self.game.id == "mom" else []))
        hero_bg.set_hexpand(True)
        hero.set_child(hero_bg)
        shade = Gtk.Box(css_classes=["hero-shade"])
        hero.add_overlay(shade)
        if self.game.logo.is_file():
            logo = Gtk.Picture.new_for_filename(str(self.game.logo))
            logo.set_content_fit(Gtk.ContentFit.CONTAIN)
            logo.set_can_shrink(True)
            logo.set_size_request(-1, 150)
            logo.set_halign(Gtk.Align.CENTER)
            logo.set_valign(Gtk.Align.CENTER)
            logo.set_margin_start(40)
            logo.set_margin_end(40)
            hero.add_overlay(logo)
        self.badge = Gtk.Label(css_classes=["hero-badge"], halign=Gtk.Align.START,
                               valign=Gtk.Align.END, margin_start=18, margin_bottom=16)
        hero.add_overlay(self.badge)
        box.append(hero)

        # Primary action row.
        actions = Gtk.Box(spacing=10)
        self.play_button = Gtk.Button(css_classes=["pill", "suggested-action", "play-button"])
        self.play_button.connect("clicked", self._on_primary)
        actions.append(self.play_button)

        self.more_button = Gtk.MenuButton(icon_name="view-more-symbolic",
                                          css_classes=["circular", "flat"],
                                          valign=Gtk.Align.CENTER,
                                          tooltip_text=_("More actions"))
        menu = Gio.Menu()
        menu.append(_("Verify game files"), f"game.{self.game.id}.verify")
        menu.append(_("Open game folder"), f"game.{self.game.id}.open-folder")
        menu.append(_("Open saves folder"), f"game.{self.game.id}.open-saves")
        menu.append(_("View last log"), f"game.{self.game.id}.view-log")
        danger = Gio.Menu()
        danger.append(_("Remove from library"), f"game.{self.game.id}.remove")
        menu.append_section(None, danger)
        self.more_button.set_menu_model(menu)
        actions.append(self.more_button)

        spacer = Gtk.Box(hexpand=True)
        actions.append(spacer)
        self.status_label = Gtk.Label(css_classes=["dim-label"], xalign=1, wrap=True)
        actions.append(self.status_label)
        box.append(actions)

        self._install_actions()

        # Progress panel (install / verify / build), with a Lutris-like log.
        self.progress_group = Adw.PreferencesGroup(title=_("Working"))
        self.progress_bar = Gtk.ProgressBar(show_text=True, margin_top=6)
        self.progress_group.add(self.progress_bar)
        cancel = Gtk.Button(label=_("Cancel"), css_classes=["pill"], halign=Gtk.Align.END,
                            margin_top=8)
        cancel.connect("clicked", lambda _b: self.job and self.job.cancel())
        self.log_buffer = Gtk.TextBuffer()
        log_view = Gtk.TextView(buffer=self.log_buffer, editable=False, monospace=True,
                                css_classes=["log-view"], wrap_mode=Gtk.WrapMode.CHAR,
                                top_margin=8, bottom_margin=8, left_margin=8, right_margin=8)
        self.log_scroller = Gtk.ScrolledWindow(child=log_view, min_content_height=180,
                                               css_classes=["card"])
        expander = Gtk.Expander(label=_("Details"), margin_top=8, child=self.log_scroller)
        self.progress_group.add(expander)
        self.progress_group.add(cancel)
        self.progress_group.set_visible(False)
        box.append(self.progress_group)

        # Stats cards.
        stats = Gtk.FlowBox(selection_mode=Gtk.SelectionMode.NONE, max_children_per_line=4,
                            min_children_per_line=2, column_spacing=10, row_spacing=10,
                            homogeneous=True)
        self.stat_values: dict[str, Gtk.Label] = {}
        for key, title, icon in (("playtime", _("Time played"), "alarm-symbolic"),
                                 ("last", _("Last played"), "document-open-recent-symbolic"),
                                 ("runtime", _("Runtime"), "application-x-executable-symbolic"),
                                 ("status", _("Build"), "emblem-system-symbolic")):
            card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4,
                           css_classes=["card", "stat-card"])
            head = Gtk.Box(spacing=6)
            head.append(Gtk.Image.new_from_icon_name(icon))
            head.append(Gtk.Label(label=title, css_classes=["dim-label", "caption"], xalign=0))
            card.append(head)
            value = Gtk.Label(css_classes=["stat-value"], xalign=0,
                              ellipsize=Pango.EllipsizeMode.END)
            card.append(value)
            self.stat_values[key] = value
            stats.append(card)
        box.append(stats)

        # Details list.
        details = Adw.PreferencesGroup(title=_("Installation"))
        self.location_row = Adw.ActionRow(title=_("Location"), subtitle_selectable=True)
        details.add(self.location_row)
        self.save_row = Adw.ActionRow(title=_("Saves"),
                                      subtitle=str(backend.DATA_HOME / "saves" / self.game.id),
                                      subtitle_selectable=True)
        details.add(self.save_row)
        box.append(details)

        if not self.game.playable:
            note = Adw.StatusPage(icon_name="applications-engineering-symbolic",
                                  title=_("In development"),
                                  description=_("This title is not playable yet. Follow the project for updates."))
            note.set_vexpand(False)
            box.append(note)

        scroller = Gtk.ScrolledWindow(vexpand=True, hscrollbar_policy=Gtk.PolicyType.NEVER)
        scroller.set_child(clamp)
        return scroller

    def _install_actions(self) -> None:
        group = Gio.SimpleActionGroup()
        for name, handler in (("verify", self._on_verify), ("open-folder", self._on_open_folder),
                              ("open-saves", self._on_open_saves), ("view-log", self._on_view_log),
                              ("remove", self._on_remove)):
            action = Gio.SimpleAction.new(name, None)
            action.connect("activate", lambda _a, _p, h=handler: h())
            group.add_action(action)
        self.actions = group
        self.window.insert_action_group(f"game.{self.game.id}", group)

    # ------------------------------------------------------------------ settings
    def _build_settings(self) -> Gtk.Widget:
        page = Adw.PreferencesPage()
        s = self.settings

        def setter(attr):
            def apply(value):
                setattr(s, attr, value)
                backend.save_settings(self.game.id, s)
            return apply

        display = Adw.PreferencesGroup(title=_("Display"))
        display.add(make_combo("Display mode", DISPLAY_MODES, s.mode, setter("mode")))
        display.add(make_combo("Aspect ratio", ASPECTS, s.aspect_ratio, setter("aspect_ratio")))
        display.add(make_combo("Internal resolution", SCALES, s.resolution_scale,
                               setter("resolution_scale")))
        vsync = Adw.SwitchRow(title=_("VSync"), active=s.vsync)
        vsync.connect("notify::active", lambda r, _p: setter("vsync")(r.get_active()))
        display.add(vsync)
        page.add(display)

        graphics = Adw.PreferencesGroup(title=_("Graphics"))
        graphics.add(make_combo("Anti-aliasing", AA_MODES, s.anti_aliasing,
                                setter("anti_aliasing")))
        graphics.add(make_combo("Texture filtering", FILTERING, s.texture_filtering,
                                setter("texture_filtering")))
        graphics.add(make_combo("Frame rate", FRAME_RATES, s.frame_rate, setter("frame_rate"),
                                subtitle="30+ FPS is experimental and may affect timing."))
        page.add(graphics)

        diag = Adw.PreferencesGroup(title=_("Diagnostics"))
        logging_row = Adw.SwitchRow(title=_("Write runtime log"),
                                    subtitle=str(backend.STATE_HOME / self.game.id / "logs"),
                                    active=s.logging_enabled)
        logging_row.connect("notify::active",
                            lambda r, _p: setter("logging_enabled")(r.get_active()))
        diag.add(logging_row)
        reset = Adw.ButtonRow(title=_("Restore defaults"))
        reset.connect("activated", self._on_reset_settings)
        diag.add(reset)
        page.add(diag)
        return page

    def _on_reset_settings(self, _row) -> None:
        self.settings = backend.RuntimeSettings(profile=self.settings.profile,
                                                xbox_language=self.settings.xbox_language)
        backend.save_settings(self.game.id, self.settings)
        self.stack.remove(self.stack.get_child_by_name("settings"))
        self.stack.add_titled_with_icon(self._build_settings(), "settings", _("Game Settings"),
                                        "preferences-system-symbolic")
        self.stack.set_visible_child_name("settings")
        self.window.toast(_("Settings restored to defaults"))

    # ------------------------------------------------------------ languages
    def _build_languages(self) -> Gtk.Widget:
        page = Adw.PreferencesPage()

        # Launcher interface language.
        ui_group = Adw.PreferencesGroup(
            title=_("Launcher language"),
            description=_("Language used by this launcher's menus and messages."))
        ui_first: Gtk.CheckButton | None = None
        for code, native in i18n.UI_LANGUAGES:
            check = Gtk.CheckButton(group=ui_first, active=code == i18n.current_language())
            ui_first = ui_first or check
            row = Adw.ActionRow(title=native, activatable_widget=check)
            row.add_prefix(check)
            check.connect("toggled", lambda c, value=code: c.get_active() and
                          value != i18n.current_language() and
                          GLib.idle_add(self.window.set_ui_language, value))
            ui_group.add(row)
        page.add(ui_group)

        # Game language (disc languages plus the optional text pack).
        game_group = Adw.PreferencesGroup(
            title=_("Game language"),
            description=_("Voices, subtitles and menus inside the game. "
                          "The first six come from your disc."))
        self.game_language_rows: dict[str, tuple[Adw.ActionRow, Gtk.CheckButton]] = {}
        game_first: Gtk.CheckButton | None = None
        for profile, _xbox, native, english, needs_pack in backend.LANGUAGES:
            check = Gtk.CheckButton(group=game_first, active=profile == self.settings.profile)
            game_first = game_first or check
            subtitle = english + " - " + (
                _("Text translation by the MojoRecomp Localization Pack (English voices)")
                if needs_pack else _("From your disc"))
            row = Adw.ActionRow(title=native, subtitle=subtitle, activatable_widget=check)
            row.add_prefix(check)
            check.connect("toggled", self._on_game_language_toggled, profile)
            game_group.add(row)
            self.game_language_rows[profile] = (row, check)
        page.add(game_group)

        # Localization Pack location.
        pack_group = Adw.PreferencesGroup(
            title=_("Localization Pack"),
            description=_("Optional community translations that are layered over the "
                          "original game files."))
        self.pack_row = Adw.ActionRow(title=_("Pack folder"), subtitle_selectable=True)
        choose = Gtk.Button(label=_("Choose"), valign=Gtk.Align.CENTER, css_classes=["pill"])
        choose.connect("clicked", self._on_choose_pack)
        clear = Gtk.Button(icon_name="edit-clear-symbolic", valign=Gtk.Align.CENTER,
                           css_classes=["flat"], tooltip_text=_("Clear"))
        clear.connect("clicked", self._on_clear_pack)
        self.pack_row.add_suffix(choose)
        self.pack_row.add_suffix(clear)
        pack_group.add(self.pack_row)
        page.add(pack_group)
        self._refresh_pack_state()
        return page

    def _refresh_pack_state(self) -> None:
        pack = self.state.localization_pack
        has_pack = bool(pack) and Path(pack).is_dir()
        self.pack_row.set_subtitle(pack if pack else _("Not selected"))
        for profile, _xbox, _native, _english, needs_pack in backend.LANGUAGES:
            if needs_pack:
                self.game_language_rows[profile][0].set_sensitive(has_pack)

    def _on_game_language_toggled(self, check: Gtk.CheckButton, profile: str) -> None:
        if not check.get_active() or profile == self.settings.profile:
            return
        entry = backend.language_entry(profile)
        if entry[4] and not (self.state.localization_pack and
                             Path(self.state.localization_pack).is_dir()):
            self.window.toast(_("Choose the Localization Pack folder first"))
            self.game_language_rows[self.settings.profile][1].set_active(True)
            return
        self.settings.profile = profile
        self.settings.xbox_language = entry[1]
        backend.save_settings(self.game.id, self.settings)
        self.state.language_chosen = True
        self.window.state.save()
        self.window.toast(_("Game language set to {name}").format(name=entry[2]))

    def _on_choose_pack(self, _button) -> None:
        def chosen(chooser, result):
            try:
                folder = chooser.select_folder_finish(result).get_path()
            except GLib.Error:
                return
            self.state.localization_pack = folder
            self.window.state.save()
            self._refresh_pack_state()

        Gtk.FileDialog(title=_("Select Localization Pack folder")).select_folder(
            self.window, None, chosen)

    def _on_clear_pack(self, _button) -> None:
        self.state.localization_pack = ""
        self.window.state.save()
        if backend.language_entry(self.settings.profile)[4]:
            self.game_language_rows["en"][1].set_active(True)
        self._refresh_pack_state()

    # ------------------------------------------------------------ launch options
    def _build_launch_options(self) -> Gtk.Widget:
        page = Adw.PreferencesPage()
        st = self.state

        perf = Adw.PreferencesGroup(title=_("Performance tools"),
                                    description=_("Wrap the runtime with tools installed on this system."))
        for attr, title, tool, subtitle in (
                ("use_gamemode", "Feral GameMode", "gamemoderun",
                 "Asks the system to optimise CPU and GPU for gaming"),
                ("use_mangohud", "MangoHud overlay", "mangohud",
                 "Shows FPS, frame time and hardware usage")):
            available = shutil.which(tool) is not None
            row = Adw.SwitchRow(title=_(title),
                                subtitle=_(subtitle) if available else _("{tool} is not installed").format(tool=tool),
                                active=getattr(st, attr) and available, sensitive=available)
            row.connect("notify::active",
                        lambda r, _p, a=attr: (setattr(st, a, r.get_active()),
                                               self.window.state.save()))
            perf.add(row)
        page.add(perf)

        adv = Adw.PreferencesGroup(title=_("Advanced"))
        args = Adw.EntryRow(title=_("Extra runtime arguments"), text=st.extra_args)
        args.connect("changed", lambda r: (setattr(st, "extra_args", r.get_text()),
                                           self.window.state.save()))
        adv.add(args)
        env_buffer = Gtk.TextBuffer(text=st.extra_env)
        env_buffer.connect("changed", lambda b: (
            setattr(st, "extra_env", b.get_text(b.get_start_iter(), b.get_end_iter(), False)),
            self.window.state.save()))
        env_view = Gtk.TextView(buffer=env_buffer, monospace=True, top_margin=10,
                                bottom_margin=10, left_margin=12, right_margin=12)
        env_frame = Gtk.ScrolledWindow(child=env_view, min_content_height=90,
                                       css_classes=["card"])
        env_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6, margin_top=12)
        env_box.append(Gtk.Label(label=_("Environment variables (one KEY=VALUE per line)"),
                                 xalign=0, css_classes=["dim-label", "caption"]))
        env_box.append(env_frame)
        adv.add(env_box)
        page.add(adv)

        runtime = Adw.PreferencesGroup(
            title=_("Runtime"),
            description=_("On Linux the runtime is compiled locally from your own default.xex; no game code is downloaded."))
        self.runtime_row = Adw.ActionRow(title=_("Native runtime"))
        rebuild = Gtk.Button(label=_("Rebuild"), valign=Gtk.Align.CENTER, css_classes=["pill"])
        rebuild.connect("clicked", lambda _b: self._start_build())
        self.runtime_row.add_suffix(rebuild)
        runtime.add(self.runtime_row)
        native = Adw.SwitchRow(
            title=_("Optimize for this CPU (experimental)"),
            subtitle=_("Compiles with every instruction your processor supports (AVX2, FMA...). "
                       "The gain is usually small and the runtime will not run on other PCs. "
                       "Rebuild to apply."),
            active=st.native_cpu)

        def toggle_native(row, _param):
            st.native_cpu = row.get_active()
            self.window.state.save()
            self.refresh()
            if backend.runtime_native_cpu() not in (None, st.native_cpu):
                self.window.toast(_("Rebuild the runtime to apply this change"))

        native.connect("notify::active", toggle_native)
        runtime.add(native)
        self.toolchain_row = Adw.ActionRow(title=_("Recompilation toolchain"))
        runtime.add(self.toolchain_row)
        page.add(runtime)
        return page

    # ------------------------------------------------------------------ state
    def installed_root(self) -> Path | None:
        path = self.state.installed_path
        if path and (Path(path) / "default.xex").is_file():
            return Path(path)
        return None

    def refresh(self) -> None:
        root = self.installed_root()
        runtime = backend.runtime_binary(self.game.id)
        busy = self.job is not None
        running = self.session is not None and self.session.running()

        if not self.game.playable:
            self.play_button.set_label(_("COMING SOON"))
            self.play_button.set_sensitive(False)
            self.badge.set_label(_("IN DEVELOPMENT"))
        elif running:
            self.play_button.set_label(_("STOP"))
            self.play_button.remove_css_class("suggested-action")
            self.play_button.add_css_class("destructive-action")
            self.badge.set_label(_("PLAYING"))
        else:
            self.play_button.remove_css_class("destructive-action")
            self.play_button.add_css_class("suggested-action")
            if root is None:
                self.play_button.set_label(_("SET UP"))
                self.badge.set_label(_("NOT INSTALLED"))
            elif not runtime.is_file():
                self.play_button.set_label(_("BUILD RUNTIME"))
                self.badge.set_label(_("RUNTIME MISSING"))
            else:
                self.play_button.set_label(_("PLAY"))
                self.badge.set_label(self.game.status.upper() + " " + self.game.runtime_version)
            self.play_button.set_sensitive(not busy)
        self.more_button.set_sensitive(root is not None and not busy and not running)

        if running:
            self.status_label.set_label(_("Running"))
        elif root is None and self.game.playable:
            self.status_label.set_label(_("Requires your Xbox 360 ISO"))
        else:
            self.status_label.set_label("")

        self.stat_values["playtime"].set_label(backend.format_playtime(self.state.playtime_seconds))
        self.stat_values["last"].set_label(backend.format_last_played(self.state.last_played))
        self.stat_values["runtime"].set_label(self.game.runtime_version)
        self.stat_values["status"].set_label(_("Compiled") if runtime.is_file() else _("Not built"))
        self.location_row.set_subtitle(str(root) if root else _("Not installed"))
        if hasattr(self, "runtime_row"):
            if runtime.is_file():
                mode = backend.runtime_native_cpu()
                self.runtime_row.set_subtitle(
                    _("Optimized for this CPU") if mode else _("Generic x86-64 build"))
            else:
                self.runtime_row.set_subtitle(_("Not built yet"))
            self.toolchain_row.set_subtitle(_("Ready") if backend.toolchain_ready()
                                            else _("Will be prepared on first build"))
        self.window.update_sidebar(self.game.id)

    # ------------------------------------------------------------------ jobs
    def _run_job(self, title: str, work: Callable[[backend.Job], object],
                 done: Callable[[object], None] | None = None) -> None:
        self.log_buffer.set_text("")
        self.progress_group.set_title(title)
        self.progress_group.set_visible(True)
        self.progress_bar.set_fraction(0)
        self.progress_bar.set_text(_("Starting"))

        def progress(fraction: float, label: str) -> None:
            idle(self._set_progress, fraction, label)

        def log(line: str) -> None:
            idle(self._append_log, line)

        self.job = backend.Job(progress, log)
        self.refresh()
        job = self.job

        def runner() -> None:
            try:
                result = work(job)
                idle(self._job_finished, None, result, done)
            except backend.Cancelled:
                idle(self._job_finished, _("Cancelled"), None, None)
            except Exception as error:  # surfaced to the user
                idle(self._job_finished, str(error), None, None)

        threading.Thread(target=runner, daemon=True).start()

    def _set_progress(self, fraction: float, label: str) -> None:
        self.progress_bar.set_fraction(max(0.0, min(1.0, fraction)))
        self.progress_bar.set_text(f"{label} - {fraction * 100:.0f}%")

    def _append_log(self, line: str) -> None:
        end = self.log_buffer.get_end_iter()
        self.log_buffer.insert(end, line + "\n")
        if self.log_buffer.get_line_count() > 4000:
            start = self.log_buffer.get_start_iter()
            cut = self.log_buffer.get_iter_at_line(1000)[1]
            self.log_buffer.delete(start, cut)
        adj = self.log_scroller.get_vadjustment()
        adj.set_value(adj.get_upper())

    def _job_finished(self, error: str | None, result, done) -> None:
        self.job = None
        if error:
            self.progress_bar.set_text(error)
            self.window.alert(_("Operation did not complete"), error)
        else:
            self.progress_group.set_visible(False)
            if done:
                done(result)
        self.refresh()

    # ------------------------------------------------------------------ actions
    def _on_primary(self, _button) -> None:
        if self.session is not None and self.session.running():
            self.session.stop()
            return
        if self.installed_root() is None:
            self._choose_setup()
        elif not backend.runtime_binary(self.game.id).is_file():
            self._start_build()
        elif not self.state.language_chosen:
            self.window.choose_language(self.game, self._language_selected)
        else:
            self._launch()

    def _language_selected(self, profile: str) -> None:
        self.settings.profile = profile
        self.settings.xbox_language = backend.language_entry(profile)[1]
        backend.save_settings(self.game.id, self.settings)
        self.state.language_chosen = True
        self.window.state.save()
        if profile in getattr(self, "game_language_rows", {}):
            self.game_language_rows[profile][1].set_active(True)
        self._launch()

    def _choose_setup(self) -> None:
        dialog = Adw.AlertDialog(
            heading=_("Set up {name}").format(name=self.game.name),
            body=_("Install from your Xbox 360 disc image, or use a folder you already extracted. The ISO is only read, never modified."))
        dialog.add_response("cancel", _("Cancel"))
        dialog.add_response("folder", _("Use Extracted Folder"))
        dialog.add_response("iso", _("Install from ISO"))
        dialog.set_response_appearance("iso", Adw.ResponseAppearance.SUGGESTED)
        dialog.set_default_response("iso")
        dialog.connect("response", self._on_setup_response)
        dialog.present(self.window)

    def _on_setup_response(self, _dialog, response: str) -> None:
        if response == "iso":
            chooser = Gtk.FileDialog(title=_("Select Xbox 360 ISO"))
            iso_filter = Gtk.FileFilter(name=_("Xbox 360 disc image (*.iso)"))
            iso_filter.add_pattern("*.iso")
            iso_filter.add_pattern("*.ISO")
            filters = Gio.ListStore.new(Gtk.FileFilter)
            filters.append(iso_filter)
            chooser.set_filters(filters)
            chooser.open(self.window, None, self._on_iso_chosen)
        elif response == "folder":
            Gtk.FileDialog(title=_("Select extracted game folder")).select_folder(
                self.window, None, self._on_folder_chosen)

    def _on_iso_chosen(self, chooser: Gtk.FileDialog, result) -> None:
        try:
            iso = Path(chooser.open_finish(result).get_path())
        except GLib.Error:
            return
        destination = Path(self.window.state.library) / self.game.id

        def work(job):
            backend.install_from_iso(job, self.game, iso, destination)
            return destination

        self._run_job(_("Installing from ISO"), work, self._installed)

    def _on_folder_chosen(self, chooser: Gtk.FileDialog, result) -> None:
        try:
            folder = Path(chooser.select_folder_finish(result).get_path())
        except GLib.Error:
            return

        def work(job):
            problems = backend.verify_game(job, self.game, folder)
            if problems:
                raise RuntimeError("; ".join(problems))
            return folder

        self._run_job(_("Checking game folder"), work, self._installed)

    def _installed(self, root: Path) -> None:
        self.state.installed_path = str(root)
        self.window.state.save()
        self.window.toast(_("{name} is installed").format(name=self.game.name))
        if not backend.runtime_binary(self.game.id).is_file():
            self._start_build()

    def _start_build(self) -> None:
        root = self.installed_root()
        if root is None:
            self.window.alert(_("Game not installed"), _("Set up the game before building the runtime."))
            return
        self.stack.set_visible_child_name("overview")
        self._run_job(_("Building native runtime"),
                      lambda job: backend.build_runtime(job, root, self.state.native_cpu),
                      lambda _r: self.window.toast(_("Runtime built")))

    def _on_verify(self) -> None:
        root = self.installed_root()
        if root is None:
            return

        def work(job):
            return backend.verify_game(job, self.game, root)

        def done(problems):
            if problems:
                self.window.alert(_("Some files are damaged"), "\n".join(problems))
            else:
                self.window.toast(_("All game files verified"))

        self._run_job(_("Verifying game files"), work, done)

    def _launch(self) -> None:
        backend.save_settings(self.game.id, self.settings)
        try:
            self.session = backend.GameSession(self.game, self.state, self.settings,
                                               lambda code, secs: idle(self._exited, code, secs))
        except OSError as error:
            self.window.alert(_("Could not start the game"), str(error))
            return
        self.state.last_played = time.time()
        self.window.state.save()
        self.refresh()

    def _exited(self, code: int, seconds: float) -> None:
        self.state.playtime_seconds += int(seconds)
        self.window.state.save()
        self.session = None
        self.refresh()
        if code not in (0, -15, 143) and seconds < 15:
            self.window.alert(_("The game closed unexpectedly"),
                              _("Exit code {code}. Check the log for details.").format(code=code),
                              extra=("log", _("View Log"), self._on_view_log))

    def _on_open_folder(self) -> None:
        root = self.installed_root()
        if root:
            Gio.AppInfo.launch_default_for_uri(root.as_uri(), None)

    def _on_open_saves(self) -> None:
        saves = backend.DATA_HOME / "saves" / self.game.id
        saves.mkdir(parents=True, exist_ok=True)
        Gio.AppInfo.launch_default_for_uri(saves.as_uri(), None)

    def _on_view_log(self) -> None:
        log = backend.STATE_HOME / self.game.id / "logs" / "runtime.log"
        self.window.show_log(f"{self.game.name} - runtime.log", log)

    def _on_remove(self) -> None:
        dialog = Adw.AlertDialog(
            heading=_("Remove from library?"),
            body=_("The launcher forgets this installation. Game files on disk and your saves are kept."))
        dialog.add_response("cancel", _("Cancel"))
        dialog.add_response("remove", _("Remove"))
        dialog.set_response_appearance("remove", Adw.ResponseAppearance.DESTRUCTIVE)

        def respond(_d, response):
            if response == "remove":
                self.state.installed_path = ""
                self.window.state.save()
                self.refresh()

        dialog.connect("response", respond)
        dialog.present(self.window)


class LauncherWindow(Adw.ApplicationWindow):
    def __init__(self, app: Adw.Application):
        super().__init__(application=app, title=APP_NAME, default_width=1180,
                         default_height=780)
        self.set_size_request(400, 520)
        self.state = backend.LauncherState.load()
        i18n.set_language(self.state.ui_language or i18n.system_language())
        self.games = backend.load_catalog()
        self.pages: dict[str, GamePage] = {}
        self.rows: dict[str, Adw.ActionRow] = {}

        self.toasts = Adw.ToastOverlay()
        split = Adw.NavigationSplitView(min_sidebar_width=240, max_sidebar_width=300)
        self.toasts.set_child(split)
        self.set_content(self.toasts)

        breakpoint = Adw.Breakpoint.new(Adw.BreakpointCondition.parse("max-width: 720sp"))
        breakpoint.add_setter(split, "collapsed", True)
        self.add_breakpoint(breakpoint)
        self.split = split

        # Sidebar: library.
        side_view = Adw.ToolbarView()
        side_header = Adw.HeaderBar()
        brand = Gtk.Box(spacing=8)
        brand_icon = ICON_FILE
        if brand_icon.is_file():
            pic = Gtk.Image.new_from_file(str(brand_icon))
            pic.set_pixel_size(22)
            brand.append(pic)
        brand.append(Gtk.Label(label=APP_NAME, css_classes=["heading"]))
        side_header.set_title_widget(brand)
        menu = Gio.Menu()
        menu.append(_("Library Folder"), "app.library")
        menu.append(_("About TitanJack"), "app.about")
        side_header.pack_end(Gtk.MenuButton(icon_name="open-menu-symbolic", menu_model=menu,
                                            tooltip_text=_("Main menu")))
        side_view.add_top_bar(side_header)

        self.list = Gtk.ListBox(css_classes=["navigation-sidebar"])
        self.list.connect("row-selected", self._on_row_selected)
        for game in self.games:
            row = Adw.ActionRow(title=game.name, activatable=True)
            if game.icon.is_file():
                icon = Gtk.Image.new_from_file(str(game.icon))
                icon.set_pixel_size(40)
                icon.add_css_class("sidebar-icon")
                row.add_prefix(icon)
            row.game_id = game.id
            self.rows[game.id] = row
            self.list.append(row)
        side_scroll = Gtk.ScrolledWindow(child=self.list, vexpand=True)
        side_view.set_content(side_scroll)
        split.set_sidebar(Adw.NavigationPage(title=_("Library"), child=side_view))

        # Content.
        self.content_view = Adw.ToolbarView()
        self.content_header = Adw.HeaderBar()
        self.switcher = Adw.ViewSwitcher(policy=Adw.ViewSwitcherPolicy.WIDE)
        self.content_header.set_title_widget(self.switcher)
        self.content_view.add_top_bar(self.content_header)
        self.switcher_bar = Adw.ViewSwitcherBar()
        self.content_view.add_bottom_bar(self.switcher_bar)
        breakpoint.add_setter(self.switcher_bar, "reveal", True)
        self.content_page = Adw.NavigationPage(title="Game", child=self.content_view)
        split.set_content(self.content_page)

        for game in self.games:
            self.pages[game.id] = GamePage(self, game)
        first = self.list.get_row_at_index(0)
        if first:
            self.list.select_row(first)

        self.connect("close-request", self._on_close)
        GLib.timeout_add_seconds(30, self._tick)

    def _tick(self) -> bool:
        for page in self.pages.values():
            if page.session and page.session.running():
                page.refresh()
        return True

    def _on_row_selected(self, _list, row) -> None:
        if row is None:
            return
        page = self.pages[row.game_id]
        self.content_view.set_content(page)
        self.switcher.set_stack(page.stack)
        self.switcher_bar.set_stack(page.stack)
        self.content_page.set_title(page.game.name)
        self.split.set_show_content(True)

    def update_sidebar(self, game_id: str) -> None:
        row = self.rows.get(game_id)
        page = self.pages.get(game_id)
        if not row:
            return
        game = next(g for g in self.games if g.id == game_id)
        if not game.playable:
            row.set_subtitle(_("In development"))
        elif page and page.session and page.session.running():
            row.set_subtitle(_("Playing"))
        elif page and page.job:
            row.set_subtitle(_("Working..."))
        elif page and page.installed_root():
            row.set_subtitle(_("Installed"))
        elif self.state.game(game_id).installed_path:
            row.set_subtitle(_("Installed"))
        else:
            row.set_subtitle(_("Not installed"))

    def set_ui_language(self, code: str) -> bool:
        if any(p.job or (p.session and p.session.running()) for p in self.pages.values()):
            # Rebuilding the window would drop the running job/game tracking.
            i18n.set_language(code)
            self.state.ui_language = code
            self.state.save()
            self.toast(_("Language changed"))
            return False
        self.state.ui_language = code
        self.state.save()
        selected = self.list.get_selected_row()
        game_id = selected.game_id if selected else None
        app = self.get_application()
        replacement = LauncherWindow(app)
        if game_id and game_id in replacement.rows:
            replacement.list.select_row(replacement.rows[game_id])
            replacement.pages[game_id].stack.set_visible_child_name("languages")
        replacement.set_default_size(self.get_width(), self.get_height())
        replacement.present()
        replacement.toast(_("Language changed"))
        self.destroy()
        return False

    def toast(self, text: str) -> None:
        self.toasts.add_toast(Adw.Toast(title=text, timeout=3))

    def alert(self, heading: str, body: str, extra: tuple | None = None) -> None:
        dialog = Adw.AlertDialog(heading=heading, body=body)
        dialog.add_response("ok", _("OK"))
        if extra:
            dialog.add_response(extra[0], extra[1])
            dialog.connect("response", lambda _d, r: extra[2]() if r == extra[0] else None)
        dialog.present(self)

    def choose_language(self, game: GameInfo, callback: Callable[[str], None]) -> None:
        dialog = Adw.AlertDialog(heading=_("Choose your game language"),
                                 body=_("You can change it later in Languages."))
        group = Gtk.ListBox(css_classes=["boxed-list"], selection_mode=Gtk.SelectionMode.NONE)
        first_check: Gtk.CheckButton | None = None
        # Pre-select the disc language matching the launcher language when possible.
        ui_code = i18n.current_language()
        default = ui_code if ui_code in ("es", "en") else "en"
        chosen = {"profile": default}
        for profile, _xbox, native, english, needs_pack in backend.LANGUAGES:
            if needs_pack:
                continue
            check = Gtk.CheckButton(group=first_check, active=profile == default)
            first_check = first_check or check
            check.connect("toggled", lambda c, p=profile: c.get_active() and chosen.update(profile=p))
            row = Adw.ActionRow(title=native, subtitle=english, activatable_widget=check)
            row.add_prefix(check)
            group.append(row)
        dialog.set_extra_child(group)
        dialog.add_response("cancel", _("Cancel"))
        dialog.add_response("play", _("Play"))
        dialog.set_response_appearance("play", Adw.ResponseAppearance.SUGGESTED)
        dialog.connect("response", lambda _d, r: callback(chosen["profile"]) if r == "play" else None)
        dialog.present(self)

    def show_log(self, title: str, path: Path) -> None:
        try:
            text = path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            self.alert(_("No log yet"), _("Play the game once with logging enabled."))
            return
        lines = text.splitlines()
        if len(lines) > 3000:
            text = "\n".join([_("[...] showing the last 3000 lines"), *lines[-3000:]])
        dialog = Adw.Dialog(title=title, content_width=900, content_height=600)
        view = Adw.ToolbarView()
        header = Adw.HeaderBar()
        open_btn = Gtk.Button(icon_name="folder-open-symbolic", tooltip_text=_("Open log folder"))
        open_btn.connect("clicked", lambda _b: Gio.AppInfo.launch_default_for_uri(
            path.parent.as_uri(), None))
        header.pack_start(open_btn)
        copy_btn = Gtk.Button(icon_name="edit-copy-symbolic", tooltip_text=_("Copy to clipboard"))
        copy_btn.connect("clicked", lambda _b: (self.get_clipboard().set(text),
                                                self.toast(_("Log copied"))))
        header.pack_start(copy_btn)
        view.add_top_bar(header)
        buffer = Gtk.TextBuffer(text=text)
        text_view = Gtk.TextView(buffer=buffer, editable=False, monospace=True,
                                 css_classes=["log-view"], top_margin=10, left_margin=12,
                                 right_margin=12, bottom_margin=10)
        scroller = Gtk.ScrolledWindow(child=text_view, vexpand=True)
        view.set_content(scroller)
        dialog.set_child(view)
        dialog.present(self)
        GLib.idle_add(lambda: (scroller.get_vadjustment().set_value(
            scroller.get_vadjustment().get_upper()), False)[1])

    def show_library_settings(self) -> None:
        dialog = Adw.PreferencesDialog(title=_("Library"))
        page = Adw.PreferencesPage(title=_("Library"), icon_name="folder-symbolic")
        group = Adw.PreferencesGroup(
            title=_("Game library"),
            description=_("New installations from an ISO are extracted here. Saves are stored separately and are never moved."))
        row = Adw.ActionRow(title=_("Folder"), subtitle=self.state.library, subtitle_selectable=True)
        change = Gtk.Button(label=_("Change"), valign=Gtk.Align.CENTER, css_classes=["pill"])

        def chosen(chooser, result):
            try:
                folder = chooser.select_folder_finish(result).get_path()
            except GLib.Error:
                return
            self.state.library = folder
            self.state.save()
            row.set_subtitle(folder)

        change.connect("clicked", lambda _b: Gtk.FileDialog(title=_("Choose library folder"))
                       .select_folder(self, None, chosen))
        row.add_suffix(change)
        group.add(row)
        page.add(group)

        integration = Adw.PreferencesGroup(title=_("Desktop"))
        menu_row = Adw.SwitchRow(title=_("Show in applications menu"),
                                 subtitle=str(desktop.DESKTOP_FILE),
                                 active=self.state.desktop_integration and desktop.is_integrated())

        def toggle_menu(row, _param):
            enabled = row.get_active()
            self.state.desktop_integration = enabled
            self.state.save()
            try:
                if enabled:
                    desktop.install()
                else:
                    desktop.uninstall()
            except OSError as error:
                self.alert(_("Operation did not complete"), str(error))

        menu_row.connect("notify::active", toggle_menu)
        integration.add(menu_row)
        page.add(integration)

        paths = Adw.PreferencesGroup(title=_("Data locations"))
        for title, path in ((_("Saves"), backend.DATA_HOME / "saves"),
                            (_("Game settings"), backend.CONFIG_HOME),
                            (_("Logs"), backend.STATE_HOME)):
            paths.add(Adw.ActionRow(title=title, subtitle=str(path), subtitle_selectable=True))
        page.add(paths)
        dialog.add(page)
        dialog.present(self)

    def _on_close(self, _window) -> bool:
        running = [p for p in self.pages.values() if p.session and p.session.running()]
        if not running:
            return False
        dialog = Adw.AlertDialog(heading=_("A game is still running"),
                                 body=_("Closing the launcher keeps the game running, but its play time for this session will not be recorded."))
        dialog.add_response("cancel", _("Keep Launcher Open"))
        dialog.add_response("close", _("Close Anyway"))
        dialog.set_response_appearance("close", Adw.ResponseAppearance.DESTRUCTIVE)
        dialog.connect("response", lambda _d, r: r == "close" and self.destroy())
        dialog.present(self)
        return True


class LauncherApp(Adw.Application):
    def __init__(self):
        super().__init__(application_id=APP_ID, flags=Gio.ApplicationFlags.DEFAULT_FLAGS)
        self.connect("activate", self._on_activate)
        for name, handler in (("library", lambda *_: self.props.active_window.show_library_settings()),
                              ("about", lambda *_: self._about()),
                              ("quit", lambda *_: self.quit())):
            action = Gio.SimpleAction.new(name, None)
            action.connect("activate", handler)
            self.add_action(action)
        self.set_accels_for_action("app.quit", ["<Control>q"])

    def _on_activate(self, _app) -> None:
        # Make the bundled icon resolvable by name (about dialog, window icon).
        theme = Gtk.IconTheme.get_for_display(Gdk.Display.get_default())
        theme.add_search_path(str(ICON_FILE.parent))
        Gtk.Window.set_default_icon_name(APP_ID)
        provider = Gtk.CssProvider()
        provider.load_from_data(CSS)
        Gtk.StyleContext.add_provider_for_display(Gdk.Display.get_default(), provider,
                                                  Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
        Adw.StyleManager.get_default().set_color_scheme(Adw.ColorScheme.PREFER_DARK)
        window = self.props.active_window or LauncherWindow(self)
        window.present()
        # Self-integrate into the applications menu (and repair the entry if
        # this folder was moved since the last launch).
        if window.state.desktop_integration:
            try:
                first_time = not desktop.DESKTOP_FILE.exists()
                if desktop.install():
                    window.toast(_("TitanJack was added to your applications menu")
                                 if first_time else _("Applications menu entry updated"))
            except OSError as error:
                print(f"titanjack: could not create the menu entry: {error}")

    def _about(self) -> None:
        about = Adw.AboutDialog(
            application_name=APP_NAME,
            application_icon=APP_ID,
            version=VERSION,
            developer_name="TitanJack contributors",
            website=REPO_URL,
            issue_url=REPO_URL + "/issues",
            license_type=Gtk.License.CUSTOM,
            copyright="© 2026 TitanJack (danx_7)",
            license="TitanJack is distributed under the ISC License (see LICENSE).\n"
                    "Copyright (c) 2026 TitanJack (danx_7 / danielnop) - TitanJack launcher "
                    "and Linux port.\n"
                    "Copyright (c) 2026 Alex \"OAleex\" Félix - original MojoRecomp code.\n\n"
                    "The license does not cover game code, game data, names, logos, "
                    "characters or artwork owned by other rights holders.",
            comments=_("Native Linux launcher for the MojoRecomp ports. You must provide your own legally obtained Xbox 360 game."))
        about.add_credit_section("MojoRecomp", [
            "OAleex and the MojoRecomp contributors https://github.com/OAleex/MojoRecomp",
        ])
        about.add_credit_section("Recompilation tools", [
            "XenonRecomp / XenosRecomp (hedge-dev) https://github.com/hedge-dev",
        ])
        about.add_legal_section(
            "Crash Bandicoot",
            None,
            Gtk.License.CUSTOM,
            "Crash Bandicoot, Crash of the Titans and Crash: Mind Over Mutant, including "
            "their names, logos, characters and artwork, are trademarks and copyrights of "
            "Activision Publishing, Inc. Crash of the Titans was developed by Radical "
            "Entertainment. TitanJack is an unofficial fan project and is not affiliated "
            "with or endorsed by Activision. The application icon is fan artwork based on "
            "the game's mask character and remains the property of its rights holders.")
        about.present(self.props.active_window)


def main() -> int:
    return LauncherApp().run(None)
