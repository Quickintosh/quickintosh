#version 440
// The title, search field and history arrows are drawn above this pass.
layout(location = 0) in vec2 qt_TexCoord0;
layout(location = 0) out vec4 fragColor;
layout(std140, binding = 0) uniform buf {
    mat4 qt_Matrix;
    float qt_Opacity;
    vec2 stripSize;
    vec4 region;
    float fadeStart;
    float lens;
    float rimLight;
} glass;
layout(binding = 1) uniform sampler2D source;

// A small Gaussian kernel in logical pixels. Samples stay premultiplied,
// including at the edges of cards and transparent gaps between groups.
vec4 row(vec2 uv, vec2 dx)
{
    return texture(source, uv) * .4
         + (texture(source, uv - dx) + texture(source, uv + dx)) * .24
         + (texture(source, uv - dx * 2.) + texture(source, uv + dx * 2.)) * .06;
}

vec4 blurAt(vec2 point, float radius)
{
    vec2 size = max(glass.stripSize, vec2(1.));
    vec2 uv = point / size;
    // Rotate the kernel to avoid repeating fine horizontal strokes.
    vec2 dx = vec2(.8944, .4472) * radius / size;
    vec2 dy = vec2(-.4472, .8944) * radius / size;
    return row(uv, dx) * .4
         + (row(uv - dy, dx) + row(uv + dy, dx)) * .24
         + (row(uv - dy * 2., dx) + row(uv + dy * 2., dx)) * .06;
}

void main()
{
    vec2 size = glass.region.zw;
    vec2 point = qt_TexCoord0 * size;
    if (glass.lens > .5) {
        // Bend the page inward near the capsule rim, leaving its centre stable.
        float radius = size.y * .5;
        vec2 axis = vec2(clamp(point.x, radius, size.x - radius), radius);
        vec2 delta = point - axis;
        float depth = radius - length(delta);
        vec2 normal = delta / max(length(delta), .001);
        float edge = 1. - smoothstep(0., 8., depth);
        vec2 samplePoint = glass.region.xy + point - normal * (3. * edge);
        vec4 tint = blurAt(samplePoint, 1.8) * .14;
        float sheen = glass.rimLight * edge * edge * (.07 + .11 * max(0., -normal.y));
        vec4 reflection = vec4(sheen) + tint * (1. - sheen);
        fragColor = reflection * smoothstep(.6, 1.6, depth) * glass.qt_Opacity;
    } else {
        // At the viewport seam the kernel collapses to the original pixel
        // and coverage reaches one, with zero slope on both curves.
        float depth = (1. - qt_TexCoord0.y) / (1. - glass.fadeStart);
        // Soften fine strokes as they enter the strip. Keep the longer
        // fade for the colour of the row and its hover highlight.
        float entry = smoothstep(0., .21, depth);
        float coverage = 1. - smoothstep(0., 1., depth);
        coverage *= sqrt(coverage) * (1. - .13 * entry);
        float radius = .8 * entry + 1.55 * smoothstep(0., .66, depth);
        fragColor = blurAt(point, radius) * coverage * glass.qt_Opacity;
    }
}
