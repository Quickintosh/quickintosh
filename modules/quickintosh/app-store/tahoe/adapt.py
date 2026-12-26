"""Compile the Quickintosh layout into the pinned Bazaar build, after branding."""
from pathlib import Path
import sys

source = Path(sys.argv[1]) / "src"
here = Path(__file__).parent

def replace(s, anchor, value):
    if s.count(anchor) != 1:
        raise ValueError("Check the pinned Bazaar layout at " + anchor)
    return s.replace(anchor, value)

p = source / "bz-window.blp"
s = p.read_text()
s = replace(s, "default-height: 900;", "default-height: 758;")
s = replace(s, "  content: Gtk.Overlay window_overlay {", '''
  Adw.Breakpoint {
    condition ("max-width: 780px")
    setters {
      qi_split.collapsed: true;
      qi_split.show-sidebar: false;
      qi_toggle.visible: true;
      qi_find.visible: true;
      top_header_bar.show-start-title-buttons: true;
    }
  }

  content: Adw.OverlaySplitView qi_split {
    min-sidebar-width: 218;
    max-sidebar-width: 246;
    sidebar-width-fraction: 0.195;
    sidebar: Box qi_sidebar {
      styles ["qi-sidebar"]
      orientation: vertical;
      HeaderBar {
        styles ["qi-lights"]
        show-title-buttons: false;
        title-widget: Box {};
        [start]
        Box qi_controls { spacing: 6; styles ["qi-controls"] }
      }
      Box qi_search { orientation: vertical; }
      ScrolledWindow {
        hscrollbar-policy: never;
        vexpand: true;
        child: Box qi_links { orientation: vertical; };
      }
      Box qi_profile { orientation: vertical; }
    };
    content: Gtk.Overlay window_overlay {
      styles ["qi-content"]''')
s = replace(s, "\n}\n\nmenu primary_menu", "\n  };\n}\n\nmenu primary_menu")
s = replace(s, 'Adw.HeaderBar top_header_bar {', '''Adw.HeaderBar top_header_bar {
                    styles ["qi-header"]
                    show-start-title-buttons: false;
                    show-end-title-buttons: false;
                    [start]
                    Button qi_find {
                      visible: false;
                      child: Image { file: "@QI_ART@/search.png"; pixel-size: 18; styles ["qi-glyph"] };
                      tooltip-text: _("Search");
                      clicked => $open_search_cb(template);
                    }
                    [start]
                    ToggleButton qi_toggle {
                      visible: false;
                      icon-name: "sidebar-show-symbolic";
                      active: bind qi_split.show-sidebar bidirectional;
                      tooltip-text: _("Show Sidebar");
                    }''')
start = s.index('                    [title]\n')
end = s.index('                    [end]', start)
s = s[:start]+'''                    [title]
                    Label qi_title { styles ["title"] }
''' + s[end:]
s = replace(s, 'top_header_bar.title-widget: null;', 'top_header_bar.show-title: true;')
s = replace(s, 'toolbar_view.reveal-bottom-bars: true;', 'toolbar_view.reveal-bottom-bars: false;')
s = replace(s, 'name: "browse";', '''name: "tahoe";
                        child: ScrolledWindow qi_scroll {
                          // Allow the viewport to shrink below the two-card minimum.
                          hscrollbar-policy: external;
                          child: Adw.Clamp { maximum-size: 1140; tightening-threshold: 860; child: Box qi_catalog {
                            orientation: vertical;
                            styles ["qi-catalog"]
                          };
                          };
                        };
                      }
                      Adw.ViewStackPage {
                        name: "updates";
                        child: ScrolledWindow {
                          hscrollbar-policy: never;
                          child: Box {
                            orientation: vertical;
                            spacing: 16;
                            margin-top: 26;
                            margin-start: 24;
                            margin-end: 24;
                            $BzUpdatesCard {
                              state: bind template.state;
                              visible: bind $invert_boolean($is_empty(template.state as <$BzStateInfo>.available-updates) as <bool>) as <bool>;
                              update => $update_cb(template);
                            }
                            Label qi_update_status { wrap: true; }
                            Button {
                              label: _("_Refresh");
                              use-underline: true;
                              action-name: "app.sync-remotes";
                              halign: center;
                              styles ["pill"]
                            }
                          };
                        };
                      }
                      Adw.ViewStackPage {
                        name: "browse";''')
s = replace(s, 'menu primary_menu {', '''menu primary_menu {
  section {
    item { label: _("Explore"); action: "window.open-flathub-page"; }
    item { label: _("Library"); action: "window.open-library"; }
  }''')
p.write_text(s)
p = source / "bz-window.c"
s = p.read_text()
children = {"qi_controls":"GtkBox", "qi_split":"AdwOverlaySplitView", "qi_links":"GtkBox", "qi_profile":"GtkBox",
            "qi_search":"GtkBox", "qi_catalog":"GtkBox", "qi_scroll":"GtkScrolledWindow",
            "qi_title":"GtkLabel", "qi_update_status":"GtkLabel"}
s = replace(s, "  /* Template widgets */", "  guint qi_route, qi_limit;\n  GtkWidget *qi_buttons[9];\n" +
    "".join(f"  {t} *{k};\n" for k,t in children.items()))
anchor = "  gtk_widget_class_bind_template_child (widget_class, BzWindow, navigation_view);"
s = replace(s, anchor, anchor + "".join(f"\n  gtk_widget_class_bind_template_child (widget_class, BzWindow, {k});" for k in children))
s = replace(s, "BzWindow *\nbz_window_new (", '#include "qi-catalog.inc"\n\nBzWindow *\nbz_window_new (')
s = replace(s, "  set_page (window);", "  qi_setup (window);\n  set_page (window);")
s = replace(s, "  /* Ignore if this is a modifier-shortcut of some sort */", """  GtkWidget *focus = gtk_window_get_focus (GTK_WINDOW (self));
  if (focus && GTK_IS_EDITABLE (focus))
    return FALSE;
  /* Ignore if this is a modifier-shortcut of some sort */""")
p.write_text(s)
# Preview and version history share the same release row. Keep the theme's
# editable text surfaces out of the read-only notes.
p = source / "bz-releases-list.c"
anchor = '      description_widget = bz_appstream_description_render_new ();'
s = replace(p.read_text(), anchor, anchor + '''
      gtk_widget_add_css_class (GTK_WIDGET (description_widget), "qi-release-notes");''')
for widget in ('fading_clamp', 'description_widget'):
    margin = f'gtk_widget_set_margin_top (GTK_WIDGET ({widget}), 10);'
    s = replace(s, margin, f'gtk_widget_set_margin_top (GTK_WIDGET ({widget}), 4);')
p.write_text(s)
p = source / "bz-full-view.blp"
s = p.read_text().replace('pixel-size: 128;', 'pixel-size: 104;')
s = replace(s, 'Adw.HeaderBar header_bar {', '''Adw.HeaderBar header_bar {
        show-start-title-buttons: false;
        show-end-title-buttons: false;
        [end]
        Button {
          child: Image { file: "@QI_ART@/share.png"; pixel-size: 18; styles ["qi-glyph"] };
          tooltip-text: C_("Quickintosh", "Share");
          action-name: "win.share-app";
          styles ["circular"]
        }''')
a = s.index("                        $BzReleasesPreview releases_list {")
b = s.index("\n                        }", a) + len("\n                        }")
releases = replace(s[a:b], '$BzReleasesPreview releases_list {', '''child: $BzReleasesPreview releases_list {
                          margin-start: 25;
                          margin-end: 25;''')
s = s[:a] + s[b:]
s = replace(s, "                  $BzScreenshotsCarousel screenshots {", '''
                  Adw.Clamp {
                    visible: bind releases_list.visible;
                    maximum-size: 910;
                    child: Label {
                      margin-start: 25;
                      xalign: 0;
                      label: _("Release Notes");
                      styles ["qi-heading"]
                    };
                  }
                  Adw.Clamp {
                    visible: bind releases_list.visible;
                    maximum-size: 910;
''' + releases.rstrip() + ''';
                  }
                  Adw.Clamp {
                    visible: bind screenshots.visible;
                    maximum-size: 910;
                    child: Label {
                      margin-start: 25;
                      xalign: 0;
                      label: C_("Quickintosh", "Preview");
                      styles ["qi-heading"]
                    };
                  }
                  $BzScreenshotsCarousel screenshots {''')
# Keep the primary action below the title and utility actions alongside it.
a = s.index('                          $BzInstallControls wide_install_controls {')
b = s.index('\n                          }', a) + len('\n                          }')
install = s[a:b]
s = s[:a] + s[b:]
anchor = '                              layout-manager: Adw.WrapLayout {'
a = s.index(anchor, s.index('Box app_name_box {'))
b = s.index('                              Button {', a)
s = s[:b] + install + '\n' + s[b:]
s = replace(s, 'Box not_icon {\n                          orientation: horizontal;\n                          baseline-position: center;', 'Box not_icon {\n                          orientation: vertical;\n                          valign: center;')
s = replace(s, 'selectable: true;\n                              label: bind template.ui-entry as <$BzResult>.object as <$BzEntry>.title;', 'selectable: false;\n                              label: bind template.ui-entry as <$BzResult>.object as <$BzEntry>.title;')
s = replace(s, '$BzDeveloperBadge {', '''Label {
                              label: bind template.entry-group as <$BzEntryGroup>.description;
                              xalign: 0;
                              ellipsize: end;
                              styles ["qi-desc"]
                            }
                            $BzDeveloperBadge {''')
p.write_text(s)
# Keep verified developer links interactive without selecting the name on focus.
p = source / "bz-developer-badge.blp"
p.write_text(replace(p.read_text(), 'selectable: true;', 'selectable: false;'))
# Start on the image surface, not the first toolbar action. The page's
# shortcut controller still receives arrow keys, zoom and Ctrl+C.
p = source / "bz-screenshot-page.vala"
p.write_text(replace(p.read_text(), '        child_focus (Gtk.DirectionType.TAB_FORWARD);',
                     '''        overlay.focusable = true;
        overlay.grab_focus ();'''))
p = source / "bz-screenshot-page.blp"
p.write_text(replace(p.read_text(), '          "view-dark",', '          "view-dark",\n          "qi-preview",'))
# Size the wide action row to its visible page, without reserving the width
# of Open + Remove beside Install. Keep the compact full-width controls.
p = source / "bz-install-controls.blp"
s = replace(p.read_text(), '  Stack stack {', '''  Stack stack {
    hhomogeneous: bind template.wide inverted;''')
s = replace(s, 'margin-start: 4;', 'margin-start: bind $choose(template.wide, 0, 4) as <int>;')
p.write_text(s)
p = source / "bz-screenshots-carousel.blp"
s = replace(p.read_text(), 'Gtk.Button next_button {', 'Gtk.Button next_button { margin-end: 24;')
p.write_text(replace(s, 'Gtk.Button prev_button {', 'Gtk.Button prev_button { margin-start: 24;'))
p = source / "bz-preferences-dialog.blp"
s = p.read_text()
s = replace(s, 'content-height: 500;', 'content-height: 550;\n  content-width: 535;\n  styles ["qi-preferences"]')
s = s.replace('[prefix]\n        CheckButton', '[suffix]\n        CheckButton')
s = replace(s, 'Adw.SwitchRow auto_notif_switch {', 'Adw.SwitchRow auto_notif_switch {\n        sensitive: bind automatic_updates_check.active;')
p.write_text(s)
catalog = (here/'catalog.c').read_text()
catalog = replace(catalog, 'static void\nqi_setup (', (here/'controls.c').read_text() + '\nstatic void\nqi_setup (')
(source/'qi-catalog.inc').write_text((here/'material.c').read_text() + catalog)

# Local messages absent from the upstream catalogue.
for code, preview, share in [('pt_BR', 'Prévia', 'Compartilhar'), ('es', 'Vista previa', 'Compartir')]:
    po = source.parent/'po'/(code+'.po')
    text = po.read_text()
    for key, label in [('Preview', preview), ('Share', share)]:
        text += f'\n\nmsgctxt "Quickintosh"\nmsgid "{key}"\nmsgstr "{label}"\n'
    po.write_text(text)
