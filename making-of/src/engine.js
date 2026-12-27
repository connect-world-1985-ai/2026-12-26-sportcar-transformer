// ---------------------------------------------------------------- engine: one scene, one machine, ten looks
const $ = (s, e = document) => e.querySelector(s), $$ = (s, e = document) => [...e.querySelectorAll(s)];
const clamp = (x, a, b) => Math.min(b, Math.max(a, x)), lerp = (a, b, k) => a + (b - a) * k, ease = k => k * k * (3 - 2 * k), step3 = (a, b, x) => ease(clamp((x - a) / (b - a), 0, 1));
const V3 = THREE.Vector3, Q4 = THREE.Quaternion, qs = new URLSearchParams(location.search);
const LOW = qs.has('low') ? true : qs.has('high') ? false : matchMedia('(pointer:coarse)').matches && Math.min(innerWidth, innerHeight) < 900;
const CALM = matchMedia('(prefers-reduced-motion: reduce)').matches;
const tick = () => new Promise(r => setTimeout(r));

function asset(id) { const e = document.getElementById('a-' + id), s = e.textContent.trim(); e.textContent = ''; if (Uint8Array.fromBase64) return Uint8Array.fromBase64(s); const b = atob(s), n = b.length, u = new Uint8Array(n); for (let i = 0; i < n; i++) u[i] = b.charCodeAt(i); return u; }
const urls = {}; const assetURL = (id, type) => urls[id] ||= URL.createObjectURL(new Blob([asset(id)], { type }));
const gunzip = async u => new Uint8Array(await new Response(new Blob([u]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer());

const D = {};            // decoded film data
async function loadData(say) {
  const m = D.m = JSON.parse(new TextDecoder().decode(asset('meta'))), buf = await gunzip(asset('hero')), B = m.blob, N = D.N = m.n; await say(.25);
  const dec = (k, series, T = Int16Array) => { const b = B[k], n = b.n / 2, len = n / series, o = new T(n); let i = 0; for (let s = 0; s < series; s++) { let a = 0; for (let j = 0; j < len; j++, i++) { const z = buf[b.o + i] | buf[b.o + n + i] << 8; a += (z >>> 1) ^ -(z & 1); o[i] = a; } } return o; };
  const pos = dec('pos', 3), nor = dec('nor', 2), nv = m.nv, np = D.np = m.parts.length; await say(.35);
  const ni = m.ni, bi = B.idx.o, idx = new Uint32Array(ni); { let a = 0; for (let i = 0; i < ni; i++) { const z = buf[bi + i] | buf[bi + ni + i] << 8 | buf[bi + 2 * ni + i] << 16; a += (z >>> 1) ^ -(z & 1); idx[i] = a; } }
  D.ap = dec('ap', np * 3, Int32Array); D.aq = dec('aq', np * 4); D.as = dec('as', np * 3, Int32Array); D.bp = dec('bp', m.bones.length * 3); D.bq = dec('bq', m.bones.length * 4);
  D.hide = (k, f) => buf[B.hide.o + k * (N / 8) + (f >> 3)] >> (7 - (f & 7)) & 1; D.cont = i => buf[B.cont.o + (i >> 3)] >> (7 - (i & 7)) & 1; D.idx = idx; await say(.45);
  const ao = await gunzip(asset('ao')); let tv = 0, ti = 0; for (const p of m.parts) { tv += m.meshes[p[1]][1]; ti += m.meshes[p[1]][3]; }
  const P = new Int16Array(tv * 4), Nn = new Int16Array(tv * 2), A = new Uint8Array(tv * 4), I = new Uint32Array(ti); let v = 0, t = 0; const mo = B.mat.o; D.first = [];
  m.parts.forEach((p, k) => { const [v0, n, i0, c] = m.meshes[p[1]]; D.first.push(v); for (let j = 0; j < n; j++) { const a = v0 + j, b = v + j; P[b * 4] = pos[a]; P[b * 4 + 1] = pos[nv + a]; P[b * 4 + 2] = pos[2 * nv + a]; P[b * 4 + 3] = k; Nn[b * 2] = nor[a]; Nn[b * 2 + 1] = nor[nv + a]; A[b * 4] = buf[mo + a]; A[b * 4 + 1] = ao[b]; A[b * 4 + 2] = ao[tv + b]; } for (let j = 0; j < c; j++) I[t + j] = idx[i0 + j] + v; v += n; t += c; });
  D.P = P; D.Nn = Nn; D.A = A; D.I = I; D.tv = tv; D.tris = ti / 3; await say(.6);
  D.parts = m.parts.map(([name, mesh, kind, bone, t0, t1], i) => { const b = m.meshes[mesh].slice(4), c = [0, 1, 2].map(k => (b[k] + b[k + 3]) / 2), h = [0, 1, 2].map(k => Math.max(.004, (b[k + 3] - b[k]) / 2)); return { i, name, mesh, kind, bone, t0, t1, c, h, vol: 8 * h[0] * h[1] * h[2], R: Math.hypot(...h) }; });
  D.bones = m.bones.map(([name, parent]) => ({ name, parent })); D.bi = Object.fromEntries(D.bones.map((b, i) => [b.name, i])); D.parts.forEach(p => p.b = D.bi[p.bone] ?? -1); D.matNames = Object.keys(m.mats);
}

// ---------------------------------------------------------------- the picture
const E = { F: 118, explode: 0, linear: false, pose: null, dirty: true, hl: null, camMode: 0, camK: 0, shift: [0, 0], quality: 1 };
const S = {              // everything that can change between chapters, eased every frame
  paper: 1, city: 0, grid: 0, env: 0, envI: 1, key: 2.5, rimL: 0, rimR: 0, bloom: .2, edge: 0, refl: 0, wet: 0, exp: 1, grade: 0, vig: .3, own: 1, rain: 0, mist: 0, spark: 0, stomp: 1, wire: 0, bones: 0, path: 0, camp: 0, ao: 1, bg: [.2, .2, .22], floor: [.2, .2, .22], clay: [.62, .56, .50], keyC: [1, .96, .9], keyAz: 40, keyEl: 48
};
let S0 = {}, S1 = {}, sk = 1;
function build() {
  const cv = $('#gl'); let r;
  r = E.r = new THREE.WebGLRenderer({ canvas: cv, antialias: false, powerPreference: 'high-performance', preserveDrawingBuffer: qs.has('test') }); r.autoClear = false; r.toneMapping = THREE.NoToneMapping; r.info.autoReset = false;
  const cam = E.cam = new THREE.PerspectiveCamera(35, 1, .05, 1000); cam.up.set(0, 0, 1);
  const np = D.np; E.poseData = new Float32Array(np * 16); const pt = E.poseTex = new THREE.DataTexture(E.poseData, np, 4, THREE.RGBAFormat, THREE.FloatType); pt.needsUpdate = true;
  E.matData = new Float32Array(32 * 3 * 4); E.matTex = new THREE.DataTexture(E.matData, 32, 3, THREE.RGBAFormat, THREE.FloatType); setMaterials();
  const shSize = LOW ? 1024 : 2048, sh = E.sh = new THREE.WebGLRenderTarget(shSize, shSize, { depthTexture: new THREE.DepthTexture(shSize, shSize, THREE.UnsignedIntType) }); sh.depthTexture.minFilter = sh.depthTexture.magFilter = THREE.NearestFilter; E.shCam = new THREE.OrthographicCamera(-1, 1, 1, -1, .1, 60); E.shCam.up.set(0, 0, 1);
  const U = E.U = { uPose: { value: pt }, uMat: { value: E.matTex }, uShT: { value: sh.depthTexture }, uShM: { value: new THREE.Matrix4() }, uShOn: { value: 1 }, uShR: { value: 1 }, uAo: { value: new THREE.Vector2() }, uClay: { value: new THREE.Color() }, uGain: { value: new THREE.Vector4(1, 1, 1, 1) }, uEnvB: { value: null }, uEnvMix: { value: 0 }, uEnvI: { value: 1 }, uSplit: { value: -1 }, uIso: { value: -1 }, uT: { value: 0 }, uF: { value: 1 }, uResH: { value: new THREE.Vector2(1, 1) }, uSplitX: { value: 0 } };
  // ---- machine geometry
  const g = E.geo = new THREE.BufferGeometry(); g.setAttribute('aP', new THREE.BufferAttribute(D.P, 4)); g.setAttribute('aN', new THREE.BufferAttribute(D.Nn, 2)); g.setAttribute('aM', new THREE.BufferAttribute(D.A, 4)); g.setIndex(new THREE.BufferAttribute(D.I, 1));
  const box = new THREE.BoxGeometry(2, 2, 2), bg = E.boxGeo = new THREE.InstancedBufferGeometry(); bg.setAttribute('bP', box.attributes.position); bg.setAttribute('bN', box.attributes.normal); bg.setIndex(box.index);
  const bl = D.parts.filter(p => (p.kind === 'car' || p.kind === 'robot') && p.vol > 2e-5), iC = new Float32Array(bl.length * 4), iH = new Float32Array(bl.length * 3); bl.forEach((p, k) => { iC.set([...p.c, p.i], k * 4); iH.set(p.h, k * 3); }); bg.setAttribute('iC', new THREE.InstancedBufferAttribute(iC, 4)); bg.setAttribute('iH', new THREE.InstancedBufferAttribute(iH, 3)); bg.instanceCount = bl.length; D.boxes = bl.length;
  const sm = (v, f, u = {}, o = {}) => new THREE.ShaderMaterial({ vertexShader: v, fragmentShader: f, uniforms: { ...U, ...u }, side: THREE.DoubleSide, ...o }); E.sm = sm;
  const rep = (s, a, b) => { if (!s.includes(a)) throw Error('shader text not found: ' + a); return s.replaceAll(a, b); };
  function solid(boxy, mirror) {
    const u = { uWipe: { value: new V3() }, uInk: { value: 0 }, uPaint: { value: 0 } };
    const m = new THREE.MeshPhysicalMaterial({ clearcoat: 1, side: THREE.DoubleSide }); m.u = u; m.defines = { ...m.defines, ...(boxy && { BOX: 1 }), ...(mirror && { MIRROR: 1 }), SHN: LOW ? 6 : 10 }; m.customProgramCacheKey = () => 'h' + boxy + mirror;
    m.envMap = E.envA; m.onBeforeCompile = s => {
      Object.assign(s.uniforms, U, u); let v = s.vertexShader, f = s.fragmentShader;
      v = rep(v, '#include <common>', `#include <common>\n${G.pose}\nvarying vec3 vW,vL; varying vec2 vAo; flat varying vec4 vId;`);
      v = rep(v, '#include <beginnormal_vertex>', `vec3 hp,hn,hl; float hh=heroT(hp,hn,hl); vW=hp; vL=hl;
        #ifdef BOX
        vId=vec4(fract(PART*.61803),-1.,hh,0.); vAo=vec2(1.);
        #else
        vId=vec4(fract(PART*.61803),aM.x,hh,0.); vAo=aM.yz/255.;
        #endif
        #ifdef MIRROR
        hp.z*=-1.; hn=vec3(-hn.xy,hn.z);
        #endif
        vec3 objectNormal=hn;`);
      v = rep(v, '#include <begin_vertex>', 'vec3 transformed=hp;');
      f = rep(f, '#include <common>', `${mirror ? '' : G.info}#include <common>\nvarying vec3 vW,vL; varying vec2 vAo; flat varying vec4 vId; uniform highp sampler2D uMat; uniform float uInk,uPaint,uSplit,uIso,uSplitX,uEnvMix,uEnvI; uniform vec2 uAo; uniform vec3 uClay; uniform vec4 uGain; uniform samplerCube uEnvB; vec3 zup(vec3 d){return vec3(d.x,d.z,-d.y);} float hero_sh=1.,hero_ao=1.,hero_coat=0.,hero_cr=.03;\n${G.noise}${G.shadow}${G.wipe}`);
      f = rep(f, '#include <clipping_planes_fragment>', `float ws=1.; if(uWipe.z>.5){ws=wipeSide(vW);if(ws<0.)discard;}
        #ifdef MIRROR
        if(vW.z<.0)discard;
        #endif`);
      f = rep(f, '#include <color_fragment>', `
        int mi=int(max(vId.y,0.)+.5); vec4 m0=texelFetch(uMat,ivec2(mi,0),0),m1=texelFetch(uMat,ivec2(mi,1),0),m2=texelFetch(uMat,ivec2(mi,2),0);
        float pk=uPaint; if(uIso>=0.&&abs(m1.w-uIso)>.5)pk=0.; if(uSplit>=0.&&gl_FragCoord.x>uSplitX)pk=0.; if(vId.y<-.5)pk=0.;
        vec3 clay=uClay*(.93+.14*vId.x); clay=mix(clay,vec3(.40,.006,.002),vId.z); if(vId.z<0.)clay=uClay*(1.+vId.z*.5);
        diffuseColor.rgb=mix(clay,mix(m0.rgb,vec3(.8,.02,.01),max(vId.z,0.)*.35),pk);
        hero_coat=m1.y*pk; hero_cr=mix(.3,m1.z,pk); hero_sh=shadowAt(vW,.0022,.006); hero_ao=pow(clamp(mix(vAo.x,vAo.y,uAo.x),0.,1.),.62); hero_ao=mix(1.,hero_ao,uAo.y);
        float gr=n3(vL*9.)-.5;`);
      f = rep(f, '#include <roughnessmap_fragment>', 'float roughnessFactor=mix(.78,clamp(m1.x+gr*.16*step(.5,m0.a),.04,1.),pk);'); f = rep(f, '#include <metalnessmap_fragment>', 'float metalnessFactor=mix(0.,m0.a,pk);');
      f = rep(f, '#include <emissivemap_fragment>', `{float gk=m2.a<.5?0.:m2.a<1.5?uGain.x:m2.a<2.5?uGain.y:m2.a<3.5?uGain.z:uGain.w; totalEmissiveRadiance=m2.rgb*gk*pk+vec3(1.,.12,.05)*max(vId.z,0.)*.05*(1.-uInk); if(uWipe.z>.5)totalEmissiveRadiance+=vec3(1.,.16,.05)*3.*exp(-ws*26.)*(1.-uInk);}`);
      f = rep(f, '#include <lights_physical_fragment>', THREE.ShaderChunk.lights_physical_fragment.replace('material.clearcoat = clearcoat;', 'material.clearcoat = hero_coat;').replace('material.clearcoatRoughness = clearcoatRoughness;', 'material.clearcoatRoughness = hero_cr;'));
      const lb = THREE.ShaderChunk.lights_fragment_begin, key = 'getDirectionalLightInfo( directionalLight, directLight );'; f = rep(f, '#include <lights_fragment_begin>', rep(lb, key, key + '\n#if UNROLLED_LOOP_INDEX == 0\n directLight.color*=hero_sh;\n#else\n directLight.color*=mix(.35,1.,hero_ao);\n#endif\n'));
      f = rep(f, '#include <aomap_fragment>', `reflectedLight.indirectDiffuse*=hero_ao; reflectedLight.indirectSpecular*=mix(.06,1.,hero_ao); 
        #ifdef USE_CLEARCOAT
        clearcoatSpecularIndirect*=mix(.10,1.,hero_ao);
        #endif`);
      let ep = THREE.ShaderChunk.envmap_physical_pars_fragment.replace(/textureLod\( envMap, envMapRotation \* (\w+), ([^;]+) \);/g, (_, d, l) => `mix(textureLod(envMap,envMapRotation*zup(${d}),${l}),textureLod(uEnvB,envMapRotation*zup(${d}),${l}),uEnvMix);`).replaceAll('envMapIntensity', 'uEnvI'); if (!ep.includes('uEnvB')) throw Error('environment text not found');
      f = rep(f, '#include <envmap_physical_pars_fragment>', ep);
      f = rep(f, '#include <dithering_fragment>', mirror ? '' : 'gInfo=vec4(normal.xy*.5+.5,vViewPosition.z,floor(vId.x*14.+1.)+uInk*32.);'); s.vertexShader = v; s.fragmentShader = f;
    }; return m;
  }
  // ---- light from the studio and from the film street
  const quad = E.quad = new THREE.Mesh(new THREE.BufferGeometry()); quad.geometry.setAttribute('position', new THREE.Float32BufferAttribute([-1, -1, 0, 3, -1, 0, -1, 3, 0], 3)); quad.frustumCulled = false; const qScene = E.qScene = new THREE.Scene(); qScene.add(quad); E.qCam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);
  E.pass = (mat, to) => { quad.material = mat; r.setRenderTarget(to); r.render(qScene, E.qCam); }; E.fsm = (f, u) => new THREE.ShaderMaterial({ vertexShader: G.fs, fragmentShader: f, uniforms: u, depthTest: false, depthWrite: false });
  const HF = { type: THREE.HalfFloatType, depthBuffer: false }, pm = new THREE.PMREMGenerator(r), envs = [0, 1].map(k => { const t = new THREE.WebGLRenderTarget(1024, 512, HF); t.texture.mapping = THREE.EquirectangularReflectionMapping; E.pass(E.fsm(G.equi, { uPano: { value: E.panoTex }, uKind: { value: k } }), t); const o = pm.fromEquirectangular(t.texture); r.setRenderTarget(null); t.dispose(); return o.texture; }); E.envA = envs[0]; U.uEnvB.value = envs[1];
  // ---- the three ways to show the machine, twice (old look and new look during a change)
  const sc = E.sc = new THREE.Scene(); E.slots = [0, 1].map(k => {
    const a = new THREE.Mesh(g, solid(false, false)), b = new THREE.Mesh(bg, solid(true, false)), xu = { uWipe: { value: new V3() } }, x = new THREE.Mesh(g, sm(G.xrayV, G.xrayF, xu, { blending: THREE.AdditiveBlending, depthWrite: false, depthTest: false, transparent: true })); x.material.u = xu; const s = { solid: a, box: b, xray: x }; for (const o of Object.values(s)) { o.frustumCulled = false; o.visible = false; sc.add(o); } return s;
  });
  const mi = E.mirror = new THREE.Mesh(g, solid(false, true)), mb = E.mirrorBox = new THREE.Mesh(bg, solid(true, true)); E.msc = new THREE.Scene(); mi.frustumCulled = mb.frustumCulled = false; E.msc.add(mi, mb);
  const L = E.L = [0, 1, 2].map(() => new THREE.DirectionalLight(0xffffff, 1)), L2 = E.L2 = L.map(l => l.clone()); L.forEach(l => sc.add(l, l.target)); L2.forEach(l => E.msc.add(l, l.target));
  const depth = sm(G.depthV, G.depthF), depthB = sm(G.depthV, G.depthF, {}, { defines: { BOX: 1 } }); E.dsc = new THREE.Scene(); E.dA = new THREE.Mesh(g, depth); E.dB = new THREE.Mesh(bg, depthB); E.dA.frustumCulled = E.dB.frustumCulled = false; E.dsc.add(E.dA, E.dB);
  E.pickT = new THREE.WebGLRenderTarget(1, 1); E.psc = new THREE.Scene(); const pk = new THREE.Mesh(g, sm(G.pickV, G.pickF)); pk.frustumCulled = false; E.psc.add(pk);
  E.room = E.fsm(G.room, { ...U, uIVP: { value: new THREE.Matrix4() }, uCam: { value: new V3() }, uPaper: { value: 0 }, uCity: { value: 0 }, uGrid: { value: 0 }, uRefl: { value: 0 }, uWet: { value: 0 }, uStomp: { value: 1 }, uBg: { value: new THREE.Color() }, uFloor: { value: new THREE.Color() }, uBlob: { value: new THREE.Vector4(0, 0, 1, 1) }, uImp: { value: new THREE.Vector4() }, uRes: { value: new THREE.Vector2() }, uPano: { value: E.panoTex }, uMirrorT: { value: null } });
  const wr = boneAt(D.bi.wrist_R, 195), an = boneAt(D.bi.ankle_L, 337); E.room.uniforms.uImp.value.set(wr.x, wr.y, an.x + .25, an.y);
  // ---- skeleton
  const oct = new THREE.BufferGeometry(), w = .5, k = .16, op = [[0, 0, 0], [w, w, k], [-w, w, k], [-w, -w, k], [w, -w, k], [0, 0, 1]], ot = [[0, 2, 1], [0, 3, 2], [0, 4, 3], [0, 1, 4], [5, 1, 2], [5, 2, 3], [5, 3, 4], [5, 4, 1]], pos = []; ot.forEach(t => t.forEach(i => pos.push(...op[i]))); oct.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); oct.computeVertexNormals();
  const nb = D.bones.length, mk = (geo, n) => { const q = new THREE.InstancedBufferGeometry(); q.setAttribute('position', geo.attributes.position); q.setAttribute('normal', geo.attributes.normal); if (geo.index) q.setIndex(geo.index); for (const [a, c] of [['iA', 3], ['iB', 3], ['iK', 4]]) { const t = new THREE.InstancedBufferAttribute(new Float32Array(n * c), c); t.setUsage(THREE.DynamicDrawUsage); q.setAttribute(a, t); } q.instanceCount = n; return q; }; E.boneU = { uFade: { value: 1 } };
  E.boneG = mk(oct, nb); E.jointG = mk(new THREE.SphereGeometry(1, 14, 10), nb); E.boneM = [E.boneG, E.jointG].map(q => { const o = new THREE.Mesh(q, sm(G.boneV, G.boneF, E.boneU)); o.frustumCulled = false; sc.add(o); return o; });
  // ---- lines: camera path, part paths, viewfinder
  E.fat = (n, col, wd, mode = 0) => { const q = new THREE.InstancedBufferGeometry(); q.setAttribute('position', new THREE.Float32BufferAttribute([-1, 0, 0, 1, 0, 0, 1, 1, 0, -1, 1, 0], 3)); q.setIndex([0, 1, 2, 0, 2, 3]); const A = new THREE.InstancedBufferAttribute(new Float32Array(n * 3), 3), B = new THREE.InstancedBufferAttribute(new Float32Array(n * 3), 3), T = new THREE.InstancedBufferAttribute(new Float32Array(n), 1); q.setAttribute('iA', A); q.setAttribute('iB', B); q.setAttribute('iT', T); q.instanceCount = n; const o = new THREE.Mesh(q, sm(G.fatV, G.fatF, { uCol: { value: new THREE.Color(...col) }, uW: { value: wd }, uA: { value: 0 }, uMode: { value: mode }, uRes: E.room.uniforms.uRes }, { transparent: true, blending: THREE.AdditiveBlending, depthWrite: false })); o.frustumCulled = false; o.renderOrder = 5; sc.add(o); return { o, A, B, T, u: o.material.uniforms, seg(i, a, b, t = 0) { A.setXYZ(i, ...a); B.setXYZ(i, ...b); T.setX(i, t); }, done() { A.needsUpdate = B.needsUpdate = T.needsUpdate = true; } }; };
  const cp = f => { const c = D.m.cam.p[f], p = D.m.path[f]; return [c[0] - p[0], c[1] - p[1], c[2]]; }; E.filmPos = cp; E.camLine = E.fat(239, [1, .10, .05], 1.6, 0); for (let i = 0; i < 239; i++) E.camLine.seg(i, cp(i * 2), cp(i * 2 + 2), i * 2); E.camLine.done(); E.view = E.fat(12, [1, .55, .12], 1.3, 0);
  const big = D.parts.filter(p => p.kind === 'car'), segs = []; for (const p of big) { let a = null; const f0 = Math.max(100, p.t0 - 2), f1 = p.t1 + 4; for (let f = Math.floor(f0); f <= f1; f += 2) { const c = centreAt(p, f - 1); if (a) segs.push([a, c, f]); a = c; } } E.paths = E.fat(segs.length, [1, .16, .06], 1.5, 1); segs.forEach((s, i) => E.paths.seg(i, ...s)); E.paths.done(); E.paths.o.material.depthTest = false;
  // ---- weather, sparks, steam
  let seed = 7; const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647, gs = () => Math.sqrt(-2 * Math.log(rnd() + 1e-9)) * Math.cos(6.2832 * rnd()); const strip = [-1, 0, 0, 1, 0, 0, 1, 1, 0, -1, 1, 0];
  const inst = (posA, n, at) => { const q = new THREE.InstancedBufferGeometry(); q.setAttribute('position', new THREE.Float32BufferAttribute(posA, 3)); q.setIndex([0, 1, 2, 0, 2, 3]); for (const [k, c, a] of at) q.setAttribute(k, new THREE.InstancedBufferAttribute(new Float32Array(a), c)); q.instanceCount = n; return q; }, add = (q, m) => { const o = new THREE.Mesh(q, m); o.frustumCulled = false; o.visible = false; sc.add(o); return o; }, addM = (v, f, u) => sm(v, f, u, { transparent: true, blending: THREE.AdditiveBlending, depthWrite: false });
  const nR = LOW ? 1100 : 3200; E.rain = add(inst(strip, nR, [['iR', 4, Array.from({ length: nR * 4 }, rnd)]]), addM(G.rainV, G.rainF, { uA: { value: 1 }, uC: { value: new V3() } }));
  const sp = [[], [], []]; let ns = 0; const spark = (f, p, v, life, size, kind) => { sp[0].push(...p, f); sp[1].push(...v, life); sp[2].push(size, kind); ns++; };
  for (const p of D.parts) if (p.t1 > 0 && p.kind !== 'rod' && !/^f\d/.test(p.bone)) { const c = centreAt(p, Math.min(479, Math.round(p.t1) - 1)), z = clamp(p.R, .1, 1), d = [gs(), gs(), gs()], l = Math.hypot(...d), n = LOW ? 2 + 4 * z : 4 + 12 * z; for (let i = 0; i < n; i++) spark(p.t1 - 3 + rnd() * 3, c.map(x => x + gs() * .08), d.map((x, k) => x / l * (1 + rnd() * 3) + gs() * 1.5 + (k === 2 ? 1.2 : 0)), 8 + rnd() * 14, .006 + rnd() * .006, 0); }
  for (let f = 112; f < 262; f += 2) if (rnd() < .6) { const c = boneAt(D.bi[['chest', 'pelvis', 'knee_L', 'knee_R'][Math.floor(rnd() * 4)]], f - 1), d = [gs(), gs(), gs()]; for (let i = 0; i < 8; i++) spark(f + rnd() * 2, [c.x + gs() * .2, c.y + gs() * .2, Math.max(.4, c.z)], d.map(x => x * 1.6 + gs()), 6 + rnd() * 11, .005 + rnd() * .005, 0); }
  for (const [f, c, n, v, R] of [[196, wr, 420, 3.8, .35], [338, { x: an.x + .25, y: an.y }, LOW ? 700 : 1500, 5.6, .65]]) { for (let i = 0; i < n; i++) { const a = rnd() * 6.2832, u = rnd() ** .6, h = .35 + rnd() * .9; spark(f - .5 + rnd() * 2, [c.x + Math.cos(a) * R * 1.2, c.y + Math.sin(a) * R * .8, .04], [Math.cos(a) * v * u, Math.sin(a) * v * u, v * h * (1.15 - .55 * u)], 34, .008 + .018 * rnd() ** 2.5, 1); } for (let i = 0; i < n / 9; i++) { const a = rnd() * 6.2832, q = 2 + rnd() * 4; spark(f + rnd(), [c.x, c.y, .06], [Math.cos(a) * q, Math.sin(a) * q, q * (.3 + rnd())], 10 + rnd() * 14, .009, 0); } }
  D.sparks = ns; E.spark = add(inst(strip, ns, [['iP', 4, sp[0]], ['iV', 4, sp[1]], ['iS', 2, sp[2]]]), addM(G.sparkV, G.sparkF, { uA: { value: 1 } }));
  const nM = LOW ? 16 : 40; { const a = [], c = []; for (let i = 0; i < nM; i++) { a.push(rnd() * 6.2832, 1 + rnd() * 3.4, .5 + rnd(), rnd()); const w = rnd(); c.push(...(w < .4 ? [.95, .30, .55] : w < .7 ? [.25, .55, 1] : [.7, .75, .85])); } E.mist = add(inst([-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0], nM, [['iR', 4, a], ['iC', 3, c]]), addM(G.mistV, G.mistF, { uA: { value: 1 }, uH: { value: 2.2 } })); }
  E.final = E.fsm(G.final, { uC: { value: null }, uI: { value: null }, uB: { value: null }, uRes: { value: new THREE.Vector2() }, uDpr: { value: 1 }, uBloom: { value: 0 }, uExp: { value: 1 }, uGrade: { value: 0 }, uEdge: { value: 0 }, uBoil: { value: 0 }, uVig: { value: 0 }, uT: { value: 0 }, uSplit: { value: 0 }, uPaperCol: { value: new V3(.935, .915, .865) } });
  E.dn = E.fsm(G.down, { uS: { value: null }, uP: { value: new THREE.Vector2() }, uThr: { value: 0 } }); E.up = E.fsm(G.up, { uS: { value: null }, uP: { value: new THREE.Vector2() }, uK: { value: 1 } }); E.up.blending = THREE.AdditiveBlending; E.up.transparent = true;
  E.main = targets(1, 1); resize(); addEventListener('resize', resize);
}
function targets(w, h, tiny) {
  const HF = { type: THREE.HalfFloatType, depthBuffer: false }, t = { w, h, main: new THREE.WebGLRenderTarget(w, h, { count: 2, type: THREE.HalfFloatType, samples: LOW ? 2 : 4 }), mir: new THREE.WebGLRenderTarget(Math.max(1, w >> 1), Math.max(1, h >> 1), { type: THREE.HalfFloatType }), mips: [] }; const i = t.main.textures[1]; i.minFilter = i.magFilter = THREE.NearestFilter;
  for (let k = 1; k <= (tiny ? 0 : 5); k++) t.mips.push(new THREE.WebGLRenderTarget(Math.max(1, w >> k), Math.max(1, h >> k), HF)); return t;
}
const freeT = t => { t.main.dispose(); t.mir.dispose(); t.mips.forEach(m => m.dispose()); };
function resize() { const W = innerWidth, H = innerHeight, cap = LOW ? 1.6 : 2, px = Math.min(devicePixelRatio || 1, cap) * E.quality, lim = Math.min(1, 3840 / (Math.max(W, H) * px)); E.dpr = px * lim; const w = Math.max(2, Math.round(W * E.dpr)), h = Math.max(2, Math.round(H * E.dpr)); E.r.setPixelRatio(1); E.r.setSize(w, h, false); if (E.main.w !== w || E.main.h !== h) { freeT(E.main); E.main = targets(w, h); } E.W = W; E.H = H; E.dirty = true; E.onresize?.(); }

// ---------------------------------------------------------------- materials table
const PAINTS = { red: [[.29, .0015, .012], [.10, .003, .005]], blue: [[.006, .045, .34], [.003, .014, .11]], green: [[.004, .15, .06], [.003, .05, .025]], yellow: [[.55, .26, .004], [.20, .08, .004]], white: [[.62, .63, .65], [.22, .23, .25]], black: [[.012, .012, .014], [.006, .006, .007]] };
const FAMILY = { red: 0, red2: 0, carbon: 1, black: 2, dark: 2, glass: 3, rubber: 4, steel: 5, gun: 5, silver: 5, chrome: 6, brass: 7, rim: 6, caliper: 7, led: 8, tail: 8, eye: 8, core: 8, ember: 8 }, GAIN = { led: 1, tail: 1, ember: 1, core: 2, eye: 3 };
function setMaterials(paint = 'red') { D.matNames.forEach((n, i) => { const m = D.m.mats[n], c = n === 'red' ? PAINTS[paint][0] : n === 'red2' ? PAINTS[paint][1] : m.c, a = E.matData; a.set([...c, m.m], i * 4); a.set([m.r, m.k, m.kr, FAMILY[n] ?? 2], (32 + i) * 4); a.set([...m.e.map(x => x * (n === 'eye' ? .55 : n === 'core' ? .5 : .28)), GAIN[n] || 0], (64 + i) * 4); }); E.matTex.needsUpdate = true; E.dirty = true; }

// ---------------------------------------------------------------- movement
const N480 = 480, _q = new Q4(), _q2 = new Q4(), _v = new V3(), _v2 = new V3();
function boneAt(b, f) { const n = D.N, o = b * 3 * n, i = clamp(Math.floor(f), 0, n - 1), j = Math.min(n - 1, i + 1), a = clamp(f - i, 0, 1), P = D.bp, g = k => lerp(P[o + k * n + i], P[o + k * n + j], a) / 1000; return new V3(g(0), g(1), g(2)); }
function sample(k, f, out) { // part k at frame f (from 0)
  const n = D.N, i = clamp(Math.floor(f), 0, n - 1), j = Math.min(n - 1, i + 1), a = clamp(f - i, 0, 1), o3 = k * 3 * n, o4 = k * 4 * n, P = D.ap, Q = D.aq, C = D.as; for (let c = 0; c < 3; c++) { out[c] = lerp(P[o3 + c * n + i], P[o3 + c * n + j], a) / 1000; out[8 + c] = lerp(C[o3 + c * n + i], C[o3 + c * n + j], a) / 8000; }
  let d = 0; for (let c = 0; c < 4; c++) d += Q[o4 + c * n + i] * Q[o4 + c * n + j]; const s = d < 0 ? -1 : 1; let l = 0; const q = [0, 0, 0, 0]; for (let c = 0; c < 4; c++) { q[c] = lerp(Q[o4 + c * n + i], s * Q[o4 + c * n + j], a); l += q[c] * q[c]; } l = 1 / Math.sqrt(l || 1); out[4] = q[1] * l; out[5] = q[2] * l; out[6] = q[3] * l; out[7] = q[0] * l; out[3] = D.hide(k, Math.round(f)) ? 0 : 1; return out;
}
const _a = new Float32Array(12), _b = new Float32Array(12);
function centreAt(p, f) { sample(p.i, f, _a); _v.set(p.c[0] * _a[8], p.c[1] * _a[9], p.c[2] * _a[10]).applyQuaternion(_q.set(_a[4], _a[5], _a[6], _a[7])); return [_v.x + _a[0], _v.y + _a[1], _v.z + _a[2]]; }
function applyPose() {
  const f = clamp(E.F, 1, 480) - 1, T = E.poseData, np = D.np, bend = E.bend; let lo = [9, 9, 9], hi = [-9, -9, -9]; E.centres ||= D.parts.map(() => new V3());
  const Db = bend && skeletonBend(f); for (let k = 0; k < np; k++) {
    const p = D.parts[k]; let a = sample(k, f, _a); if (E.linear && p.t1 > p.t0 && f + 1 > p.t0 && f + 1 < p.t1) { const s = sample(k, p.t0 - 1, _a), e = sample(k, p.t1 - 1, _b), m = (f + 1 - p.t0) / (p.t1 - p.t0); let d = 0; for (let c = 4; c < 8; c++) d += s[c] * e[c]; const g = d < 0 ? -1 : 1; let l = 0; for (let c = 0; c < 12; c++) { if (c === 3) continue; s[c] = lerp(s[c], (c > 3 && c < 8 ? g : 1) * e[c], m); if (c > 3 && c < 8) l += s[c] * s[c]; } l = 1 / Math.sqrt(l); for (let c = 4; c < 8; c++) s[c] *= l; a = s; }
    if (Db && p.b >= 0) { const { q, t } = Db[p.b]; _v.set(a[0], a[1], a[2]).applyQuaternion(q).add(t); a[0] = _v.x; a[1] = _v.y; a[2] = _v.z; _q.set(a[4], a[5], a[6], a[7]).premultiply(q); a[4] = _q.x; a[5] = _q.y; a[6] = _q.z; a[7] = _q.w; } if (p.kind === 'rod' && (Db || E.explode > .02)) a[3] = 0;
    const c = E.centres[k].set(p.c[0] * a[8], p.c[1] * a[9], p.c[2] * a[10]).applyQuaternion(_q.set(a[4], a[5], a[6], a[7])).add(_v.set(a[0], a[1], a[2])); if (a[3] > .5 && p.kind !== 'rod') for (let x = 0; x < 3; x++) { const w = c.getComponent(x), r = Math.min(p.R * a[8], .8); lo[x] = Math.min(lo[x], w - r); hi[x] = Math.max(hi[x], w + r); }
    T.set(a.subarray(0, 4), k * 4); T.set(a.subarray(4, 8), (np + k) * 4); T.set(a.subarray(8, 11), (2 * np + k) * 4); T[(2 * np + k) * 4 + 3] = 1;
  }
  const mid = E.mid = new V3((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, (lo[2] + hi[2]) / 2), x = E.explode; E.lo = lo; E.hi = hi; const joints = E.joints = D.bones.map((_, b) => { const j = boneAt(b, f); return Db ? j.applyQuaternion(Db[b].q).add(Db[b].t) : j; });
  for (let k = 0; k < np; k++) { const o = (3 * np + k) * 4, c = E.centres[k], p = D.parts[k]; let ox = 0, oy = 0, oz = 0; if (x > 0) { const h = hi[2]; ox = (c.x - mid.x) * 1.15 * x; oy = (c.y - mid.y) * 1.0 * x; oz = (c.z - h * .30) * .62 * x; if (p.b >= 0 && h > 3) { const j = joints[p.b]; _v.copy(c).sub(j); const l = _v.length() || 1, m = x * .55 / Math.max(.6, l); ox += _v.x * m; oy += _v.y * m; oz += _v.z * m * .5; } oz = Math.max(oz, .12 - c.z); c.x += ox; c.y += oy; c.z += oz; } T[o] = ox; T[o + 1] = oy; T[o + 2] = oz; T[o + 3] = E.hl ? E.hl(p, f + 1) : 0; }
  const R = E.R = Math.hypot(hi[0] - lo[0], hi[1] - lo[1], hi[2] - lo[2]) / 2 * (1 + x * .9) + .2; E.poseTex.needsUpdate = true; E.shDirty = true; E.U.uAo.value.set(step3(130, 300, f + 1), S.ao * (1 - Math.min(1, x * 2.2)) * (E.bend ? .6 : 1)); E.U.uF.value = f + 1; poseBones();
}
function skeletonBend(f) { const J = D.bones.map((_, b) => boneAt(b, f)), out = []; D.bones.forEach((b, i) => { const P = b.parent >= 0 ? out[b.parent] : { q: new Q4(), t: new V3() }, own = E.bend[b.name === 'pauld_L' ? D.bi.shoulder_L : b.name === 'pauld_R' ? D.bi.shoulder_R : i], q = P.q.clone(), t = P.t.clone(); if (own) { const j = J[i].clone().applyQuaternion(P.q).add(P.t); q.premultiply(own); t.sub(j).applyQuaternion(own).add(j); } out.push({ q, t }); }); return out; }
const CHILD = { pelvis: 'waist', waist: 'chest', chest: 'neck', neck: 'head' };
function poseBones() {
  const J = E.joints, a = E.boneG.attributes, b = E.jointG.attributes; D.bones.forEach((bn, i) => { let e = null; const kid = CHILD[bn.name] ? D.bi[CHILD[bn.name]] : D.bones.findIndex((c, k) => c.parent === i && !/^(ta|f[13])/.test(c.name)); if (kid >= 0) e = J[kid].clone(); else { const p = bn.parent >= 0 ? J[bn.parent] : J[i]; _v.copy(J[i]).sub(p); const l = _v.length() || 1, w = bn.name === 'head' ? .75 : /^ankle/.test(bn.name) ? .5 : .16; e = bn.name === 'head' ? J[i].clone().add(_v.set(0, 0, w)) : /^ankle/.test(bn.name) ? J[i].clone().add(_v.set(.55, 0, -.25)) : J[i].clone().add(_v.multiplyScalar(w / l)); }
    const L = e.distanceTo(J[i]), th = clamp(L * .24, .035, .30), h = E.boneHl === i ? 1 : 0, hide = /^pauld/.test(bn.name); a.iA.setXYZ(i, ...J[i]); a.iB.setXYZ(i, ...e); a.iK.setXYZW(i, hide ? 0 : th, 0, h, 0); b.iA.setXYZ(i, ...J[i]); b.iB.setXYZ(i, ...J[i]); b.iK.setXYZW(i, hide ? 0 : clamp(L * .10, .026, .11), 1, h, 0); }); for (const q of [a, b]) q.iA.needsUpdate = q.iB.needsUpdate = q.iK.needsUpdate = true;
}

// ---------------------------------------------------------------- camera
const C = { az: 35, el: 12, dist: 9, t: new V3(0, 0, .8), fov: 32 }, Cw = { az: 35, el: 12, dist: 9, t: new V3(0, 0, .8), fov: 32 }; // now, wanted
function filmCam(f, out) { const c = D.m.cam, i = clamp(Math.floor(f), 0, 479), j = Math.min(479, i + 1), a = f - i, p = E.filmPos(i), p2 = E.filmPos(j), q = c.q[i], r = c.q[j]; out.p.set(lerp(p[0], p2[0], a), lerp(p[1], p2[1], a), lerp(p[2], p2[2], a)); _q.set(q[1], q[2], q[3], q[0]); _q2.set(r[1], r[2], r[3], r[0]); out.q.copy(_q).slerp(_q2, a); const ln = lerp(c.lens[i], c.lens[j], a), as = E.W / E.H; out.fov = 2 * Math.atan(18 / ln / (as > 1.7778 ? 1.7778 : Math.max(as, 1.15))) * 180 / Math.PI; return out; }
const camF = { p: new V3(), q: new Q4(), fov: 30 }, _m = new THREE.Matrix4();
function updateCam(dt) {
  const k = 1 - Math.exp(-dt * (E.drag ? 16 : 4.2)); let mv = 0; for (const a of ['az', 'el', 'dist', 'fov']) { const d = Cw[a] - C[a]; mv = Math.max(mv, Math.abs(d)); C[a] += d * k; } mv = Math.max(mv, C.t.distanceTo(Cw.t) * 10); C.t.lerp(Cw.t, k);
  const w = E.camMode, dk = w - E.camK; if (Math.abs(dk) > 1e-3) { E.camK += clamp(dk, -dt / 1.1, dt / 1.1); mv = 1; } const e = ease(E.camK), cam = E.cam, a = C.az * Math.PI / 180, l = C.el * Math.PI / 180, port = E.W < E.H, d = C.dist * (port ? 1.8 : Math.max(1, 1.45 / (E.W / E.H))) * (1 + .42 * E.explode), tz = C.t.z + E.explode * E.hi[2] * .14;
  cam.position.set(C.t.x + Math.cos(a) * Math.cos(l) * d, C.t.y + Math.sin(a) * Math.cos(l) * d, tz + Math.sin(l) * d); if (S.city > .5) { const y = 10.6; cam.position.y = clamp(cam.position.y, -y, y); } cam.position.z = Math.max(.12, cam.position.z); _m.lookAt(cam.position, _v2.set(C.t.x, C.t.y, tz), cam.up); cam.quaternion.setFromRotationMatrix(_m); let fov = C.fov; if (e > 0) { filmCam(clamp(E.F, 1, 480) - 1, camF); cam.position.lerp(camF.p, e); cam.quaternion.slerp(camF.q, e); fov = lerp(fov, camF.fov, e); }
  if (E.shake > .001) { E.shake *= Math.exp(-dt * 5); const s = E.shake, t = performance.now() / 1000; cam.position.z += Math.sin(t * 61) * s * .05; cam.position.y += Math.sin(t * 47) * s * .05; mv = 1; }
  cam.fov = fov; cam.aspect = E.W / E.H; const sx = E.shift[0], sy = E.shift[1]; E.sh_ = [(E.sh_?.[0] ?? sx) + (sx - (E.sh_?.[0] ?? sx)) * k, (E.sh_?.[1] ?? sy) + (sy - (E.sh_?.[1] ?? sy)) * k]; if (Math.abs(E.sh_[0] - sx) + Math.abs(E.sh_[1] - sy) > 1e-4) mv = 1; cam.setViewOffset(E.W, E.H, -E.sh_[0] * E.W, E.sh_[1] * E.H, E.W, E.H); cam.updateMatrixWorld(); return mv > .004;
}
function project(v) { _v2.copy(v).applyMatrix4(E.cam.matrixWorldInverse); if (_v2.z > -.05) return null; _v2.applyMatrix4(E.cam.projectionMatrix); return [(_v2.x * .5 + .5) * E.W, (.5 - _v2.y * .5) * E.H]; }
function pick(x, y) { const c = E.cam, r = E.r; c.setViewOffset(E.W, E.H, -E.sh_[0] * E.W + x, E.sh_[1] * E.H + y, 1, 1); r.setRenderTarget(E.pickT); r.setClearColor(0, 1); r.clear(); r.render(E.psc, c); const b = new Uint8Array(4); r.readRenderTargetPixels(E.pickT, 0, 0, 1, 1, b); c.setViewOffset(E.W, E.H, -E.sh_[0] * E.W, E.sh_[1] * E.H, E.W, E.H); const i = b[0] + b[1] * 256 - 1; return i >= 0 ? D.parts[i] : null; }

// ---------------------------------------------------------------- looks and changes between them
const LOOK = { pencil: ['solid', 1, 0], box: ['box', 0, 0], clay: ['solid', 0, 0], xray: ['xray', 0, 0], paint: ['solid', 0, 1] };
let lookA = null, lookB = 'pencil', wipe = 1;
function setLook(l, instant) { if (l === lookB) return; if (wipe < 1 && !instant) { lookA = lookB; } else lookA = lookB; lookB = l; wipe = instant || CALM ? 1 : 0; E.dirty = true; }
function putLook(slot, name, side, h, on) { const [k, ink, paint] = LOOK[name], s = E.slots[slot], o = s[k]; o.visible = true; o.material.u.uWipe.value.set(h, side, on ? 1 : 0); if (o.material.u.uInk) { o.material.u.uInk.value = ink; o.material.u.uPaint.value = paint; } }
function go(target, sec = 1.3) { S0 = structuredClone(S); S1 = { ...(sk < 1 ? S1 : S0), ...target }; sk = sec > 0 ? 0 : 1; E.sk_t = sec || 1; if (sk === 1) Object.assign(S, structuredClone(S1)); E.dirty = true; }
const table = (T, f) => { let i = 0; while (i < T.length - 2 && f > T[i + 1][0]) i++; const [a, x] = T[i], [b, y] = T[i + 1]; return lerp(x, y, clamp((f - a) / (b - a), 0, 1)); };
const EYE = [[1, 0], [350, 0], [352, 6], [354, .4], [357, 9], [359, 1.5], [364, 12], [420, 12], [430, 34], [446, 18], [480, 20]];

// ---------------------------------------------------------------- draw
function light() { const a = S.keyAz * Math.PI / 180, l = S.keyEl * Math.PI / 180, d = new V3(Math.cos(a) * Math.cos(l), Math.sin(a) * Math.cos(l), Math.sin(l)); for (const L of [E.L, E.L2]) { L[0].position.copy(d); L[0].color.setRGB(...S.keyC); L[0].intensity = S.key; L[1].position.set(-1, -.8, .55); L[1].color.setRGB(.08, .5, 1); L[1].intensity = S.rimL; L[2].position.set(-1, .85, .6); L[2].color.setRGB(1, .08, .38); L[2].intensity = S.rimR; L.forEach(x => { x.updateMatrixWorld(); x.target.updateMatrixWorld(); }); } return d; }
function shadow(d) { const c = E.shCam, R = E.R * 1.05 + .3, m = E.mid; c.left = c.bottom = -R; c.right = c.top = R; c.near = .1; c.far = R * 4 + 8; c.position.copy(m).addScaledVector(d, R * 2 + 4); c.lookAt(m); c.updateProjectionMatrix(); c.updateMatrixWorld(); E.U.uShM.value.multiplyMatrices(c.projectionMatrix, c.matrixWorldInverse); E.U.uShR.value = 5 / R; const bx = LOOK[lookB][0] === 'box'; E.dA.visible = !bx; E.dB.visible = bx; E.r.setRenderTarget(E.sh); E.r.setClearColor(0, 1); E.r.clear(); E.r.render(E.dsc, c); }
function draw(T, out, dpr, opt = {}) {
  const r = E.r, U = E.U, rm = E.room.uniforms, cam = opt.cam || E.cam, d = light(); if (E.shDirty || E.shKey !== S.keyAz + S.keyEl * 1000 + lookB) { shadow(d); E.shDirty = false; E.shKey = S.keyAz + S.keyEl * 1000 + lookB; }
  U.uClay.value.setRGB(...S.clay); U.uEnvMix.value = S.env; U.uEnvI.value = S.envI; const own = S.own; U.uGain.value.set(own, own * (.35 + .65 * table([[1, 0], [106, 0], [120, 1.6], [200, 1.8], [300, .7], [480, .7]], E.F)), own * table(EYE, E.F) / 16 + .02 * own, own); U.uSplitX.value = U.uSplit.value * T.w;
  for (const s of E.slots) for (const o of Object.values(s)) o.visible = false; const w = opt.still ? 1 : wipe; if (w < 1 && lookA) { const h = lerp(-.45, E.hi[2] * (1 + E.explode * .7) + .5, ease(w)); putLook(0, lookA, 1, h, true); putLook(1, lookB, -1, h, true); } else putLook(1, lookB, 0, 0, false);
  const x = !opt.still; E.boneM.forEach(o => o.visible = x && S.bones > .01); E.boneU.uFade.value = S.bones; E.rain.visible = x && S.rain > .01; E.rain.material.uniforms.uA.value = S.rain; E.rain.material.uniforms.uC.value.set(cam.position.x * .5, cam.position.y * .5, 0); E.spark.visible = x && S.spark > .01; E.spark.material.uniforms.uA.value = S.spark; E.mist.visible = x && S.mist > .01; E.mist.material.uniforms.uA.value = S.mist; E.mist.material.uniforms.uH.value = clamp(E.hi[2] * .8, 1, 4.5);
  E.camLine.o.visible = E.view.o.visible = x && S.camp > .01 && E.camK < .6; E.camLine.u.uA.value = S.camp * .9; E.view.u.uA.value = S.camp; E.paths.o.visible = x && S.path > .01; E.paths.u.uA.value = S.path * .42; if (E.wire) { E.wire.visible = x && S.wire > .01; E.wire.material.uniforms.uA.value = S.wire * .20; }
  if (E.view.o.visible) { filmCam(clamp(E.F, 1, 480) - 1, camF); const p = camF.p, L = 1.25, hw = L * Math.tan(camF.fov * Math.PI / 360) * 1.7778, hh = hw / 1.7778, q = [[-hw, -hh], [hw, -hh], [hw, hh], [-hw, hh]].map(([a, b]) => new V3(a, b, -L).applyQuaternion(camF.q).add(p)), t = new V3(0, hh * 1.45, -L).applyQuaternion(camF.q).add(p); q.forEach((a, i) => { E.view.seg(i, p, a); E.view.seg(4 + i, a, q[(i + 1) % 4]); E.view.seg(8 + i, i < 2 ? q[2 + i] : p, i < 2 ? t : p); }); E.view.done(); }
  rm.uIVP.value.multiplyMatrices(cam.projectionMatrix, cam.matrixWorldInverse).invert(); rm.uCam.value.copy(cam.position); rm.uPaper.value = S.paper; rm.uCity.value = S.city; rm.uGrid.value = S.grid; rm.uWet.value = S.wet; rm.uStomp.value = S.stomp; rm.uBg.value.setRGB(...S.bg); rm.uFloor.value.setRGB(...S.floor); rm.uRes.value.set(T.w, T.h); const m = E.mid; rm.uBlob.value.set(m.x, m.y, Math.max(.8, (E.hi[0] - E.lo[0]) * .42), Math.max(.6, (E.hi[1] - E.lo[1]) * .40));
  const L = LOOK[lookB], refl = L[0] !== 'xray' && S.refl > .02 && E.quality > .55 && !opt.still; rm.uRefl.value = refl ? S.refl : 0; rm.uMirrorT.value = T.mir.texture; if (refl) { E.mirror.visible = L[0] === 'solid'; E.mirrorBox.visible = L[0] === 'box'; for (const o of [E.mirror, E.mirrorBox]) { o.material.u.uPaint.value = L[2]; } r.setRenderTarget(T.mir); r.setClearColor(0, 1); r.clear(); U.uSplitX.value /= 2; r.render(E.msc, cam); U.uSplitX.value *= 2; }
  r.setRenderTarget(T.main); r.setClearColor(0, 1); r.clear(); E.quad.material = E.room; r.render(E.qScene, E.qCam); r.clearDepth(); r.render(E.sc, cam);
  const f = E.final.uniforms, bl = S.bloom > .01 && T.mips.length; if (bl) { let src = T.main.textures[0], sw = T.w, sh = T.h; T.mips.forEach((m, i) => { E.dn.uniforms.uS.value = src; E.dn.uniforms.uP.value.set(1 / sw, 1 / sh); E.dn.uniforms.uThr.value = i ? 0 : 1.05; E.pass(E.dn, m); src = m.texture; sw = m.width; sh = m.height; }); for (let i = T.mips.length - 1; i > 0; i--) { E.up.uniforms.uS.value = T.mips[i].texture; E.up.uniforms.uP.value.set(.5 / T.mips[i].width, .5 / T.mips[i].height); E.up.uniforms.uK.value = .9; E.pass(E.up, T.mips[i - 1]); } }
  f.uC.value = T.main.textures[0]; f.uI.value = T.main.textures[1]; f.uB.value = bl ? T.mips[0].texture : null; f.uBloom.value = bl ? S.bloom : 0; f.uRes.value.set(T.w, T.h); f.uDpr.value = dpr; f.uExp.value = S.exp; f.uGrade.value = S.grade; f.uEdge.value = S.edge; f.uVig.value = S.vig; f.uT.value = U.uT.value; E.pass(E.final, out); r.setRenderTarget(null);
}
function shot(frame, w, h, look) { // small still through the film camera, returned as a canvas
  const keep = { F: E.F, x: E.explode, l: lookB, a: lookA, w: wipe, hl: E.hl, b: E.bend, W: E.W, H: E.H }, T = targets(w, h, true), out = new THREE.WebGLRenderTarget(w, h, { depthBuffer: false }), s = structuredClone(S); Object.assign(S, CH[1].set, { bloom: 0, refl: 0 }); E.F = frame; E.explode = 0; E.hl = null; E.bend = null; lookB = look; E.W = w; E.H = h; applyPose(); const cam = E.cam.clone(); cam.clearViewOffset(); filmCam(frame - 1, camF); cam.position.copy(camF.p); cam.quaternion.copy(camF.q); cam.fov = camF.fov; cam.aspect = w / h; cam.updateProjectionMatrix(); cam.updateMatrixWorld(); draw(T, out, w / 560, { cam, still: true });
  const b = new Uint8ClampedArray(w * h * 4); E.r.readRenderTargetPixels(out, 0, 0, w, h, b); const c = document.createElement('canvas'); c.width = w; c.height = h; const im = new ImageData(w, h); for (let y = 0; y < h; y++) im.data.set(b.subarray((h - 1 - y) * w * 4, (h - y) * w * 4), y * w * 4); c.getContext('2d').putImageData(im, 0, 0); freeT(T); out.dispose(); Object.assign(S, s); E.F = keep.F; E.explode = keep.x; lookB = keep.l; lookA = keep.a; wipe = keep.w; E.hl = keep.hl; E.bend = keep.b; E.W = keep.W; E.H = keep.H; E.dirty = true; return c;
}
function makeWire() { if (E.wire) return; const m = D.m, seen = {}, out = []; D.parts.forEach((p, k) => { const [, , i0, c] = m.meshes[p.mesh]; const e = seen[p.mesh] ||= (() => { const l = [], I = D.idx; let a = i0; while (a < i0 + c) { let b = a + 3; while (b < i0 + c && D.cont(b / 3)) b += 3; const s = new Map(); for (let t = a; t < b; t += 3) for (let q = 0; q < 3; q++) { const x = I[t + q], y = I[t + (q + 1) % 3], key = x < y ? x * 1048576 + y : y * 1048576 + x; s.has(key) ? s.set(key, null) : s.set(key, [x, y]); } for (const v of s.values()) if (v) l.push(v[0], v[1]); a = b; } return l; })(); const o = D.first[k]; for (const x of e) out.push(x + o); });
  const g = new THREE.BufferGeometry(); for (const a of ['aP', 'aN', 'aM']) g.setAttribute(a, E.geo.attributes[a]); g.setIndex(new THREE.BufferAttribute(new Uint32Array(out), 1)); E.wire = new THREE.LineSegments(g, E.sm(G.wireV, G.wireF, { uA: { value: .3 }, uCol: { value: new THREE.Color(.02, .02, .03) }, uPush: { value: 0 } }, { transparent: true, depthWrite: false })); E.wire.frustumCulled = false; E.wire.renderOrder = 3; E.sc.add(E.wire); }

// ---------------------------------------------------------------- the clock
let last = 0, busy = [], boilAt = 0; E.play = 0; E.frames = 0;
function loop(now) {
  requestAnimationFrame(loop); if (document.hidden) { last = now; return; } const dt = Math.min(.1, (now - last) / 1000 || .016), real = now - last; last = now; let live = E.dirty, pose = E.dirty; E.dirty = false; E.tick?.(dt);
  if (E.play) { const f = E.clock ? E.clock() : E.F + dt * 24 * E.play; E.F = f; if (f >= E.to) { E.F = E.to; E.play = 0; E.onstop?.(); } pose = live = true; E.onframe?.(); }
  if (E.Fto != null) { const d = E.Fto - E.F, k = 1 - Math.exp(-dt * 5); if (Math.abs(d) < .05) { E.F = E.Fto; E.Fto = null; } else E.F += clamp(d * k, -dt * 160, dt * 160); pose = live = true; E.onframe?.(); }
  if (E.Xto != null) { const d = E.Xto - E.explode, k = 1 - Math.exp(-dt * 6); if (Math.abs(d) < .002) { E.explode = E.Xto; E.Xto = null; } else E.explode += d * k; pose = live = true; }
  if (sk < 1) { sk = Math.min(1, sk + dt / E.sk_t); const k = ease(sk); for (const a in S1) S[a] = Array.isArray(S1[a]) ? S1[a].map((x, i) => lerp(S0[a][i], x, k)) : lerp(S0[a], S1[a], k); live = pose = true; } if (wipe < 1 && !E.freeze) { wipe = Math.min(1, wipe + dt / 1.5); live = true; }
  if (updateCam(dt)) live = true; const moving = S.rain > .01 || S.mist > .01 || S.wet > .01; if (moving && !CALM) live = true; if (S.paper > .5 && !CALM && now - boilAt > 170) { boilAt = now; E.final.uniforms.uBoil.value = Math.floor(now / 170) % 7; live = true; }
  if (!live) { busy.length = 0; return; } if (pose) applyPose(); E.U.uT.value = now / 1000 % 1000; draw(E.main, null, E.dpr); E.frames++; E.onview?.();
  if (!qs.has('test')) { busy.push(real); if (busy.length >= 50) { const b = busy.slice(5).sort((a, b) => a - b), md = b[b.length >> 1]; busy.length = 0; if (md > 36 && E.quality > .45) { E.quality = Math.max(.45, E.quality * .8); resize(); } } }
}
