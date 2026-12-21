    SettingsCard {
        id: spacingCard
        objectName: "dock-spacing"
        title: I18n.tr("Spacing")
        readonly property var prefs: ShellConfig.options.dockAppearance
        SettingsRow {
            label: I18n.tr("Inner padding")
            kind: "slider"; minimum: 4; maximum: 24; step: 1
            number: spacingCard.prefs.innerPadding; value: number + " px"
            onCommitted: v => spacingCard.prefs.innerPadding = Math.round(v)
        }
        SettingsRow {
            label: I18n.tr("Space between icons")
            kind: "slider"; minimum: 0; maximum: 20; step: 1
            number: spacingCard.prefs.iconSpacing; value: number + " px"
            onCommitted: v => spacingCard.prefs.iconSpacing = Math.round(v)
        }
        SettingsRow {
            label: I18n.tr("Distance from edge")
            kind: "slider"; minimum: 0; maximum: 32; step: 1
            number: spacingCard.prefs.edgeDistance; value: number + " px"
            onCommitted: v => spacingCard.prefs.edgeDistance = Math.round(v)
        }
        SettingsRow {
            label: I18n.tr("Dock spacing"); kind: "button"; buttonText: I18n.tr("Reset")
            onActivated: {
                spacingCard.prefs.innerPadding = 8
                spacingCard.prefs.iconSpacing = 3
                spacingCard.prefs.edgeDistance = 4
            }
        }
    }
    SettingsCard {
        id: clickCard
        objectName: "dock-actions"
        title: I18n.tr("App icon clicks")
        readonly property var prefs: ShellConfig.options.dockAppearance
        readonly property var names: [I18n.tr("macOS default"), I18n.tr("Minimize and restore"),
            I18n.tr("Focus"), I18n.tr("Restore"), I18n.tr("New window"), I18n.tr("Cycle windows")]
        readonly property var apps: SettingsState.data.apps?.apps || []
        function edit(id, index) {
            prefs.clickOverrides = index < 0
                ? prefs.clickOverrides.filter(rule => rule.id !== id)
                : prefs.clickOverrides.map(rule => rule.id === id
                    ? {id:id, action:DockPolicy.actions[index]} : rule)
        }
        SettingsRow {
            label: I18n.tr("Default action"); kind: "choice"
            choices: clickCard.names
            selection: Math.max(0,DockPolicy.actions.indexOf(clickCard.prefs.clickAction))
            onPicked: i => clickCard.prefs.clickAction = DockPolicy.actions[i]
        }
        SettingsRow {
            label: I18n.tr("Customize by app"); kind: "apps"
            value: clickCard.prefs.clickOverrides.map(rule => clickCard.apps.find(a => DockPolicy.appKey(a.id)===rule.id)?.id || rule.id).join(", ")
            onEdited: ids => {
                const old = clickCard.prefs.clickOverrides
                const keys = [...new Set(ids.split(",").map(id=>DockPolicy.appKey(id.trim())).filter(Boolean))]
                clickCard.prefs.clickOverrides = keys.map(id => old.find(o=>o.id===id) || {id:id,action:clickCard.prefs.clickAction})
            }
        }
        Repeater {
            model: clickCard.prefs.clickOverrides
            delegate: SettingsRow {
                required property var modelData
                label: clickCard.apps.find(a => DockPolicy.appKey(a.id)===modelData.id)?.name || modelData.id
                kind: "choice"
                choices: [I18n.tr("Use default")].concat(clickCard.names)
                selection: DockPolicy.actions.indexOf(modelData.action)+1
                onPicked: i => clickCard.edit(modelData.id,i-1)
            }
        }
    }
