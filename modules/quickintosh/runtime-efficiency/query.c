// Read-only probes for the pinned compositor. Leave commands, user CLI
// invocations and non-bundled sessions on the original hyprctl path.
#include <dirent.h>
#include <errno.h>
#include <limits.h>
#include <sys/stat.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/socket.h>
#include <sys/time.h>
#include <sys/un.h>
#include <unistd.h>

static const char *request(int argc, char **argv) {
    if (argc == 3 && !strcmp(argv[2], "-j")) {
        if (!strcmp(argv[1], "clients")) return "j/clients";
        if (!strcmp(argv[1], "monitors")) return "j/monitors";
        if (!strcmp(argv[1], "activewindow")) return "j/activewindow";
    }
    if (argc == 4 && !strcmp(argv[1], "-j") && !strcmp(argv[2], "--batch")
        && !strcmp(argv[3], "activewindow;monitors"))
        return "[[BATCH]]j/activewindow;j/monitors";
    return NULL;
}

// The Python inventory appends hidden Finder and shell windows. Only
// bypass it if neither registry can have records. Errors fail closed.
static int no_hidden_windows(void) {
    const char *state = getenv("XDG_STATE_HOME");
    const char *base = state ? state : getenv("HOME");
    if (!base || *base != '/') return 0;
    char path[PATH_MAX];
    int n = snprintf(path, sizeof path, "%s%s/quickintosh/", base, state ? "" : "/.local/state");
    if (n < 0 || (size_t)n + sizeof "finder-minimized.json" > sizeof path) return 0;
    struct stat info;
    strcpy(path + n, "finder-minimized.json");
    if (lstat(path, &info) == 0 || errno != ENOENT) return 0;
    strcpy(path + n, "window-controls");
    DIR *dir = opendir(path);
    if (!dir) return errno == ENOENT;
    errno = 0;
    struct dirent *entry;
    while ((entry = readdir(dir))) {
        size_t len = strlen(entry->d_name);
        if (len >= 5 && !strcmp(entry->d_name + len - 5, ".json")) break;
    }
    int empty = !entry && !errno;
    closedir(dir);
    return empty;
}

static int probe(int fd, const char *cmd, int dock) {
    const char *runtime = getenv("XDG_RUNTIME_DIR");
    const char *signature = getenv("HYPRLAND_INSTANCE_SIGNATURE");
    if (!runtime || *runtime != '/' || !signature || !*signature || strchr(signature, '/'))
        return 0;
    struct sockaddr_un addr = {.sun_family = AF_UNIX};
    int len = snprintf(addr.sun_path, sizeof addr.sun_path, "%s/hypr/%s/.socket.sock",
                       runtime, signature);
    if (len < 0 || (size_t)len >= sizeof addr.sun_path) return 0;
    struct timeval timeout = {.tv_sec = 2};
    if (setsockopt(fd, SOL_SOCKET, SO_RCVTIMEO, &timeout, sizeof timeout) ||
        setsockopt(fd, SOL_SOCKET, SO_SNDTIMEO, &timeout, sizeof timeout) ||
        connect(fd, (struct sockaddr *)&addr, sizeof addr) ||
        send(fd, cmd, strlen(cmd), MSG_NOSIGNAL) != (ssize_t)strlen(cmd)) return 0;

    // Never mix a partial result with fallback output. BSS is demand-paged.
    static char response[4 * 1024 * 1024];
    size_t used = 0;
    while (used < sizeof response) {
        ssize_t n = read(fd, response + used, sizeof response - used);
        if (n < 0 && errno == EINTR) continue;
        if (n < 0) return 0;
        if (!n) break;
        used += n;
    }
    if (used < 2 || used == sizeof response) return 0;
    int batch = cmd[0] == '[';
    int window = !strcmp(cmd, "j/activewindow");
    if (response[0] != (window || batch ? '{' : '[') ||
        response[used - 1] != (window ? '}' : ']')) return 0;
    // A minimize may finish while the compositor is answering.
    if (dock && !no_hidden_windows()) return 0;
    response[used++] = '\n';
    if (fwrite(response, 1, used, stdout) != used || fflush(stdout)) exit(1);
    return 1;
}

int main(int argc, char **argv) {
    const char *cmd = request(argc, argv);
    int dock = argc == 5 && !strcmp(argv[1], "--dock") && !strcmp(argv[4], "clients");
    if (dock && !getenv("QUICKINTOSH_HYPRCTL") && no_hidden_windows())
        cmd = "j/clients";
    if (cmd) {
        int fd = socket(AF_UNIX, SOCK_STREAM | SOCK_CLOEXEC, 0);
        if (fd >= 0) {
            int ok = probe(fd, cmd, dock);
            close(fd);
            if (ok) return 0;
        }
    }
    if (dock) {
        // Keep the original registry validation and stale-session recovery.
        // Finder's command override also accepts the helper's CLI fallback.
        if (argv[0][0] == '/') setenv("QUICKINTOSH_HYPRCTL", argv[0], 0);
        argv += 2;
    } else {
        argv[0] = "hyprctl";
    }
    execvp(argv[0], argv);
    perror("hyprctl");
    return 127;
}
