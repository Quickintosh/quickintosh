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
        unsubscribe:id=>calls.push(['unsubscribe',id])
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

test('Wrong client ID offers Steam handoff and never changes subscriptions', async () => {
    const client = {utils:{getAppId:()=>291550},workshop:{
        getAllItems:async()=>({items:[],totalResults:0}),
        subscribe:()=>assert.fail(),unsubscribe:()=>assert.fail(),state:()=>assert.fail()
    }}
    for (const action of ['search','subscribe','unsubscribe']) {
        const events=[]
        await transact.dispatch(client,{action,id:'42'},e=>events.push(e))
        assert.equal(events.length,1)
        assert.equal(events[0].direct,false)
        assert.equal('items' in events[0],action==='search')
    }
})

test('Correct client ID keeps direct subscriptions available',async()=>{
    const events=[]
    await transact.dispatch({utils:{getAppId:()=>431960},workshop:{unsubscribe:async id=>assert.equal(id,42n)}},
        {action:'unsubscribe',id:'42'},e=>events.push(e))
    assert.deepEqual(events,[{removed:'42',direct:true}])
})
