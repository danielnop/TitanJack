// SDL3 implementation of the host window seam (non-Windows platforms).
//
// Mirrors host/window.cpp: a dedicated owner thread creates the window, pumps
// events and publishes resize state; callers never see SDL types. The native
// handle returned to the presenter is the SDL_Window*, which vk_presenter uses
// with SDL_Vulkan_CreateSurface.
#include "window.h"

#include <SDL3/SDL.h>

#include <algorithm>
#include <atomic>
#include <chrono>
#include <condition_variable>
#include <cstdlib>
#include <cwchar>
#include <mutex>
#include <string>
#include <thread>

#include "../kernel/klog.h"
#include "../debug_mode.h"

namespace {

std::atomic<SDL_Window*> g_window{nullptr};
std::atomic<bool> g_alive{false};
std::atomic<bool> g_shutdownRequested{false};
std::atomic<bool> g_titlePending{false};
std::mutex g_titleMutex;
std::string g_pendingTitle;
std::thread g_windowThread;
std::mutex g_windowInitMutex;
std::condition_variable g_windowInitCv;
bool g_windowInitDone = false;
bool g_windowInitOk = false;
std::atomic<uint32_t> g_clientWidth{0};
std::atomic<uint32_t> g_clientHeight{0};
std::atomic<uint64_t> g_resizeGeneration{0};
std::atomic<bool> g_minimized{false};
std::atomic<bool> g_focused{false};

void PublishClientExtent(SDL_Window* window, bool minimized)
{
    int width = 0;
    int height = 0;
    if (!minimized)
        SDL_GetWindowSizeInPixels(window, &width, &height);
    width = std::max(0, width);
    height = std::max(0, height);
    g_clientWidth.store(static_cast<uint32_t>(width), std::memory_order_release);
    g_clientHeight.store(static_cast<uint32_t>(height), std::memory_order_release);
    g_minimized.store(minimized || width == 0 || height == 0, std::memory_order_release);
    g_resizeGeneration.fetch_add(1, std::memory_order_acq_rel);
}

std::string WideToUtf8(const wchar_t* text)
{
    std::string out;
    for (; text && *text; ++text)
    {
        uint32_t cp = static_cast<uint32_t>(*text);
        if (cp < 0x80)
        {
            out.push_back(static_cast<char>(cp));
        }
        else if (cp < 0x800)
        {
            out.push_back(static_cast<char>(0xC0 | (cp >> 6)));
            out.push_back(static_cast<char>(0x80 | (cp & 0x3F)));
        }
        else if (cp < 0x10000)
        {
            out.push_back(static_cast<char>(0xE0 | (cp >> 12)));
            out.push_back(static_cast<char>(0x80 | ((cp >> 6) & 0x3F)));
            out.push_back(static_cast<char>(0x80 | (cp & 0x3F)));
        }
        else
        {
            out.push_back(static_cast<char>(0xF0 | (cp >> 18)));
            out.push_back(static_cast<char>(0x80 | ((cp >> 12) & 0x3F)));
            out.push_back(static_cast<char>(0x80 | ((cp >> 6) & 0x3F)));
            out.push_back(static_cast<char>(0x80 | (cp & 0x3F)));
        }
    }
    return out;
}

void HandleCloseRequest(SDL_Window* window)
{
    const bool shutdownRequested = g_shutdownRequested.load(std::memory_order_acquire);
    g_alive.store(false, std::memory_order_release);
    if (!shutdownRequested)
    {
        KLOG("host window closed by user; terminating runtime\n");
        // Guest threads are still running; skip static destructors like
        // ExitProcess does on Windows.
        std::quick_exit(0);
    }
    (void)window;
}

void WindowThreadMain(uint32_t width, uint32_t height, bool hidden, bool fullscreen)
{
    if (!SDL_InitSubSystem(SDL_INIT_VIDEO | SDL_INIT_EVENTS))
    {
        KLOG("host window: SDL video init failed: %s\n", SDL_GetError());
        std::lock_guard lock(g_windowInitMutex);
        g_windowInitOk = false;
        g_windowInitDone = true;
        g_windowInitCv.notify_all();
        return;
    }

    SDL_WindowFlags flags = SDL_WINDOW_VULKAN | SDL_WINDOW_RESIZABLE |
                            SDL_WINDOW_HIGH_PIXEL_DENSITY;
    if (hidden)
        flags |= SDL_WINDOW_HIDDEN;
    if (fullscreen)
        flags |= SDL_WINDOW_FULLSCREEN;

    SDL_Window* window = SDL_CreateWindow("MojoRecomp - Crash of the Titans",
                                          static_cast<int>(width),
                                          static_cast<int>(height), flags);
    {
        std::lock_guard lock(g_windowInitMutex);
        g_window.store(window, std::memory_order_release);
        g_windowInitOk = window != nullptr;
        if (window)
        {
            g_alive.store(true, std::memory_order_release);
            PublishClientExtent(window, false);
        }
        g_windowInitDone = true;
    }
    g_windowInitCv.notify_all();

    if (!window)
    {
        KLOG("host window creation failed: %s\n", SDL_GetError());
        return;
    }

    KLOG("host window ready: sdl=%p client=%ux%u hidden=%u fullscreen=%u driver=%s\n",
         static_cast<void*>(window), width, height, hidden ? 1u : 0u,
         fullscreen ? 1u : 0u, SDL_GetCurrentVideoDriver());

    using Clock = std::chrono::steady_clock;
    auto nextHotkeyPoll = Clock::now();
    while (!g_shutdownRequested.load(std::memory_order_acquire))
    {
        SDL_Event event;
        // 8 ms matches the Win32 debug timer cadence.
        if (SDL_WaitEventTimeout(&event, 8))
        {
            do
            {
                switch (event.type)
                {
                    case SDL_EVENT_QUIT:
                    case SDL_EVENT_WINDOW_CLOSE_REQUESTED:
                        HandleCloseRequest(window);
                        break;
                    case SDL_EVENT_WINDOW_PIXEL_SIZE_CHANGED:
                    case SDL_EVENT_WINDOW_RESIZED:
                    case SDL_EVENT_WINDOW_RESTORED:
                    case SDL_EVENT_WINDOW_MAXIMIZED:
                    case SDL_EVENT_WINDOW_ENTER_FULLSCREEN:
                    case SDL_EVENT_WINDOW_LEAVE_FULLSCREEN:
                        PublishClientExtent(window, false);
                        break;
                    case SDL_EVENT_WINDOW_MINIMIZED:
                        PublishClientExtent(window, true);
                        break;
                    case SDL_EVENT_WINDOW_FOCUS_GAINED:
                        g_focused.store(true, std::memory_order_release);
                        break;
                    case SDL_EVENT_WINDOW_FOCUS_LOST:
                        g_focused.store(false, std::memory_order_release);
                        break;
                    default:
                        break;
                }
            } while (SDL_PollEvent(&event));
        }

        if (g_titlePending.exchange(false, std::memory_order_acq_rel))
        {
            std::string title;
            {
                std::lock_guard lock(g_titleMutex);
                title = g_pendingTitle;
            }
            if (!title.empty())
                SDL_SetWindowTitle(window, title.c_str());
        }

        const auto now = Clock::now();
        if (now >= nextHotkeyPoll)
        {
            // Debug pause freezes guest time; hotkeys stay live on this thread.
            mojorecomp::debug::PollHotkeys();
            nextHotkeyPoll = now + std::chrono::milliseconds(8);
        }
    }

    g_alive.store(false, std::memory_order_release);
    g_window.store(nullptr, std::memory_order_release);
    SDL_DestroyWindow(window);
}

} // namespace

bool HostWindow_Init(uint32_t width, uint32_t height, bool hidden, bool fullscreen)
{
    static std::once_flag shutdownHook;
    std::call_once(shutdownHook, [] { std::atexit(HostWindow_Shutdown); });

    if (g_window.load(std::memory_order_acquire))
        return true;

    if (g_windowThread.joinable())
        g_windowThread.join();

    {
        std::lock_guard lock(g_windowInitMutex);
        g_windowInitDone = false;
        g_windowInitOk = false;
    }
    g_clientWidth.store(width, std::memory_order_release);
    g_clientHeight.store(height, std::memory_order_release);
    g_minimized.store(false, std::memory_order_release);
    g_focused.store(!hidden, std::memory_order_release);
    g_shutdownRequested.store(false, std::memory_order_release);
    g_resizeGeneration.store(0, std::memory_order_release);
    g_windowThread = std::thread(WindowThreadMain, width, height, hidden, fullscreen);

    std::unique_lock lock(g_windowInitMutex);
    g_windowInitCv.wait(lock, [] { return g_windowInitDone; });
    return g_windowInitOk;
}

void HostWindow_Pump()
{
    // The dedicated window thread owns and continuously pumps SDL events.
}

void HostWindow_Shutdown()
{
    g_shutdownRequested.store(true, std::memory_order_release);
    if (g_windowThread.joinable() &&
        g_windowThread.get_id() != std::this_thread::get_id())
        g_windowThread.join();
    g_window.store(nullptr, std::memory_order_release);
    g_alive.store(false, std::memory_order_release);
}

void* HostWindow_NativeHandle()
{
    return static_cast<void*>(g_window.load(std::memory_order_acquire));
}

bool HostWindow_Alive()
{
    return g_alive.load(std::memory_order_acquire) &&
           g_window.load(std::memory_order_acquire) != nullptr;
}

bool HostWindow_AcceptsInput()
{
    if (!g_window.load(std::memory_order_acquire) ||
        g_minimized.load(std::memory_order_acquire))
        return false;
    return g_focused.load(std::memory_order_acquire);
}

void HostWindow_SetTitle(const wchar_t* title)
{
    if (!g_window.load(std::memory_order_acquire) || !title || !*title)
        return;
    {
        std::lock_guard lock(g_titleMutex);
        g_pendingTitle = WideToUtf8(title);
    }
    g_titlePending.store(true, std::memory_order_release);
}

bool HostWindow_ConsumeResize(uint64_t& generation, uint32_t& width,
                              uint32_t& height, bool& minimized)
{
    const uint64_t current = g_resizeGeneration.load(std::memory_order_acquire);
    if (current == generation)
        return false;
    width = g_clientWidth.load(std::memory_order_acquire);
    height = g_clientHeight.load(std::memory_order_acquire);
    minimized = g_minimized.load(std::memory_order_acquire);
    generation = current;
    return true;
}
