import sys


def _cli() -> int | None:
    args = sys.argv[1:]
    if "--install-desktop" in args or "--uninstall-desktop" in args:
        from . import desktop
        if "--install-desktop" in args:
            from .backend import LauncherState
            state = LauncherState.load()
            state.desktop_integration = True
            state.save()
            changed = desktop.install()
            print(("Installed " if changed else "Already up to date: ") + str(desktop.DESKTOP_FILE))
        else:
            removed = desktop.uninstall()
            print("Removed TitanJack from the applications menu" if removed
                  else "TitanJack was not in the applications menu")
            # Remember the choice so the next launch does not re-add it.
            from .backend import LauncherState
            state = LauncherState.load()
            state.desktop_integration = False
            state.save()
        return 0
    return None


code = _cli()
if code is None:
    from .app import main
    code = main()
sys.exit(code)
