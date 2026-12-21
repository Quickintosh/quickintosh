// This review uses the exact product crops and SDL positions from the desktop shell.
const devices={
    padSense:["dualsense","DualSense","ps"],
    padXbox:["xbox","Xbox Wireless Controller","xbox"],
    pad360:["xbox360","Xbox 360","xbox"],
    padSwitch:["switchPro","Nintendo Switch Pro Controller","nin"],
    padSwitch2:["switch2","Nintendo Switch 2 Pro Controller","nin"],
    padXboxOne:["xboxOne","Xbox One","xbox"],
    padEdge:["edge","DualSense Edge","ps"],
    padElite:["elite","Xbox Elite Series 2","xbox"],
    padAdaptive:["adaptive","Xbox Adaptive Controller","xbox"],
    padAccess:["access","PlayStation Access","access"],
    padPS4:["dualshock","DualShock 4","ps"],
    padPS3:["dualshock3","DualShock 3","ps"],
    padJoy:["joyPair","Joy-Con","nin"],
    padL:["joyLeft","Joy-Con (L)","nin"],
    padR:["joyRight","Joy-Con (R)","nin"],
    padSteam:["steam","Steam Controller","xbox"],
    padCube:["gamecube","GameCube","cube"],
    padRetro:["pro2","8BitDo Pro 2","nin"],
    padUltimate:["ultimate2","8BitDo Ultimate 2 Wireless","xbox"],
    padArcade:["arcade","8BitDo Arcade Stick","xbox"],
    padG7:["gameSirG7","GameSir G7 SE","xbox"],
    padF310:["symmetric","Logitech F310","xbox"],
    padWheel:["wheel","Logitech G29","ps"],
    padStick:["joystick","Logitech Extreme 3D Pro","joy"]
}
function layout(item) {return item[0]==="switchPro"?"switch":item[0]}
function annotation(point,name) {
    if(point[5])return point[5].length?point[5]:null
    const sym=["dualsense","edge","dualshock","dualshock3","symmetric","pro2"].includes(name)
    return ({"-1":[0,.052],"-2":[1,.052],9:[0,.19],10:[1,.19],
        "d":[0,sym?.406:.685],7:[0,sym?.72:.418],8:[1,.862],3:[1,.314],1:[1,.446],2:[1,.58],0:[1,.715]})[point[0]]
}
function describe(item,n) {
    const ps=item[2]==="ps",nin=item[2]==="nin",cube=item[2]==="cube"
    if(n==="d"||n===11)return ["D-Pad","Direcional","Navegar"]
    if(item[2]==="access"&&n!==7&&n!==5)
        return [String([9,2,3,10,1,6,4,0].indexOf(n)+1),"Entrada","Personalizar"]
    if(n>=0&&n<4) {
        const codes=({ps:["×","○","□","△"],nin:["B","A","Y","X"],cube:["A","X","B","Y"],joy:["1","2","3","4"]})[item[2]]||["A","B","X","Y"]
        const color=ps?["#88bfff","#ff9187","#ffabc4","#80e8d4"]:nin||cube||item[2]==="joy"?[]:["#7be995","#ff887e","#82bcff","#ffe081"]
        const label=ps?["Cruz","Círculo","Quadrado","Triângulo"][n]:"Botão "+codes[n]
        return [codes[n],label,["Confirmar","Voltar","Ação secundária","Buscar"][n],color[n]]
    }
    if(n===-1 || n===-2) {
        const button=(ps?["L2","R2"]:nin?["ZL","ZR"]:cube?["L","R"]:["LT","RT"])[-n-1]
        return [button,"Gatilho "+(n===-1?"esquerdo":"direito"),"Configurar curso"]
    }
    if(n===-3||n===-4)return [n===-3?"L":"R","Superfície tátil","Cursor"]
    if(n===9||n===10)return [(ps?["L1","R1"]:nin?["L","R"]:cube?["","Z"]:["LB","RB"])[n-9],
        item[0]==="arcade"?"Botão superior":n===9?"Superior esquerdo":"Superior direito",n===9?"Aba anterior":"Próxima aba"]
    if(n===7||n===8) {
        const stick=(ps?["L3","R3"]:cube?["LS","C"]:["LS","RS"])[n-7]
        const label=item[0]==="wheel"?"Botão "+stick:item[0]==="joystick"?"Manche":item[0]==="access"?"Analógico":"Analógico "+(n===7?"esquerdo":"direito")
        return [stick,label,"Configurar resposta"]
    }
    return ({4:["−","Selecionar","Voltar"],5:["⌂","Início","Central"],6:["+","Menu","Opções"],15:["▣","Captura","Capturar tela"]})[n]||[String(n),"Botão","Personalizar"]
}
function map(points,item) {
    const links=points.filter(p=>annotation(p,item[0])).map(p=>({
        code:p[0],x:p[1],y:p[2],custom:!!p[5],rail:annotation(p,item[0]),key:describe(item,p[0])}))
    // Wider pills than the desktop use a minimum spacing even on a one-handed device.
    for(const side of [0,1]) {
        const column=links.filter(o=>o.rail[0]===side).sort((a,b)=>a.rail[1]-b.rail[1])
        for(let k=0;k<column.length;k++) {
            const min=k===0?.05:column[k-1].place+.112
            column[k].place=Math.max(min,Math.min(.95-(column.length-k-1)*.112,column[k].rail[1]))
        }
    }
    return links.sort((a,b)=>Number(b.code===0)-Number(a.code===0)||a.rail[0]-b.rail[0]||a.rail[1]-b.rail[1])
}
function move(labels,index,key) {
    const from=labels[index]
    if(!from)return 0
    const side=key==="left"?0:key==="right"?1:from.rail[0]
    const vertical=key==="up"||key==="down"
    if(!vertical&&side===from.rail[0])return index
    const targets=labels.filter(p=>p.rail[0]===side&&(!vertical || (key==="up"?p.place<from.place:p.place>from.place)))
    targets.sort((a,b)=>Math.abs(a.place-from.place)-Math.abs(b.place-from.place))
    return targets.length?labels.indexOf(targets[0]):index
}
