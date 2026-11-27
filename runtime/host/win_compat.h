#pragma once

// Small POSIX stand-ins for the handful of MSVC/Win32 helpers that the runtime
// uses in otherwise platform-neutral code. Included explicitly on non-Windows
// builds (and force-included for the runtime targets) so Windows builds are
// unaffected.
#if !defined(_WIN32)

#include <cerrno>
#include <cfloat>
#include <ctime>
#include <cstdint>
#include <cstdlib>
#include <pthread.h>
#include <sched.h>
#include <sys/syscall.h>
#include <time.h>
#include <unistd.h>

#ifndef _byteswap_ushort
inline uint16_t _byteswap_ushort(uint16_t value) { return __builtin_bswap16(value); }
inline uint32_t _byteswap_ulong(uint32_t value) { return __builtin_bswap32(value); }
inline uint64_t _byteswap_uint64(uint64_t value) { return __builtin_bswap64(value); }
#endif

using DWORD = uint32_t;
using LONG = int32_t;
using WORD = uint16_t;

#pragma pack(push, 2)
struct BITMAPFILEHEADER
{
    WORD bfType;
    DWORD bfSize;
    WORD bfReserved1;
    WORD bfReserved2;
    DWORD bfOffBits;
};
#pragma pack(pop)

struct BITMAPINFOHEADER
{
    DWORD biSize;
    LONG biWidth;
    LONG biHeight;
    WORD biPlanes;
    WORD biBitCount;
    DWORD biCompression;
    DWORD biSizeImage;
    LONG biXPelsPerMeter;
    LONG biYPelsPerMeter;
    DWORD biClrUsed;
    DWORD biClrImportant;
};
static_assert(sizeof(BITMAPFILEHEADER) == 14);
static_assert(sizeof(BITMAPINFOHEADER) == 40);

// 100 ns ticks since 1601-01-01 UTC, as on Windows.
struct FILETIME
{
    DWORD dwLowDateTime;
    DWORD dwHighDateTime;
};

struct SYSTEMTIME
{
    WORD wYear;
    WORD wMonth;
    WORD wDayOfWeek;
    WORD wDay;
    WORD wHour;
    WORD wMinute;
    WORD wSecond;
    WORD wMilliseconds;
};

inline constexpr int64_t kWinEpochToUnixSeconds = 11644473600LL;

inline bool FileTimeToSystemTime(const FILETIME* fileTime, SYSTEMTIME* systemTime)
{
    const uint64_t ticks = uint64_t(fileTime->dwLowDateTime) |
                           (uint64_t(fileTime->dwHighDateTime) << 32);
    if (ticks > 0x7FFFFFFFFFFFFFFFull)
        return false;
    const int64_t seconds = int64_t(ticks / 10000000ull) - kWinEpochToUnixSeconds;
    const time_t unixSeconds = static_cast<time_t>(seconds);
    std::tm tm{};
    if (!gmtime_r(&unixSeconds, &tm))
        return false;
    systemTime->wYear = WORD(tm.tm_year + 1900);
    systemTime->wMonth = WORD(tm.tm_mon + 1);
    systemTime->wDayOfWeek = WORD(tm.tm_wday);
    systemTime->wDay = WORD(tm.tm_mday);
    systemTime->wHour = WORD(tm.tm_hour);
    systemTime->wMinute = WORD(tm.tm_min);
    systemTime->wSecond = WORD(tm.tm_sec);
    systemTime->wMilliseconds = WORD((ticks / 10000ull) % 1000ull);
    return true;
}

inline bool SystemTimeToFileTime(const SYSTEMTIME* systemTime, FILETIME* fileTime)
{
    if (systemTime->wMonth < 1 || systemTime->wMonth > 12 || systemTime->wDay < 1 ||
        systemTime->wDay > 31 || systemTime->wHour > 23 || systemTime->wMinute > 59 ||
        systemTime->wSecond > 59 || systemTime->wMilliseconds > 999 ||
        systemTime->wYear < 1601)
        return false;
    std::tm tm{};
    tm.tm_year = int(systemTime->wYear) - 1900;
    tm.tm_mon = int(systemTime->wMonth) - 1;
    tm.tm_mday = int(systemTime->wDay);
    tm.tm_hour = int(systemTime->wHour);
    tm.tm_min = int(systemTime->wMinute);
    tm.tm_sec = int(systemTime->wSecond);
    const int64_t unixSeconds = int64_t(timegm(&tm));
    const uint64_t ticks = uint64_t(unixSeconds + kWinEpochToUnixSeconds) * 10000000ull +
                           uint64_t(systemTime->wMilliseconds) * 10000ull;
    fileTime->dwLowDateTime = DWORD(ticks);
    fileTime->dwHighDateTime = DWORD(ticks >> 32);
    return true;
}

inline unsigned long GetCurrentThreadId()
{
    return static_cast<unsigned long>(::syscall(SYS_gettid));
}

inline unsigned long GetCurrentProcessId()
{
    return static_cast<unsigned long>(::getpid());
}

inline unsigned long GetLastError()
{
    return static_cast<unsigned long>(errno);
}

// Recursive host lock with the Win32 CRITICAL_SECTION surface.
struct CRITICAL_SECTION
{
    pthread_mutex_t mutex;
};

inline bool InitializeCriticalSectionEx(CRITICAL_SECTION* cs, DWORD /*spinCount*/, DWORD /*flags*/)
{
    pthread_mutexattr_t attr;
    pthread_mutexattr_init(&attr);
    pthread_mutexattr_settype(&attr, PTHREAD_MUTEX_RECURSIVE);
    const int result = pthread_mutex_init(&cs->mutex, &attr);
    pthread_mutexattr_destroy(&attr);
    return result == 0;
}

inline void InitializeCriticalSection(CRITICAL_SECTION* cs)
{
    InitializeCriticalSectionEx(cs, 0, 0);
}

inline void EnterCriticalSection(CRITICAL_SECTION* cs) { pthread_mutex_lock(&cs->mutex); }
inline bool TryEnterCriticalSection(CRITICAL_SECTION* cs) { return pthread_mutex_trylock(&cs->mutex) == 0; }
inline void LeaveCriticalSection(CRITICAL_SECTION* cs) { pthread_mutex_unlock(&cs->mutex); }
inline void DeleteCriticalSection(CRITICAL_SECTION* cs) { pthread_mutex_destroy(&cs->mutex); }

// Thread naming / priority. Priorities are advisory on Linux without
// CAP_SYS_NICE, so they are accepted and ignored.
using HANDLE = void*;
inline HANDLE GetCurrentThread() { return reinterpret_cast<HANDLE>(-2); }

inline long SetThreadDescription(HANDLE, const wchar_t* name)
{
    char narrow[16] = {};
    for (int i = 0; name && name[i] && i < 15; ++i)
        narrow[i] = (name[i] >= 0x20 && name[i] < 0x7F) ? static_cast<char>(name[i]) : '?';
    pthread_setname_np(pthread_self(), narrow);
    return 0;
}

enum : int {
    THREAD_PRIORITY_IDLE = -15,
    THREAD_PRIORITY_LOWEST = -2,
    THREAD_PRIORITY_BELOW_NORMAL = -1,
    THREAD_PRIORITY_NORMAL = 0,
    THREAD_PRIORITY_ABOVE_NORMAL = 1,
    THREAD_PRIORITY_HIGHEST = 2,
    THREAD_PRIORITY_TIME_CRITICAL = 15,
};

inline bool SetThreadPriority(HANDLE, int) { return true; }

#endif // !_WIN32
