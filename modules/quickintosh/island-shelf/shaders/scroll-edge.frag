#version 440
layout(location=0) in vec2 qt_TexCoord0;
layout(location=0) out vec4 fragColor;
layout(std140,binding=0) uniform buf {
 mat4 qt_Matrix;
 float qt_Opacity;
 vec2 surfaceSize;
 float fadeLeft;
 float fadeRight;
 float vertical;
};
layout(binding=1) uniform sampler2D source;
void main(){
 vec2 pixels=qt_TexCoord0*surfaceSize;
 float axisSize=mix(surfaceSize.x,surfaceSize.y,vertical);
 float position=mix(pixels.x,pixels.y,vertical);
 float zone=max(1.,min(32.,axisSize*.2));
 float leading=mix(1.,smoothstep(0.,zone,position),clamp(fadeLeft,0.,1.));
 float trailing=mix(1.,smoothstep(0.,zone,axisSize-position),clamp(fadeRight,0.,1.));
 float coverage=min(leading,trailing);
 vec2 radius=vec2(3.*(1.-coverage))/max(surfaceSize,vec2(1.));
 vec4 color=texture(source,qt_TexCoord0)*.25;
 color+=texture(source,clamp(qt_TexCoord0+vec2(radius.x,0.),vec2(0.),vec2(1.)))*.125;
 color+=texture(source,clamp(qt_TexCoord0-vec2(radius.x,0.),vec2(0.),vec2(1.)))*.125;
 color+=texture(source,clamp(qt_TexCoord0+vec2(0.,radius.y),vec2(0.),vec2(1.)))*.125;
 color+=texture(source,clamp(qt_TexCoord0-vec2(0.,radius.y),vec2(0.),vec2(1.)))*.125;
 color+=texture(source,clamp(qt_TexCoord0+radius,vec2(0.),vec2(1.)))*.0625;
 color+=texture(source,clamp(qt_TexCoord0-radius,vec2(0.),vec2(1.)))*.0625;
 color+=texture(source,clamp(qt_TexCoord0+vec2(radius.x,-radius.y),vec2(0.),vec2(1.)))*.0625;
 color+=texture(source,clamp(qt_TexCoord0+vec2(-radius.x,radius.y),vec2(0.),vec2(1.)))*.0625;
 fragColor=color*coverage*qt_Opacity;
}
