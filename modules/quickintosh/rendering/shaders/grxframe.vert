#version 440
// Shared by CFClippingRect and GlassRim.
// Upstream ships only a binary with desktop GLSL; this is its source.
layout(location = 0) in vec4 qt_Vertex;
layout(location = 1) in vec2 qt_MultiTexCoord0;
layout(location = 0) out vec2 qt_TexCoord0;
// The block needs its own instance name: left unnamed, the compiler may give this
// and the other stage the same name for different layouts, which does not link.
layout(std140, binding = 0) uniform buf {
    mat4 qt_Matrix;
    float qt_Opacity;
} geometry;

void main()
{
    qt_TexCoord0 = qt_MultiTexCoord0;
    gl_Position = geometry.qt_Matrix * qt_Vertex;
}
