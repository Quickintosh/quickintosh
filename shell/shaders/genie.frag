#version 440
layout(location=0) in vec2 uv;
layout(location=0) out vec4 fragColor;
layout(binding=1) uniform sampler2D source;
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
    float scaleEffect;
};
float roundedDistance(vec2 point,vec2 size,float r){
    vec2 q=abs(point-size*.5)-size*.5+vec2(r);
    return length(max(q,vec2(0.0)))+min(max(q.x,q.y),0.0)-r;
}
void main(){
    vec2 point=uv*windowRect.zw-contentRect.xy;
    float r=min(radius,min(contentRect.z,contentRect.w)*.5);
    float d=roundedDistance(point,contentRect.zw,r);
    float edge=1.0-smoothstep(-.75,.75,d);
    vec2 sourceUV=point/contentRect.zw;
    vec4 body=texture(source,clamp(sourceUV,vec2(0),vec2(1)))*edge;
    body.rgb=clamp(body.rgb,vec3(0.0),vec3(body.a));
    float sd=roundedDistance(point-shadowParams.zw,contentRect.zw,r);
    float shadow=shadowParams.x>0.0 ? pow(1.0-clamp(sd/max(1.0,shadowParams.x),0.0,1.0),max(1.0,shadowParams.y))*clamp(shadowColor.a,0.0,1.0):0.0;
    shadow*=1.0-body.a;
    shadow*=1.0-smoothstep(.8,1.0,progress);
    fragColor=(body+vec4(clamp(shadowColor.rgb,vec3(0.0),vec3(1.0))*shadow,shadow))*qt_Opacity;
}
