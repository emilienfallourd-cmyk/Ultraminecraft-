// Relief : quadtree de parcelles instanciées, 8 sols mélangés, falaises projetées
import * as THREE from 'three';
import { G, Q, TAILLE, DEMI, mat, rem, tableau, haut, ile, clamp } from './base.js';
const FEUILLE = 64; // plus petite parcelle (m)
export class Terrain {
  constructor() { this.groupe = new THREE.Group(); }
  async charge() {
    const T = Q.tex, n = [0, 1, 2, 3, 4, 5, 6, 7];
    const [c, no] = await Promise.all([tableau(n.map(i => `tex/sol${i}_c.jpg`), T, true), tableau(n.map(i => `tex/sol${i}_n.jpg`), T, false)]); this.sols = [c, no];
    const g = Q.grille, P = [], I = []; // grille + jupe
    for (let j = 0; j <= g; j++) for (let i = 0; i <= g; i++) P.push(i / g, 0, j / g);
    for (let j = 0; j < g; j++) for (let i = 0; i < g; i++) { const a = j * (g + 1) + i; (i + j) & 1 ? I.push(a, a + g + 1, a + 1, a + 1, a + g + 1, a + g + 2) : I.push(a, a + g + 1, a + g + 2, a, a + g + 2, a + 1); }
    const jupe = (f, inv) => { const o = P.length / 3; for (let i = 0; i <= g; i++) { const [x, z] = f(i / g); P.push(x, 0, z, x, 1, z); } for (let i = 0; i < g; i++) { const a = o + i * 2; inv ? I.push(a, a + 1, a + 2, a + 2, a + 1, a + 3) : I.push(a, a + 2, a + 1, a + 2, a + 3, a + 1); } };
    jupe(t => [t, 0], false); jupe(t => [t, 1], true); jupe(t => [0, t], true); jupe(t => [1, t], false);
    const geo = new THREE.InstancedBufferGeometry(); geo.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); geo.setAttribute('normal', new THREE.Float32BufferAttribute(P.map((v, i) => i % 3 === 1 ? 1 : 0), 3)); geo.setIndex(I);
    this.max = 1400; this.inst = new THREE.InstancedBufferAttribute(new Float32Array(this.max * 4), 4).setUsage(THREE.DynamicDrawUsage); geo.setAttribute('aP', this.inst); geo.instanceCount = 0; this.geo = geo;
    const vtx = s => { s.vertexShader = rem(s.vertexShader, '#include <common>', '#include <common>\nattribute vec4 aP; varying vec2 vXZ;'); s.vertexShader = rem(s.vertexShader, '#include <begin_vertex>', `
      vec2 w=aP.xy+position.xz*aP.z; float dc=length(vec3(w.x,relief(w),w.y)-uCam); float pasg=aP.z/${g}.; float mo=clamp((dc-aP.w*.62)/(aP.w*.34),0.,1.);
      vec2 gr=position.xz*${g}.; vec2 im=fract(gr*.5)*2.; w-=im*pasg*mo; vXZ=w; vec3 transformed=vec3(w.x,relief(w)-position.y*aP.z*.09,w.y);`); };
    const m = this.materiau = mat(new THREE.MeshStandardMaterial({ roughness: 1, metalness: 0 }), 'terrain' + Q.id, s => {
      vtx(s); s.uniforms.uSolC = { value: c }; s.uniforms.uSolN = { value: no };
      let f = s.fragmentShader; f = f.replace('#include <common>', '#include <common>\nvarying vec2 vXZ; precision highp sampler2DArray; uniform sampler2DArray uSolC,uSolN;\nvec3 gN; float gR,gAO,mbRef=0.;\n#define MB_REFLET\n');
      f = rem(f, '#include <map_fragment>', /* glsl */`
      vec4 nm=texture2D(uNorm,uvMonde(vXZ)); vec3 N0; N0.xz=nm.rg*2.-1.; N0.y=sqrt(max(1.-dot(N0.xz,N0.xz),.02)); N0=normalize(N0);
      vec4 b=bio(vXZ); float sec=nm.b, dr=nm.a*32., pente=length(N0.xz)/N0.y, alt=vMonde.y; float dist=length(vMonde-uCam);
      vec4 n1=texture2D(uBruit,vXZ*.0021),n2=texture2D(uBruit,vXZ*.017),n3=texture2D(uBruit,vXZ*.11);
      float roc=smoothstep(.62,1.02,pente+(n2.g-.5)*.55+(n3.r-.5)*.2), W[8];
      float plage=(1.-smoothstep(2.4,6.5,alt+(n2.r-.5)*3.5))*(1.-smoothstep(.35,.7,pente));
      float foret=smoothstep(.40,.72,b.r+(n2.b-.5)*.30), hum=smoothstep(.45,.9,b.b+(n2.g-.5)*.4);
      float piste=1.-smoothstep(2.2,5.2,dr+(n3.g-.5)*2.4);
      W[3]=roc*1.6; W[6]=smoothstep(.40,.8,pente+(n2.r-.5)*.6)*(1.-roc)*1.1+smoothstep(420.,640.,alt)*(1.-roc)*.5;
      float reste=1.-roc; W[5]=plage*reste*2.4; W[4]=piste*reste*2.6; W[7]=hum*reste*(1.-plage)*.9;
      W[2]=foret*reste*(1.-plage)*1.25; float he=reste*(1.-plage)*(1.-foret); float se=clamp(sec*.9+(n1.g-.5)*1.1,0.,1.); W[0]=he*(1.-se)+.02; W[1]=he*se;
      int i1=0,i2=0,i3=0; float w1=0.,w2=0.,w3=0.; for(int i=0;i<8;i++){float w=W[i]; if(w>w1){w3=w2;i3=i2;w2=w1;i2=i1;w1=w;i1=i;}else if(w>w2){w3=w2;i3=i2;w2=w;i2=i;}else if(w>w3){w3=w;i3=i;}}
      vec3 aN=abs(N0); vec2 pxz=vXZ,pv=aN.x>aN.z?vec2(vMonde.z,-vMonde.y):vec2(vMonde.x,-vMonde.y); vec2 dx1=dFdx(pxz),dy1=dFdy(pxz),dx2=dFdx(vMonde.y)*vec2(0.,-1.)+(aN.x>aN.z?vec2(dx1.y,0.):vec2(dx1.x,0.)),dy2=dFdy(vMonde.y)*vec2(0.,-1.)+(aN.x>aN.z?vec2(dy1.y,0.):vec2(dy1.x,0.));
      vec3 col=vec3(0.),acc=vec3(0.); float ht=0.,sw=0.; float hs[3]; vec3 cs[3],ns[3];
      for(int k=0;k<3;k++){ int l=k==0?i1:k==1?i2:i3; float w=k==0?w1:k==1?w2:w3; cs[k]=vec3(0.);ns[k]=vec3(0.,1.,0.);hs[k]=0.; if(w<.03*w1)continue; bool ver=l==3; float ec=l==3?.085:l==6?.16:l==5?.30:l==4?.24:.36; vec2 u=(ver?pv:pxz)*ec,ux=(ver?dx2:dx1)*ec,uy=(ver?dy2:dy1)*ec;
        vec4 q=textureGrad(uSolN,vec3(u,float(l)),ux,uy); vec3 a=textureGrad(uSolC,vec3(u,float(l)),ux,uy).rgb; const mat2 ro=mat2(.8,.6,-.6,.8); vec2 v=ro*u*.17+.37; vec3 a2=textureGrad(uSolC,vec3(v,float(l)),ro*ux*.17,ro*uy*.17).rgb; float lo=smoothstep(12.,150.,dist);
        a=mix(a,a2*(.55+.9*dot(a,vec3(.33))/max(dot(a2,vec3(.33)),.02)*.5),.35+.4*lo); vec2 t=(q.xy*2.-1.)*(1.-.65*lo); hs[k]=w*(.35+q.z); cs[k]=a; ns[k]=ver?(aN.x>aN.z?vec3(0.,-t.y,t.x):vec3(t.x,-t.y,0.)):vec3(t.x,0.,-t.y); }
      float mx=max(hs[0],max(hs[1],hs[2]))-.16; for(int k=0;k<3;k++){float w=max(hs[k]-mx,0.);col+=cs[k]*w;acc+=ns[k]*w;sw+=w;} col/=sw;acc/=sw;
      {float t4=(i1==4?w1:0.)+(i2==4?w2:0.)+(i3==4?w3:0.);t4/=w1+w2+w3;float lu=dot(col,vec3(.3,.5,.2));col=mix(col,mix(col,vec3(1.08,.92,.74)*lu,.62)*(.82+.35*n3.r),clamp(t4*1.4,0.,1.));float orn=smoothstep(.95,.45,abs(dr-1.0))*piste;col*=1.-.22*orn;} col*=.74+.56*n1.r*(.6+.8*n2.r);
      // pelouses entretenues des deux quartiers : gazon ras, passes de tondeuse
      {vec2 g1=abs(vXZ-vec2(172.,-552.))-vec2(112.,110.),g2=abs(vXZ-vec2(466.,268.))-vec2(140.,170.);float gz=max(smoothstep(4.,-10.,max(g1.x,g1.y)+(n2.r-.5)*14.),smoothstep(4.,-10.,max(g2.x,g2.y)+(n2.r-.5)*14.))*(1.-foret)*(1.-roc)*(1.-piste)*smoothstep(.5,.75,b.g);if(gz>.01){float ba=smoothstep(-.06,.06,sin((vXZ.x+vXZ.y*.18)*.7854)),lu=dot(col,vec3(.3,.6,.1));vec3 v=mix(vec3(.060,.100,.026),vec3(.082,.124,.036),ba)*(.72+.34*n2.r+.22*n1.g)*(.55+.9*clamp(lu/.10,0.,1.6)*.5);col=mix(col,v,gz*.86);}}
      // routes de visite : enrobé clair, bords ensablés, fissures et reprises
      float vis=piste*step(-480.,vXZ.x)*step(vXZ.x,700.)*step(-905.,vXZ.y)*step(vXZ.y,520.),enr=0.;
      if(vis>.01){vec4 g1=texture2D(uBruit,vXZ*.173+n2.rg*.3),g2=texture(uSolN,vec3(mat2(.8,.6,-.6,.8)*vXZ*.83,6.));float g3=dot(texture(uSolC,vec3(mat2(.6,-.8,.8,.6)*vXZ*1.31,4.)).rgb,vec3(3.2));float bord=dr+(n3.r-.5)*.9+(g1.g-.5)*.35;enr=vis*smoothstep(2.95,2.62,bord);float gr=smoothstep(22.,3.,dist);vec3 e=vec3(.098,.093,.086)*(.80+.42*n2.g)*(.62+.38*g3)*(1.+(g1.b-.5)*.30);e=mix(e,e*vec3(1.28,1.12,.90),smoothstep(1.6,2.7,bord)*.8);
        float rep=smoothstep(.70,.72,texture2D(uBruit,vXZ*.026+.6).r);e*=1.-.30*rep;float fi=abs(texture2D(uBruit,vXZ*.21).g-.5);e*=1.-.62*smoothstep(.010,.002,fi)*smoothstep(45.,8.,dist)*step(.45,n2.r);e*=1.-.16*smoothstep(.55,.15,abs(bord-1.05));
        float fe=smoothstep(.70,.80,g1.r+(n3.b-.5)*.4)*smoothstep(1.4,2.8,bord);e=mix(e,vec3(.12,.075,.035)*(.5+g3),fe*.55);col=mix(col,e,enr);acc=mix(acc,vec3(g2.x*2.-1.,0.,1.-g2.y*2.)*.55*gr,enr);}
      {float cou=texture2D(uBruit,vec2((vXZ.x+vXZ.y)*.0042,vMonde.y*.0007)).g;float ver=smoothstep(.42,.62,cou+(n2.b-.5)*.5+(N0.y-.55)*.7)*roc;col=mix(col,vec3(.040,.072,.020)*(.6+1.1*n3.g),ver*.80);col*=1.-.30*roc*smoothstep(.45,.75,texture2D(uBruit,vec2((vXZ.x-vXZ.y)*.02,vMonde.y*.0016)).r);} float loin=smoothstep(140.,900.,dist);
      // vues lointaines : la canopée et l'herbe prennent leur vraie teinte
      col=mix(col,vec3(.030,.058,.016)*(.75+.7*n2.g+.5*(n3.r-.5)),foret*reste*loin*.88); col=mix(col,mix(vec3(.066,.090,.027),vec3(.138,.124,.050),se)*(.75+.5*n2.r),he*(.25+.45*loin)*(1.-piste));
      float mou=max(uMouille*.75,max(hum*.7,(1.-smoothstep(.15,1.3,alt))*(1.-roc*.4))); mou=max(mou,(1.-smoothstep(.1,1.2,alt-24.2))*step(.5,b.b)*.0); col*=1.-.42*mou; gR=mix(.96,.42,mou*mou*(.5+.5*acc.y)); gR=mix(gR,.88,roc*.6); gAO=mix(1.,.27,foret*(1.-loin)); 
      {float plat=smoothstep(.11,.025,pente),k=max(piste,(1.-foret)*(1.-roc)*hum*.7)*plat*(1.-loin);if(k>.02){float cr=.045*smoothstep(.55,.0,abs(dr-1.05))*piste-(1.-k)*.30;vec2 fl=flaque(vXZ,cr,.24+uMouille*.72);float au=fl.y*k,ea=fl.x*k*smoothstep(150.,70.,dist);col*=1.-.42*au*(1.-mou);gR=mix(gR,.38,au*.7);col=mix(col,col*vec3(.62,.60,.55),ea);gR=mix(gR,.035,ea);acc*=1.-ea;N0=normalize(mix(N0,vec3(0.,1.,0.),ea));if(ea>.02){vec2 ri=rides(vXZ,dist);N0=normalize(N0+vec3(ri.x,0.,ri.y)*ea);}mbRef=ea;}}
      {float lu=dot(col,vec3(.3,.6,.1));col=max(mix(vec3(lu),col,1.04),0.)*vec3(1.05,1.,.94);}
      gN=normalize(N0+acc*(1.35-.5*loin)); diffuseColor.rgb=col;`);
      f = rem(f, '#include <roughnessmap_fragment>', 'float roughnessFactor=gR;'); f = rem(f, '#include <normal_fragment_maps>', 'normal=normalize((viewMatrix*vec4(gN,0.)).xyz);');
      f = rem(f, '#include <aomap_fragment>', 'reflectedLight.indirectDiffuse*=gAO*mix(vec3(1.14,1.06,.62),vec3(1.),gAO); reflectedLight.indirectSpecular*=mix(gAO*gAO*smoothstep(1.,.3,gR),1.,mbRef);'); s.fragmentShader = f;
    }, { MB_LUM: '', MB_OMBRE_LOIN: '(1.-.72*smoothstep(.25,.6,texture2D(uBio,(vMonde.xz+uVersSoleil.xz*9.+4096.)/8192.).r))' });
    this.mesh = new THREE.Mesh(geo, m); this.mesh.frustumCulled = false; this.mesh.receiveShadow = true; this.groupe.add(this.mesh);
    // bornes verticales par nœud
    this.niv = []; let k = TAILLE / FEUILLE; const A = new Float32Array(k * k), B = new Float32Array(k * k), s = FEUILLE / 4, H = ile.H;
    for (let j = 0; j < k; j++) for (let i = 0; i < k; i++) { let a = 1e9, b = -1e9; for (let y = j * s; y <= Math.min((j + 1) * s, 2047); y += 2) for (let x = i * s; x <= Math.min((i + 1) * s, 2047); x += 2) { const h = H[y * 2048 + x]; if (h < a) a = h; if (h > b) b = h; } A[j * k + i] = a - 3; B[j * k + i] = b + 3; }
    this.niv.push([k, A, B]); while (k > 1) { const [K, a, b] = this.niv.at(-1); k >>= 1; const c = new Float32Array(k * k), d = new Float32Array(k * k); for (let j = 0; j < k; j++) for (let i = 0; i < k; i++) { const q = [0, 1, K, K + 1].map(o => (j * 2) * K + i * 2 + o); c[j * k + i] = Math.min(...q.map(o => a[o])); d[j * k + i] = Math.max(...q.map(o => b[o])); } this.niv.push([k, c, d]); }
  }
  maj(cam, frustum) {
    const A = this.inst.array; let n = 0; const boite = new THREE.Box3(), px = cam.position.x, py = cam.position.y, pz = cam.position.z, base = FEUILLE * Q.lod;
    const va = (l, i, j) => {
      const [k, lo, hi] = this.niv[l], t = TAILLE / k, x = -DEMI + i * t, z = -DEMI + j * t, a = lo[j * k + i], b = hi[j * k + i]; if (b < -62) return;
      boite.min.set(x, a, z); boite.max.set(x + t, b, z + t); if (!frustum.intersectsBox(boite)) return;
      const d = Math.hypot(Math.max(x - px, 0, px - x - t), Math.max(a - py, 0, py - b), Math.max(z - pz, 0, pz - z - t)), r = base * 2 ** (l - 1);
      if (l > 0 && d < r) { va(l - 1, i * 2, j * 2); va(l - 1, i * 2 + 1, j * 2); va(l - 1, i * 2, j * 2 + 1); va(l - 1, i * 2 + 1, j * 2 + 1); return; }
      if (n < this.max) { A[n * 4] = x; A[n * 4 + 1] = z; A[n * 4 + 2] = t; A[n * 4 + 3] = base * 2 ** l; n++; }
    };
    va(this.niv.length - 1, 0, 0); this.geo.instanceCount = this.nb = n; this.inst.clearUpdateRanges(); this.inst.addUpdateRange(0, n * 4); this.inst.needsUpdate = true;
  }
}
