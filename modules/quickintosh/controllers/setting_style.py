"""Opt in only the controller pages to the Settings spacing and text contract."""
from navigation import edit, after


def install(root):
    card = root / "settingsapp/SettingsCard.qml"
    # The newer Settings card also has a compact illustrated presentation.
    # Preserve it on ordinary pages in both versions of the shell.
    illustrated = "property bool illustrated:" in card.read_text()
    large = "root.illustrated" if illustrated else "false"
    title = ("font.pixelSize:root.illustrated ? 13:12;font.weight:Font.DemiBold;color:root.illustrated ? Theme.textPrimary:Theme.textSecondary"
             if illustrated else "font.pixelSize:12;font.weight:Font.DemiBold;color:Theme.textSecondary")
    gap = "root.illustrated ? 6:8" if illustrated else "8"
    background = ("Theme.isLight ? '#f3f3f6':'#252529'" if "'#f3f3f6':'#252529'" in card.read_text()
                  else "Theme.isLight ? '#f2f2f4':'#19191b'" if "'#f2f2f4':'#19191b'" in card.read_text()
                  else "Theme.isLight ? '#ffffff':'#2b2b2d'")
    edit(card, [
        after("id:root", """
 property bool controllerPage:false
 readonly property bool controllerPresentation:controllerPage && !Controllers.settingsClient
 readonly property real controllerFont:controllerPage ? SettingsPreferences.accessibility.textScale:1"""),
        ("color:"+background+";border.width:", f"""
  color:root.controllerPresentation && !SettingsPreferences.accessibility.reduceTransparency &&
        !SettingsPreferences.accessibility.increaseContrast ? (Theme.isLight ? '#80ffffff':'#18ffffff') :
        {background};border.width:"""),
        (title, f"font.pixelSize:Math.round((root.controllerPresentation || {large} ? 13:12)*root.controllerFont);font.weight:Font.DemiBold;color:root.controllerPresentation || {large} ? Theme.textPrimary:Theme.textSecondary"),
        ("column.implicitHeight+(root.compactPreview ? 0:12)", "column.implicitHeight+(root.compactPreview ? 0:root.controllerPresentation ? 24:12)"),
        ("Math.floor(column.spacing/2)", "(root.controllerPresentation ? 5:Math.floor(column.spacing/2))"),
        ("topMargin:root.compactPreview ? 0:6", "topMargin:root.compactPreview ? 0:root.controllerPresentation ? 12:6"),
        ("rightMargin:root.compactPreview ? 0:16}spacing:"+gap+"}\n }", """rightMargin:root.compactPreview ? 0:16}spacing:root.controllerPresentation ? 12:"""+gap+"""}
 }
 Text{
  visible:root.controllerPage && root.footer.length>0
  Layout.fillWidth:true;Layout.leftMargin:4;Layout.rightMargin:4
  text:root.footer;textFormat:Text.PlainText;wrapMode:Text.Wrap
  font.family:'SF Pro Text';font.pixelSize:Math.round(12*root.controllerFont)
  color:SettingsPreferences.accessibility.increaseContrast ? Theme.textPrimary:Theme.textSecondary
 }"""),
    ])
    # Literal user labels must never be resolved as keys in the system
    # language table or parsed as rich text in the popup.
    combo = root / "components/TahoeCombo.qml"
    # Newer TahoeCombo already renders both labels as plain text.
    format_choice = "" if "textFormat:Text.PlainText" in combo.read_text() else (
        "textFormat:control.literalChoices ? Text.PlainText:Text.AutoText;")
    edit(combo, [
        after("id:control", " property bool literalChoices:false"),
        ("text:I18n.tr(control.displayText);", "text:control.literalChoices ? control.displayText:I18n.tr(control.displayText);"+format_choice),
        ("text:I18n.tr(control.textAt(sourceIndex))", "text:control.literalChoices ? control.textAt(sourceIndex):I18n.tr(control.textAt(sourceIndex))"),
        *([("text:option.text;font:", "text:option.text;"+format_choice+"font:")] if format_choice else []),
    ])
    row = root / "settingsapp/SettingsRow.qml"
    button = ("id:button;TahoeButton { settingsAction:true;" if "id:button;TahoeButton { settingsAction:true;" in row.read_text()
              else "id:button;TahoeButton{")
    edit(row, [
        ("border.width:root.activeFocus ? 2:0", "border.width:root.activeFocus && !(root.controllerPage && Controllers.method==='controller') ? 2:0"),
        after("id:root", """
 property bool controllerPage:false
 readonly property bool controllerPresentation:controllerPage && !Controllers.settingsClient
 property bool controllerLiteral:false
 property bool controllerLive:false
 readonly property real controllerFont:controllerPage ? SettingsPreferences.accessibility.textScale:1
 readonly property int controllerText:controllerPage ? Text.PlainText:Text.AutoText"""),
        ("text:I18n.tr(root.label);color:", "text:I18n.tr(root.label);textFormat:root.controllerText;color:"),
        ("text:I18n.tr(root.description);visible:", "text:I18n.tr(root.description);textFormat:root.controllerText;visible:"),
        ("font.pixelSize:13;wrapMode:Text.WordWrap", "font.pixelSize:Math.round((root.controllerPresentation ? 14:13)*root.controllerFont);wrapMode:root.controllerPresentation ? Text.Wrap:Text.WordWrap"),
        ("font.pixelSize:12;wrapMode:Text.WordWrap", "font.pixelSize:Math.round(12*root.controllerFont);wrapMode:root.controllerPresentation ? Text.Wrap:Text.WordWrap"),
        ("text:root.value;color:Theme.textSecondary;font.family:'SF Pro Text';font.pixelSize:12;",
         "text:root.value;textFormat:root.controllerText;color:Theme.textSecondary;font.family:'SF Pro Text';font.pixelSize:Math.round(12*root.controllerFont);"),
        ("labels.implicitHeight+14)", "labels.implicitHeight+14,root.controllerPage && controllerValue.item ? controllerValue.item.implicitHeight+12:0)"),
        ("  Loader{\n   Layout.maximumWidth:", "  Loader{\n   id:controllerValue\n   Layout.maximumWidth:"),
        (button + "text:", button + "font.pixelSize:Math.round(12*root.controllerFont);text:"),
        ("id:field;TahoeField{maximumLength:", "id:field;TahoeField{font.pixelSize:Math.round(12*root.controllerFont);Accessible.name:root.controllerPage ? I18n.tr(root.label):'';onTextChanged:if(root.controllerLive && acceptableInput && text!==root.value)root.edited(text);maximumLength:"),
        ("id:choice;TahoeCombo{model:", "id:choice;TahoeCombo{literalChoices:root.controllerLiteral;font.pixelSize:Math.round(13*root.controllerFont);implicitHeight:root.controllerPresentation ? 32:26;model:"),
        ("font.pixelSize:11;horizontalAlignment:Text.AlignRight", "font.pixelSize:Math.round((root.controllerPresentation ? 12:11)*root.controllerFont);horizontalAlignment:Text.AlignRight"),
    ])
    install_console(root)


def install_console(root):
    """Let a controller page provide its own presentation without duplicating its actions."""
    edit(root / "settingsapp/SettingsRow.qml", [
        after("property bool controllerPage:false", " property Item controllerSurface:null"),
        ("implicitHeight:Math.max(description", "implicitHeight:controllerSurface ? controllerSurface.implicitHeight:Math.max(description"),
        ("border.width:root.activeFocus", "border.width:!root.controllerSurface && root.activeFocus"),
        ("anchors.fill:parent;anchors.leftMargin:0;anchors.rightMargin:0;spacing:14",
         "visible:!root.controllerSurface;anchors.fill:parent;anchors.leftMargin:0;anchors.rightMargin:0;spacing:14"),
        ("id:controllerValue", "id:controllerValue;active:!root.controllerSurface"),
        ("enabled:root.available && root.kind==='navigate';hoverEnabled:true",
         "enabled:!root.controllerSurface && root.available && root.kind==='navigate';hoverEnabled:true"),
    ])
    edit(root / "settingsapp/SettingsCard.qml", [
        after("property bool controllerPage:false", " property bool controllerConsole:false"),
        ("column.implicitHeight+(root.compactPreview ?", "column.implicitHeight+(root.controllerConsole || root.compactPreview ?"),
        ("color:root.controllerPresentation && !SettingsPreferences", "color:root.controllerConsole ? 'transparent':root.controllerPresentation && !SettingsPreferences"),
        (";border.width:SettingsPreferences.accessibility.increaseContrast ?", ";border.width:root.controllerConsole ? 0:SettingsPreferences.accessibility.increaseContrast ?"),
        ("model:root.separators().slice", "model:root.controllerConsole ? []:root.separators().slice"),
        ("topMargin:root.compactPreview ?", "topMargin:root.controllerConsole || root.compactPreview ?"),
        ("leftMargin:root.compactPreview ?", "leftMargin:root.controllerConsole || root.compactPreview ?"),
        ("rightMargin:root.compactPreview ?", "rightMargin:root.controllerConsole || root.compactPreview ?"),
        ("spacing:root.controllerPresentation ? 12:", "spacing:root.controllerConsole ? 5:root.controllerPresentation ? 12:"),
        ("font.weight:Font.DemiBold;color:root.controllerPresentation", "font.weight:Font.DemiBold;color:root.controllerConsole ? 'white':root.controllerPresentation"),
        ("color:SettingsPreferences.accessibility.increaseContrast ? Theme.textPrimary:Theme.textSecondary",
         "color:root.controllerConsole ? '#d2dcf0':SettingsPreferences.accessibility.increaseContrast ? Theme.textPrimary:Theme.textSecondary"),
    ])
