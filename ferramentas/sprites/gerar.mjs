// Fotografa tudo para ecocity/interface/sprites. Uso: node gerar.mjs <pasta de saída> [grupo]
import {abrir} from './estudio.mjs'; import * as P from './pecas.mjs'; import fs from 'node:fs'; import path from 'node:path';
const [,,DESTINO,SO]=process.argv, L=192, ppu=L/Math.SQRT2; const e=await abrir(); const t0=Date.now();
const grava=async(n,s)=>{ const f=path.join(DESTINO,n+'.png'); fs.mkdirSync(path.dirname(f),{recursive:true}); fs.writeFileSync(f,await e.foto({ppu,...s})); };
const quer=g=>!SO||SO.split(',').includes(g);
if(quer('edificios')) for(const [n,p] of Object.entries(P.EDIFICIOS)) for(const g of [0,90]) await grava(`edificios/${n}_${g}`,{pecas:p,giro:g,larg:L,alto:250,base:52,plano:1});
if(quer('luzes')) for(const [n,p] of Object.entries(P.EDIFICIOS)) for(const g of [0,90]) await grava(`luzes/${n}_${g}`,{pecas:p,giro:g,larg:L,alto:250,base:52,luz:true});
if(quer('ruas')){ for(const [m,p] of Object.entries(P.RUAS)) await grava(`ruas/${m}`,{pecas:p,larg:L,alto:104,base:52,sombra:false}); await grava('ruas/ponte',{pecas:P.PONTE,larg:L+8,alto:140,base:66,sombra:false}); }
const DIR=[90,270,0,180]; // +x, -x, +y, -y
if(quer('gente')) for(const [perfil,lista] of Object.entries(P.GENTE_POR_PERFIL)) for(const [i,p] of lista.entries()) for(const [d,ry] of DIR.entries()) for(let q=0;q<8;q++) await grava(`_folhas/gente/${perfil}_${i+1}/${d}_${q}`,{pecas:P.pessoa(p,q/8,ry),larg:p.filho?84:64,alto:76,base:16});
if(quer('carros')) for(const [n,f] of Object.entries(P.CARROS)) for(const [d,ry] of DIR.entries()) await grava(`_folhas/carros/${n}/${d}_0`,{pecas:f(ry),larg:110,alto:86,base:32});
if(quer('barcos')) for(const [n,f] of Object.entries(P.BARCOS)) for(const [d,ry] of [0,180].entries()) await grava(`_folhas/barcos/${n}/${d}_0`,{pecas:f(ry),larg:150,alto:170,base:52,sombra:false});
if(quer('natureza')) for(const [n,s] of Object.entries(P.NATUREZA)) await grava(`natureza/${n}`,{pecas:s.p,larg:240,alto:230,base:52});
if(quer('ferramentas')) for(const [n,p] of Object.entries(P.FERRAMENTAS)) await grava(`ferramentas/${n}`,{pecas:p,larg:L,alto:210,base:56});
console.log((Date.now()-t0)/1000,'s'); await e.fechar();
