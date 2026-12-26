#version 440
// Qt Quick vertex stage shared by clipping, settings, rims and glass.
// Legacy materials link by varying name on OpenGL ES. Keep both interfaces.
layout(location = 0) in vec4 qt_Vertex;
layout(location = 1) in vec2 qt_MultiTexCoord0;
#ifdef GLASS_UV
layout(location = 0) out vec2 v_TexCoord;
#else
layout(location = 0) out vec2 qt_TexCoord0;
#endif

layout(std140, binding = 0) uniform buf {
    mat4 qt_Matrix;
    float qt_Opacity;
#ifdef GLASS_UV
};
#else
// The rim fragments have a different uniform layout and need a named instance.
} geometry;
#endif

void main()
{
#ifdef GLASS_UV
#if GLASS_UV == 2
    v_TexCoord = vec2(qt_MultiTexCoord0.x, 1.0 - qt_MultiTexCoord0.y);
#else
    v_TexCoord = qt_MultiTexCoord0;
#endif
    gl_Position = qt_Matrix * qt_Vertex;
#else
    qt_TexCoord0 = qt_MultiTexCoord0;
    gl_Position = geometry.qt_Matrix * qt_Vertex;
#endif
}
