#version 440

layout(location = 0) in vec2 v_TexCoord;
layout(location = 0) out vec4 fragColor;

layout(binding = 1) uniform sampler2D maskTex;
layout(binding = 2) uniform sampler2D backTex;

layout(std140, binding = 0) uniform buf {
    mat4 qt_Matrix;
    float qt_Opacity;
    vec2 size;
    vec2 screenOrigin;
    vec2 backgroundSize;
    float ringRadius;
    float thickness;
    float highlightStrength;
    float highlightWidth;
    float saturation;
    float lift;
    vec2 maskSize;
    vec2 sceneAxisX;
    vec2 sceneAxisY;
};

float coverage(vec2 uv)
{
    if (uv.x < 0.0 || uv.y < 0.0 || uv.x > 1.0 || uv.y > 1.0) {
        return 0.0;
    }
    return texture(maskTex, uv).a;
}

void main()
{
    vec2 texel = 1.0 / size;
    // Integrate coverage at output-pixel footprints, independent of mask DPI.
    vec2 footprint = max(fwidth(v_TexCoord), 1.0 / max(max(maskSize, size), vec2(1.0)));
    vec2 offset = footprint * 0.25;
    float a = 0.25 * (coverage(v_TexCoord + vec2(-offset.x,-offset.y))
                    + coverage(v_TexCoord + vec2(offset.x,-offset.y))
                    + coverage(v_TexCoord + vec2(-offset.x,offset.y))
                    + coverage(v_TexCoord + offset));
    if (a <= 0.003) {
        fragColor = vec4(0.0);
        return;
    }

    float sum = 0.0;
    float total = 0.0;
    vec2 inward = vec2(0.0);
    for (int ring = 1; ring <= 2; ++ring) {
        float r = ringRadius * (ring == 1 ? 0.5 : 1.0);
        float phase = ring == 2 ? 0.2618 : 0.0;
        for (int i = 0; i < 12; ++i) {
            float ang = 6.2831853 * float(i) / 12.0 + phase;
            vec2 dir = vec2(cos(ang), sin(ang));
            float c = coverage(v_TexCoord + dir * r * texel);
            sum += c;
            total += 1.0;
            inward += dir * c;
        }
    }

    float depth01 = clamp((sum / total - 0.5) * 2.0, 0.0, 1.0);
    float inside = depth01 * ringRadius;
    float len = length(inward);
    vec2 n = len > 0.0001 ? -inward / len : vec2(0.0, -1.0);
    float edgeQ = (1.0 - depth01) * (1.0 - depth01);

    vec2 uv = (screenOrigin + v_TexCoord.x * sceneAxisX + v_TexCoord.y * sceneAxisY) / backgroundSize;
    vec2 sceneNormal = n.x * sceneAxisX / max(size.x, 1.0) + n.y * sceneAxisY / max(size.y, 1.0);
    vec2 lensUV = clamp(uv - sceneNormal * thickness * edgeQ / backgroundSize, 0.0, 1.0);
    vec3 col = texture(backTex, lensUV).rgb;

    float luma = dot(col, vec3(0.2126, 0.7152, 0.0722));
    col = mix(vec3(luma), col, saturation) + lift;
    // Darken transmitted glass on bright artwork, retaining scene detail.
    float brightScene = smoothstep(0.55, 0.88, luma);
    col = mix(col, vec3(0.14, 0.17, 0.22), brightScene * 0.65);

    float rim = exp(-inside * (2.0 / max(highlightWidth, 0.5)));
    float angular = 0.65 + 0.55 * clamp(-n.y * 0.5 + 0.5, 0.0, 1.0);
    vec3 rimTint = mix(vec3(0.87, 0.93, 1.0), vec3(0.10, 0.14, 0.20), brightScene);
    col = mix(col, rimTint, clamp(rim * highlightStrength * angular, 0.0, 0.95));

    fragColor = vec4(clamp(col, 0.0, 1.0) * a, a) * qt_Opacity;
}
