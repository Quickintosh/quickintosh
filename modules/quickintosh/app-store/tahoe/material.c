// SPDX-License-Identifier: GPL-3.0-or-later
// Reload only the application's material when the shell atomically replaces
// its settings. libadwaita still owns automatic mode and high contrast.
#include <json-glib/json-glib.h>
#include <math.h>
#include <string.h>

static JsonObject *
qi_read (JsonParser *parser, const char *relative)
{
  g_autofree char *path = g_build_filename (g_get_user_config_dir (), "quickintosh", relative, NULL);
  if (!json_parser_load_from_file (parser, path, NULL)) return NULL;
  JsonNode *node = json_parser_get_root (parser);
  return JSON_NODE_HOLDS_OBJECT (node) ? json_node_get_object (node) : NULL;
}

static JsonObject *
qi_child (JsonObject *parent, const char *name)
{
  JsonNode *node = parent ? json_object_get_member (parent, name) : NULL;
  return node && JSON_NODE_HOLDS_OBJECT (node) ? json_node_get_object (node) : NULL;
}

static double
qi_linear (double channel)
{
  return channel <= .04045 ? channel / 12.92 : pow ((channel + .055) / 1.055, 2.4);
}

static double
qi_luminance (GdkRGBA color)
{
  return .2126 * qi_linear (color.red) + .7152 * qi_linear (color.green) + .0722 * qi_linear (color.blue);
}

static void
qi_accent (GString *rules, JsonObject *appearance, const char *mode, gboolean dark)
{
  // Theme.setAccent writes the resolved color for manual, multicolor and wallpaper.
  const char *hex = json_object_get_string_member_with_default (appearance, "accentOverride", "");
  GdkRGBA fill;
  if (!hex || hex[0] != '#' || strspn (hex + 1, "0123456789abcdefABCDEF") != 6 || hex[7] != '\0')
    hex = g_str_equal (mode, "light") ? "#0088ff" : g_str_equal (mode, "dark") ? "#0091ff" : "#1c7aff";
  gdk_rgba_parse (&fill, hex);

  // Keep the exact fill. Only adjust standalone text if it would disappear
  // against the pill, the darkest light surface or lightest dark surface.
  GdkRGBA ink = fill;
  double surface = qi_linear (dark ? .21 : .93);
  double target = dark ? 1 : 0;
  for (int i = 0; i < 20; ++i)
    {
      double lum = qi_luminance (ink);
      if ((MAX (surface, lum) + .05) >= 4.5 * (MIN (surface, lum) + .05))
        break;
      ink.red += (target - ink.red) * .10;
      ink.green += (target - ink.green) * .10;
      ink.blue += (target - ink.blue) * .10;
    }
  g_autofree char *text = gdk_rgba_to_string (&ink);
  g_string_append_printf (rules,
    "window.quickintosh-app-store { --accent-color:%s; --accent-bg-color:%s; --accent-fg-color:%s; }",
    text, hex, qi_luminance (fill) > .179 ? "black" : "white");
}

static void
qi_palette (BzWindow *self)
{
  g_autoptr(JsonParser) config = json_parser_new ();
  g_autoptr(JsonParser) settings = json_parser_new ();
  JsonObject *root = qi_read (config, "shell-config.json");
  JsonObject *a = qi_child (root, "appearance");
  JsonObject *perf = qi_child (root, "performance");
  JsonObject *access = qi_child (qi_read (settings, "core/settings-preferences.json"), "accessibility");
  JsonObject *all = qi_child (qi_child (a, "glassElements"), "*");
  const char *mode = a ? json_object_get_string_member_with_default (a, "mode", "auto") : "auto";
  gboolean solid = (perf && !json_object_get_boolean_member_with_default (perf, "glassEnabled", TRUE))
    || (access && json_object_get_boolean_member_with_default (access, "reduceTransparency", FALSE));
  AdwStyleManager *manager = adw_style_manager_get_default ();
  AdwColorScheme scheme = g_str_equal (mode, "light") ? ADW_COLOR_SCHEME_FORCE_LIGHT :
                          g_str_equal (mode, "auto") ? ADW_COLOR_SCHEME_DEFAULT : ADW_COLOR_SCHEME_FORCE_DARK;
  GtkCssProvider *provider = g_object_get_data (G_OBJECT (self), "qi-material");
  if (adw_style_manager_get_color_scheme (manager) != scheme)
    adw_style_manager_set_color_scheme (manager, scheme);
  gboolean dark = adw_style_manager_get_dark (manager);
  GtkCssProvider *theme = g_object_get_data (G_OBJECT (self), "qi-theme");
  const char *palette = dark ? "MacTahoe-Dark" : "MacTahoe-Light";
  if (g_strcmp0 (g_object_get_data (G_OBJECT (theme), "palette"), palette))
    {
      g_autofree char *path = g_build_filename ("@QI_THEME@", palette, "gtk-4.0", "gtk.css", NULL);
      gtk_css_provider_load_from_path (theme, path);
      g_object_set_data_full (G_OBJECT (theme), "palette", g_strdup (palette), g_free);
    }
  double tint = a ? json_object_get_double_member_with_default (a, dark ? "glassTintDark" : "glassTintLight", .42) : .42;
  if (all) tint = json_object_get_double_member_with_default (all, "tintAlpha", tint);
  double opacity = (solid || adw_style_manager_get_high_contrast (manager)) ? 1 : (dark ? .60 : .78) + (dark ? .39 : .21) * CLAMP (tint, 0, 1);
  char number[G_ASCII_DTOSTR_BUF_SIZE];
  g_ascii_formatd (number, sizeof number, "%.3f", opacity);
  g_autofree char *css = g_strdup_printf (
    "window.quickintosh-app-store .qi-sidebar {background-color:alpha(%s,%s);}"
    "window.quickintosh-app-store .qi-content {background-color:@view_bg_color;}"
    "window.quickintosh-app-store .qi-glyph { -gtk-icon-filter: %s; }",
    dark ? "#242529" : "#f5f6fa", number,
    dark ? "invert(1)" : "none");
  g_autoptr(GString) rules = g_string_new (css);
  if (a && !adw_style_manager_get_high_contrast (manager))
    qi_accent (rules, a, mode, dark);
  const char *actions[] = {"close", "minimize", "maximize"};
  for (guint i=0; i<G_N_ELEMENTS (actions); i++)
    for (int hover=0; hover<=1; ++hover)
      g_string_append_printf (rules,
        "window.quickintosh-app-store .qi-controls%s button#%s {"
        "background-image:url('file://@QI_THEME@/%s/gtk-4.0/windows-assets/titlebutton-%s%s@2.png');}",
        hover ? ":hover" : "", actions[i], palette, actions[i], hover ? "-hover" : "");
  g_string_append_printf (rules,
      "window.quickintosh-app-store:backdrop .qi-controls:not(:hover) button {"
      "background-image:url('file://@QI_THEME@/%s/gtk-4.0/windows-assets/titlebutton-close-backdrop@2.png');}"
      "window.quickintosh-app-store .qi-hero {background:linear-gradient(90deg,#102138,rgba(20,40,60,.12)),url('file://@QI_HERO@') center / cover;}", palette);
  gtk_css_provider_load_from_string (provider, rules->str);
}

static void
qi_changed (GFileMonitor *monitor, GFile *file, GFile *other, GFileMonitorEvent event, BzWindow *self)
{
  g_autofree char *name = g_file_get_basename (file);
  if (g_str_equal (name, "shell-config.json") || g_str_equal (name, "settings-preferences.json"))
    qi_palette (self);
}

static void
qi_remove_provider (gpointer data)
{
  gtk_style_context_remove_provider_for_display (gdk_display_get_default (), GTK_STYLE_PROVIDER (data));
  g_object_unref (data);
}

static void
qi_style (BzWindow *self)
{
  GtkCssProvider *base = gtk_css_provider_new (), *material = gtk_css_provider_new ();
  GdkDisplay *display = gtk_widget_get_display (GTK_WIDGET (self));
  AdwStyleManager *manager = adw_style_manager_get_default ();
  GtkCssProvider *theme = gtk_css_provider_new ();
  gtk_style_context_add_provider_for_display (display, GTK_STYLE_PROVIDER (theme), GTK_STYLE_PROVIDER_PRIORITY_USER+1);
  g_object_set_data_full (G_OBJECT (self), "qi-theme", theme, qi_remove_provider);
  gtk_css_provider_load_from_path (base, "@QI_STYLE@");
  gtk_style_context_add_provider_for_display (display, GTK_STYLE_PROVIDER (base), GTK_STYLE_PROVIDER_PRIORITY_USER+2);
  gtk_style_context_add_provider_for_display (display, GTK_STYLE_PROVIDER (material), GTK_STYLE_PROVIDER_PRIORITY_USER+3);
  g_object_set_data_full (G_OBJECT (self), "qi-style", base, qi_remove_provider);
  g_object_set_data_full (G_OBJECT (self), "qi-material", material, qi_remove_provider);
  qi_palette (self);
  g_signal_connect_object (manager, "notify::dark", G_CALLBACK (qi_palette), self, G_CONNECT_SWAPPED);
  g_signal_connect_object (manager, "notify::high-contrast", G_CALLBACK (qi_palette), self, G_CONNECT_SWAPPED);
  for (int i=0; i<2; i++)
    {
      g_autofree char *path = g_build_filename (g_get_user_config_dir (), "quickintosh", i ? "core" : NULL, NULL);
      g_autoptr(GFile) dir = g_file_new_for_path (path);
      GFileMonitor *watch = g_file_monitor_directory (dir, G_FILE_MONITOR_NONE, NULL, NULL);
      if (!watch) continue;
      g_object_set_data_full (G_OBJECT (self), i ? "qi-access-watch" : "qi-watch", watch, g_object_unref);
      g_signal_connect_object (watch, "changed", G_CALLBACK (qi_changed), self, 0);
    }
}
