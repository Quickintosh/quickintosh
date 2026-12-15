#version 440
layout(location=0) in vec2 uv;
layout(location=0) out vec4 fragColor;
layout(binding=1) uniform sampler2D source;
layout(std140,binding=0) uniform buf {
    mat4 qt_Matrix;
    float qt_Opacity;
    vec4 windowRect;
    vec4 dockRect;
    float progress;
    float direction;
    float radius;
};
void main(){
    vec2 halfSize=windowRect.zw*0.5;
    float r=min(radius,min(halfSize.x,halfSize.y));
    vec2 q=abs(uv*windowRect.zw-halfSize)-halfSize+vec2(r);
    float distance=length(max(q,vec2(0.0)))+min(max(q.x,q.y),0.0)-r;
    float edge=1.0-smoothstep(-0.75,0.75,distance);
    fragColor=texture(source,uv)*(qt_Opacity*edge);
}
