#version 440
// CFClippingRect: content over a background, clipped to the rectangle's red channel.
// Upstream ships only a binary with desktop GLSL; this is its source.
layout(location = 0) in vec2 qt_TexCoord0;
layout(location = 0) out vec4 fragColor;
// The block needs its own instance name: left unnamed, the compiler may give this
// and the other stage the same name for different layouts, which does not link.
layout(std140, binding = 0) uniform buf {
    mat4 qt_Matrix;
    float qt_Opacity;
    vec4 backgroundColor;
} clip;
layout(binding = 1) uniform sampler2D rect;
layout(binding = 2) uniform sampler2D content;

void main()
{
    vec4 over = texture(content, qt_TexCoord0);
    vec4 color = over + clip.backgroundColor * (1.0 - over.a);
    fragColor = color * texture(rect, qt_TexCoord0).r * clip.qt_Opacity;
}
