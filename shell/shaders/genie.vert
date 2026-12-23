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
    float scaleEffect;
};
const float PI=3.141592653589793;
float ease(float t){return .5-.5*cos(PI*clamp(t,0.0,1.0));}
void main(){
    uv=qt_MultiTexCoord0;
    if (scaleEffect > 0.5) {
        // Collapse the snapshot uniformly into the centre of its actual Dock
        // target. Run the same trajectory backwards for restoration.
        vec2 start = windowRect.xy + uv * windowRect.zw;
        vec2 end = dockRect.xy + 0.5 * dockRect.zw;
        gl_Position = qt_Matrix * vec4(mix(start, end, ease(progress)), 0.0, 1.0);
        return;
    }
    // Work in a coordinate system whose positive Y always points into the Dock.
    bool horizontal=direction>.5;
    float signAlong=direction>0.5 && direction<1.5 ? -1.0:1.0;
    vec2 sourceStart=horizontal ? windowRect.yx:windowRect.xy;
    vec2 sourceSize=horizontal ? windowRect.wz:windowRect.zw;
    vec2 slotStart=horizontal ? dockRect.yx:dockRect.xy;
    vec2 slotSize=horizontal ? dockRect.wz:dockRect.zw;
    vec2 coord=horizontal ? uv.yx:uv;
    float a=signAlong>0.0 ? sourceStart.y:-(sourceStart.y+sourceSize.y);
    float slot=signAlong>0.0 ? slotStart.y+slotSize.y*.5:-(slotStart.y+slotSize.y*.5);
    float travel=max(1.0,slot-a);
    float gap=max(0.0,slot-(a+sourceSize.y));
    float side=max((abs(sourceStart.x-slotStart.x)+abs(sourceStart.x+sourceSize.x-slotStart.x-slotSize.x))*.125,1.0);
    float bendLength=max(50.0,floor(log(side*.5+1.0))*50.0);
    float slideLength=max(50.0,floor(log(travel*.5+1.0))*50.0);
    float reach=slideLength*acos(clamp(1.0-2.0*gap/travel,-1.0,1.0))/PI;
    float narrow=max(bendLength,reach);
    float lead=max(bendLength-reach,0.0);
    float clock=(slideLength+lead)*clamp(progress,0.0,1.0);
    float bend=ease(clock/max(1.0,narrow));
    float slide=ease((clock-lead)/slideLength);
    float row=signAlong>0.0 ? coord.y:1.0-coord.y;
    float along=min(slot,a+row*sourceSize.y+slide*travel);
    // Every row follows the same stationary cosine funnel: no diagonal lerps,
    // inverted triangles, independent row easing, or late jump to an icon quad.
    float funnel=ease((along-a)/travel)*bend;
    float left=mix(sourceStart.x,slotStart.x,funnel);
    float right=mix(sourceStart.x+sourceSize.x,slotStart.x+slotSize.x,funnel);
    vec2 point=vec2(mix(left,right,coord.x),signAlong*along);
    if(horizontal)point=point.yx;
    gl_Position=qt_Matrix*vec4(point,0.0,1.0);
}
