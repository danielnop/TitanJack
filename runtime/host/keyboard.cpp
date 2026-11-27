#include "keyboard.h"

#if defined(_WIN32)
#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
#include <windows.h>

bool HostKeyboard_Down(int virtualKey)
{
    return (GetAsyncKeyState(virtualKey) & 0x8000) != 0;
}
#else
#include <SDL3/SDL.h>

namespace {

SDL_Scancode ToScancode(int vk)
{
    if (vk >= 'A' && vk <= 'Z')
        return static_cast<SDL_Scancode>(SDL_SCANCODE_A + (vk - 'A'));
    if (vk >= '1' && vk <= '9')
        return static_cast<SDL_Scancode>(SDL_SCANCODE_1 + (vk - '1'));
    if (vk == '0')
        return SDL_SCANCODE_0;
    if (vk >= VK_F1 && vk <= VK_F12)
        return static_cast<SDL_Scancode>(SDL_SCANCODE_F1 + (vk - VK_F1));
    switch (vk)
    {
        case VK_BACK: return SDL_SCANCODE_BACKSPACE;
        case VK_TAB: return SDL_SCANCODE_TAB;
        case VK_RETURN: return SDL_SCANCODE_RETURN;
        case VK_PAUSE: return SDL_SCANCODE_PAUSE;
        case VK_ESCAPE: return SDL_SCANCODE_ESCAPE;
        case VK_SPACE: return SDL_SCANCODE_SPACE;
        case VK_PRIOR: return SDL_SCANCODE_PAGEUP;
        case VK_NEXT: return SDL_SCANCODE_PAGEDOWN;
        case VK_END: return SDL_SCANCODE_END;
        case VK_HOME: return SDL_SCANCODE_HOME;
        case VK_LEFT: return SDL_SCANCODE_LEFT;
        case VK_UP: return SDL_SCANCODE_UP;
        case VK_RIGHT: return SDL_SCANCODE_RIGHT;
        case VK_DOWN: return SDL_SCANCODE_DOWN;
        case VK_INSERT: return SDL_SCANCODE_INSERT;
        case VK_DELETE: return SDL_SCANCODE_DELETE;
        case VK_LSHIFT: return SDL_SCANCODE_LSHIFT;
        case VK_RSHIFT: return SDL_SCANCODE_RSHIFT;
        case VK_LCONTROL: return SDL_SCANCODE_LCTRL;
        case VK_RCONTROL: return SDL_SCANCODE_RCTRL;
        case VK_LMENU: return SDL_SCANCODE_LALT;
        case VK_RMENU: return SDL_SCANCODE_RALT;
        case VK_OEM_1: return SDL_SCANCODE_SEMICOLON;
        case VK_OEM_PLUS: return SDL_SCANCODE_EQUALS;
        case VK_OEM_COMMA: return SDL_SCANCODE_COMMA;
        case VK_OEM_MINUS: return SDL_SCANCODE_MINUS;
        case VK_OEM_PERIOD: return SDL_SCANCODE_PERIOD;
        case VK_OEM_2: return SDL_SCANCODE_SLASH;
        case VK_OEM_3: return SDL_SCANCODE_GRAVE;
        case VK_OEM_4: return SDL_SCANCODE_LEFTBRACKET;
        case VK_OEM_5: return SDL_SCANCODE_BACKSLASH;
        case VK_OEM_6: return SDL_SCANCODE_RIGHTBRACKET;
        case VK_OEM_7: return SDL_SCANCODE_APOSTROPHE;
        default: return SDL_SCANCODE_UNKNOWN;
    }
}

} // namespace

bool HostKeyboard_Down(int virtualKey)
{
    if (!SDL_WasInit(SDL_INIT_VIDEO))
        return false;
    int count = 0;
    const bool* keys = SDL_GetKeyboardState(&count);
    if (!keys)
        return false;
    const auto check = [&](SDL_Scancode code) {
        return code != SDL_SCANCODE_UNKNOWN && static_cast<int>(code) < count && keys[code];
    };
    switch (virtualKey)
    {
        case VK_SHIFT: return check(SDL_SCANCODE_LSHIFT) || check(SDL_SCANCODE_RSHIFT);
        case VK_CONTROL: return check(SDL_SCANCODE_LCTRL) || check(SDL_SCANCODE_RCTRL);
        case VK_MENU: return check(SDL_SCANCODE_LALT) || check(SDL_SCANCODE_RALT);
        default: return check(ToScancode(virtualKey));
    }
}
#endif
