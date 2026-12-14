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
function dispatch(client, request, send) {
    const direct = Number(client.utils.getAppId()) === APP
    if (!direct && request.action !== 'search') {
        send({direct:false})
        return
    }
    return transact(client.workshop, request, event => send({...event, direct}))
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
