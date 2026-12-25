// Benchmark-only launcher. A small native parent keeps the Python harness's
// resident pages out of a forked child's high-water mark on Linux.
#include <errno.h>
#include <spawn.h>
#include <stdio.h>
#include <sys/resource.h>
#include <sys/wait.h>

extern char **environ;

int main(int argc, char **argv) {
    if (argc < 3) return 125;
    pid_t pid;
    int err = posix_spawnp(&pid, argv[2], NULL, NULL, argv + 2, environ);
    if (err) {
        errno = err;
        perror(argv[2]);
        return 125;
    }
    int status;
    struct rusage usage;
    while (wait4(pid, &status, 0, &usage) == -1) {
        if (errno == EINTR) continue;
        perror("wait4");
        return 125;
    }
    long long bytes = usage.ru_maxrss;
#ifdef __linux__
    bytes *= 1024; // Linux returns KiB, Darwin returns bytes.
#elif !defined(__APPLE__)
#error "Check ru_maxrss units for this platform"
#endif
    FILE *report = fopen(argv[1], "w");
    if (!report) return 125;
    if (fprintf(report, "%lld\n", bytes) < 0 || fclose(report) != 0) return 125;
    return WIFEXITED(status) ? WEXITSTATUS(status) : 128 + WTERMSIG(status);
}
