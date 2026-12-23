// All distances are logical pixels. A band has six clockwise slots, starting north.
const step = Math.PI / 3
function hit(x, y, count) {
    const distance = Math.hypot(x, y)
    if (distance < 62 || distance > 164 + (count-1)*86) return -1
    const band = Math.min(count-1, Math.max(0, Math.floor((distance-68)/86)))
    const slot = Math.round(Math.atan2(x, -y)/step)
    return band*6 + (slot+6)%6
}

// Draw the north sector with a constant-width inset along each radial edge.
// Short quadratic turns join the concentric arcs to the straight edges.
function sector(inner, outer) {
    const gap = 1.8
    const a = step/2 - Math.asin(gap/outer)
    const b = step/2 - Math.asin(gap/inner)
    function point(r,angle) {
        return (Math.sin(angle)*r).toFixed(3)+' '+(-Math.cos(angle)*r).toFixed(3)
    }
    const start = a-15/outer
    const end = b-10/inner
    return ['M',point(outer,-start),'A',outer,outer,0,0,1,point(outer,start),
        'Q',point(outer,a),point(outer-15,a),
        'L',point(inner+9,b),'Q',point(inner,b),point(inner,end),
        'A',inner,inner,0,0,0,point(inner,-end),
        'Q',point(inner,-b),point(inner+9,-b),
        'L',point(outer-15,-a),'Q',point(outer,-a),point(outer,-start),'Z'].join(' ')
}
