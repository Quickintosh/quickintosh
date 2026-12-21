// SPDX-License-Identifier: GPL-3.0-or-later
// Some Wayland compositors omit the minimize capability. Quickintosh owns
// minimization on Hyprland and identifies the window by address, not title.
#include <unistd.h>

static void
qi_window_action (GtkButton *btn, BzWindow *self)
{
  GtkWindow *window = GTK_WINDOW (self);
  const char *name = gtk_widget_get_name (GTK_WIDGET (btn));
  if (g_str_equal (name, "close"))
    gtk_window_close (window);
  else if (g_str_equal (name, "minimize"))
    {
      if (g_getenv ("HYPRLAND_INSTANCE_SIGNATURE"))
        {
          g_autofree char *pid = g_strdup_printf ("%ld", (long) getpid ());
          g_autoptr(GSubprocess) child = g_subprocess_new (G_SUBPROCESS_FLAGS_NONE, NULL,
              "@QI_PYTHON@", "-I", "@QI_MINIMIZE@", pid, NULL);
          if (child) return;
        }
      gtk_window_minimize (window);
    }
  else if (gtk_window_is_maximized (window))
    gtk_window_unmaximize (window);
  else
    gtk_window_maximize (window);
}

static void
qi_controls (BzWindow *self)
{
  const char *names[] = { "close", "minimize", "maximize" };
  const char *labels[] = { qi_local ("Close", "Fechar", "Cerrar"),
                           qi_local ("Minimize", "Minimizar", "Minimizar"),
                           qi_local ("Zoom", "Ampliar", "Ampliar") };
  for (guint i = 0; i < G_N_ELEMENTS (names); i++)
    {
      GtkWidget *button = gtk_button_new ();
      gtk_widget_set_name (button, names[i]);
      gtk_widget_set_tooltip_text (button, labels[i]);
      gtk_widget_set_valign (button, GTK_ALIGN_CENTER);
      gtk_box_append (self->qi_controls, button);
      g_signal_connect_object (button, "clicked", G_CALLBACK (qi_window_action), self, 0);
    }
}
