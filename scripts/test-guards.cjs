const {chromium}=require('playwright-core')
const assert=require('node:assert/strict'),path=require('node:path')
;(async()=>{
 const b=await chromium.launch({channel:'chrome',headless:true})
 try{
 const p=await b.newPage({viewport:{width:320,height:710}})
 let calls=0,busy=false
 await p.route('https://preview.local/**',r=>r.fulfill({path:path.resolve('release/space',new URL(r.request().url()).pathname.slice(1)||'index.html')}))
 await p.route('https://art-of-war-inference.vercel.app/**',r=>{
  calls++
  return r.fulfill({status:busy?429:200,json:busy?{error:'capacity',retry:174}:{answer:'Pause for a moment.',revision:'test'},headers:{'Access-Control-Allow-Origin':'*'}})
 })
 await p.goto('https://preview.local/')
 const q=p.locator('#question')
 const send=p.locator('#send')
 await p.locator('.tiles button').first().waitFor()
 await q.fill('x'.repeat(100))
 await send.click()
 assert.equal(calls,0)
 for(let j=0;j<5;j++){
  await q.fill('How should I choose a path? '+j)
  await send.click()
  await p.locator('#reply').waitFor()
 }
 await send.click()
 await p.locator('#error').waitFor()
 assert.equal(calls,5)
 assert.match(await p.locator('#error').innerText(),/10 minutes/)
 assert(await p.locator('#examples').isVisible())
 await p.reload()
 busy=true
 await q.fill('Should we meet today?')
 await send.click()
 await p.locator('#error').waitFor()
 assert.match(await p.locator('#error').innerText(),/3 minutes/)
 assert.equal(await q.inputValue(),'Should we meet today?')
 assert(await p.locator('#examples').isVisible())
 assert.equal(await p.evaluate(()=>document.body.scrollWidth),320)
 console.log('spam text, cooldown, preserved input, sample gallery and small-screen layout passed')
 } finally {await b.close()}
})().catch(e=>{console.error(e.message);process.exitCode=1})
