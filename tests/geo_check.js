// Validação geométrica da proposta (sobreposições, paredes cortando cômodos, aberturas)
const fs=require('fs');const h=fs.readFileSync(require('path').join(__dirname,'..','app','index.html'),'utf8');
const js=h.split('<script>')[1].split('</script>')[0];
const pre=js.slice(js.indexOf('const T=0.15'),js.indexOf('const $=q=>'));
const P=new Function(pre+';return {p:'+(process.argv[2]||'proposta2')+'(),o:original()}')();
const S=P.p;
const area=r=>r.w*r.h,ov=(a,b)=>Math.max(0,Math.min(a.x+a.w,b.x+b.w)-Math.max(a.x,b.x))*Math.max(0,Math.min(a.y+a.h,b.y+b.h)-Math.max(a.y,b.y));
let bad=0;
// 1) sobreposição entre cômodos (exceto piscina dentro do deck)
for(let i=0;i<S.rooms.length;i++)for(let j=i+1;j<S.rooms.length;j++){const a=S.rooms[i],b=S.rooms[j];const o=ov(a,b);
 const ok=(a.name==='Deck'&&b.name==='Piscina')||a.kind==='toldo'||b.kind==='toldo';if(o>0.01&&!ok){console.log('SOBREPÕE',a.name,'x',b.name,o.toFixed(3));bad++}}
// 2) parede atravessando cômodo (retângulo da parede encolhido 1 cm)
for(const w of S.walls){const t=w.t/2,x0=Math.min(w.x1,w.x2)-(w.x1===w.x2?t:0),x1=Math.max(w.x1,w.x2)+(w.x1===w.x2?t:0),y0=Math.min(w.y1,w.y2)-(w.y1===w.y2?t:0),y1=Math.max(w.y1,w.y2)+(w.y1===w.y2?t:0);
 const wr={x:x0+.01,y:y0+.01,w:x1-x0-.02,h:y1-y0-.02};
 for(const r of S.rooms){if(r.kind==='toldo')continue;const o=ov(wr,r);if(o>0.005){console.log('PAREDE',w.id,'invade',r.name,o.toFixed(3));bad++}}}
// 3) aberturas dentro da parede
for(const o of S.ops){const w=S.walls.find(x=>x.id===o.wall);const L=Math.hypot(w.x2-w.x1,w.y2-w.y1),sp=o.w+(o.type==='pivotante'?2*(o.fix||0):0);if(o.off-sp/2<-1e-6||o.off+sp/2>L+1e-6){console.log('ABERTURA fora',o.id);bad++}}
// 4) áreas
const rep=n=>{const r=S.rooms.filter(x=>x.name===n);return r.map(x=>area(x).toFixed(2)).join('+')};
for(const n of ['Estar','Suíte master','Banho master','Closet master','Quarto 1','Banho quarto 1','Suíte 3','Banho suíte 3','Jantar','Cozinha','Lavabo','Hall','Gourmet'])console.log(n.padEnd(16),rep(n));
const lotA=23.85*10.02+9.5*10;
const perm=S.rooms.filter(r=>r.kind==='jardim'&&r.x>=0).reduce((s,r)=>s+area(r),0);
const cob=S.rooms.filter(r=>['social','intimo','molhado','garagem','varanda'].includes(r.kind)&&!['Circ. suíte'].includes('x')).reduce((s,r)=>s+area(r),0);
console.log('terrenos',lotA.toFixed(2),'| jardim',perm.toFixed(2),'(20% =',(lotA*.2).toFixed(2)+')','| cômodos cobertos',cob.toFixed(2));
console.log(bad?'PROBLEMAS: '+bad:'GEOMETRIA OK');
