	/* Keep GTK's normal delete-event path, including unsaved changes. */
	GtkWidget *bar = gtk_header_bar_new ();
	GtkWidget *close_button = gtk_button_new ();
	GtkWidget *close_image = gtk_image_new_from_file ("@CLOSE_PNG@");
	gtk_button_set_image (GTK_BUTTON (close_button), close_image);
	gtk_button_set_always_show_image (GTK_BUTTON (close_button), TRUE);
	gtk_button_set_relief (GTK_BUTTON (close_button), GTK_RELIEF_NONE);
	gtk_widget_set_tooltip_text (close_button, _("Close"));
	g_signal_connect_swapped (close_button, "clicked", G_CALLBACK (gtk_window_close), list);
	gtk_header_bar_pack_start (GTK_HEADER_BAR (bar), close_button);
	gtk_header_bar_set_title (GTK_HEADER_BAR (bar), gtk_window_get_title (GTK_WINDOW (list)));
	gtk_window_set_titlebar (GTK_WINDOW (list), bar);
	gtk_widget_show_all (bar);
