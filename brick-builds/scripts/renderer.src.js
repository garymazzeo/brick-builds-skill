import * as T from 'three';
import {LineSegments2} from 'three/examples/jsm/lines/LineSegments2.js';
import {LineSegmentsGeometry} from 'three/examples/jsm/lines/LineSegmentsGeometry.js';
import {LineMaterial} from 'three/examples/jsm/lines/LineMaterial.js';
T.Object3D.DEFAULT_UP.set(0,0,1);
const V=(x,y,z)=>new T.Vector3(x,y,z);
const R=new T.WebGLRenderer({antialias:true,preserveDrawingBuffer:true});R.shadowMap.enabled=true;R.shadowMap.type=T.PCFShadowMap;
document.body.appendChild(R.domElement);
const SEG=28;
// one brick -> {tris:[Vector3], norms, segs:[Vector3 pairs]}; dir = unit vector toward camera, for round outlines
function brick(p,dir,o){
  const m=new T.Matrix4();
  if(p.front) m.makeBasis(V(1,0,0),V(0,0,1),V(0,-1,0)).setPosition(p.x,p.y,p.z);
  else if(p.dir) m.makeRotationZ(Math.atan2(p.dir[0],-p.dir[1])).setPosition(p.x,p.y,p.z);
  else m.makeTranslation(p.x,p.y,p.z);
  const nm=new T.Matrix3().getNormalMatrix(m), inv=m.clone().invert(), d=dir.clone().transformDirection(inv);
  const sw=p.dir&&p.dir[0]!==0,gw=sw?p.l:p.w,gl=sw?p.w:p.l,W=gw*8-.2,L=gl*8-.2,H=p.h;
  const tri=(a,b,c,na,nb,nc)=>{for(const[q,n]of[[a,na],[b,nb],[c,nc]]){const w=q.clone().applyMatrix4(m),k=n.clone().applyMatrix3(nm).normalize();o.pos.push(w.x,w.y,w.z);o.nor.push(k.x,k.y,k.z);const cc=o.c;o.col.push(cc.r,cc.g,cc.b)}};
  const seg=(a,b)=>{for(const q of[a,b]){const w=q.clone().applyMatrix4(m);o.seg.push(w.x,w.y,w.z)}};
  const cyl=(cx,cy,z0,z1,r,ax,cap=true,bottom=false)=>{ // ax: 'z' or '-y'
    const P=(u,v,t)=>ax==='z'?V(cx+u,cy+v,t):V(cx+u,-t,cy+v), N=(u,v)=>ax==='z'?V(u,v,0):V(u,0,v), U=ax==='z'?V(0,0,1):V(0,-1,0);
    for(let i=0;i<SEG;i++){const a=i/SEG*2*Math.PI,b=(i+1)/SEG*2*Math.PI,c1=Math.cos(a),s1=Math.sin(a),c2=Math.cos(b),s2=Math.sin(b);
      const A=P(r*c1,r*s1,z0),B=P(r*c2,r*s2,z0),C=P(r*c2,r*s2,z1),D=P(r*c1,r*s1,z1);
      tri(A,B,C,N(c1,s1),N(c2,s2),N(c2,s2));tri(A,C,D,N(c1,s1),N(c2,s2),N(c1,s1));
      if(cap)tri(P(0,0,z1),D,C,U,U,U);
      seg(D,C);seg(A,B)}
    const e=ax==='z'?[d.x,d.y]:[d.x,d.z],n=Math.hypot(...e)||1,u=-e[1]/n*r,v=e[0]/n*r;
    seg(P(u,v,z0),P(u,v,z1));seg(P(-u,-v,z0),P(-u,-v,z1));
  };
  if(p.k==='sl'||p.k==='ch'){
    const x=W/2,y=L/2,pr=p.k==='sl'?[[-y,0],[y,0],[y,H],[0,H],[-y,1.7]]:[[-y,0],[y,0],[y,H],[-y,1.2]],n=pr.length;
    for(let i=0;i<n;i++){const a=pr[i],b=pr[(i+1)%n],N=V(0,b[1]-a[1],-(b[0]-a[0])).normalize(),A=V(-x,a[0],a[1]),B=V(x,a[0],a[1]),C=V(x,b[0],b[1]),D=V(-x,b[0],b[1]);
      tri(A,B,C,N,N,N);tri(A,C,D,N,N,N);seg(A,B);seg(A,D);seg(B,C)}
    for(const q of[-x,x])for(let i=1;i<n-1;i++){const N=V(Math.sign(q),0,0);tri(V(q,...pr[0]),V(q,...pr[i]),V(q,...pr[i+1]),N,N,N)}
    if(p.k==='sl')for(let i=0;i<gw;i++)cyl((i-(gw-1)/2)*8,4,H,H+1.7,2.4,'z');
    return}
  if(p.k==='op'){cyl(0,0,0,H,W/2,'z');cyl(0,0,H,H+1.7,2.4,'z');const k=o.c;o.c=new T.Color('#15181a');cyl(0,0,H+1.7,H+1.75,1.6,'z');o.c=k;return}
  if(p.k==='rb'||p.k==='rp') cyl(0,0,0,H,W/2,'z');
  else{const x=W/2,y=L/2,f=(a,b,c,e,n)=>{tri(a,b,c,n,n,n);tri(a,c,e,n,n,n)};
    const c=[V(-x,-y,0),V(x,-y,0),V(x,y,0),V(-x,y,0),V(-x,-y,H),V(x,-y,H),V(x,y,H),V(-x,y,H)];
    f(c[4],c[5],c[6],c[7],V(0,0,1));f(c[3],c[2],c[1],c[0],V(0,0,-1));f(c[0],c[1],c[5],c[4],V(0,-1,0));f(c[1],c[2],c[6],c[5],V(1,0,0));f(c[2],c[3],c[7],c[6],V(0,1,0));f(c[3],c[0],c[4],c[7],V(-1,0,0));
    for(const[a,b]of[[0,1],[1,2],[2,3],[3,0],[4,5],[5,6],[6,7],[7,4],[0,4],[1,5],[2,6],[3,7]])seg(c[a],c[b])}
  for(let i=0;i<p.w;i++)for(let j=0;j<p.l;j++)if(!p.off||!p.off.includes(i+','+j))cyl((i-(p.w-1)/2)*8,(j-(p.l-1)/2)*8,H,H+1.7,2.4,'z');
  if(p.k==='sb')cyl(0,5.6,L/2,L/2+1.7,2.4,'-y');
}
window.shot=(q)=>{ // {w,h,groups:[{pieces,fade,line,lineColor}],az,el,box,zoom,persp,bg,shadow}
  R.setPixelRatio(1);R.setSize(q.w,q.h);R.toneMapping=T.NoToneMapping;
  const S=new T.Scene();S.background=new T.Color(q.bg||'#ffffff');
  const az=q.az*Math.PI/180,el=q.el*Math.PI/180,dir=V(Math.cos(el)*Math.cos(az),Math.cos(el)*Math.sin(az),Math.sin(el));
  const add=(pieces,fade,line,lc)=>{ if(!pieces.length)return;const o={pos:[],nor:[],col:[],seg:[]};
    for(const p of pieces){o.c=new T.Color(p.hex);if(fade){const s=o.c.clone().convertLinearToSRGB();s.lerp(new T.Color(1,1,1),fade);o.c=s.convertSRGBToLinear()}brick(p,dir,o)}
    const g=new T.BufferGeometry();g.setAttribute('position',new T.Float32BufferAttribute(o.pos,3));g.setAttribute('normal',new T.Float32BufferAttribute(o.nor,3));g.setAttribute('color',new T.Float32BufferAttribute(o.col,3));
    const M=new T.Mesh(g,new T.MeshLambertMaterial({vertexColors:true,side:T.DoubleSide,polygonOffset:true,polygonOffsetFactor:1,polygonOffsetUnits:2}));M.castShadow=M.receiveShadow=!!q.shadow;S.add(M);
    if(line){const lg=new LineSegmentsGeometry();lg.setPositions(o.seg);const lm=new LineMaterial({color:lc,linewidth:line});lm.resolution.set(q.w,q.h);S.add(new LineSegments2(lg,lm))}};
  for(const g of q.groups)add(g.pieces,g.fade||0,g.line,g.lc||'#222222');
  S.add(new T.HemisphereLight('#ffffff',q.shadow?'#8fa3b8':'#c8ccd2',q.shadow?2.3:2.9));
  const s=new T.DirectionalLight('#fff4e2',q.shadow?2.6:1.5);
  const sd=q.sun?V(...q.sun):V(Math.cos(az+.9),Math.sin(az+.9),1.9);
  const E=q.extent||210;s.position.copy(sd.normalize().multiplyScalar(E*2.5));
  if(q.shadow){s.castShadow=true;s.shadow.mapSize.set(4096,4096);Object.assign(s.shadow.camera,{left:-E,right:E,top:E,bottom:-E,near:1,far:E*5});s.shadow.bias=-.0006;s.shadow.normalBias=.25;s.shadow.radius=3;
    const G=new T.Mesh(new T.PlaneGeometry(6000,6000),new T.ShadowMaterial({opacity:.22}));G.position.z=-.05;G.receiveShadow=true;S.add(G)}
  S.add(s);
  const[b0,b1]=q.box,ctr=V((b0[0]+b1[0])/2,(b0[1]+b1[1])/2,(b0[2]+b1[2])/2);let cam;
  if(q.persp){cam=new T.PerspectiveCamera(q.persp,q.w/q.h,10,30000);cam.position.copy(ctr).addScaledVector(dir,q.dist);cam.lookAt(ctr)}
  else{cam=new T.OrthographicCamera(-1,1,1,-1,1,6000);cam.position.copy(ctr).addScaledVector(dir,2500);cam.lookAt(ctr);cam.updateMatrixWorld();
    let mx=[1e9,-1e9],my=[1e9,-1e9];for(const x of[b0[0],b1[0]])for(const y of[b0[1],b1[1]])for(const z of[b0[2],b1[2]]){const v=V(x,y,z).applyMatrix4(cam.matrixWorldInverse);mx=[Math.min(mx[0],v.x),Math.max(mx[1],v.x)];my=[Math.min(my[0],v.y),Math.max(my[1],v.y)]}
    let hw=(mx[1]-mx[0])/2*1.03,hh=(my[1]-my[0])/2*1.03,cx=(mx[0]+mx[1])/2,cy=(my[0]+my[1])/2;const a=q.w/q.h;if(hw/hh>a)hh=hw/a;else hw=hh*a;
    if(q.scale){hh=q.h/2/q.scale;hw=q.w/2/q.scale}
    Object.assign(cam,{left:cx-hw,right:cx+hw,top:cy+hh,bottom:cy-hh})}
  cam.updateProjectionMatrix();R.render(S,cam);
  const u=R.domElement.toDataURL(q.png?'image/png':'image/jpeg',.93);
  S.traverse(x=>{x.geometry?.dispose();x.material?.dispose()});s.shadow?.map?.dispose();return u};
window.ready=1;
