// ---------------------------------------------------------------- shaders
const G = {};
G.info = `layout(location=1) out highp vec4 gInfo;\n`;
G.noise = `
float h11(float p){p=fract(p*.1031);p*=p+33.33;p*=p+p;return fract(p);}
float h21(vec2 p){vec3 q=fract(vec3(p.xyx)*.1031);q+=dot(q,q.yzx+33.33);return fract((q.x+q.y)*q.z);}
float n2(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h21(i),h21(i+vec2(1,0)),f.x),mix(h21(i+vec2(0,1)),h21(i+vec2(1,1)),f.x),f.y);}
float n3(vec3 p){return .5*(n2(p.xy+p.z*7.3)+n2(p.yz+p.x*5.1+17.));}
float ign(vec2 p){return fract(52.9829189*fract(dot(p,vec2(.06711056,.00583715))));}
`;
// every part of the machine is moved here, from one small texture
G.pose = `
uniform highp sampler2D uPose;
#ifdef BOX
attribute vec3 bP; attribute vec3 bN; attribute vec4 iC; attribute vec3 iH;
#define PART iC.w
#else
attribute vec4 aP; attribute vec2 aN; attribute vec4 aM;
#define PART aP.w
#endif
vec3 qrot(vec4 q,vec3 v){return v+2.*cross(q.xyz,cross(q.xyz,v)+q.w*v);}
float heroT(out vec3 p,out vec3 n,out vec3 lp){
  int i=int(PART+.5);
  vec4 a=texelFetch(uPose,ivec2(i,0),0),q=texelFetch(uPose,ivec2(i,1),0),s=texelFetch(uPose,ivec2(i,2),0),e=texelFetch(uPose,ivec2(i,3),0);
  #ifdef BOX
  lp=iC.xyz+bP*iH; vec3 ln=bN;
  #else
  lp=aP.xyz*${2e-4};
  vec2 o=aN/2047.; vec3 ln=vec3(o,1.-abs(o.x)-abs(o.y)); float t=max(-ln.z,0.); ln.x+=ln.x>=0.?-t:t; ln.y+=ln.y>=0.?-t:t;
  #endif
  p=qrot(q,lp*s.xyz)+a.xyz+e.xyz; n=qrot(q,normalize(ln/max(s.xyz,vec3(1e-4))));
  if(a.w<.5) p=vec3(0.,0.,-60.);
  return e.w;
}
`;
G.shadow = `
uniform highp sampler2D uShT; uniform mat4 uShM; uniform float uShOn; uniform float uShR;
float shadowAt(vec3 w,float bias,float rad){
  if(uShOn<.5) return 1.;
  vec3 c=(uShM*vec4(w,1.)).xyz*.5+.5;
  if(c.x<0.||c.x>1.||c.y<0.||c.y>1.||c.z>1.) return 1.;
  float s=0.,a=ign(gl_FragCoord.xy)*6.2832;
  for(int i=0;i<SHN;i++){float r=sqrt((float(i)+.5)/float(SHN)),t=float(i)*2.39996+a; s+=step(c.z-bias,texture(uShT,c.xy+vec2(cos(t),sin(t))*r*rad*uShR).r);}
  return s/float(SHN);
}
`;
G.wipeV = ``;
G.wipe = `
uniform vec3 uWipe; // height, side, on
float wipeSide(vec3 w){return (w.z-uWipe.x+(n3(w*2.6)-.5)*.5)*uWipe.y;}
`;

// ---- one-pixel full screen triangle
G.fs = `out vec2 vUv; void main(){vUv=position.xy*.5+.5;gl_Position=vec4(position.xy,1.,1.);}`;

// ---- the room: paper, viewport grid, studio or the real street
G.room = `
in vec2 vUv; ${G.info}
uniform mat4 uIVP; uniform vec3 uCam; uniform float uPaper,uCity,uGrid,uT,uF,uRefl,uWet,uStomp; uniform vec3 uBg,uFloor; uniform vec4 uBlob; uniform vec2 uRes;
uniform sampler2D uPano,uMirrorT;
#define SHN 14
${G.noise}${G.shadow}
vec3 pano(vec3 d){vec2 uv=vec2(.5-atan(d.y,d.x)/6.2831853,.5+asin(clamp(d.z,-1.,1.))/3.14159265);vec3 c=pow(textureLod(uPano,uv,0.).rgb,vec3(2.2));return c/(1.02-min(c,vec3(1.)));}
float line(float x,float w){float f=fwidth(x);float d=abs(fract(x-.5)-.5);return 1.-smoothstep(w*f,(w+1.)*f,d);}
vec2 drops(vec2 p){vec2 r=vec2(0.);for(int k=0;k<2;k++){vec2 q=p*(1.7+float(k)*.9)+float(k)*7.7,c=floor(q),f=fract(q)-.5;float h=h21(c),t=fract(uT*.9+h),a=length(f-(vec2(h,h11(h*91.))-.5)*.5);float w=sin((a-t*.45)*48.)*exp(-abs(a-t*.45)*26.)*(1.-t);r+=normalize(f+1e-4)*w;}return r;}
void main(){
  vec4 f4=uIVP*vec4(vUv*2.-1.,1.,1.); vec3 dir=normalize(f4.xyz/f4.w-uCam);
  float tf=dir.z<-1e-4?-uCam.z/dir.z:1e5; vec3 w=uCam+dir*min(tf,400.); bool fl=tf<1e4;
  float r=length(w.xy);
  float sh=1.,sh2=1.; if(fl&&r<22.){sh=shadowAt(w+vec3(0,0,.01),.0015,.012);sh2=shadowAt(w+vec3(0,0,.01),.0015,.05);}
  float blob=fl?exp(-dot((w.xy-uBlob.xy)/uBlob.zw,(w.xy-uBlob.xy)/uBlob.zw)):0.;
  // ---- studio
  float fall=exp(-r*r*.006); vec3 far=uBg*(1.-.35*smoothstep(-.05,.9,dir.z)); vec3 st=fl?mix(uBg,uFloor,fall*.95):far; 
  if(fl){st*=mix(1.,mix(.30,1.,mix(sh,sh2,.45)),fall);st*=1.-.42*blob;}
  if(fl&&uGrid>0.){float g=max(line(w.x,.4),line(w.y,.4))*.22,g5=max(line(w.x*.2,.6),line(w.y*.2,.6))*.25;float k=uGrid*exp(-r*.045);st+=(g+g5)*k*.35;float ax=1.-smoothstep(0.,1.5,abs(w.y)/fwidth(w.y)),ay=1.-smoothstep(0.,1.5,abs(w.x)/fwidth(w.x));st=mix(st,vec3(.65,.09,.10),ax*k*.8);st=mix(st,vec3(.12,.42,.10),ay*k*.8);}
  if(fl&&uRefl>0.&&uCity<.99){vec3 m=vec3(0.);float a=ign(gl_FragCoord.xy);for(int i=0;i<6;i++){float o=(float(i)+a)/6.;m+=texture(uMirrorT,vUv+vec2((o-.5)*.006,-o*.014)).rgb;}st+=m/6.*.10*uRefl*fall*(1.-uCity);}
  vec3 col=st;
  // ---- street: the panorama is projected on the road and the house fronts, so it moves correctly
  if(uCity>0.){
    float ty=abs(dir.y)>1e-4?((dir.y>0.?11.4:-11.4)-uCam.y)/dir.y:1e5; float t=min(min(tf,ty),95.); vec3 p=uCam+dir*t; vec3 c=pano(normalize(p-vec3(0.,0.,2.6)));
    if(fl&&tf<=ty){
      vec2 rp=drops(w.xy)*uWet*exp(-r*.12); float pd=.35+.65*smoothstep(.38,.62,n2(w.xy*.55+3.));
      vec3 c2=pano(normalize(p+vec3(rp*.35,0.)-vec3(0.,0.,2.6))); c=mix(c,c2,.8);
      c*=mix(.42,1.,sh2)*(1.-.55*blob);
      if(uRefl>0.){vec3 m=vec3(0.);float a=ign(gl_FragCoord.xy);vec2 nn=vec2(n2(w.xy*5.)-.5,n2(w.xy*5.+9.)-.5)*.012+rp*.02;for(int i=0;i<8;i++){float o=(float(i)+a)/8.;m+=texture(uMirrorT,vUv+nn+vec2((o-.5)*.010,-o*.030)).rgb;}
        float fr=.16+.70*pow(1.-clamp(-dir.z,0.,1.),2.2);c+=m/8.*fr*pd*uRefl;}
      for(int k=0;k<2;k++){float age=(uF-(k==0?196.:338.))/24.;vec2 ce=k==0?uImp.xy:uImp.zw;if(age>0.&&age<1.2){float q=length(w.xy-ce),R=age*(k==0?6.:9.);c+=vec3(.9,.95,1.1)*exp(-abs(q-R)*3.5)*(1.-age/1.2)*.5*uStomp;}}
    }
    col=mix(st,c*1.15,uCity);
  }
  pc_fragColor=vec4(col,1.); gInfo=vec4(.5,.5,900.,uPaper*32.);
}`.replace('uniform vec4 uBlob;', 'uniform vec4 uBlob,uImp;');

// ---- film finish: glow, tone, colour grade, and the pencil drawing
G.down = `in vec2 vUv; uniform sampler2D uS; uniform vec2 uP; uniform float uThr; 
void main(){vec3 c=texture(uS,vUv).rgb*4.;c+=texture(uS,vUv+uP*vec2(-1,-1)).rgb;c+=texture(uS,vUv+uP*vec2(1,-1)).rgb;c+=texture(uS,vUv+uP*vec2(-1,1)).rgb;c+=texture(uS,vUv+uP*vec2(1,1)).rgb;c/=8.;
if(uThr>0.){c=min(c,vec3(24.));float l=max(c.r,max(c.g,c.b));c*=smoothstep(uThr,uThr*2.4,l);} pc_fragColor=vec4(max(c,vec3(0.)),1.);}`;
G.up = `in vec2 vUv; uniform sampler2D uS; uniform vec2 uP; uniform float uK;
void main(){vec3 c=vec3(0.);c+=texture(uS,vUv+uP*vec2(-2,0)).rgb+texture(uS,vUv+uP*vec2(2,0)).rgb+texture(uS,vUv+uP*vec2(0,2)).rgb+texture(uS,vUv+uP*vec2(0,-2)).rgb;c+=2.*(texture(uS,vUv+uP*vec2(-1,1)).rgb+texture(uS,vUv+uP).rgb+texture(uS,vUv-uP).rgb+texture(uS,vUv+uP*vec2(1,-1)).rgb);pc_fragColor=vec4(c/12.*uK,1.);}`;
G.final = `
in vec2 vUv; uniform sampler2D uC,uI,uB; uniform vec2 uRes; uniform float uDpr,uBloom,uExp,uGrade,uEdge,uBoil,uVig,uT,uSplit; uniform vec3 uPaperCol;
${G.noise}
vec3 agx(vec3 c){
  const mat3 A=mat3(.6274,.0691,.0164,.3293,.9195,.0880,.0433,.0113,.8956),B=mat3(1.6605,-.1246,-.0182,-.5876,1.1329,-.1006,-.0728,-.0083,1.1187);
  const mat3 I=mat3(.856627153315983,.137318972929847,.11189821299995,.0951212405381588,.761241990602591,.0767994186031903,.0482516061458583,.101439036467562,.811302368396859);
  const mat3 O=mat3(1.1271005818144368,-.1413297634984383,-.14132976349843826,-.11060664309660323,1.157823702216272,-.11060664309660294,-.016493938717834573,-.016493938717834257,1.2519364065950405);
  c=I*(A*c);c=clamp((log2(max(c,1e-10))+12.47393)/16.5,0.,1.);vec3 x=c,x2=x*x,x4=x2*x2;c=15.5*x4*x2-40.14*x4*x+31.96*x4-6.868*x2*x+.4298*x2+.1191*x-.00232;
  // medium high contrast look
  c=clamp(c,0.,1.);c=mix(c,c*c*(3.-2.*c),.42*uGrade+.18);float l=dot(c,vec3(.2126,.7152,.0722));c=l+(c-l)*(1.14+.26*uGrade);
  c=O*c;return clamp(B*pow(max(c,vec3(0.)),vec3(2.2)),0.,1.);}
vec4 I(vec2 uv){return texture(uI,uv);}
float edge(vec2 uv,float r){vec2 p=r/uRes;vec4 c=I(uv),n=I(uv+vec2(0,p.y)),s=I(uv-vec2(0,p.y)),e=I(uv+vec2(p.x,0)),w=I(uv-vec2(p.x,0));
  float z=min(c.z,min(min(n.z,s.z),min(e.z,w.z)));float d=(abs(n.z+s.z-2.*c.z)+abs(e.z+w.z-2.*c.z))/z;d=smoothstep(.012,.05,d);
  n.a=mod(n.a,32.);s.a=mod(s.a,32.);e.a=mod(e.a,32.);w.a=mod(w.a,32.);float a=smoothstep(.30,.85,distance(n.xy,s.xy)+distance(e.xy,w.xy));float i=(abs(floor(n.a)-floor(s.a))+abs(floor(e.a)-floor(w.a)))>.5?1.:0.;return z>800.?0.:max(d,max(a*.85,i*.55));}
float hat(vec2 p,float a,float sp,float k){float s=sin(a),c=cos(a);vec2 q=vec2(c*p.x+s*p.y,-s*p.x+c*p.y);q.y+=(n2(q*vec2(.012,.05))-.5)*sp*1.1;float v=abs(fract(q.y/sp)-.5)*2.;float g=.55+.45*n2(q*vec2(.03,.4)+floor(q.y/sp)*3.1);return smoothstep(1.-k,1.,v)*g;}
void main(){
  vec2 px=gl_FragCoord.xy/uDpr; vec2 uv=vUv; vec3 c=texture(uC,uv).rgb; vec4 g=I(uv); float ink=g.z>800.?clamp((g.a-2.)/30.,0.,1.):smoothstep(16.,31.,g.a);
  c+=texture(uB,uv).rgb*uBloom; vec3 raw=c;
  c=agx(c*uExp); 
  if(uGrade>0.){float l=dot(c,vec3(.2126,.7152,.0722));vec3 t=c*mix(vec3(.90,.98,1.10),vec3(1.06,.99,.96),smoothstep(.02,.45,l));c=mix(c,t,uGrade);}
  float v=length((vUv-.5)*vec2(uRes.x/uRes.y,1.)*.9);c*=1.-uVig*smoothstep(.35,1.25,v);
  if(uEdge>0.){float e=max(edge(uv,uDpr*.75),0.);c*=1.-uEdge*e*(1.-ink)*.8;}
  c=pow(max(c,vec3(0.)),vec3(1./2.2));
  if(ink>.01){
    vec2 j=(vec2(n2(px*.035+uBoil*13.),n2(px*.035+31.+uBoil*17.))-.5);vec2 j2=(vec2(n2(px*.028+77.+uBoil*11.),n2(px*.028+5.+uBoil*7.))-.5);
    float e=edge(uv+j*3.2*uDpr/uRes,uDpr*.8)*.95;float e2=edge(uv+(j2*5.5+vec2(.9,-.7))*uDpr/uRes,uDpr*.7)*.45;
    float grain=n2(px*1.1)*.6+n2(px*2.3)*.4;float ln=clamp(max(e,e2)*(.72+.6*grain),0.,1.);
    vec3 rc=texture(uC,uv).rgb;float mx=max(rc.r,max(rc.g,rc.b)),mn=min(rc.r,min(rc.g,rc.b));float sat=smoothstep(.45,.8,(mx-mn)/max(mx,1e-4));float lum=dot(c,vec3(.3,.6,.1));
    bool bgp=g.z>800.; float H=0.; if(!bgp){H=max(H,hat(px,.72,5.5,.55)*smoothstep(.74,.52,lum));H=max(H,hat(px,1.05,5.,.6)*smoothstep(.52,.34,lum));H=max(H,hat(px,-.55,5.5,.6)*smoothstep(.36,.20,lum));H=max(H,sat*hat(px,.45,3.6,.95));}
    else{H=hat(px,.72,7.,.5)*smoothstep(.62,.30,lum)*.8;}
    H*=.45+.7*grain;
    vec3 pap=uPaperCol*(1.-.035*n2(px*.9)-.03*n2(px*.012));pap*=1.-.10*smoothstep(.5,1.3,v);
    vec3 pen=mix(vec3(.17,.16,.19),vec3(.80,.10,.07),sat);
    vec3 d=mix(pap,mix(pap,pen,.72),clamp(H,0.,1.));d=mix(d,mix(vec3(.13,.12,.15),pen,sat*.55),ln*.92);
    c=mix(c,d,ink);
  }
  c+=(ign(gl_FragCoord.xy+fract(uT)*61.)-.5)/255.*(1.+uGrade*4.*(1.-ink));
  pc_fragColor=vec4(c,1.);
}`;
G.equi = `
in vec2 vUv; uniform sampler2D uPano; uniform float uKind;
float soft(vec3 d,vec3 c,vec3 x,vec3 y,vec2 h){vec3 n=normalize(c);float k=dot(d,n);if(k<=0.)return 0.;vec3 p=d*(length(c)/k)-c;vec2 q=abs(vec2(dot(p,x),dot(p,y)))-h;return (1.-smoothstep(-.12,.12,q.x))*(1.-smoothstep(-.12,.12,q.y));}
void main(){
  float a=(vUv.x-.5)*6.2831853,f=(vUv.y-.5)*3.14159265;vec3 t=vec3(cos(a)*cos(f),sin(f),sin(a)*cos(f));vec3 c;
  if(uKind>.5){c=pow(texture(uPano,vUv).rgb,vec3(2.2));c=c/(1.02-min(c,vec3(1.)));c=min(c,vec3(30.))*1.5;}
  else{vec3 X=vec3(1,0,0),Y=vec3(0,1,0),Z=vec3(0,0,1);c=mix(vec3(.10,.10,.11),vec3(.30,.31,.34),smoothstep(-.3,.9,t.y));
    c+=vec3(1.,.97,.93)*5.*soft(t,vec3(0,3,0),X,Z,vec2(3.2,.75));c+=vec3(1.,.96,.92)*3.2*soft(t,vec3(1.6,1.1,-3.),X,Y,vec2(1.8,.55));c+=vec3(.86,.93,1.)*2.6*soft(t,vec3(.6,1.2,3.),X,Y,vec2(2.2,.45));c+=vec3(1.)*2.2*soft(t,vec3(-3.,1.6,0.),Z,Y,vec2(2.,.4));c+=vec3(1.)*1.4*soft(t,vec3(3.,.9,.4),Z,Y,vec2(1.5,.22));}
  pc_fragColor=vec4(c,1.);
}`;
// ---- glass-like x-ray, bones, lines, rain, sparks, steam
G.xrayV = `${G.pose} out vec3 vN,vV,vW; flat out float vH; void main(){vec3 p,n,l;vH=heroT(p,n,l);vW=p;vec4 m=modelViewMatrix*vec4(p,1.);vN=normalMatrix*n;vV=-m.xyz;gl_Position=projectionMatrix*m;}`;
G.xrayF = `in vec3 vN,vV,vW; flat in float vH; ${G.info} ${G.noise}${G.wipe}
void main(){if(uWipe.z>.5&&wipeSide(vW)<0.)discard;float f=1.-abs(dot(normalize(vN),normalize(vV)));f=pow(f,2.4);vec3 c=mix(vec3(.03,.085,.17),vec3(1.0,.20,.10),vH)*(f*(.55+vH*1.2)+.012+vH*.035);pc_fragColor=vec4(c,1.);gInfo=vec4(0.);}`;
G.boneV = `attribute vec3 iA,iB; attribute vec4 iK; out vec3 vN; flat out float vH; out float vZ;
void main(){vec3 d=iB-iA;float L=length(d);vec3 z=L>1e-4?d/L:vec3(0,0,1),x=normalize(cross(abs(z.z)<.9?vec3(0,0,1):vec3(1,0,0),z)),y=cross(z,x);mat3 R=mat3(x,y,z);vec3 p;
if(iK.y>.5){p=iA+position*iK.x;vN=normalMatrix*normal;}else{vec3 q=position*vec3(iK.x,iK.x,L);p=iA+R*q;vN=normalMatrix*(R*normal);}
vH=iK.z;vec4 m=modelViewMatrix*vec4(p,1.);vZ=-m.z;gl_Position=projectionMatrix*m;}`;
G.boneF = `in vec3 vN; flat in float vH; in float vZ; ${G.info} uniform float uFade; ${G.noise} void main(){if(ign(gl_FragCoord.xy)>uFade)discard;vec3 n=normalize(vN);float l=.35+.65*clamp(dot(n,normalize(vec3(.3,.7,.6))),0.,1.);vec3 c=mix(vec3(.80,.86,.92),vec3(1.0,.13,.05)*1.3,vH);pc_fragColor=vec4(c*l*.95,1.);gInfo=vec4(n.xy*.5+.5,vZ,floor(vH*3.+1.));}`;
G.fatV = `attribute vec3 iA,iB; attribute float iT; uniform vec2 uRes; uniform float uW; out float vT; out float vS; void main(){vec4 a=projectionMatrix*viewMatrix*vec4(iA,1.),b=projectionMatrix*viewMatrix*vec4(iB,1.);float nz=.02;if(a.w<nz&&b.w<nz){gl_Position=vec4(2.,2.,2.,1.);return;}if(a.w<nz)a=mix(a,b,(nz-a.w)/(b.w-a.w));if(b.w<nz)b=mix(b,a,(nz-b.w)/(a.w-b.w));vec2 d=(b.xy/b.w-a.xy/a.w)*uRes;d=length(d)>1e-5?normalize(d):vec2(1,0);vec4 p=position.y<.5?a:b;vS=position.x;p.xy+=(vec2(-d.y,d.x)*position.x*uW+d*(position.y-.5)*uW*.6)/uRes*p.w*2.;vT=iT;gl_Position=p;}`;
G.fatF = `in float vT,vS; ${G.info} uniform vec3 uCol; uniform float uA,uF,uMode; void main(){float a=uA;if(uMode>.5){float k=uF-vT;a*=k<0.?.07:.10+.9*exp(-k*.05);}pc_fragColor=vec4(uCol,a);gInfo=vec4(0.);}`;
G.rainV = `attribute vec4 iR; uniform float uT; uniform vec3 uC; out float vA; out float vY; void main(){vec2 o=iR.xy*20.-10.;float sp=9.+iR.w*4.;float z=mod(iR.z*13.-uT*sp,13.);vec3 b=vec3(mod(o-uC.xy+10.,20.)-10.+uC.xy,z);vec3 v=normalize(vec3(.05,.10,-1.));vec4 m=viewMatrix*vec4(b+v*position.y*(.28+.22*iR.w),1.);vec3 vd=(viewMatrix*vec4(v,0.)).xyz;vec3 s=normalize(cross(vd,m.xyz));m.xyz+=s*position.x*(.0035+.0009*-m.z);vA=(.14+.3*iR.w)*smoothstep(.3,1.5,-m.z)*exp(m.z*.05);vY=position.y;gl_Position=projectionMatrix*m;}`;
G.rainF = `in float vA,vY; ${G.info} uniform float uA; void main(){pc_fragColor=vec4(vec3(.62,.72,.95),vA*uA*vY*(1.-vY)*4.);gInfo=vec4(0.);}`;
G.sparkV = `attribute vec4 iP,iV; attribute vec2 iS; uniform float uF; out float vA; flat out float vK; out vec2 vQ;
vec3 at(float t){vec3 p=iP.xyz+iV.xyz*(1.-exp(-.9*t))/.9;p.z-=4.9*t*t;if(p.z<.02)p.z=.02+min(.35,abs(p.z)*.22)*max(0.,1.-t);return p;}
void main(){float a=uF-iP.w;if(a<0.||a>iV.w){gl_Position=vec4(2.,2.,2.,1.);return;}float t=a/24.;vec3 p=at(t),q=at(max(0.,t-(iS.y>.5?.022:.030)));vec4 m=viewMatrix*vec4(mix(q,p,position.y),1.);vec3 d=(viewMatrix*vec4(p-q+1e-5,0.)).xyz;vec3 s=normalize(cross(d,m.xyz));m.xyz+=s*position.x*iS.x;vA=1.-a/iV.w;vK=iS.y;vQ=position.xy;gl_Position=projectionMatrix*m;}`;
G.sparkF = `in float vA; flat in float vK; in vec2 vQ; ${G.info} uniform float uA; void main(){vec3 c=vK>.5?vec3(.55,.68,.9)*.55:mix(vec3(1.,.22,.04),vec3(1.,.66,.28),vA)*9.;pc_fragColor=vec4(c,uA*(vK>.5?vA*.55:min(1.,vA*2.)));gInfo=vec4(0.);}`;
G.mistV = `attribute vec4 iR; attribute vec3 iC; uniform float uT,uH; out vec2 vQ; out vec3 vC; out float vA; void main(){float l=fract(iR.w+uT*.045);vec3 b=vec3(cos(iR.x)*iR.y,sin(iR.x)*iR.y*.9,.35+l*iR.z*uH);float s=1.1+l*1.9;vec4 m=viewMatrix*vec4(b,1.);m.xy+=position.xy*s;vQ=position.xy;vC=iC;vA=sin(l*3.1416)*smoothstep(1.6,4.5,-m.z);gl_Position=projectionMatrix*m;}`;
G.mistF = `in vec2 vQ; in vec3 vC; in float vA; ${G.info} uniform float uA,uT; ${G.noise} void main(){float d=1.-smoothstep(0.,1.,length(vQ));float n=n2(vQ*2.2+vC.xy*9.+uT*.10)*.65+n2(vQ*5.+vC.yz*7.-uT*.08)*.35;pc_fragColor=vec4(vC,d*d*smoothstep(.25,.8,n)*vA*uA*.16);gInfo=vec4(0.);}`;
G.depthF = `void main(){pc_fragColor=vec4(1.);}`;
G.depthV = `${G.pose} void main(){vec3 p,n,l;heroT(p,n,l);gl_Position=projectionMatrix*viewMatrix*vec4(p,1.);}`;
G.pickV = `${G.pose} flat out float vI; void main(){vec3 p,n,l;heroT(p,n,l);vI=PART+1.;gl_Position=projectionMatrix*viewMatrix*vec4(p,1.);}`;
G.pickF = `flat in float vI; void main(){pc_fragColor=vec4(mod(vI,256.)/255.,floor(vI/256.)/255.,0.,1.);}`;
G.wireV = `${G.pose} uniform float uPush; void main(){vec3 p,n,l;heroT(p,n,l);vec4 m=modelViewMatrix*vec4(p,1.);m.xyz*=.9985;gl_Position=projectionMatrix*m;}`;
G.wireF = `${G.info} uniform float uA; uniform vec3 uCol; void main(){pc_fragColor=vec4(uCol,uA);gInfo=vec4(0.);}`;
