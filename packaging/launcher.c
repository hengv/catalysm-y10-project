#include <errno.h>
#include <limits.h>
#include <mach-o/dyld.h>
#include <pwd.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

int main(int argc, char **argv)
{
    char executable[PATH_MAX];
    char resolved[PATH_MAX];
    uint32_t length = sizeof(executable);
    if (_NSGetExecutablePath(executable, &length) != 0 || realpath(executable, resolved) == NULL) {
        fputs("Lawn Cataclysm could not resolve its application directory.\n", stderr);
        return 1;
    }

    *strrchr(resolved, '/') = '\0';
    const char *home = getenv("HOME");
    if (home == NULL || *home == '\0') {
        const struct passwd *account = getpwuid(getuid());
        if (account == NULL) {
            fputs("Lawn Cataclysm could not locate your home directory.\n", stderr);
            return 1;
        }
        home = account->pw_dir;
    }

    char game[PATH_MAX], assets[PATH_MAX], saves[PATH_MAX];
    if (snprintf(game, sizeof(game), "%s/pvz-portable", resolved) >= sizeof(game) ||
        snprintf(assets, sizeof(assets), "%s/../Resources/Game", resolved) >= sizeof(assets) ||
        snprintf(saves, sizeof(saves), "%s/Library/Application Support/Lawn Cataclysm", home) >= sizeof(saves)) {
        fputs("The application path is too long.\n", stderr);
        return 1;
    }

    char **args = calloc((size_t)argc + 5, sizeof(*args));
    if (args == NULL)
        return 1;

    args[0] = game;
    args[1] = "-resdir";
    args[2] = assets;
    args[3] = "-savedir";
    args[4] = saves;
    for (int i = 1; i < argc; ++i)
        args[i + 4] = argv[i];

    execv(game, args);
    int launch_error = errno;
    fprintf(stderr, "Lawn Cataclysm could not start: %s\n", strerror(launch_error));
    free(args);
    return 1;
}
