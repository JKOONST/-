const {chromium}=require('playwright');
(async()=>{const b=await chromium.launch();const pg=await b.newPage({viewport:{width:900,height:1200}});
await pg.goto('file:///home/user/-/career-ai-lesson/index.html',{waitUntil:'networkidle'});
await pg.evaluate(()=>document.fonts.ready);
const of=await pg.$$eval('.page',ps=>ps.map((p,i)=>{const f=p.querySelector('.folio');let max=0;p.querySelectorAll(':scope > *:not(.folio)').forEach(c=>{const r=c.getBoundingClientRect();max=Math.max(max,r.bottom)});const fr=f?f.getBoundingClientRect().top:p.getBoundingClientRect().bottom;return [i,Math.round(max-fr)]}).filter(x=>x[1]>-2));
console.log('overlap',JSON.stringify(of));
await pg.pdf({path:'/home/user/-/career-ai-lesson/AI_진로설계_장학자료.pdf',format:'A4',printBackground:true,preferCSSPageSize:true});
const ps=await pg.$$('.page');for(let i=0;i<ps.length;i++){await ps[i].screenshot({path:process.argv[2]+'/p'+String(i).padStart(2,'0')+'.png'});}
console.log('pages',ps.length);
await b.close();})();
