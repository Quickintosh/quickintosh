#include "nautilus-bookmark-list.h"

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
    const char *op = g_variant_get_string (parameter, NULL);
    if (g_str_equal (op, "duplicate"))
    {
        NautilusFilesView *view = data;
        if (nautilus_window_slot_get_mode (view->slot) != NAUTILUS_MODE_BROWSE ||
            !nautilus_files_view_supports_creating_files (view))
            return;

        g_autolist (NautilusFile) selection = nautilus_files_view_get_selection_for_file_transfer (view);
        g_autolist (GFile) locations = NULL;
        for (GList *item = selection; item; item = item->next)
        {
            GFile *location = nautilus_file_get_location (item->data);
            if (location)
                locations = g_list_prepend (locations, location);
        }
        if (locations)
            nautilus_file_operations_duplicate (locations, nautilus_files_view_get_containing_window (view),
                                                NULL, copy_move_done_callback, pre_copy_move (view));
        return;
    }
    g_autofree char *path = qi_selected_path (data);
    if (path && (g_str_equal (op, "pin") || g_str_equal (op, "unpin")))
    {
        g_autoptr (GFile) folder = g_file_new_for_path (path);
        NautilusBookmarkList *list = nautilus_application_get_bookmarks (NAUTILUS_APPLICATION (g_application_get_default ()));
        if (g_str_equal (op, "unpin"))
        {
            if (nautilus_bookmark_list_contains (list, folder))
                nautilus_bookmark_list_remove (list, folder);
        }
        else if (g_file_test (path, G_FILE_TEST_IS_DIR) && nautilus_bookmark_list_can_bookmark (list, folder))
            nautilus_bookmark_list_add (list, folder, -1);
        return;
    }
    const char *helper = g_getenv ("QUICKINTOSH_FILE_ACTIONS");
    if (path && helper)
    {
        const char *argv[] = {helper, op, path, NULL};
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
    g_autoptr (GMenuItem) star = g_menu_item_new (
        col == 2 ? "Adicionar aos Favoritos" : col == 3 ? "Añadir a favoritos" : "Add to Starred", "view.star");
    g_menu_item_set_attribute (star, "hidden-when", "s", "action-disabled");
    g_menu_append_item (view->selection_menu_model, star);
    if (g_file_test (path, G_FILE_TEST_IS_DIR))
    {
        g_autoptr (GFile) folder = g_file_new_for_path (path);
        NautilusBookmarkList *list = nautilus_application_get_bookmarks (NAUTILUS_APPLICATION (g_application_get_default ()));
        gboolean pinned = nautilus_bookmark_list_contains (list, folder);
        if (pinned || nautilus_bookmark_list_can_bookmark (list, folder))
        {
            const char *pin[] = {"pin", "Pin to Sidebar", "Fixar na barra lateral", "Fijar en la barra lateral"};
            const char *unpin[] = {"unpin", "Unpin from Sidebar", "Desafixar da barra lateral", "Desfijar de la barra lateral"};
            const char **label = pinned ? unpin : pin;
            g_autoptr (GMenuItem) item = g_menu_item_new (label[col], NULL);
            g_menu_item_set_action_and_target (item, "view.qi-file", "s", label[0]);
            g_menu_append_item (view->selection_menu_model, item);
        }
    }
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
