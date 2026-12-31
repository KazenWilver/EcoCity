// Servidor local + Chromium sem janela. Exporta abrir() -> {foto, info, fechar}
import http from 'node:http'; import fs from 'node:fs'; import path from 'node:path'; import {chromium} from 'playwright-core';
const AQUI=path.dirname(new URL(import.meta.url).pathname.slice(1)), MOD=path.join(AQUI,'..','mod');
const TIPO={'.html':'text/html','.js':'text/javascript','.png':'image/png','.glb':'model/gltf-binary'};
export async function abrir(trocas={}){
  const s=http.createServer((q,a)=>{ const u=decodeURIComponent(q.url.split('?')[0]); let f=u.startsWith('/mod/')?path.join(MOD,u.slice(5)):path.join(AQUI,u); if(trocas[u]) f=trocas[u];
    if(!path.resolve(f).startsWith(path.resolve(AQUI,'..'))||!fs.existsSync(f)){a.writeHead(404);return a.end();} a.writeHead(200,{'content-type':TIPO[path.extname(f)]??'application/octet-stream'}); fs.createReadStream(f).pipe(a);});
  await new Promise(r=>s.listen(0,'127.0.0.1',r));
  const raiz=process.env.LOCALAPPDATA+'/ms-playwright/chromium_headless_shell-1248'; const exe=fs.readdirSync(raiz,{recursive:true}).find(f=>/headless.shell\.exe$/i.test(f));
  const b=await chromium.launch({executablePath:path.join(raiz,exe),args:['--use-angle=d3d11','--enable-gpu','--ignore-gpu-blocklist']}); const p=await b.newPage();
  p.on('pageerror',e=>console.log('ERRO',e.message)); await p.goto(`http://127.0.0.1:${s.address().port}/estudio.html`); await p.waitForFunction('window.pronto');
  return {foto:async e=>Buffer.from(await p.evaluate(e=>window.foto(e),e),'base64'), info:u=>p.evaluate(u=>window.info(u),u), fechar:async()=>{await b.close();s.close();}};
}
