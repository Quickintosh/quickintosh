#version 440

layout(location = 0) in vec2 qt_TexCoord0;
layout(location = 0) out vec4 pixel;
layout(binding = 1) uniform sampler2D oldTex;
layout(binding = 2) uniform sampler2D newTex;
layout(std140, binding = 0) uniform Cover {
    mat4 qt_Matrix;
    float qt_Opacity;
    float progress;
    vec2 itemSize;
    float radius;
    float seed;
};

// The two rows of a lattice cell share the same horizontal weights.
// Keep the phase and interpolation order stable across Qt shader targets.
float field(vec2 location)
{
    const vec2 phase = vec2(127.1, 311.7);
    vec2 origin = floor(location);
    vec4 angles = vec4(dot(origin, phase),
                       dot(origin + vec2(0, 1), phase),
                       dot(origin + vec2(1, 0), phase),
                       dot(origin + vec2(1), phase));
    vec4 samples = fract(43758.5453 * sin(angles));
    vec2 local = fract(location);
    vec2 blend = local * local * (3.0 - 2.0 * local);
    vec2 rows = mix(samples.xy, samples.zw, blend.x);
    return mix(rows.x, rows.y, blend.y);
}

float threshold(vec2 location)
{
    // Explicit bands avoid a dynamic loop on ES 2.0.
    vec2 band1 = location * 2.03;
    vec2 band2 = band1 * 2.03;
    vec2 band3 = band2 * 2.03;
    vec2 band4 = band3 * 2.03;
    float coarse = field(location) * 0.5 + field(band1) * 0.25
                 + field(band2) * 0.125 + field(band3) * 0.0625
                 + field(band4) * 0.03125;
    return coarse * 0.82 + field(location * 9.0) * 0.18;
}

vec4 artwork(vec2 uv)
{
    // The threshold is in [0, 1]. Outside the soft edge only one
    // texture is needed, including every frame of a stationary cover.
    float position = progress * 1.25 - 0.12;
    if (position <= -0.05)
        return texture(oldTex, uv);
    if (position >= 1.05)
        return texture(newTex, uv);

    vec2 aspect = vec2(itemSize.x / itemSize.y, 1.0);
    float level = threshold(uv * aspect * 3.2 + 17.0 * seed);
    float fraction = smoothstep(level - 0.05, level + 0.05, position);
    return mix(texture(oldTex, uv), texture(newTex, uv), fraction);
}

void main()
{
    vec2 halfSize = itemSize * 0.5;
    vec2 corner = abs(qt_TexCoord0 * itemSize - halfSize) - (halfSize - radius);
    float outside = length(max(corner, vec2(0)));
    float inside = min(0.0, max(corner.x, corner.y));
    float mask = clamp(0.5 - (outside + inside - radius), 0.0, 1.0);
    pixel = artwork(qt_TexCoord0) * mask * qt_Opacity;
}
