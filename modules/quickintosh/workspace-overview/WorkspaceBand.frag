#version 440
// A band touching the screen edges has only one exposed (lower) edge.
// Sample the overscanned wallpaper, never the composited strip or its labels.
layout(location = 0) in vec2 qt_TexCoord0;
layout(location = 0) out vec4 fragColor;
layout(binding = 1) uniform sampler2D scene;
layout(std140, binding = 0) uniform buf {
    mat4 qt_Matrix;
    float qt_Opacity;
    vec2 extent;
    float textureHeight;
    float refraction;
};

void main() {
    float y = qt_TexCoord0.y * extent.y;
    float depth = extent.y - y;
    float width = max(1.0, min(refraction, extent.y * 0.4));
    float lens = 1.0 - smoothstep(0.0, width, depth);
    float offset = lens * lens * min(5.0, refraction * 0.22);
    vec2 uv = vec2(qt_TexCoord0.x, (y + offset) / max(textureHeight, 1.0));
    vec3 rgb = texture(scene, uv).rgb;
    // Broad light falloff instead of the window shader's perimeter stroke.
    float rim = 0.06 * lens * min(1.0, refraction * 0.12);
    fragColor = vec4(mix(rgb, vec3(1.0), rim), 1.0) * qt_Opacity;
}
