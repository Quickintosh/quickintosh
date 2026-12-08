// Port of Noctalia's WeatherEffectRainSimulation (MIT, Noctalia Authors 2026).
// Pinned source and license: weather-shaders/PROVENANCE.json.
function create(seed) { return {drops:[], accumulator:0, rng:(seed || 0x9e3779b9)>>>0}; }
function random(state) {
    var x=state.rng;x^=x<<13;x^=x>>>17;x^=x<<5;state.rng=x>>>0;
    return state.rng/0xffffffff;
}
function advance(state, dt) {
    dt=Math.max(0,Math.min(.15,dt));state.accumulator+=5*dt;
    while(state.accumulator>=1 && state.drops.length<24) {
        state.accumulator-=1;var size=random(state);
        state.drops.push({x:random(state),y:-.038*random(state),r:.018+.020*size*size*size,momentum:.05,killed:false});
    }
    var drops=state.drops;
    for(var i=0;i<drops.length;i++) {
        var drop=drops[i];drop.momentum=Math.min(.9,drop.momentum+.4*dt);drop.y+=drop.momentum*dt;
        if(drop.y-drop.r>1)drop.killed=true;
    }
    for(var aIndex=0;aIndex<drops.length;aIndex++) {
        var a=drops[aIndex];if(a.killed)continue;
        for(var bIndex=aIndex+1;bIndex<drops.length;bIndex++) {
            var b=drops[bIndex];if(b.killed)continue;
            var big=a.r>=b.r?a:b,small=a.r>=b.r?b:a;
            var dx=big.x-small.x,dy=big.y-small.y;
            if(Math.sqrt(dx*dx+dy*dy)>=(big.r+small.r)*.85)continue;
            big.r=Math.min(.038,Math.sqrt(big.r*big.r+small.r*small.r*.8));
            big.momentum=Math.min(.9,Math.max(big.momentum,small.momentum)+.05);small.killed=true;
            if(a.killed || b.killed)break;
        }
    }
    state.drops=drops.filter(function(drop){return !drop.killed;});
}
