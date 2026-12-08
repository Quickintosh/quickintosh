#version 450
// Quickintosh independent bead overlay: analytic spherical lenses.
// This overlay does not replace the v4 ripple shader or the user's backdrop.
layout(location=0) in vec2 qt_TexCoord0;
layout(location=0) out vec4 fragColor;
layout(binding=1) uniform sampler2D source;
layout(binding=2) uniform sampler2D particles;
layout(std140,binding=0) uniform buf {
    mat4 qt_Matrix;
    float qt_Opacity;
    float itemWidth;
    float itemHeight;
    float cornerRadius;
    int particleCount;
} ubuf;
float scalar(float x) {
    vec2 bytes=floor(texture(particles,vec2((x+.5)/120.0,.5)).rg*255.0+.5);
    return dot(bytes,vec2(256.0,1.0))/65535.0;
}
vec4 particleAt(int i) {
    float x=float(i)*4.0;
    return vec4(scalar(x),mix(-.25,1.25,scalar(x+1.0)),scalar(x+2.0)*.0625,scalar(x+3.0));
}
void main() {
    vec2 uv=qt_TexCoord0;
    float aspect=ubuf.itemWidth/max(1.0,ubuf.itemHeight);
    vec2 uvA=vec2(uv.x*aspect,uv.y);
    float heightSum=0.0;vec2 gradient=vec2(0.0);
    for(int i=0;i<24;i++) {
        if(i>=ubuf.particleCount)break;
        vec4 drop=particleAt(i);vec2 c=vec2(drop.x*aspect,drop.y);
        float radius=drop.z;
        vec2 d=(uvA-c)/radius;
        // Elliptical glass lens, elongated slightly by its own falling speed.
        d.y/=1.0+drop.w*.8;
        float distanceSquared=dot(d,d);
        if(distanceSquared<1.0) {
            float dome=1.0-distanceSquared;
            heightSum+=radius*radius*dome*dome;
            gradient-=4.0*radius*d*dome;
        }
    }
    float inside=smoothstep(0.0,.00003,heightSum);
    vec3 normal=normalize(vec3(clamp(gradient*16.0,vec2(-2.5),vec2(2.5)),1.0));
    vec2 offset=vec2(normal.x/aspect,normal.y)*.035*inside;
    vec2 pixels=offset*vec2(ubuf.itemWidth,ubuf.itemHeight);
    pixels/=1.0+length(pixels)/1.8;
    vec2 bent=clamp(uv+pixels/vec2(ubuf.itemWidth,ubuf.itemHeight),vec2(0.0),vec2(1.0));
    vec3 color=texture(source,bent).rgb;
    float shine=pow(max(dot(normal,normalize(vec3(-.4,-.6,.65))),0.0),30.0);
    color+=vec3(.92,.97,1.0)*shine*.12*inside;
    color-=vec3(.025,.03,.035)*pow(clamp(1.0-normal.z,0.0,1.0),1.5)*inside;
    vec2 pos=(uv-.5)*vec2(ubuf.itemWidth,ubuf.itemHeight);
    vec2 q=abs(pos)-vec2(ubuf.itemWidth,ubuf.itemHeight)*.5+ubuf.cornerRadius;
    float edge=min(max(q.x,q.y),0.0)+length(max(q,0.0))-ubuf.cornerRadius;
    float alpha=inside*(1.0-smoothstep(-1.0,0.0,edge))*ubuf.qt_Opacity;
    fragColor=vec4(color*alpha,alpha);
}
