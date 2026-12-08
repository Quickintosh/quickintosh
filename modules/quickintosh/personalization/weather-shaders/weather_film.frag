#version 450
// Optical relief comes only from the baked raster frames. No time/noise/particles.
layout(location=0) in vec2 qt_TexCoord0;
layout(location=0) out vec4 fragColor;
layout(binding=1) uniform sampler2D source;
layout(binding=2) uniform sampler2D relief;
layout(std140,binding=0) uniform buf {
    mat4 qt_Matrix;
    float qt_Opacity;
    float itemWidth;
    float itemHeight;
    float cornerRadius;
} ubuf;
float heightAt(vec2 uv) {
    vec3 c=texture(relief,clamp(uv,vec2(0.0),vec2(1.0))).rgb;
    return 1.0-dot(c,vec3(.2126,.7152,.0722));
}
void main() {
    vec2 uv=qt_TexCoord0;
    // A slightly wider sampling footprint keeps low-resolution frame edges soft.
    vec2 stepUV=vec2(2.0/384.0,2.0/256.0);
    float h=heightAt(uv);
    vec2 slope=vec2(heightAt(uv+vec2(stepUV.x,0))-heightAt(uv-vec2(stepUV.x,0)),heightAt(uv+vec2(0,stepUV.y))-heightAt(uv-vec2(0,stepUV.y)));
    vec2 pixels=slope*16.0;
    pixels/=1.0+length(pixels)/2.5;
    vec4 background=texture(source,clamp(uv+pixels/vec2(ubuf.itemWidth,ubuf.itemHeight),vec2(0),vec2(1)));
    // Local glints/dark edges reveal the water without covering the original image.
    float shade=clamp((slope.x+slope.y)*.28,-.035,.035);
    background.rgb=clamp(background.rgb+vec3(shade)-h*.025,0.0,1.0);
    vec2 p=(uv-.5)*vec2(ubuf.itemWidth,ubuf.itemHeight);
    vec2 q=abs(p)-vec2(ubuf.itemWidth,ubuf.itemHeight)*.5+ubuf.cornerRadius;
    float distance=min(max(q.x,q.y),0.0)+length(max(q,0.0))-ubuf.cornerRadius;
    fragColor=background*(1.0-smoothstep(-1.0,0.0,distance))*ubuf.qt_Opacity;
}
