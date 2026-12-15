#version 440
layout(location=0) in vec2 qt_TexCoord0;
layout(location=0) out vec4 fragColor;
layout(std140,binding=0) uniform buf {
 mat4 qt_Matrix;
 float qt_Opacity;
 vec2 surfaceSize;
 vec4 cornerRadii;
 vec4 backgroundColor;
 vec4 borderColor;
 float borderWidth;
 float smoothTop;
};
layout(binding=1) uniform sampler2D contentTexture;
void main(){
 vec2 halfSize=surfaceSize*.5;
 vec2 p=qt_TexCoord0*surfaceSize-halfSize;
 float r=p.x<0. ? (p.y<0. ? cornerRadii.x:cornerRadii.w):(p.y<0. ? cornerRadii.y:cornerRadii.z);
 r=clamp(r,0.,min(halfSize.x,halfSize.y));
 vec2 q=abs(p)-halfSize+r;
 float d=length(max(q,0.))+min(max(q.x,q.y),0.)-r;
 float aa=max(fwidth(d),0.0001);
 float coverage=clamp(.5-d/aa,0.,1.);
 float inner=clamp(.5-(d+borderWidth)/aa,0.,1.);
 // Use the same physical filter width around the arc, independent of its slope.
 // Blend back to the original straight edge at both tangents.
 vec2 gradient=vec2(dFdx(d),dFdy(d));
 if(smoothTop>0. && p.y<0. && r>0.){
  float px=max(length(gradient),0.0001);
  float arc=smoothstep(0.,2.*px,min(q.x,q.y));
  float halfWidth=.95*px;
  coverage=mix(coverage,1.-smoothstep(-halfWidth,halfWidth,d),arc);
  inner=mix(inner,1.-smoothstep(-halfWidth,halfWidth,d+borderWidth),arc);
 }
 float band=borderWidth>0. ? clamp(1.-inner/max(coverage,.0001),0.,1.):0.;
 vec4 content=texture(contentTexture,qt_TexCoord0);
 vec4 base=content+backgroundColor*(1.-content.a);
 vec4 result=(base*(1.-borderColor.a*band)+borderColor*band)*coverage*qt_Opacity;
 fragColor=vec4(clamp(result.rgb,vec3(0.),vec3(result.a)),result.a);
}
