#version 440
layout(location=0) in vec4 qt_Vertex;
layout(location=1) in vec2 qt_MultiTexCoord0;
layout(location=0) out vec2 uv;
layout(std140,binding=0) uniform buf {
    mat4 qt_Matrix;
    float qt_Opacity;
    vec4 windowRect;
    vec4 dockRect;
    vec4 contentRect;
    vec4 shadowColor;
    vec4 shadowParams;
    float progress;
    float direction;
    float radius;
};
void main(){
    uv=qt_MultiTexCoord0;
    // The edge nearest the Dock starts travelling first. The delayed far edge
    // makes a continuous funnel, with exact original/target endpoints.
    float edge=direction<0.5 ? uv.y : direction<1.5 ? 1.0-uv.x : uv.x;
    float delay=0.27*(1.0-edge);
    float t=clamp((progress-delay)/(1.0-delay),0.0,1.0);
    t=t*t*(3.0-2.0*t);
    vec2 start=windowRect.xy+uv*windowRect.zw;
    vec2 end=dockRect.xy+uv*dockRect.zw;
    vec2 point=mix(start,end,t);
    gl_Position=qt_Matrix*vec4(point,0.0,1.0);
}
