#version 440
// Quickintosh, 2026-12-20. Qt Quick supplies its standard textured quad.
// Distances are in item coordinates. Only texture lookup uses screen units.
layout(location = 0) in vec2 qt_TexCoord0;
layout(location = 0) out vec4 result;
layout(std140, binding = 0) uniform Material {
    mat4 qt_Matrix;
    float qt_Opacity;
    vec4 bounds;
    vec4 viewport;
    vec4 plate;
    vec4 optics;
    vec4 finish;
    vec2 shade;
#ifdef SEARCH
    vec4 shortcut0;
    vec4 shortcut1;
    vec4 shortcut2;
    vec4 shortcut3;
#endif
};
layout(binding = 1) uniform sampler2D scene;

#ifdef SEARCH
// Each shortcut joins only within its moving collar. At zero radius the
// shape is absent, and at zero collar the two silhouettes are independent.
vec3 joinButton(vec3 edge, vec2 p, vec4 circle) {
    if (circle.z <= 0.0) return edge;
    float side = edge.x;
    vec2 offset = p - circle.xy;
    float radial = length(offset);
    float disc = radial - circle.z;
    vec2 normal = offset / max(0.001, radial);
    float span = min(circle.w, 1.5 * circle.z);
    float proximity = max(0.0, 1.0 - abs(side - disc) / max(span, 0.001));
    float blend = 0.5 * proximity * proximity;
    float weight = side < disc ? blend : 1.0 - blend;
    return vec3(min(side, disc) - span * proximity * blend / 3.0, mix(edge.yz, normal, weight));
}
#endif

void main() {
    vec2 point = qt_TexCoord0 * bounds.xy;
    vec2 local = point - plate.xy - plate.zw * 0.5;
    float radius = min(optics.x, 0.5 * min(plate.z, plate.w));
    vec2 corner = abs(local) - (plate.zw * 0.5 - radius);
    vec2 outside = max(corner, 0.0);
    float radial = length(outside);
    vec2 axis = corner.x > corner.y ? vec2(1.0, 0.0) : vec2(0.0, 1.0);
    vec2 direction = sign(local) * (radial > 0.001 ? outside / radial : axis);
    float distanceToEdge = radial + min(max(corner.x, corner.y), 0.0) - radius;
#ifdef SEARCH
    vec3 edge = vec3(distanceToEdge, direction);
    edge = joinButton(edge, point, shortcut0);
    edge = joinButton(edge, point, shortcut1);
    edge = joinButton(edge, point, shortcut2);
    edge = joinButton(edge, point, shortcut3);
    distanceToEdge = edge.x;
    direction = edge.yz;
#endif
    float aa = max(0.001, fwidth(distanceToEdge));
    float mask = clamp(0.5 - distanceToEdge / aa, 0.0, 1.0);
    if (mask <= 0.0) {
        result = vec4(0.0);
        return;
    }

    // A polished bevel bends most at its shoulder, then relaxes to a flat
    // pane. Keep the displacement bounded on narrow controls.
    float depth = max(0.0, -distanceToEdge);
    float band = min(optics.y, 0.4 * min(plate.z, plate.w));
    float t = clamp(depth / max(band, 0.001), 0.0, 1.0);
    float curve = (1.0 - t) * (1.0 - t) * (0.72 + 3.6 * t);
    vec2 sourcePoint = point - direction * (0.85 * band * curve);
#ifndef SEARCH
    sourcePoint -= local * optics.z / (1.0 + optics.z);
#endif
    vec2 stepUV = bounds.zw / viewport.zw;
    vec2 uv = viewport.xy / viewport.zw + sourcePoint * stepUV;
    vec2 fringe = direction * stepUV * (optics.w * curve * 0.16);
    // Average a rotated four-point footprint to smooth thin high-contrast
    // details without an extra blur pass or another scene capture.
    vec2 a = vec2(0.48, 0.94) * stepUV;
    vec2 b = vec2(-0.94, 0.48) * stepUV;
    // An uninitialized or released scene can be transparent. Preserve its
    // alpha instead of turning missing samples into opaque black glass.
    vec4 sampleColor = 0.25 * (texture(scene, uv + a) + texture(scene, uv - a)
                            + texture(scene, uv + b) + texture(scene, uv - b));
    vec3 tint = sampleColor.rgb / max(sampleColor.a, 0.001);
    if (dot(fringe, fringe) > 0.0) {
        tint.r = mix(tint.r, texture(scene, uv + fringe).r, 0.55);
        tint.b = mix(tint.b, texture(scene, uv - fringe).b, 0.55);
    }
    float brightness = dot(tint, vec3(0.25, 0.65, 0.10));
    tint = mix(vec3(brightness), tint, finish.z);
    tint *= 1.0 - shade.y * smoothstep(shade.x - 0.08, 1.02, brightness);

    float glint = max(0.0, 1.0 - depth / max(finish.x, 0.001));
    float key = dot(direction, vec2(-0.6, -0.8));
    float specular = 0.15 + 0.75 * key * key + 0.10 * key;
    tint += vec3(0.94, 0.97, 1.0) * (glint * glint * finish.y * specular);
    float coverage = mask * sampleColor.a * qt_Opacity * mix(finish.w, 1.0, glint);
    result = vec4(clamp(tint, 0.0, 1.0) * coverage, coverage);
}
