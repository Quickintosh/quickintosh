import QtQuick
import QtTest
import "../modules/quickintosh/controllers/BatterySources.js" as Power

TestCase {
    name: "AccessoryPower"

    function test_disconnectOnlyMatchingController() {
        const bt={name:"Gamepad",address:"12:34:56:78:90:AB",paired:true,connected:true}
        const other={name:"Gamepad",dbusPath:"/org/bluez/hci0/dev_12_34_56_78_90_CD",paired:true,connected:true}
        const pad={id:7,connection:"Bluetooth",link:Power.deviceTag("x",bt)}
        const second={id:8,connection:"Bluetooth",link:Power.deviceTag("x",other)}
        const find=(pads,devices,prefix="x")=>Power.pairedController(pad,pads,devices,prefix)
        compare(find([second,pad],[other,bt]),bt)
        compare(find([pad],[other]),null)
        compare(find([pad],[bt],"other"),null)
        compare(find([pad],[bt,bt]),null)
        compare(find([pad,{id:9,link:pad.link}],[bt]),null)
        compare(find([second],[bt]),null)
        compare(find([pad],[Object.assign({},bt,{paired:false})]),null)
        compare(find([pad],[Object.assign({},bt,{pairing:true})]),null)
        compare(find([pad],[Object.assign({},bt,{connected:false})]),null)
        pad.connection="USB"
        compare(find([pad],[bt]),null)
    }

    function test_identity() {
        const link=Power.tag("session","01:aa:02:bb:03:cc")
        verify(link.length===32)
        verify(!Power.tag("session","000000000000"))
        verify(!Power.tag("session","name"))
        verify(!Power.tag("","01:aa:02:bb:03:cc"))
        verify(link!==Power.tag("another","01:aa:02:bb:03:cc"))
        compare(link,Power.pathTag("session","hid-01:AA:02:BB:03:CC-battery"))
        compare(link,Power.pathTag("session","/org/bluez/hci1/dev_01_AA_02_BB_03_CC"))
    }

    function test_sources() {
        const pads=[{id:1,player:2,name:"Pad",battery:-1,link:"a"},
                    {id:2,player:1,name:"Pad",battery:38,link:"b"}]
        const bt=[{connected:true,name:"Pad",battery:72,link:"a"},
                  {connected:true,name:"Pad",battery:48,link:"b"},
                  {connected:true,name:"Air",battery:-1,link:"c"}]
        const up=[{name:"Air",battery:70,link:"c",charging:true,bluetooth:true},
                  {name:"Pad",battery:65,link:"a"}]
        const result=Power.resolve(pads,bt,up)
        compare(result.pads.map(p=>p.battery),[72,38])
        compare(result.accessories.map(p=>p.battery),[38,72,70])
        compare(result.accessories.map(p=>p.source),["SDL","Bluetooth","UPower"])
        verify(result.accessories[2].charging)
        compare(pads[0].battery,-1)
        compare(bt[2].battery,-1)
        compare(Power.resolve(pads,bt,[]).accessories[2].battery,-1)
        bt.forEach(d=>d.connected=false)
        compare(Power.resolve(pads,bt,up).accessories.length,2)
        compare(Power.resolve(pads,bt,up).pads[0].battery,-1)
        compare(Power.resolve([],[],[up[0]]).accessories.length,0)
        compare(Power.resolve(pads,[],up).pads[0].source,"UPower")
    }

    function test_anonymous() {
        const pads=[{name:"Pad",battery:-1}]
        const bt=[{connected:true,name:"Pad",battery:10,link:""}]
        const other=[{name:"Pad",battery:17,link:""}]
        const result=Power.resolve(pads,bt,other)
        compare(result.pads[0].battery,-1)
        compare(result.accessories.length,3)
        compare(Power.percent(0),0)
        compare(Power.percent(0.795),80)
        compare(Power.percent(1),100)
        for(const bad of [-1,1.1,NaN,null,undefined,""]) compare(Power.percent(bad),-1)
    }
}
