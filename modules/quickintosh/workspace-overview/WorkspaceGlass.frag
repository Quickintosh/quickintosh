#version 440

layout(location = 0) in vec2 qt_TexCoord0;
layout(location = 0) out vec4 fragColor;
layout(binding = 1) uniform sampler2D scene;
layout(std140, binding = 0) uniform buf {
    mat4 qt_Matrix;
    float qt_Opacity;
    vec2 extent;
    vec2 origin;
    vec2 screenSize;
    float radius;
    float margin;
    float glass;
    float light;
};

// A four-pixel bevel with its brightest point just inside the surface.
float bevel(float depth) {
    return smoothstep(0.0, 1.0, depth) * (1.0 - smoothstep(1.0, 4.0, depth));
}

void main() {
    vec2 p = qt_TexCoord0 * (extent + 2.0 * margin) - margin;
    vec2 center = p - extent * 0.5;
    vec2 edge = abs(center) - extent * 0.5 + radius;
    vec2 corner = max(edge, vec2(0.0));
    float depth = radius - length(corner) - min(max(edge.x, edge.y), 0.0);
    float aa = max(0.001, length(vec2(dFdx(depth), dFdy(depth))));
    float coverage = smoothstep(-0.75 * aa, 0.75 * aa, depth);
    // Match the desktop's 40 px, fourth-power shadow outside the window only.
    float shadow = margin > 0.0 ? 0.5 * pow(clamp(1.0 + depth / 40.0, 0.0, 1.0), 4.0) : 0.0;
    fragColor = vec4(0.0, 0.0, 0.0, shadow * (1.0 - coverage)) * qt_Opacity;
    if (coverage == 0.0 || glass == 0.0) return;

    vec2 normal = sign(center) * (length(corner) > 0.001 ? normalize(corner)
        : (edge.x > edge.y ? vec2(1.0, 0.0) : vec2(0.0, 1.0)));
    float lens = 1.0 - smoothstep(0.0, 0.024 * min(extent.x, extent.y), depth);
    vec2 uv = (origin + p - normal * (2.0 * lens)) / screenSize;
    vec3 sampleColor = texture(scene, clamp(uv, 0.0, 1.0)).rgb;

    // HyprGlass pomme material. Apply the tint to the backdrop, never to text.
    vec3 dark = mix(sampleColor * 0.99 + 0.05, vec3(26.0 / 255.0), 74.0 / 255.0);
    vec3 pale = mix(sampleColor * 0.8, vec3(1.0), 106.0 / 255.0);
    vec3 color = mix(dark, pale, light);
    float facing = 0.5 + 0.5 * dot(normal, vec2(-0.707107));
    float ring = 0.5 * (bevel(depth - 0.38 * aa) + bevel(depth + 0.38 * aa));
    vec3 tint = color / max(0.001, max(color.r, max(color.g, color.b)));
    color = mix(color, mix(vec3(1.0), tint, 0.5), 0.5 * facing * ring);
    color += (0.015 + 0.04 * max(0.0, -normal.y)) * lens * lens;
    fragColor += vec4(color, 1.0) * coverage * qt_Opacity;
}
