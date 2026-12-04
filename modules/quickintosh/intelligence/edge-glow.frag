#version 440
layout(location=0) in vec2 qt_TexCoord0;
layout(location=0) out vec4 fragColor;
layout(std140,binding=0) uniform buf {
 mat4 qt_Matrix;
 float qt_Opacity;
 vec2 canvasSize;
 vec2 stripOrigin;
 vec2 stripSize;
 float progress;
 float intensity;
};
vec3 palette(float value){
 float t=fract(value)*6.0;int i=int(t);float f=smoothstep(0.0,1.0,fract(t));
 vec3 a=vec3(.15,.20,1.0),b=vec3(.65,.10,1.0),c=vec3(1.0,.12,.70),d=vec3(1.0,.22,.30),e=vec3(1.0,.68,.25),g=vec3(.72,.24,1.0);
 if(i==0)return mix(a,b,f);if(i==1)return mix(b,c,f);if(i==2)return mix(c,d,f);if(i==3)return mix(d,e,f);if(i==4)return mix(e,g,f);return mix(g,a,f);
}
void main(){
 vec2 point=stripOrigin+qt_TexCoord0*stripSize;
 float radius=30.0;vec2 q=abs(point-canvasSize*.5)-(canvasSize*.5-vec2(radius));
 float distance=length(max(q,vec2(0)))+min(max(q.x,q.y),0.0)-radius;
 float inside=-distance;if(inside<0.0){fragColor=vec4(0);return;}
 float phase=progress*6.2831853;
 float angle=atan((point.y-canvasSize.y*.5)/canvasSize.y,(point.x-canvasSize.x*.5)/canvasSize.x)/6.2831853;
 float wave=.55+.25*sin(angle*18.84956-phase*1.4)+.20*sin(angle*31.41593+phase*.7);
 float edge=exp(-inside*.42),bloom=exp(-inside/(9.0+18.0*wave));
 float envelope=smoothstep(0.0,.10,progress)*(1.0-smoothstep(.62,1.0,progress));
 vec3 color=palette(angle+progress*.26+.72);color=mix(color,vec3(1.0),edge*.70);
 float alpha=min(1.0,(edge*.85+bloom*.48)*envelope*intensity)*qt_Opacity;
 fragColor=vec4(color*alpha,alpha);
}
