const test = require('node:test')
const assert = require('node:assert/strict')
const transact = require('../modules/quickintosh/engine/steam-host.cjs')

test('Search sends filters for 431960 and preserves 64-bit IDs', async () => {
    const ugc = {
        state: () => 1,
        async getAllItems(page, order, type, creator, consumer, filters) {
            assert.deepEqual([page, order, type, creator, consumer],[2,3,13,431960,431960])
            assert.deepEqual(filters.requiredTags,['Everyone','Scene'])
            assert.equal(filters.searchText,'Lake')
            return {items:[null,{banned:true},{title:'Lake',publishedFileId:9007199254740993n}],totalResults:1}
        }
    }
    await transact(ugc,{action:'search',page:2,tags:['Everyone','Scene'],query:'Lake'},event=>{
        assert.equal(event.items[0].id,'9007199254740993')
        assert.equal(event.items.length,1)
    })
})

test('Subscribe, wait for installation and unsubscribe on explicit request', async () => {
    let state = 0
    const calls = []
    const ugc = {
        state:()=>state,
        subscribe:id=>{calls.push(['subscribe',id]);state=1},
        download:(id,priority)=>{calls.push(['download',id,priority]);return true},
        downloadInfo:()=>({current:3n,total:4n}),
        installInfo:()=>({folder:'/fixture'}),
        unsubscribe:id=>{calls.push(['unsubscribe',id]);state=4}
    }
    await transact(ugc,{action:'subscribe',id:'123'},e=>calls.push(e),async()=>{state=5})
    await transact(ugc,{action:'unsubscribe',id:'123'},e=>calls.push(e))
    assert.deepEqual(calls,[['subscribe',123n],['download',123n,false],{progress:75},{installed:'123'},['unsubscribe',123n],{removed:'123'}])
})

test('Offline and rejected downloads do not report success', async () => {
    await assert.rejects(transact({getAllItems:async()=>{throw Error('offline')}},{action:'search'},assert.fail),/offline/)
    await assert.rejects(transact({state:()=>1,download:()=>false},{action:'subscribe',id:'2'},assert.fail),/rejected/)
    await assert.rejects(transact({},{action:'unsubscribe',id:'-1'},assert.fail),/Invalid/)
})

test('Refuse to send mutations in the wrong Steam app context',async()=>{
    const client={utils:{getAppId:()=>291550},workshop:{
        getItem:async publishedFileId=>({publishedFileId,consumerAppId:431960}),
        subscribe:()=>assert.fail(),unsubscribe:()=>assert.fail(),download:()=>assert.fail()
    }}
    for (const action of ['subscribe','unsubscribe']) {
        const events=[]
        await transact.dispatch(client,{action,id:'42'},e=>events.push(e))
        assert.equal(events[0].appId,291550)
        assert.match(events[0].error,/431960/)
    }
})

test('Reject writes for unrelated, banned or mismatched items in either client context',async()=>{
    for(const app of [431960,291550]) for(const action of ['subscribe','unsubscribe']){
        for(const item of [null,{consumerAppId:42,publishedFileId:42n},
            {consumerAppId:431960,publishedFileId:43n},{consumerAppId:431960,publishedFileId:42n,banned:true}]){
            const client={utils:{getAppId:()=>app},workshop:{getItem:async()=>item,
                subscribe:()=>assert.fail(),unsubscribe:()=>assert.fail()}}
            await assert.rejects(transact.dispatch(client,{action,id:'42'},assert.fail),/Not a Wallpaper Engine/)
        }
    }
})

test('Correct client ID keeps direct subscriptions available',async()=>{
    const events=[]
    await transact.dispatch({utils:{getAppId:()=>431960},workshop:{
        getItem:async publishedFileId=>({publishedFileId,consumerAppId:431960}),
        state:()=>4,unsubscribe:async id=>assert.equal(id,42n)}},
        {action:'unsubscribe',id:'42'},e=>events.push(e))
    assert.deepEqual(events,[{removed:'42'}])
})

test('Search uses the connected account across pages when process state is unrelated',async()=>{
    const client={utils:{getAppId:()=>291550},localplayer:{getSteamId:()=>({accountId:7})},workshop:{
        state:()=>0,
        getUserItems:async(page,account,list,kind,order,apps)=>{
            assert.deepEqual([account,list,apps],[7,5,{creator:431960,consumer:431960}])
            return {items:[{publishedFileId:BigInt(page)}],totalResults:51}
        },
        getAllItems:async()=>({items:[{publishedFileId:2n},{publishedFileId:3n}],totalResults:2})
    }}
    await transact.dispatch(client,{action:'search'},e=>assert.deepEqual(e.items.map(i=>i.subscribed),[true,false]))
})

test('Removal requires confirmation from Steam even if files remain installed',async()=>{
    for (const result of [true,false]) {
        await assert.rejects(transact({state:()=>5,unsubscribe:async()=>result},
            {action:'unsubscribe',id:'123'},assert.fail,async()=>{}),/confirm removal/)
    }
    let state=5
    await transact({state:()=>state,unsubscribe:async()=>true},
        {action:'unsubscribe',id:'9007199254740993'},event=>{
            assert.deepEqual(event,{removed:'9007199254740993'})
        },async()=>{state=4})
})
