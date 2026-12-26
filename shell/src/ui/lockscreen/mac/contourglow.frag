#version 440

layout(location = 0) in vec2 qt_TexCoord0;
layout(location = 0) out vec4 color;
layout(std140, binding = 0) uniform Field {
    mat4 qt_Matrix;
    float qt_Opacity;
    vec2 extent;
    vec2 pointer;
    float halfLine;
    float radius;
    float reach;
    float strength;
};

void main()
{
    // Distance from the finite horizontal axis of the password field.
    vec2 position = extent * qt_TexCoord0;
    vec2 offset = position - extent * 0.5;
    offset.x = max(abs(offset.x) - halfLine, 0.0);
    float depth = radius - length(offset);
    float feather = max(fwidth(depth), 0.001) * 0.5;
    if (depth <= -feather) {
        color = vec4(0.0);
        return;
    }

    float coverage = 1.0 - smoothstep(-feather, feather, -depth);
    // Evaluate the narrow rim and the wider interior reflection together.
    vec2 profile = exp(-max(depth, 0.0) * vec2(1.0, 0.2));
    float reflection = profile.x * coverage * 0.95 + profile.y * 0.14 * coverage;
    float intensity = mix(0.18, 1.0, exp(-distance(pointer, position) / reach));
    color = vec4(reflection * intensity * strength * qt_Opacity);
}
