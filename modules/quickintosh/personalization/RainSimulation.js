// Independent Quickintosh motion for beads over the preserved rainy backdrop.
// One bounded simulation, advanced only by the visible weather card's clock.
function create(seed) { return {drops:[], accumulator:0, nextId:0, rng:(seed || 0x9e3779b9)>>>0}; }
function random(state) {
    var x=state.rng;x^=x<<13;x^=x>>>17;x^=x<<5;state.rng=x>>>0;
    return state.rng/0xffffffff;
}
function advance(state, dt) {
    dt=Math.max(0,Math.min(.15,dt));
    if(!dt)return;
    state.accumulator=Math.min(1,state.accumulator+3*dt);
    if(state.accumulator>=1 && state.drops.length<24) {
        state.accumulator-=1;
        var size=random(state);
        state.drops.push({id:state.nextId++,x:.04+.92*random(state),y:-.04,
            r:.018+.016*size,momentum:.025+.06*random(state),
            gravity:.12+.3*size,hold:random(state)*1.5});
    }
    state.drops.forEach(function(drop) {
        if(drop.hold>0){drop.hold=Math.max(0,drop.hold-dt);return;}
        drop.momentum=Math.min(.45,drop.momentum+drop.gravity*dt);
        drop.y+=drop.momentum*dt;
    });
    state.drops=state.drops.filter(function(drop){return drop.y-drop.r<1.05;});
}
