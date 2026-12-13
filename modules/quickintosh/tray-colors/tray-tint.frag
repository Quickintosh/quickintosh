#version 440
layout(location=0) in vec2 qt_TexCoord0;
layout(location=0) out vec4 fragColor;
layout(std140,binding=0) uniform buf { mat4 qt_Matrix; float qt_Opacity; vec4 tint; };
layout(binding=1) uniform sampler2D source;
void main() {
    vec4 pixel=texture(source,qt_TexCoord0);
    vec3 rgb=pixel.rgb/max(pixel.a,0.00001);
    float hi=max(rgb.r,max(rgb.g,rgb.b));
    float lo=min(rgb.r,min(rgb.g,rgb.b));
    bool colored=hi-lo>24.0/255.0 && (hi-lo)/max(hi,0.00001)>0.16;
    // Keep notification badges and the original coverage, with no dilation.
    fragColor=(colored ? pixel : vec4(tint.rgb*pixel.a,pixel.a))*qt_Opacity;
}
