#version 440
layout(location=0) in vec2 qt_TexCoord0;
layout(location=0) out vec4 fragColor;
layout(std140,binding=0) uniform buf { mat4 qt_Matrix; float qt_Opacity; vec4 tint; float contrastMode; };
layout(binding=1) uniform sampler2D source;
void main() {
    vec4 pixel=texture(source,qt_TexCoord0);
    vec3 rgb=pixel.rgb/max(pixel.a,0.00001);
    float hi=max(rgb.r,max(rgb.g,rgb.b));
    float lo=min(rgb.r,min(rgb.g,rgb.b));
    bool colored=hi-lo>24.0/255.0 && (hi-lo)/max(hi,0.00001)>0.16;
    // Keep contrasting interior details instead of painting a solid silhouette.
    vec3 ink=tint.rgb;
    if (contrastMode != 0.0) {
        float tone=smoothstep(0.10,0.90,dot(rgb,vec3(0.2126,0.7152,0.0722)));
        ink=vec3(contrastMode < 0.0 ? 1.0-tone : tone);
    }
    fragColor=(colored ? pixel : vec4(ink*pixel.a,pixel.a))*qt_Opacity;
}
