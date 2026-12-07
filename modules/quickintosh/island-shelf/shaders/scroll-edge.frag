#version 440
layout(location=0) in vec2 qt_TexCoord0;
layout(location=0) out vec4 fragColor;
layout(std140,binding=0) uniform buf {
 mat4 qt_Matrix;
 float qt_Opacity;
 vec2 surfaceSize;
 float fadeLeft;
 float fadeRight;
};
layout(binding=1) uniform sampler2D source;
void main(){
 vec2 pixels=qt_TexCoord0*surfaceSize;
 float left=fadeLeft>.5 ? pixels.x:100000.;
 float right=fadeRight>.5 ? surfaceSize.x-pixels.x:100000.;
 float distanceToEdge=min(left,right);
 float coverage=smoothstep(0.,24.,distanceToEdge);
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
