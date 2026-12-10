/* Startup locale isolation. Called for every native application launch context.
 * No window/operation state is inferred here and no restart is attempted.
 * See locale.py for the explicitly deferred live-migration requirement. */
#pragma once
#include <gio/gio.h>

static void finder_locale_launch_context(GAppLaunchContext *context) {
    static const char *names[] = {
        "LANG", "LANGUAGE", "LC_ALL", "LOCALE_ARCHIVE", "LC_CTYPE", "LC_NUMERIC", "LC_TIME",
        "LC_COLLATE", "LC_MONETARY", "LC_MESSAGES", "LC_PAPER", "LC_NAME",
        "LC_ADDRESS", "LC_TELEPHONE", "LC_MEASUREMENT", "LC_IDENTIFICATION", NULL
    };
    const char *prefix = "QUICKINTOSH_FINDER_LOCALE_PARENT_";
    if (!context || g_strcmp0(g_getenv("QUICKINTOSH_FINDER_LOCALE_PARENT_READY"), "1"))return;
    for (guint i = 0; names[i]; i++) {
        char *key = g_strconcat(prefix, names[i], NULL);
        const char *value = g_getenv(key);
        if (value)g_app_launch_context_setenv(context, names[i], value);
        else g_app_launch_context_unsetenv(context, names[i]);
        g_app_launch_context_unsetenv(context, key);
        g_free(key);
    }
    g_app_launch_context_unsetenv(context, "QUICKINTOSH_FINDER_LOCALE_PARENT_READY");
    g_app_launch_context_unsetenv(context, "QUICKINTOSH_FINDER_LOCALE_EFFECTIVE");
    g_app_launch_context_unsetenv(context, "QUICKINTOSH_FINDER_LOCALE_ARCHIVE");
}
