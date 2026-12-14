// One process per transaction. Steamworks owns a callback timer until exit.
const APP = 431960
process.env.SteamAppId = process.env.SteamGameId = String(APP)
const delay = ms => new Promise(resolve => setTimeout(resolve, ms))

async function transact(ugc, request, send, wait = delay) {
    const {action, id, query, tags = [], order = 3, page = 1} = request
    if (action === 'search') {
        const config = {requiredTags: tags.filter(Boolean), matchAnyTag: false}
        if (query) config.searchText = query
        if (order === 3) config.rankedByTrendDays = 7
        const result = await ugc.getAllItems(page, order, 13, APP, APP, config)
        const items = result.items.filter(x => x && !x.banned).map(x => ({
            id: String(x.publishedFileId), name: x.title, tags: x.tags,
            preview: /^https:\/\/(?:images\.steamusercontent\.com|shared\.fastly\.steamstatic\.com|steamuserimages-a\.akamaihd\.net)\//.test(x.previewUrl) ? x.previewUrl : '',
            subscribed: Boolean(ugc.state(x.publishedFileId) & 1), kind: 'remote'
        }))
        send({items, total: result.totalResults})
        return
    }
    if (!/^\d{1,20}$/.test(id)) throw Error('Invalid Workshop ID')
    const key = BigInt(id)
    if (action === 'unsubscribe') {
        await ugc.unsubscribe(key)
        return send({removed: id})
    }
    if (action !== 'subscribe') throw Error('Unknown operation')
    if (!(ugc.state(key) & 1)) await ugc.subscribe(key)
    const ready = () => (ugc.state(key) & 60) === 4 && ugc.installInfo(key)
    if (!ready() && !ugc.download(key, false)) throw Error('Download rejected')
    for (let count = 0; count < 1800; count++) {
        if (ready()) return send({installed: id})
        const info = ugc.downloadInfo(key)
        send({progress: info && Number(info.total) ? Math.floor(100 * Number(info.current) / Number(info.total)) : 0})
        await wait(1000)
    }
    throw Error('Download timed out')
}

module.exports = transact
// GetItemState is scoped to the process AppID. Query the signed-in user's
// subscriptions for Wallpaper Engine explicitly when those contexts differ.
async function subscriptions(client) {
    const account = client.localplayer.getSteamId().accountId
    if (!account) throw Error('Steam unavailable')
    const ids = new Set()
    for (let page=1; page<=100; page++) {
        const result = await client.workshop.getUserItems(page,account,5,0,4,{creator:APP,consumer:APP})
        for (const item of result.items) {
            if (item) ids.add(String(item.publishedFileId))
        }
        if (!result.items.length || page*50>=result.totalResults) return ids
    }
    return ids
}

async function dispatch(client, request, send) {
    const ugc = client.workshop
    const native = Number(client.utils.getAppId()) === APP
    if (request.action === 'search') {
        if (native) return transact(ugc, request, send)
        const ids = await subscriptions(client)
        return transact(ugc,request,event=>{
            for (const item of event.items) item.subscribed=ids.has(item.id)
            send(event)
        })
    }
    if (!['subscribe','unsubscribe'].includes(request.action) ||
        !/^[1-9]\d{0,19}$/.test(request.id) || BigInt(request.id)>0xffffffffffffffffn)
        throw Error('Invalid Workshop ID')
    const key = BigInt(request.id)
    // SubscribeItem addresses a published file. Verify the consumer and the
    // full 64-bit ID even for dependencies originating in local metadata.
    const item = await ugc.getItem(key)
    if (!item || item.banned || item.consumerAppId !== APP || item.publishedFileId !== key)
        throw Error('Not a Wallpaper Engine item')
    if (native)
        return transact(ugc,request,send)
    // GetItemState and DownloadItem use the current game's install directory.
    // In a different app context, wait for Steam's own 431960 library instead.
    const ids = await subscriptions(client)
    const remove = request.action === 'unsubscribe'
    if (ids.has(request.id) === remove) {
        try {
            if (remove) await ugc.unsubscribe(key)
            else await ugc.subscribe(key)
        } catch (error) {
            if ((await subscriptions(client)).has(request.id) === remove)
                throw Error(remove ? 'Steam rejected the cancellation for this session.' : 'Steam rejected the subscription for this session.')
        }
    }
    send(remove ? {removed:request.id} : {subscribed:request.id})
}
module.exports.dispatch = dispatch

if (require.main === module) {
    const send = event => process.stdout.write(JSON.stringify(event) + '\n')
    const request = JSON.parse(process.argv[2])
    const timeout = setTimeout(() => {
        send({error:'Steam timeout'})
        process.exit(1)
    }, request.action === 'subscribe' ? 1830000 : 30000)
    Promise.resolve().then(() => {
        const client = require(process.env.QI_STEAMWORKS).init(APP)
        return dispatch(client, request, send)
    }).catch(error => {
        send({error:String(error.message)})
        process.exitCode = 1
    }).finally(() => {
        clearTimeout(timeout)
        process.stdout.write('', () => process.exit(process.exitCode || 0))
    })
}
