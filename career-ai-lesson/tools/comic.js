const {chromium}=require('playwright');
(async()=>{const b=await chromium.launch();const pg=await b.newPage({viewport:{width:900,height:1200},deviceScaleFactor:2});
await pg.goto('file:///home/user/-/career-ai-lesson/index.html',{waitUntil:'networkidle'});
await pg.evaluate(()=>document.fonts.ready);
const el=await pg.$('.comic');
await el.screenshot({path:process.argv[2]});
const bb=await el.boundingBox();console.log(JSON.stringify(bb));
await b.close();})();
