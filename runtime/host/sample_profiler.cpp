// Opt-in sampling CPU profiler for non-Windows builds.
//
//   MOJORECOMP_SAMPLE_PROFILE=/path/samples.txt          enable
//   MOJORECOMP_SAMPLE_PROFILE_DELAY=40                    seconds before sampling
//   MOJORECOMP_SAMPLE_PROFILE_SECONDS=30                  sampling window
//
// SIGPROF fires every 2 ms of consumed CPU time and records the interrupted
// thread id and instruction pointer. After the window the samples are written
// as "tid offset" lines (offset relative to the executable's load address),
// ready to be symbolized offline against `nm` of the same binary. Nothing runs
// unless the environment variable is set.
#include "sample_profiler.h"

#if !defined(_WIN32) && defined(__x86_64__)
#include <dlfcn.h>
#include <signal.h>
#include <sys/syscall.h>
#include <sys/time.h>
#include <ucontext.h>
#include <unistd.h>

#include <atomic>
#include <chrono>
#include <cstdio>
#include <cstdlib>
#include <string>
#include <thread>

namespace {

constexpr size_t kMaxSamples = 1u << 20;
struct Sample
{
    uint32_t tid;
    uint64_t ip;
};
Sample* g_samples = nullptr;
std::atomic<size_t> g_count{0};
std::atomic<bool> g_active{false};

void OnProfileSignal(int, siginfo_t*, void* raw)
{
    if (!g_active.load(std::memory_order_relaxed))
        return;
    const size_t index = g_count.fetch_add(1, std::memory_order_relaxed);
    if (index >= kMaxSamples)
        return;
    const auto* context = static_cast<const ucontext_t*>(raw);
    g_samples[index].tid = static_cast<uint32_t>(::syscall(SYS_gettid));
    g_samples[index].ip = static_cast<uint64_t>(context->uc_mcontext.gregs[REG_RIP]);
}

double EnvSeconds(const char* name, double fallback)
{
    const char* value = std::getenv(name);
    return value && *value ? std::atof(value) : fallback;
}

} // namespace

void SampleProfiler_StartFromEnvironment()
{
    const char* path = std::getenv("MOJORECOMP_SAMPLE_PROFILE");
    if (!path || !*path)
        return;
    g_samples = static_cast<Sample*>(std::calloc(kMaxSamples, sizeof(Sample)));
    if (!g_samples)
        return;

    struct sigaction action{};
    action.sa_sigaction = OnProfileSignal;
    action.sa_flags = SA_SIGINFO | SA_RESTART;
    sigemptyset(&action.sa_mask);
    sigaction(SIGPROF, &action, nullptr);

    const double delay = EnvSeconds("MOJORECOMP_SAMPLE_PROFILE_DELAY", 40.0);
    const double window = EnvSeconds("MOJORECOMP_SAMPLE_PROFILE_SECONDS", 30.0);
    const std::string output(path);

    std::thread([output, delay, window] {
        std::this_thread::sleep_for(std::chrono::duration<double>(delay));
        itimerval timer{};
        timer.it_interval.tv_usec = 2000;
        timer.it_value.tv_usec = 2000;
        g_active.store(true, std::memory_order_relaxed);
        setitimer(ITIMER_PROF, &timer, nullptr);
        std::this_thread::sleep_for(std::chrono::duration<double>(window));
        itimerval off{};
        setitimer(ITIMER_PROF, &off, nullptr);
        g_active.store(false, std::memory_order_relaxed);

        Dl_info info{};
        dladdr(reinterpret_cast<void*>(&SampleProfiler_StartFromEnvironment), &info);
        const uint64_t base = reinterpret_cast<uint64_t>(info.dli_fbase);
        FILE* file = std::fopen(output.c_str(), "w");
        if (!file)
            return;
        const size_t count = std::min(g_count.load(), kMaxSamples);
        std::fprintf(file, "# samples=%zu interval_us=2000 window_s=%.1f base=%llx\n", count,
                     window, static_cast<unsigned long long>(base));
        // Absolute addresses plus the memory map, so samples inside shared
        // libraries (libc, Vulkan driver) can be attributed too.
        for (size_t i = 0; i < count; ++i)
            std::fprintf(file, "%u %llx\n", g_samples[i].tid,
                         static_cast<unsigned long long>(g_samples[i].ip));
        std::fclose(file);
        if (FILE* maps = std::fopen("/proc/self/maps", "r"))
        {
            if (FILE* out = std::fopen((output + ".maps").c_str(), "w"))
            {
                char buffer[4096];
                size_t n;
                while ((n = std::fread(buffer, 1, sizeof(buffer), maps)) > 0)
                    std::fwrite(buffer, 1, n, out);
                std::fclose(out);
            }
            std::fclose(maps);
        }
        std::fprintf(stderr, "[profiler] wrote %zu samples to %s\n", count, output.c_str());
    }).detach();
}
#else
void SampleProfiler_StartFromEnvironment() {}
#endif
