/* Quickintosh voice metadata only. No tokens, messages or audio capture; explicit user call controls only. */
;(() => {
    const key = '__quickintoshVoiceBridge';
    const revision='guild-avatars-20261214-v1';
    if (globalThis[key]?.revision===revision) return;
    globalThis[key]?.dispose?.();
    const lifetime={revision,dispose:null};globalThis[key]=lifetime;
    let ws, reconnect, pending, common, lastChannel, joinedAt = 0, stopped = false;
    const speaking = new Map();
    const subscriptions = [];
    const stores = [];
    let lastSnapshot = "";
    const nativeChannel=globalThis.__quickintoshVoiceClient || globalThis.DiscordNative?.app?.getReleaseChannel?.();
    const client = ['canary','ptb','stable','equibop'].includes(nativeChannel) ? nativeChannel : globalThis.VesktopNative ? 'equibop'
        : location.hostname.startsWith('canary.') ? 'canary'
        : location.hostname.startsWith('ptb.') ? 'ptb' : 'stable';
    // Some auxiliary runtimes expose RPC proxies that claim every property is
    // a function. They are not Discord's local action creators or dispatcher.
    function nativeMethod(value,name){
        try {
            let descriptor,node=value;
            for(let depth=0;node && depth<8 && !descriptor;depth++,node=Object.getPrototypeOf(node))descriptor=Object.getOwnPropertyDescriptor(node,name);
            if(!descriptor)return false;
            const fn=value[name];if(typeof fn!=='function')return false;
            return !/=>\s*[$\w]+\.get\(\s*[$\w]+\s*,\s*[$\w]+\s*\)/.test(String(fn));
        } catch{return false}
    }
    function avatarOf(user,guildId) {
        if(!user)return '';
        if(guildId) {
            try {
                const hash=common.GuildMemberStore?.getMember?.(guildId,user.id)?.avatar;
                if(typeof hash==='string' && /^[a-zA-Z0-9_]+$/.test(hash))
                    return `https://cdn.discordapp.com/guilds/${guildId}/users/${user.id}/avatars/${hash}.png?size=256`;
            } catch {} // Member data can arrive after the global profile.
        }
        if(user.avatar)return `https://cdn.discordapp.com/avatars/${user.id}/${user.avatar}.png?size=256`;
        try {const url=user.getAvatarURL?.(guildId || null,256,false);if(url)return url;}catch{}
        const index=user.discriminator && user.discriminator!=='0' ? Number(user.discriminator)%5:Number((BigInt(user.id)>>22n)%6n);
        return `https://cdn.discordapp.com/embed/avatars/${index}.png?size=256`;
    }
    function incoming() {
        const self=common?.UserStore?.getCurrentUser();
        const calls=common?.CallStore?.getAllCalls?.() || {};
        return Object.values(calls).find(c=>Array.isArray(c?.ringing) && c.ringing.includes(self?.id)) || null;
    }
    function snapshot() {
        if (ws?.readyState !== WebSocket.OPEN || !common) return;
        try {
            const {UserStore, VoiceStateStore, ChannelStore, GuildStore, GuildMemberStore, StreamerModeStore, ChannelRTCStore, MediaEngineStore} = common;
            const self = UserStore.getCurrentUser();
            const ringing=incoming();
            const joinedId = (self && VoiceStateStore.getVoiceStateForUser?.(self.id)?.channelId) || common.SelectedChannelStore?.getVoiceChannelId?.();
            const channelId=ringing?.channelId || ringing?.channel_id || joinedId;
            const state=ringing ? 'incoming':joinedId ? 'active':'idle';
            if (channelId !== lastChannel) { speaking.clear(); lastChannel = channelId; joinedAt = Date.now(); }
            const channel = channelId && ChannelStore?.getChannel?.(channelId);
            const guildId = channel?.guild_id || channel?.guildId;
            const guild = guildId ? GuildStore?.getGuild?.(guildId) : null;
            const states = channelId ? Object.values(VoiceStateStore.getVoiceStatesForChannel?.(channelId) || {}) : [];
            let rtc = [];
            try { rtc = ChannelRTCStore?.getSpeakingParticipants(channelId) || []; } catch {}
            // Local audio controls update before gateway voice state, including offline.
            let localMute, localDeaf;
            try { localMute=MediaEngineStore?.isSelfMute?.() ?? MediaEngineStore?.getSelfMute?.(); localDeaf=MediaEngineStore?.isSelfDeaf?.() ?? MediaEngineStore?.getSelfDeaf?.(); } catch {}
            if(channelId && self && !states.some(s=>s.userId===self.id)) states.push({userId:self.id,channelId});
            const participants = states.slice(0, 64).map(s => {
                const user = UserStore.getUser(s.userId);
                return {id:s.userId, name:(guildId ? GuildMemberStore?.getNick?.(guildId, s.userId) : null) || user?.globalName || user?.username || 'Participant',
                    avatar:avatarOf(user,guildId),
                    self:s.userId === self.id, muted:s.userId===self.id && typeof localMute==="boolean" ? !!(localMute || localDeaf || s.mute) : !!(s.mute || s.selfMute),
                    deaf:s.userId===self.id && typeof localDeaf==="boolean" ? !!(localDeaf || s.deaf) : !!(s.deaf || s.selfDeaf),
                    speaking:speaking.has(s.userId) ? speaking.get(s.userId) : rtc.some(p => p.user?.id === s.userId && p.speaking)};
            });
            // Recipients exist before remote voice states: ringing DMs must not
            // depend on the other participant having joined the channel.
            const recipients = !guildId ? (channel?.recipients || channel?.getRecipientIds?.() || [])
                .map(value=>typeof value==='string' ? value:value?.id).filter(id=>id && id!==self?.id)
                .map(id=>UserStore.getUser(id)).filter(Boolean) : [];
            const recipientNames=recipients.map(user=>user.globalName || user.global_name || user.username).filter(Boolean);
            const recipient=recipients[0];
            const recipientAvatar=avatarOf(recipient,null);
            const payload=JSON.stringify({type:'voice', version:1, client, active:!!channelId, state,
                channelId:channelId || '', channel:channel?.name || recipientNames.join(', ') || participants.filter(p=>!p.self).map(p=>p.name).join(', ') || 'Private call',
                guild:guild?.name || '', joinedAt,
                controls:typeof common.AudioActions?.toggleSelfMute==='function'
                    && typeof common.AudioActions?.toggleSelfDeaf==='function'
                    && typeof common.VoiceActions?.selectVoiceChannel==='function',
                incomingControls:!!ringing && typeof common.VoiceActions?.selectVoiceChannel==='function' && typeof common.CallActions?.stopRinging==='function',
                image:guild?.icon
                    ? `https://cdn.discordapp.com/icons/${guildId}/${guild.icon}.png?size=256`
                    : channel?.icon ? `https://cdn.discordapp.com/channel-icons/${channelId}/${channel.icon}.png?size=256`
                    : recipientAvatar || participants.find(p=>!p.self)?.avatar || '',
                streamer:!!StreamerModeStore?.enabled, participants});
            if(payload!==lastSnapshot) {ws.send(payload);lastSnapshot=payload;}
        } catch { /* Discord stores can be temporarily unavailable during login. */ }
    }
    function schedule() { if (!pending) pending = setTimeout(() => {pending = null; snapshot();}, 35); }
    function connect() {
        if (stopped) return;
        ws = new WebSocket('ws://127.0.0.1:6891/voice');
        ws.onopen = () => {lastSnapshot=""; snapshot();};
        ws.onmessage = async event => {
            try {
                const data=JSON.parse(event.data);
                const self=common.UserStore.getCurrentUser();
                if(data.type!=="control" || !self)return;
                if(['accept','reject'].includes(data.action)){
                    const ring=incoming();
                    if(!ring || data.channelId!==(ring.channelId || ring.channel_id))return;
                    if(data.action==='accept')common.VoiceActions?.selectVoiceChannel?.(data.channelId);
                    else common.CallActions?.stopRinging?.(data.channelId,[self.id]);
                    schedule();return;
                }
                const currentChannel=common.VoiceStateStore.getVoiceStateForUser?.(self.id)?.channelId
                    || common.SelectedChannelStore?.getVoiceChannelId?.();
                if(data.channelId!==currentChannel) return;
                // Action creators perform the native audio/RTC work. A raw
                // Flux event can update a store without changing the call.
                if(data.action==='mute')await common.AudioActions?.toggleSelfMute?.();
                else if(data.action==='deaf')await common.AudioActions?.toggleSelfDeaf?.();
                else if(data.action==='disconnect')await common.VoiceActions?.selectVoiceChannel?.(null);
                else return;
                schedule();
            } catch {}
        };
        ws.onerror = () => ws.close();
        ws.onclose = () => { if (!stopped) reconnect = setTimeout(connect, 2500); };
    }
    async function init() {
        const api = globalThis.Vencord || globalThis.Equicord;
        if (api?.Webpack?.onceReady) await api.Webpack.onceReady;
        if (stopped) return;
        common = Object.assign({},api?.Webpack?.Common || {});
        // Store exports move between builds; resolve by identity and capability,
        // without depending on webpack numeric module IDs or source file paths.
        // Official clients share the chunk queue between the app, workers and
        // auxiliary runtimes. Every runtime invokes this callback; retaining
        // only the last one discards the app's already-loaded voice stores.
        const runtimes=[];
        try{globalThis.webpackChunkdiscord_app?.push([[Symbol('quickintosh-voice')],{},r=>{if(r?.c && !runtimes.includes(r))runtimes.push(r)}]);}catch{}
        const exports=[];
        for(const runtime of runtimes)for(const module of Object.values(runtime.c)){
            const value=module?.exports;if(!value)continue;
            exports.push(value);try{for(const v of Object.values(value))if(v && (typeof v==='object'||typeof v==='function'))exports.push(v)}catch{}
        }
        const names=['VoiceStateStore','UserStore','ChannelStore','GuildStore','GuildMemberStore','StreamerModeStore','ChannelRTCStore','MediaEngineStore','SelectedChannelStore','CallStore'];
        for(const name of names)if(!common[name]){
            try{common[name]=api?.Webpack?.findStore?.(name)}catch{}
            if(!common[name])common[name]=exports.find(value=>{try{return value.getName?.()===name}catch{return false}});
        }
        if(!['subscribe','unsubscribe'].every(k=>nativeMethod(common.FluxDispatcher,k)))common.FluxDispatcher=exports.find(v=>['dispatch','subscribe','unsubscribe'].every(k=>nativeMethod(v,k)));
        common.VoiceActions=exports.find(v=>nativeMethod(v,'selectVoiceChannel')) || common.VoiceActions;
        common.AudioActions=exports.find(v=>nativeMethod(v,'toggleSelfMute') && nativeMethod(v,'toggleSelfDeaf'))
            || common.AudioActions || common.MediaEngineActions;
        common.CallActions=exports.find(v=>nativeMethod(v,'stopRinging')) || common.CallActions;
        if (!common?.VoiceStateStore || !common?.UserStore || !common?.FluxDispatcher) {
            reconnect = setTimeout(init, 2000); return;
        }
        for (const type of ['CALL_CREATE','CALL_UPDATE','CALL_DELETE','CALL_RING','CALL_STOP_RINGING','VOICE_STATE_UPDATES','RTC_CONNECTION_STATE','CONNECTION_OPEN','CURRENT_USER_UPDATE','STREAMER_MODE_UPDATE','AUDIO_TOGGLE_SELF_MUTE','AUDIO_TOGGLE_SELF_DEAF','AUDIO_SET_SELF_MUTE','AUDIO_SET_SELF_DEAF']) {
            const handler = () => { if(type === 'CONNECTION_OPEN') speaking.clear(); schedule(); };
            common.FluxDispatcher.subscribe(type, handler); subscriptions.push([type,handler]);
        }
        const handler = e => { speaking.set(e.userId, !!(e.speakingFlags & 1)); schedule(); };
        common.FluxDispatcher.subscribe('SPEAKING', handler); subscriptions.push(['SPEAKING',handler]);
        for(const store of [common.CallStore,common.MediaEngineStore,common.VoiceStateStore,common.UserStore,common.ChannelStore,common.GuildMemberStore,common.GuildStore,common.StreamerModeStore]) {
            if(store?.addChangeListener) {store.addChangeListener(schedule);stores.push(store);}
        }
        connect();
    }
    function dispose() {
        stopped = true; clearTimeout(reconnect); clearTimeout(pending);
        for(const [type,handler] of subscriptions) common?.FluxDispatcher.unsubscribe(type,handler);
        for(const store of stores) store.removeChangeListener?.(schedule);
        ws?.close(); speaking.clear();globalThis.removeEventListener?.('beforeunload',dispose);
    }
    lifetime.dispose=dispose;
    addEventListener('beforeunload',dispose,{once:true});
    init();
})();
