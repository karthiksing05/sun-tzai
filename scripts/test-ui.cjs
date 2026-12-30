// Run from the repository root. Browser requests for inference are intercepted.
const {chromium}=require('playwright-core')
const path=require('node:path'), fs=require('node:fs')
const assert=require('node:assert/strict')
const deployed=process.argv.includes('--deployed')
const base=deployed?'https://karthiksing05-sun-tzai.static.hf.space/?ui='+Date.now():'https://preview.local/'
const text='Examine the ground before you commit your strength. When the way is clear, let the smallest step be the first proof of your resolve.'
const snap=process.argv.includes('--snapshots')
const frame=(page,name)=>snap?page.screenshot({path:'work/'+(deployed?'online-':'local-')+name+'.png',scale:'css'}):Promise.resolve()
;(async()=>{
 const browser=await chromium.launch({channel:'chrome',headless:true})
 try {
 const page=await browser.newPage({viewport:{width:1280,height:860},deviceScaleFactor:2})
 const issues=[]
 page.on('pageerror',err=>issues.push(err.message))
 page.on('response',r=>{if(/\.(?:gguf|safetensors|wasm)(?:$|\?)/.test(r.url()))issues.push('unexpected model file')})
 if(!deployed)await page.route('https://preview.local/**',r=>r.fulfill({path:path.resolve('release/space',new URL(r.request().url()).pathname.slice(1)||'index.html')}))
 let calls=0,code=200
 await page.route('https://art-of-war-inference.vercel.app/**',async r=>{
   calls++
   await new Promise(ok=>setTimeout(ok,1400))
   await r.fulfill({status:code,json:code===200?{answer:text,revision:'test'}:{error:'busy',retry:15},headers:{'Access-Control-Allow-Origin':'*'}})
 })
 await page.goto(base,{timeout:60000})
 const at=s=>page.locator(s)
 const input=at('#question')
 await at('.tiles button').first().waitFor()
 const draft='I feel nearly ready. Is it time to go?'
 await input.fill(draft)
 await at('#t-counsel').focus()
 for(const id of ['training','hyperparameters','evaluation','counsel']){
   await page.keyboard.press('ArrowRight')
   assert.equal(await page.evaluate(()=>document.activeElement.id),'t-'+id)
   assert.equal(await page.getByRole('tabpanel').count(),1)
   assert(await at('#'+id).isVisible())
 }
 assert.equal(await input.inputValue(),draft)
 await at('#more').click()
 await at('.tiles button').first().click()
 assert.equal(await at('#source').innerText().then(s=>s.toLowerCase()),'recorded reply')
 assert.equal(calls,0)
 await at('#reset').click()
 assert.equal(await input.inputValue(),draft)
 await input.press('Control+Enter')
 await at('#status.thinking').waitFor()
 assert(await at('#send').isDisabled())
 await page.waitForTimeout(550)
 await frame(page,'thinking')
 await at('#show').waitFor()
 assert.equal(await at('#answer').textContent(),text)
 assert(await at('#answer .word').count()>1)
 await page.waitForTimeout(265)
 await frame(page,'reveal')
 await at('#show').click()
 assert.equal(await at('#answer .word').count(),0)
 await at('#reset').click()
 assert.equal(await input.inputValue(),'')
 await page.emulateMedia({reducedMotion:'reduce'})
 await input.fill(draft)
 await at('#send').click()
 await at('#reply').waitFor()
 assert.equal(await at('#answer').textContent(),text)
 assert.equal(await at('#answer .word').count(),0)
 assert.equal(await page.evaluate(()=>document.getAnimations().filter(a=>a.playState==='running').length),0)
 await at('#reset').click()
 code=429
 await input.fill(draft)
 await at('#send').click()
 await at('#error').waitFor()
 assert.equal(await input.inputValue(),draft)
 assert.match(await at('#error').innerText(),/15 seconds/)
 assert(await at('.tiles button').first().isVisible())
 for(const width of [320,375,414,600,768,820,1024,1440]){
   await page.setViewportSize({width,height:800})
   for (const id of ['counsel','training','hyperparameters','evaluation']){
     await at('#t-'+id).click()
     await at('#'+id+' details').evaluateAll(all=>all.forEach(d=>d.open=true))
     assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth),width,'overflow in '+id+' at '+width)
   }
 }
 await page.goto(base+'#hyperparameters')
 await at('#hyperparameters').waitFor()
 await at('#instruction').waitFor({state:'attached'})
 await page.waitForFunction(()=>document.querySelector('#instruction').textContent.length>130)
 assert.equal(await at('#instruction').textContent(),JSON.parse(fs.readFileSync('release/space/edition.json')).instruction)
 assert.equal(calls,3)
 assert.deepEqual(issues,[])
 console.log('32 layout checks, keyboard navigation, deep links, draft recovery, timed reveal, reduced motion and retry passed')
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1})
