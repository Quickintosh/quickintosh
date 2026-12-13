static char *
qi_selected_path (NautilusFilesView *view)
{
    g_autolist (NautilusFile) files = nautilus_files_view_get_selection (view);
    if (!files || files->next || nautilus_file_is_in_trash (files->data))
        return NULL;
    g_autoptr (GFile) location = nautilus_file_get_activation_location (files->data);
    return location ? g_file_get_path (location) : NULL;
}

static void
qi_file_action (GSimpleAction *action, GVariant *parameter, gpointer data)
{
    g_autofree char *path = qi_selected_path (data);
    const char *helper = g_getenv ("QUICKINTOSH_FILE_ACTIONS");
    if (path && helper)
    {
        const char *argv[] = {helper, g_variant_get_string (parameter, NULL), path, NULL};
        g_spawn_async (NULL, (char **) argv, NULL, G_SPAWN_DEFAULT, NULL, NULL, NULL, NULL);
    }
}

static void
qi_add_actions (NautilusFilesView *view)
{
    g_autofree char *path = qi_selected_path (view);
    if (!path || !g_getenv ("QUICKINTOSH_FILE_ACTIONS"))
        return;
    const char *lang = g_getenv ("LANGUAGE");
    int col = lang && g_str_has_prefix (lang, "pt") ? 2 :
              lang && g_str_has_prefix (lang, "es") ? 3 : 1;
    const char *labels[][4] = {
        {"shortcut","Make Shortcut","Criar atalho","Crear acceso directo"},
        {"wallpaper","Set Desktop Picture","Definir como papel de parede","Usar como fondo de escritorio"},
        {"lockscreen","Set Lock Screen","Definir fundo de bloqueio","Usar en pantalla de bloqueo"},
        {"rotate-left","Rotate Left","Girar à esquerda","Girar a la izquierda"},
        {"rotate-right","Rotate Right","Girar à direita","Girar a la derecha"},
        {"png","Convert to PNG","Converter para PNG","Convertir a PNG"},
        {"jpeg","Convert to JPEG","Converter para JPEG","Convertir a JPEG"},
        {"webp","Convert to WebP","Converter para WebP","Convertir a WebP"}
    };
    g_autoptr (GMenu) menu = g_menu_new ();
    gboolean regular = g_file_test (path, G_FILE_TEST_IS_REGULAR);
    gboolean raster = regular && g_regex_match_simple ("[.](jpe?g|png|webp)$", path, G_REGEX_CASELESS, 0);
    gboolean image = raster || (regular && g_regex_match_simple ("[.](gif|avif)$", path, G_REGEX_CASELESS, 0));
    gboolean movie = regular && g_regex_match_simple ("[.](mp4|webm|mov|mkv|m4v)$", path, G_REGEX_CASELESS, 0);
    guint count = raster ? G_N_ELEMENTS (labels) : image ? 3 : movie ? 2 : 1;
    for (guint i = 0; i < count; i++)
    {
        g_autoptr (GMenuItem) item = g_menu_item_new (labels[i][col], NULL);
        g_menu_item_set_action_and_target (item, "view.qi-file", "s", labels[i][0]);
        g_menu_append_item (menu, item);
    }
    g_menu_append_submenu (view->selection_menu_model, col == 2 ? "Ações rápidas" : col == 3 ? "Acciones rápidas" : "Quick Actions", G_MENU_MODEL (menu));
}
