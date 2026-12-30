const {chromium}=require('playwright-core');
(async()=>{
 const browser=await chromium.launch({channel:'chrome',headless:true});
 try{
 const p=await browser.newPage({viewport:{width:1220,height:850}})
 const downloads=[]
 p.on('pageerror',err=>console.log('ERROR',err.message))
 p.on('response',r=>{if(r.url().includes('api/ask'))console.log('API',r.status());if(/gguf|safetensors|wllama/.test(r.url()))downloads.push(r.url())})
 await p.goto('https://karthiksing05-sun-tzai.static.hf.space/?v='+Date.now(),{timeout:50000})
 await p.locator('.tiles button').first().waitFor({timeout:18000})
 console.log('title',await p.title(),await p.locator('#status').textContent())
 await p.screenshot({path:'work/cloud.png',fullPage:true})
 await p.locator('.tiles button').nth(1).click()
 console.log('recorded',await p.locator('#answer').textContent())
 await p.locator('#reset').click()
 await p.setViewportSize({width:390,height:845})
 await p.screenshot({path:'work/cloud-mobile.png',fullPage:true})
 const q=process.argv[2]||'A coworker repeated my idea and got the credit. Should I speak up?'
 await p.locator('#question').fill(q)
 const edition=await p.evaluate(()=>fetch('./edition.json').then(r=>r.json()))
 const live=p.waitForResponse(r=>r.url().endsWith('/api/ask')&&r.request().method()==='POST',{timeout:245000})
 const then=Date.now()
 await p.locator('#send').click()
 await p.locator('#reply:visible, #error:visible').first().waitFor({timeout:250000})
 console.log('elapsed',Date.now()-then,'model downloads',downloads.length)
 if(await p.locator('#error').isVisible())throw Error(await p.locator('#error').textContent())
 const result=await (await live).json()
 if(result.revision!==edition.revision)throw Error('Wrong model revision')
 console.log('verified',edition.repo,result.revision)
 console.log('answer',await p.locator('#answer').textContent(),await p.locator('#source').textContent())
 await p.locator('#show').waitFor({state:'hidden',timeout:15000})
 await p.screenshot({path:'work/cloud-reply.png',fullPage:true})
 if(downloads.length)throw Error('Unexpected model download')
 }finally{await browser.close()}
})().catch(e=>{console.error(e.message);process.exitCode=1})
