from pathlib import Path
p=Path('src/nautilus-files-view.c')
s=p.read_text()
marker='const GActionEntry view_entries[] =\n{'
assert marker in s
s=s.replace(marker,Path(__file__).with_name('finder.inc').read_text()+'\n'+marker+'\n    { .name = "qi-file", .activate = qi_file_action, .parameter_type = "s" },')
copy_binding = '    gtk_widget_class_add_binding_action (widget_class, GDK_KEY_c, GDK_CONTROL_MASK, "view.copy", NULL);'
assert s.count(copy_binding) == 1
s=s.replace(copy_binding, copy_binding + '''
    gtk_widget_class_add_binding_action (widget_class, GDK_KEY_d, GDK_CONTROL_MASK | GDK_ALT_MASK | GDK_SHIFT_MASK,
                                         "view.qi-file", "s", "duplicate");''')
s=s.replace('    update_selection_menu (self, builder);','''    update_selection_menu (self, builder);
    if (nautilus_window_slot_get_mode (self->slot) == NAUTILUS_MODE_BROWSE)
        qi_add_actions (self);''')
s=s.replace('                                 can_set_wallpaper (selection));','                                 !g_getenv ("QUICKINTOSH_FILE_ACTIONS") && can_set_wallpaper (selection));')
p.write_text(s)
