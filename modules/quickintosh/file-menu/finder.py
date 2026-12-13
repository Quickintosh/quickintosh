from pathlib import Path
p=Path('src/nautilus-files-view.c')
s=p.read_text()
marker='const GActionEntry view_entries[] =\n{'
assert marker in s
s=s.replace(marker,Path(__file__).with_name('finder.inc').read_text()+'\n'+marker+'\n    { .name = "qi-file", .activate = qi_file_action, .parameter_type = "s" },')
s=s.replace('    update_selection_menu (self, builder);','''    update_selection_menu (self, builder);
    if (nautilus_window_slot_get_mode (self->slot) == NAUTILUS_MODE_BROWSE)
        qi_add_actions (self);''')
s=s.replace('                                 can_set_wallpaper (selection));','                                 !g_getenv ("QUICKINTOSH_FILE_ACTIONS") && can_set_wallpaper (selection));')
p.write_text(s)
