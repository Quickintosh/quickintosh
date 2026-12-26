#version 440
// Two compile-time passes over the captured desktop. The uniform order is
// part of the Qt Quick interface used by GlassWindows and LiquidGlassBackdrop.
layout(location = 0) in vec2 v_TexCoord;
layout(location = 0) out vec4 result;
layout(std140, binding = 0) uniform Capture {
    mat4 qt_Matrix;
    float qt_Opacity;
#ifdef SOFTEN
    vec2 u_direction;
    vec2 u_resolution;
    float u_radius;
#else
    float bgAlpha;
    float lumaLow;
    float lumaHigh;
#endif
};

#ifdef SOFTEN
layout(binding = 1) uniform sampler2D u_in;

// Truncate row 16 of Pascal's triangle at +/-6. The retained mass is
// 2^16 - 2*(16 + 1). Each linear tap covers two adjacent coefficients.
const float mass = 65502.0;
void accumulatePair(inout vec4 sum, float first, float left, float right)
{
    float weight = (left + right) / mass;
    float center = first + right / (left + right);
    vec2 delta = (center * (u_direction * u_radius)) / u_resolution;
    sum += weight * texture(u_in, v_TexCoord + delta);
    sum += weight * texture(u_in, v_TexCoord - delta);
}

void main()
{
    vec4 sum = texture(u_in, v_TexCoord) * (12870.0 / mass);
    accumulatePair(sum, 1.0, 11440.0, 8008.0);
    accumulatePair(sum, 3.0, 4368.0, 1820.0);
    accumulatePair(sum, 5.0, 560.0, 120.0);
    result = sum;
}
#else
layout(binding = 1) uniform sampler2D source;

// Interpolate between the background and opaque foreground using Rec. 709
// luminance. A captured window already contains its composited background.
void main()
{
    const vec3 rec709 = vec3(0.2126, 0.7152, 0.0722);
    vec3 pixel = texture(source, v_TexCoord).rgb;
    float ink = smoothstep(lumaLow, lumaHigh, dot(rec709, pixel));
    result = (vec4(pixel, 1.0) * mix(bgAlpha, 1.0, ink)) * qt_Opacity;
}
#endif
