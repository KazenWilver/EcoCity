import * as T from 'three';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {clone} from 'three/addons/utils/SkeletonUtils.js';
const W=256, PPU=W/Math.SQRT2;                     // um losango de 256 x 128
const r=new T.WebGLRenderer({alpha:true,antialias:true,preserveDrawingBuffer:true});
r.setClearColor(0,0); r.shadowMap.enabled=true; r.shadowMap.type=T.PCFSoftShadowMap; r.toneMapping=T.NoToneMapping;
const TX={}; async function textura(n){ if(!TX[n]){ TX[n]=new T.TextureLoader().loadAsync('/tex/'+n+'.png').then(t=>{t.flipY=false;t.colorSpace=T.SRGBColorSpace;t.magFilter=T.NearestFilter;return t;}); } return TX[n]; }
const L=new GLTFLoader(), cache={};
async function modelo(u){ if(!cache[u]) cache[u]=L.loadAsync('/mod/'+u); return cache[u]; }
function luzes(s,sombra){
  s.add(new T.HemisphereLight(0xffffff,0xb8c0a0,1.75));
  const d=new T.DirectionalLight(0xfff0d8,2.3); d.position.set(-2.2,5,3.2); // de frente-esquerda
  if(sombra){d.castShadow=true;d.shadow.mapSize.set(2048,2048);const c=d.shadow.camera;c.left=c.bottom=-2;c.right=c.top=2;c.far=14;d.shadow.radius=3;d.shadow.bias=-0.0008;d.shadow.normalBias=0.01;}
  s.add(d);
}
const FORMAS={
  caixa:p=>new T.BoxGeometry(...p.dim), cilindro:p=>new T.CylinderGeometry(p.raio,p.base??p.raio,p.alto,p.lados??20),
  esfera:p=>new T.SphereGeometry(p.raio,14,10), cone:p=>new T.ConeGeometry(p.raio,p.alto,p.lados??16)};
const VIDRO={'city-kit-suburban':'luz_sub','city-kit-commercial':'luz_com','city-kit-industrial':'luz_ind'};
// De noite: preto, menos os vidros. O que esta a frente continua a tapar o que esta atras.
async function anoitecer(o,p){ const t=p.glb&&VIDRO[p.glb.split('/')[0]], map=t?await textura(t):null; o.traverse(n=>{ if(n.isMesh) n.material=new T.MeshBasicMaterial({color:map?0xffffff:(p.luz??0x000000),map,transparent:false}); }); }
async function peca(p,luz){
  let o;
  if(p.glb){ const tx=p.tex?await textura(p.tex):null; const g=await modelo(p.glb); o=clone(g.scene);
    o.traverse(n=>{ if(n.isMesh){ n.castShadow=true;n.receiveShadow=true; n.frustumCulled=false;
      n.material=n.material.clone(); n.material.metalness=0; n.material.roughness=1;
      if(tx&&n.material.map) n.material.map=tx; if(p.cor){ n.material.color=new T.Color(p.cor); if(p.liso) n.material.map=null; }
      if(p.troca && n.material.name in p.troca) n.material.color=new T.Color(p.troca[n.material.name]); }});
    if(p.pose){ const m=new T.AnimationMixer(o), a=g.animations.find(a=>a.name===p.pose.nome); if(!a) throw Error('sem '+p.pose.nome+': '+g.animations.map(a=>a.name)); m.clipAction(a).play(); m.setTime(p.pose.parte*a.duration); }
  } else { o=new T.Mesh(FORMAS[p.forma](p), new T.MeshStandardMaterial({color:p.cor,roughness:1,metalness:0,transparent:!!p.alfa,opacity:p.alfa??1})); o.castShadow=!p.alfa;o.receiveShadow=true; }
  if(luz) await anoitecer(o,p);
  const e=p.escala??1; Array.isArray(e)?o.scale.set(...e):o.scale.setScalar(e);
  o.rotation.set((p.rx??0)*Math.PI/180,(p.ry??0)*Math.PI/180,(p.rz??0)*Math.PI/180);
  const g=new T.Group(); g.add(o);
  if(p.assentar){ const b=new T.Box3().setFromObject(o); const c=b.getCenter(new T.Vector3()); o.position.set(-c.x,-b.min.y,-c.z); }
  if(p.caber){ const b=new T.Box3().setFromObject(o), s=b.getSize(new T.Vector3()); const k=p.caber/Math.max(s.x,s.z); g.scale.setScalar(k); }
  g.position.set(...(p.pos??[0,0,0])); return g;
}
// spec: {pecas, larg, alto, base (px do centro do losango até ao fundo), sombra}
window.foto=async function(spec){
  const w=spec.larg??W, h=spec.alto??256, base=spec.base??64;
  const s=new T.Scene(); luzes(s,spec.sombra!==false);
  const lote=new T.Group(); lote.rotation.y=(spec.giro??0)*Math.PI/180; s.add(lote); for(const p of spec.pecas) (p.fixo?s:lote).add(await peca(p,spec.luz));
  if(spec.sombra!==false&&!spec.luz){ const c=new T.Mesh(new T.PlaneGeometry(spec.plano??8,spec.plano??8),new T.ShadowMaterial({opacity:.26,color:0x14281e})); c.rotation.x=-Math.PI/2; c.position.y=spec.chao??0.002; c.receiveShadow=true; s.add(c); }
  const k=spec.ppu??PPU;
  const cam=new T.OrthographicCamera(-w/2/k,w/2/k,(h-base)/k,-base/k,-20,40);
  const e=Math.PI/6; cam.position.set(Math.cos(e)*Math.SQRT1_2*10,Math.sin(e)*10,Math.cos(e)*Math.SQRT1_2*10); cam.lookAt(0,0,0);
  r.setPixelRatio(2); r.setSize(w,h,false); r.render(s,cam);
  const c=document.createElement('canvas'); c.width=w;c.height=h; const x=c.getContext('2d'); x.imageSmoothingQuality='high'; x.drawImage(r.domElement,0,0,w,h);
  s.traverse(n=>{ if(n.isLight&&n.shadow?.map) n.shadow.map.dispose(); });
  return c.toDataURL('image/png').slice(22);
};
window.info=async u=>{const g=await modelo(u); const b=new T.Box3().setFromObject(g.scene); const m=new Set(); g.scene.traverse(n=>n.isMesh&&m.add(n.material.name+'#'+n.material.color.getHexString()+(n.material.map?'+tex':''))); return {min:b.min.toArray().map(v=>+v.toFixed(2)),max:b.max.toArray().map(v=>+v.toFixed(2)),mat:[...m],anim:g.animations.map(a=>a.name)}};
window.pronto=true;
