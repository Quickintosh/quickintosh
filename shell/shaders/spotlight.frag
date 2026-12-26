#version 440

#ifdef REFRACT
layout(location = 0) in vec2 v_TexCoord;
layout(binding = 1) uniform sampler2D backTex;
#else
layout(location = 0) in vec2 qt_TexCoord0;
#endif
layout(location = 0) out vec4 fragColor;

layout(std140, binding = 0) uniform buf {
    mat4 qt_Matrix;
    float qt_Opacity;
    vec2 itemSize;
    vec4 bar;
    float barRadius;
#ifndef REFRACT
    float rimWidth;
    vec2 lightDir;
    vec4 baseColor;
    vec4 rimColor;
#endif
    vec4 bud0;
    vec4 bud1;
    vec4 bud2;
    vec4 bud3;
#ifdef REFRACT
    vec2 backgroundSize;
    vec2 screenOrigin;
    vec2 halfpixel;
    float thickness;
    float refractionWidth;
    float rgbDriftStrength;
    float highlightWidth;
    float highlightStrength;
    float saturation;
    float centerOpacity;
    float darkThreshold;
    float darkStrength;
#endif
};

// The solid rim and refractive material share one outline. A lobe carries
// its center, radius and blend length. Preserve the order of the merges.
float attach(float contour, vec2 point, vec4 lobe)
{
    if (lobe.z <= 0.01) return contour;
    float disk = length(point - lobe.xy) - lobe.z;
    float span = lobe.w;
    if (span <= 0.001) return min(contour, disk);
    float overlap = max(span - abs(contour - disk), 0.0) / span;
    return min(contour, disk) - (overlap * overlap * span) * 0.25;
}

float outline(vec2 point)
{
    vec2 extent = 0.5 * bar.zw;
    float radius = min(min(extent.x, extent.y), barRadius);
    vec2 corner = abs(point - (bar.xy + extent)) - extent + radius;
    float farthest = max(corner.x, corner.y);
    float edge = length(max(corner, vec2(0.0))) + min(farthest, 0.0);
    float first = attach(edge - radius, point, bud0);
    float second = attach(first, point, bud1);
    return attach(attach(second, point, bud2), point, bud3);
}

float slope(vec2 point, vec2 axis)
{
    return outline(point + axis) - outline(point - axis);
}

vec2 normalAt(vec2 point)
{
    vec2 direction = vec2(slope(point, vec2(1, 0)), slope(point, vec2(0, 1)));
    if (length(direction) > 0.0001) return normalize(direction);
    return vec2(0, -1);
}

#ifdef REFRACT
// Optical material from MacTahoeLiquidKDE. See THIRD_PARTY_LICENSES.
vec3 lgGaussianBlur(sampler2D texUnit, vec2 texel, vec2 uvCenter)
{
    vec3 total = vec3(0.0);
    for (int y = -1; y <= 1; ++y) {
        for (int x = -1; x <= 1; ++x) {
            float weight = (x == 0 ? 6.0 : 5.0) * (y == 0 ? 6.0 : 5.0);
            vec2 coord = uvCenter + vec2(float(x), float(y)) * texel * 1.2;
            total += texture(texUnit, clamp(coord, 0.0, 1.0)).rgb * weight;
        }
    }
    return total / 256.0;
}

vec3 lgApplyRgbDrift(sampler2D texUnit,
                     vec3 baseColor,
                     vec2 lensUV,
                     vec2 outwardNormal,
                     vec2 blurSizePx,
                     float rgbDriftStrength,
                     float edgeQ)
{
    vec2 safeSize = max(blurSizePx, vec2(1.0));
    vec2 drift = outwardNormal * (rgbDriftStrength / safeSize);

    float r = texture(texUnit, clamp(lensUV + drift, 0.0, 1.0)).r;
    float g = texture(texUnit, clamp(lensUV + drift * 0.30, 0.0, 1.0)).g;
    float b = texture(texUnit, clamp(lensUV - drift * 0.25, 0.0, 1.0)).b;

    return mix(baseColor, vec3(r, g, b), edgeQ);
}

float lgRimAngularWeight(vec2 outNorm)
{
    return 0.65 + 0.55 * clamp(-outNorm.y * 0.5 + 0.5, 0.0, 1.0);
}

vec3 lgApplyHighlight(vec3 color, float inside, vec2 outNorm,
                      float highlightWidth, float highlightStrength)
{
    float band = max(highlightWidth, 1.0);
    float rim = 1.6 * exp(-inside * (2.0 / band));
    float intensity = rim * highlightStrength * lgRimAngularWeight(outNorm);
    return mix(color, vec3(0.87, 0.93, 1.0), clamp(intensity, 0.0, 0.95));
}

#endif

void main()
{
#ifdef REFRACT
    vec2 p = v_TexCoord * itemSize;
#else
    vec2 p = qt_TexCoord0 * itemSize;
#endif
    float d = outline(p);
    float mask;
#ifdef REFRACT
    mask = clamp(0.5 - d / max(fwidth(d), 0.0001), 0.0, 1.0);
#else
    mask = clamp(0.5 - d, 0.0, 1.0);
#endif
    fragColor = vec4(0.0);
    if (mask == 0.0) return;

#ifndef REFRACT
    vec4 fill = vec4(baseColor.rgb, 1.0) * baseColor.a;
    float depth = max(rimWidth, 0.001);
    // Interior pixels need no further distance evaluations.
    if (d > -depth && rimColor.a > 0.0) {
        float intensity = 1.0 - clamp(-d / depth, 0.0, 1.0);
        float cosine = abs(dot(normalAt(p), normalize(lightDir)));
        float reflection = intensity * intensity * (0.25 + 0.75 * cosine * cosine);
        float alpha = rimColor.a * reflection;
        fill = fill * (1.0 - alpha) + vec4(rimColor.rgb, 1.0) * alpha;
    }
    fragColor = (fill * mask) * qt_Opacity;
#else
    vec2 outNorm = normalAt(p);
    float inside = max(-d, 0.0);

    float refrBand = max(refractionWidth * 1.25, 1.0);
    float edgeT = smoothstep(-refrBand, 0.0, d);
    float edgeQ = edgeT * edgeT;

    vec2 uv = (screenOrigin + p) / backgroundSize;
    vec2 lensUV = clamp(uv - outNorm * thickness * edgeQ / max(backgroundSize, vec2(1.0)), 0.0, 1.0);

    vec3 col = lgGaussianBlur(backTex, halfpixel * 2.0, lensUV);
    col = lgApplyRgbDrift(backTex, col, lensUV, outNorm, backgroundSize, rgbDriftStrength, edgeQ);
    float bright = dot(col, vec3(0.2126, 0.7152, 0.0722));
    float darkK = clamp((bright - darkThreshold) / max(1.0 - darkThreshold, 0.01), 0.0, 1.0);
    col *= 1.0 - darkK * darkStrength;
    col = lgApplyHighlight(col, inside, outNorm, highlightWidth, highlightStrength);

    float luma = dot(col, vec3(0.2126, 0.7152, 0.0722));
    col = mix(vec3(luma), col, saturation);

    float coverage = mix(centerOpacity, 1.0, edgeQ);
    // Missing backdrop samples must remain transparent during capture startup.
    coverage *= texture(backTex, lensUV).a;
    fragColor = vec4(col, 1.0) * (mask * qt_Opacity * coverage);
#endif
}
