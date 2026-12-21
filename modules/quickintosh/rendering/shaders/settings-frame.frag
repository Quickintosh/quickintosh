#version 440
layout(location = 0) in vec2 qt_TexCoord0;
layout(location = 0) out vec4 fragColor;
layout(std140, binding = 0) uniform buf {
    mat4 qt_Matrix;
    float qt_Opacity;
    vec2 frameSize;
    vec4 sidebarRect;
    float outerRadius;
    float innerRadius;
    float pixelSize;
    vec4 surface;
    vec4 material;
    float light;
} frame;

// Signed distance from a rounded edge in logical pixels. Integrate over
// one physical pixel, even when text scale and output scale differ.
float coverage(vec2 p, vec2 size, float radius)
{
    vec2 q = abs(p - .5 * size) - (.5 * size - radius);
    float distanceToEdge = length(max(q, vec2(0.))) + min(max(q.x, q.y), 0.) - radius;
    return clamp(.5 - distanceToEdge / frame.pixelSize, 0., 1.);
}

void main()
{
    vec2 p = qt_TexCoord0 * frame.frameSize;
    vec2 local = p - frame.sidebarRect.xy;
    vec2 size = frame.sidebarRect.zw;
    float outer = coverage(p, frame.frameSize, frame.outerRadius);
    float side = coverage(local, size, frame.innerRadius);
    // Qt supplies premultiplied colours. A soft diagonal wash catches the
    // light only in the sidebar, without tinting its text or controls.
    float wash = frame.light * mix(.10, .025, dot(local / size, vec2(.5)));
    vec4 glass = mix(frame.material, vec4(1.), wash);
    fragColor = mix(frame.surface, glass, side) * outer * frame.qt_Opacity;
}
