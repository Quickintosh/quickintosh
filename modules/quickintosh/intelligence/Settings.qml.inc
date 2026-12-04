 SettingsCard{title:I18n.tr('ChatGPT Account')
  SettingsRow{label:I18n.tr('ChatGPT');value:IntelligenceState.session.status==='authenticated' ? I18n.tr('Connected') : I18n.tr('Not signed in');kind:'button';buttonText:IntelligenceState.session.status==='authenticated' ? I18n.tr('Sign Out'):I18n.tr('Sign In…');onActivated:IntelligenceState.session.status==='authenticated' ? IntelligenceState.signOut():IntelligenceState.signIn()}
  SettingsRow{visible:IntelligenceState.session.status==='authenticated';label:I18n.tr('Voice');kind:'choice';choices:IntelligenceState.voiceLabels;selection:Math.max(0,IntelligenceState.voices.indexOf(IntelligenceState.voice));onPicked:index=>IntelligenceState.selectVoice(IntelligenceState.voices[index])}
  Text{Layout.fillWidth:true;Layout.bottomMargin:12;wrapMode:Text.WordWrap;text:I18n.tr('Connect your ChatGPT website account for voice and typed conversations. Uses ChatGPT voice limits, with no Codex fallback. This unofficial connection may require signing in again.');color:Theme.textSecondary;font.family:'SF Pro Text';font.pixelSize:12}
  SettingsRow{visible:IntelligenceState.session.status==='pending';label:I18n.tr('Complete sign-in in the ChatGPT window');kind:'button';buttonText:I18n.tr('Sign In…');onActivated:IntelligenceState.signIn()}
  Text{visible:!!IntelligenceState.error;Layout.fillWidth:true;Layout.bottomMargin:12;wrapMode:Text.WordWrap;text:IntelligenceState.error;color:Theme.textSecondary;font.family:'SF Pro Text';font.pixelSize:12}
 }
 SettingsCard{title:I18n.tr('Voice and typing')
  SettingsRow{label:I18n.tr('Microphone when opening');kind:'switch';checked:IntelligenceState.features.microphone;onToggled:value=>IntelligenceState.updateFeatures({microphone:value})}
  SettingsRow{label:I18n.tr('Speak approval requests');kind:'switch';checked:IntelligenceState.features.speakApprovals;onToggled:value=>IntelligenceState.updateFeatures({speakApprovals:value})}
  SettingsRow{label:I18n.tr('Speak responses');kind:'switch';checked:IntelligenceState.features.replySpeech;onToggled:value=>IntelligenceState.updateFeatures({replySpeech:value})}
 }
 SettingsCard{title:I18n.tr('Project tools')
  SettingsRow{label:I18n.tr('Enable project tools');description:I18n.tr('Use ChatGPT Web with a private local Codex harness.');kind:'switch';checked:IntelligenceState.features.agentEnabled;onToggled:value=>IntelligenceState.updateFeatures({agentEnabled:value})}
  SettingsRow{label:I18n.tr('Project folder');value:IntelligenceState.features.workspace || I18n.tr('Not selected');kind:'button';buttonText:I18n.tr('Choose…');onActivated:intelligenceFolder.open()}
  SettingsRow{label:I18n.tr('Project connection');value:IntelligenceState.harness.configured?I18n.tr('Connected'):I18n.tr('Not connected');kind:'button';buttonText:I18n.tr('Set Up…');onActivated:intelligenceHarnessSetup.open()}
  SettingsRow{visible:IntelligenceState.session.status==='authenticated' && !IntelligenceState.session.browserReady;label:I18n.tr('Connect browser session for projects');kind:'button';buttonText:I18n.tr('Connect…');onActivated:IntelligenceState.signIn()}
  SettingsRow{label:I18n.tr('Available models');value:IntelligenceState.catalog.state==='loading'?I18n.tr('Loading…'):IntelligenceState.catalog.state==='needs-login'?I18n.tr('Connect your browser session'):IntelligenceState.catalog.models.length+' '+I18n.tr('models');kind:'button';buttonText:I18n.tr('Refresh');enabled:IntelligenceState.catalog.state!=='loading';onActivated:IntelligenceState.refreshModels()}
  SettingsRow{visible:IntelligenceState.catalog.models.length>0;label:I18n.tr('Project model');kind:'choice';choices:[I18n.tr('Choose a model')].concat(IntelligenceState.catalog.models.map(model=>model.name));selection:Math.max(0,IntelligenceState.catalog.models.findIndex(model=>model.id===IntelligenceState.features.agentModel)+1);onPicked:index=>{if(index>0)IntelligenceState.selectModel(index-1)}}
  SettingsRow{visible:IntelligenceState.currentEfforts.length>1;label:I18n.tr('Reasoning effort');kind:'choice';choices:IntelligenceState.currentEfforts.map(value=>I18n.tr(({low:'Low',medium:'Medium',high:'High',xhigh:'Extra High',max:'Maximum',ultra:'Ultra'})[value] || value));selection:Math.max(0,IntelligenceState.currentEfforts.indexOf(IntelligenceState.features.agentEffort || IntelligenceState.currentModel?.defaultEffort));onPicked:index=>IntelligenceState.updateFeatures({agentEffort:IntelligenceState.currentEfforts[index]})}
  Text{visible:!!IntelligenceState.catalog.error;Layout.fillWidth:true;Layout.bottomMargin:12;wrapMode:Text.WordWrap;text:I18n.tr(IntelligenceState.catalog.error || '');color:Theme.textSecondary;font.pixelSize:12}

  SettingsRow{label:I18n.tr('Access mode');description:I18n.tr('You can also change this by voice or typing.');kind:'choice';choices:[I18n.tr('Ask for approval'),I18n.tr('Automatic in project folder'),I18n.tr('Full control')];selection:Math.max(0,['ask','auto','full'].indexOf(IntelligenceState.features.accessMode));onPicked:index=>IntelligenceState.selectAccess(['ask','auto','full'][index])}
  Text{Layout.fillWidth:true;Layout.bottomMargin:12;wrapMode:Text.WordWrap;text:I18n.tr('Say or type: enable full control, enable automatic approval, allow once, decline, or stop.');color:Theme.textSecondary;font.family:'SF Pro Text';font.pixelSize:12}
  SettingsRow{visible:IntelligenceState.features.accessMode==='ask';label:I18n.tr('Command approvals');kind:'choice';choices:[I18n.tr('Ask when needed'),I18n.tr('Review untrusted commands')];selection:IntelligenceState.features.approval==='untrusted'?1:0;onPicked:index=>IntelligenceState.updateFeatures({approval:index===1?'untrusted':'on-request'})}
  Text{Layout.fillWidth:true;Layout.bottomMargin:12;wrapMode:Text.WordWrap;text:I18n.tr('Tasks keep running when the panel closes. Use Stop to interrupt them. Full control permits actions outside the project folder.');color:Theme.textSecondary;font.pixelSize:12;font.family:'SF Pro Text'}
  SettingsRow{visible:IntelligenceState.harness.active;label:I18n.tr('Current task');kind:'button';buttonText:I18n.tr('Stop');onActivated:IntelligenceState.run('harness-cancel',{})}
 }
 SettingsCard{title:I18n.tr('Screen, input and audio')
  SettingsRow{label:I18n.tr('Allow screen observation');description:I18n.tr('Only during a requested task while Inteligence is visible.');kind:'switch';checked:IntelligenceState.features.screen;onToggled:value=>IntelligenceState.updateFeatures({screen:value})}
  SettingsRow{label:I18n.tr('Allow mouse and keyboard control');kind:'switch';checked:IntelligenceState.features.control;onToggled:value=>IntelligenceState.updateFeatures({control:value})}
  SettingsRow{label:I18n.tr('Allow desktop access while closed');description:I18n.tr('Only while a task is running; no idle capture.');kind:'switch';checked:IntelligenceState.features.backgroundDesktop;onToggled:value=>IntelligenceState.updateFeatures({backgroundDesktop:value})}
  SettingsRow{label:I18n.tr('Listen to computer audio');description:I18n.tr('Include system output during a visible voice call or requested audio observation.');kind:'switch';checked:IntelligenceState.features.systemAudio;onToggled:value=>IntelligenceState.updateFeatures({systemAudio:value})}
  SettingsRow{label:I18n.tr('Screen update rate');kind:'choice';choices:['0.5 fps','1 fps','2 fps','5 fps'];selection:Math.max(0,[0.5,1,2,5].indexOf(IntelligenceState.features.screenFps));onPicked:index=>IntelligenceState.updateFeatures({screenFps:[0.5,1,2,5][index]})}
  SettingsRow{label:I18n.tr('Screen detail');kind:'choice';choices:['1280 px','1920 px','2560 px'];selection:Math.max(0,[1280,1920,2560].indexOf(IntelligenceState.features.screenWidth));onPicked:index=>IntelligenceState.updateFeatures({screenWidth:[1280,1920,2560][index]})}
  SettingsRow{label:I18n.tr('Audio observation length');kind:'slider';number:IntelligenceState.features.audioSeconds;minimum:1;maximum:30;step:1;onCommitted:value=>IntelligenceState.updateFeatures({audioSeconds:Math.round(value)})}
 }
 SettingsCard{title:I18n.tr('Screen glow')
  SettingsRow{label:I18n.tr('Show glow when opening');kind:'switch';checked:IntelligenceState.features.edgeGlow;onToggled:value=>IntelligenceState.updateFeatures({edgeGlow:value})}
  SettingsRow{label:I18n.tr('Duration');kind:'choice';choices:['0.8 s','1.6 s','2.4 s','4 s'];selection:Math.max(0,[800,1600,2400,4000].indexOf(IntelligenceState.features.edgeDuration));onPicked:index=>IntelligenceState.updateFeatures({edgeDuration:[800,1600,2400,4000][index]})}
  SettingsRow{label:I18n.tr('Intensity');kind:'slider';number:IntelligenceState.features.edgeIntensity;minimum:0.1;maximum:1;step:0.05;onCommitted:value=>IntelligenceState.updateFeatures({edgeIntensity:value})}
 }
 SettingsCard{title:I18n.tr('MCP servers')
  Repeater{model:IntelligenceState.features.mcp || [];delegate:SettingsRow{required property var modelData;label:modelData.name;kind:'button';buttonText:I18n.tr('Edit…');onActivated:{intelligenceMcpSetup.item=modelData;intelligenceMcpSetup.open()}}}
  SettingsRow{label:I18n.tr('Add MCP server');kind:'button';buttonText:I18n.tr('Add…');onActivated:{intelligenceMcpSetup.item=null;intelligenceMcpSetup.open()}}
 }
 SettingsCard{title:I18n.tr('ChatGPT apps and plugins')
  Text{Layout.fillWidth:true;Layout.topMargin:8;Layout.bottomMargin:8;text:I18n.tr('Connect apps in the same ChatGPT account. Availability follows your plan and workspace policy.');wrapMode:Text.WordWrap;color:Theme.textSecondary;font.family:'SF Pro Text';font.pixelSize:12}
  SettingsRow{label:I18n.tr('Manage connected apps and plugins');kind:'button';buttonText:I18n.tr('Open…');onActivated:Qt.openUrlExternally('https://chatgpt.com/#settings/Plugins')}
 }
 SettingsCard{title:I18n.tr('Conversation history')
  SettingsRow{label:I18n.tr('Save local conversation history');kind:'switch';checked:IntelligenceState.features.history;onToggled:value=>IntelligenceState.updateFeatures({history:value})}
  TahoeField{Layout.fillWidth:true;Layout.topMargin:8;Layout.bottomMargin:8;placeholderText:I18n.tr('Search conversations');onTextEdited:{intelligenceHistorySearch.query=text;intelligenceHistorySearch.restart()}}
  SettingsRow{label:I18n.tr('New conversation');kind:'button';buttonText:I18n.tr('New…');onActivated:IntelligenceState.newChat()}
  SettingsRow{label:I18n.tr('Show archived conversations');kind:'switch';checked:IntelligenceState.historyArchived;onToggled:value=>{IntelligenceState.historyArchived=value;IntelligenceState.refreshHistory()}}
  Repeater{model:IntelligenceState.chats;delegate:SettingsRow{required property var modelData;label:modelData.title || I18n.tr('New conversation');kind:'button';buttonText:I18n.tr('Open…');onActivated:{intelligenceHistoryDetails.chat=modelData;IntelligenceState.loadMessages(modelData.id);intelligenceHistoryDetails.open()}}}
  RowLayout{Layout.fillWidth:true;Layout.bottomMargin:8;Item{Layout.fillWidth:true}TahoeButton{text:I18n.tr('Previous');enabled:IntelligenceState.historyOffset>0;onClicked:IntelligenceState.historyPage(-1)}TahoeButton{text:I18n.tr('Next');enabled:IntelligenceState.chats.length===50;onClicked:IntelligenceState.historyPage(1)}}
  SettingsRow{label:I18n.tr('Context budget');kind:'choice';choices:['32,000','64,000','90,000','120,000'];selection:Math.max(0,[32000,64000,90000,120000].indexOf(IntelligenceState.features.contextBudget));onPicked:index=>IntelligenceState.updateFeatures({contextBudget:[32000,64000,90000,120000][index]})}
  SettingsRow{label:I18n.tr('Delete all local conversations');kind:'button';buttonText:I18n.tr('Delete…');onActivated:intelligenceClearHistory.open()}
  Text{visible:!!IntelligenceState.exportedPath;Layout.fillWidth:true;text:I18n.tr('Export saved to')+': '+IntelligenceState.exportedPath;wrapMode:Text.Wrap;color:Theme.textSecondary;font.pixelSize:12}
 }
 Timer{id:intelligenceHistorySearch;property string query:'';interval:350;onTriggered:IntelligenceState.refreshHistory(query)}
 FolderDialog{id:intelligenceFolder;title:I18n.tr('Choose a project folder');onAccepted:IntelligenceState.updateFeatures({workspace:decodeURIComponent(selectedFolder.toString().replace(/^file:\/\//,''))})}
 Dialog{id:intelligenceClearHistory;parent:Overlay.overlay;anchors.centerIn:parent;modal:true;title:I18n.tr('Delete all local conversations?');standardButtons:Dialog.Cancel|Dialog.Ok;onAccepted:IntelligenceState.clearHistory()}
 Dialog{
  id:intelligenceHarnessSetup;parent:Overlay.overlay;anchors.centerIn:parent;modal:true;width:Math.min(560,parent.width-48);title:I18n.tr('Connect project tools');standardButtons:Dialog.Cancel|Dialog.Save
  onOpened:standardButton(Dialog.Save).enabled=Qt.binding(()=>/^[A-Za-z0-9_-]{3,128}$/.test(intelligenceTunnel.text.trim()) && intelligenceRuntimeKey.text.trim().length>=16)
  onRejected:intelligenceRuntimeKey.text=''
  onAccepted:{IntelligenceState.configureHarness(intelligenceTunnel.text.trim(),intelligenceRuntimeKey.text.trim());intelligenceRuntimeKey.text=''}
  contentItem:ColumnLayout{spacing:12
   Label{Layout.fillWidth:true;wrapMode:Text.WordWrap;text:I18n.tr('Create an OpenAI tunnel and a runtime key with Tunnels Read + Use. Then add a ChatGPT developer connector named Codex Quickintosh for this tunnel.');color:Theme.textSecondary}
   RowLayout{TahoeButton{text:I18n.tr('Tunnels');onClicked:Qt.openUrlExternally('https://platform.openai.com/settings/organization/tunnels')}TahoeButton{text:I18n.tr('Runtime keys');onClicked:Qt.openUrlExternally('https://platform.openai.com/settings/organization/api-keys')}TahoeButton{text:I18n.tr('ChatGPT connector');onClicked:Qt.openUrlExternally('https://chatgpt.com/#settings/Plugins')}}
   Label{text:I18n.tr('Tunnel ID');color:Theme.textPrimary}TahoeField{id:intelligenceTunnel;Layout.fillWidth:true;placeholderText:I18n.tr('Tunnel ID')}
   Label{text:I18n.tr('Runtime key');color:Theme.textPrimary}TahoeField{id:intelligenceRuntimeKey;Layout.fillWidth:true;echoMode:TextInput.Password;placeholderText:I18n.tr('Stored encrypted on this computer')}
   Label{Layout.fillWidth:true;wrapMode:Text.WordWrap;text:I18n.tr('The harness stays separate from your existing Codex installation. No native Codex model fallback is used.');color:Theme.textSecondary}
  }
 }
 Dialog{
  id:intelligenceMcpSetup;property var item:null;parent:Overlay.overlay;anchors.centerIn:parent;modal:true;width:Math.min(520,parent.width-48);title:I18n.tr('MCP server');standardButtons:Dialog.Cancel|Dialog.Save
  onOpened:{intelligenceMcpName.text=item?.name || '';intelligenceMcpTarget.text=item?.command || item?.url || '';intelligenceMcpArgs.text=(item?.args || []).join('\n');intelligenceMcpEnabled.checked=item?.enabled || false;standardButton(Dialog.Save).enabled=Qt.binding(()=>!!intelligenceMcpName.text.trim() && (intelligenceMcpTarget.text.startsWith('/') || intelligenceMcpTarget.text.startsWith('https://')))}
  onAccepted:{const value={id:item?.id || 'mcp-'+Date.now(),name:intelligenceMcpName.text.trim(),enabled:intelligenceMcpEnabled.checked};if(intelligenceMcpTarget.text.startsWith('https://'))value.url=intelligenceMcpTarget.text.trim();else{value.command=intelligenceMcpTarget.text.trim();value.args=intelligenceMcpArgs.text.split('\n').filter(text=>text.length>0)}IntelligenceState.saveMcp(value)}
  contentItem:ColumnLayout{spacing:10
   Label{text:I18n.tr('Name');color:Theme.textPrimary}TahoeField{id:intelligenceMcpName;Layout.fillWidth:true}
   Label{text:I18n.tr('Program path or HTTPS URL');color:Theme.textPrimary}TahoeField{id:intelligenceMcpTarget;Layout.fillWidth:true;placeholderText:'/path/to/server or https://…'}
   Label{text:I18n.tr('Arguments — one per line');color:Theme.textPrimary}TextArea{id:intelligenceMcpArgs;Layout.fillWidth:true;Layout.preferredHeight:90;wrapMode:TextEdit.Wrap;font.family:'SF Pro Text';font.pixelSize:13}
   CheckBox{id:intelligenceMcpEnabled;text:I18n.tr('Enabled')}
   TahoeButton{visible:!!intelligenceMcpSetup.item;text:I18n.tr('Remove server');onClicked:{IntelligenceState.removeMcp(intelligenceMcpSetup.item.id);intelligenceMcpSetup.close()}}
  }
 }
 Dialog{
  id:intelligenceHistoryDetails;property var chat:null;parent:Overlay.overlay;anchors.centerIn:parent;modal:true;width:Math.min(680,parent.width-48);height:Math.min(620,parent.height-48);title:chat?.title || I18n.tr('Conversation');standardButtons:Dialog.Close
  contentItem:ColumnLayout{spacing:10
   RowLayout{TahoeButton{text:I18n.tr('Continue');onClicked:{IntelligenceState.selectChat(intelligenceHistoryDetails.chat.id);intelligenceHistoryDetails.close()}}TahoeButton{text:I18n.tr('Export');onClicked:IntelligenceState.exportChat(intelligenceHistoryDetails.chat.id)}TahoeButton{text:I18n.tr(intelligenceHistoryDetails.chat?.archived?'Unarchive':'Archive');onClicked:{IntelligenceState.archiveChat(intelligenceHistoryDetails.chat.id,!intelligenceHistoryDetails.chat.archived);intelligenceHistoryDetails.close()}}TahoeButton{text:I18n.tr('Delete');onClicked:intelligenceDeleteChat.open()}}
   TahoeField{id:intelligenceRenameChat;Layout.fillWidth:true;placeholderText:I18n.tr('Conversation title');text:intelligenceHistoryDetails.chat?.title || '';onEditingFinished:if(text.trim())IntelligenceState.renameChat(intelligenceHistoryDetails.chat.id,text.trim())}
   TahoeButton{text:I18n.tr('Load older messages');visible:IntelligenceState.messages.length>=100 && IntelligenceState.messages.length<500;onClicked:IntelligenceState.olderMessages(intelligenceHistoryDetails.chat.id)}
   ListView{Layout.fillWidth:true;Layout.fillHeight:true;clip:true;spacing:14;model:IntelligenceState.messages;delegate:Column{required property var modelData;width:ListView.view.width;spacing:5
    Text{text:I18n.tr(modelData.role==='user'?'You':modelData.role==='assistant'?'Inteligence':'Tool');font.weight:Font.DemiBold;color:Theme.textSecondary;font.pixelSize:12}
    Text{width:parent.width;text:modelData.text;textFormat:Text.PlainText;wrapMode:Text.Wrap;color:Theme.textPrimary;font.family:'SF Pro Text';font.pixelSize:13}
   }}
  }
 }
 Dialog{id:intelligenceDeleteChat;parent:Overlay.overlay;anchors.centerIn:parent;modal:true;title:I18n.tr('Delete this conversation?');standardButtons:Dialog.Cancel|Dialog.Ok;onAccepted:{IntelligenceState.deleteChat(intelligenceHistoryDetails.chat.id);intelligenceHistoryDetails.close()}}
