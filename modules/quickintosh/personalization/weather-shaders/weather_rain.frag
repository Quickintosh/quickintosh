#version 450

layout(location = 0) in vec2 qt_TexCoord0;
layout(location = 0) out vec4 fragColor;

layout(binding = 1) uniform sampler2D source;

layout(std140, binding = 0) uniform buf {
    mat4 qt_Matrix;
    float qt_Opacity;
    float time;
    float itemWidth;
    float itemHeight;
    vec4 bgColor;
    float cornerRadius;
    float refractionStrength;
    float rainAmount;
} ubuf;

// Signed distance function for rounded rectangle
float roundedBoxSDF(vec2 center, vec2 size, float radius) {
    vec2 q = abs(center) - size + radius;
    return min(max(q.x, q.y), 0.0) + length(max(q, 0.0)) - radius;
}

vec3 hash3(vec2 p) {
    vec3 q = vec3(dot(p, vec2(127.1, 311.7)),
                  dot(p, vec2(269.5, 183.3)),
                  dot(p, vec2(419.2, 371.9)));
    return fract(sin(q) * 43758.5453);
}

vec2 noise(vec2 x, float iTime) {
    vec2 p = floor(x);
    vec2 f = fract(x);

    vec2 va = vec2(0.0);
    for (int j = -2; j <= 2; j++) {
        for (int i = -2; i <= 2; i++) {
            vec2 g = vec2(float(i), float(j));
            vec3 o = hash3(p + g);
            // Stable per-cell selection: drizzle has fewer active rings than rain.
            if(o.z > ubuf.rainAmount)continue;
            vec2 r = g - f + o.xy;
            float d = sqrt(dot(r, r));
            float wave = max(cos(d - iTime * 2.0 + (o.x + o.y) * 5.0), 0.0);
            // Preserve the approved thin rim; use a broader continuous field for optics.
            vec2 ripple = vec2(smoothstep(0.99, 0.999, wave), smoothstep(0.90, 0.999, wave));
            va += max(mix(ripple, vec2(0.0), d), vec2(0.0));
        }
    }

    return va;
}

void main() {
    vec2 uv = qt_TexCoord0;
    float iTime = ubuf.time * 0.07;

    // Aspect ratio correction for circular ripples
    float aspect = ubuf.itemWidth / ubuf.itemHeight;
    vec2 uvAspect = vec2(uv.x * aspect, uv.y);

    vec2 f = noise(6.0 * uvAspect, iTime) * smoothstep(0.0, 0.2, sin(uv.x * 3.141592) * sin(uv.y * 3.141592));

    // Calculate normal from noise for distortion
    float normalScale = 0.5;
    vec2 e = normalScale / vec2(ubuf.itemWidth, ubuf.itemHeight);
    vec2 eAspect = vec2(e.x * aspect, e.y);
    vec2 cx = noise(6.0 * (uvAspect + vec2(eAspect.x, 0.0)), iTime) * smoothstep(0.0, 0.2, sin((uv.x + e.x) * 3.141592) * sin(uv.y * 3.141592));
    vec2 cy = noise(6.0 * (uvAspect + vec2(0.0, e.y)), iTime) * smoothstep(0.0, 0.2, sin(uv.x * 3.141592) * sin((uv.y + e.y) * 3.141592));
    vec2 n = vec2(cx.x - f.x, cy.x - f.x);
    vec2 opticalNormal = vec2(cx.y - f.y, cy.y - f.y);

    // Retain the approved v4 surface highlight and shadow exactly.
    float slope = dot(n, vec2(0.6, 0.8));
    float surfaceAlpha = clamp(abs(slope) * 1.2 + f.x * 0.03, 0.0, 0.16);
    vec3 shade = mix(ubuf.bgColor.rgb * 0.35,
                     min(vec3(1.0), ubuf.bgColor.rgb + vec3(0.30)),
                     step(0.0, slope));

    // Apply rounded corner mask
    vec2 pixelPos = qt_TexCoord0 * vec2(ubuf.itemWidth, ubuf.itemHeight);
    vec2 center = pixelPos - vec2(ubuf.itemWidth, ubuf.itemHeight) * 0.5;
    vec2 halfSize = vec2(ubuf.itemWidth, ubuf.itemHeight) * 0.5;
    float dist = roundedBoxSDF(center, halfSize, ubuf.cornerRadius);
    float cornerMask = 1.0 - smoothstep(-1.0, 0.0, dist);

    // Refract only the captured sky/photograph, never the foreground typography.
    // Smooth saturation avoids hard clipping of the optical normal at ripple rims.
    vec2 pixels = vec2(opticalNormal.x / aspect, opticalNormal.y)
                  * vec2(ubuf.itemWidth, ubuf.itemHeight);
    pixels /= 1.0 + length(pixels) / 3.0;
    pixels *= smoothstep(0.0, 12.0, -dist) * ubuf.refractionStrength;
    vec2 bent = clamp(uv + pixels / vec2(ubuf.itemWidth, ubuf.itemHeight), vec2(0.0), vec2(1.0));
    vec4 backdrop = texture(source, bent);
    vec3 color = mix(backdrop.rgb, shade * backdrop.a, surfaceAlpha);
    fragColor = vec4(color, backdrop.a) * (ubuf.qt_Opacity * cornerMask);
}
