// Run from the repository root with playwright-core and Chrome installed.
const {chromium} = require('playwright-core')
const path = require('node:path')
const assert = require('node:assert/strict')
const data = require('../release/space/figures.json')
const live = process.argv.includes('--deployed')
const url = live ? 'https://karthiksing05-sun-tzai.static.hf.space/?fig='+Date.now() : 'https://preview.local/'
const capture = process.argv.includes('--snapshots')
;(async()=>{
 const browser=await chromium.launch({channel:'chrome'})
 try {
  const page=await browser.newPage({viewport:{width:1280,height:900},deviceScaleFactor:2,hasTouch:true})
  const errors=[], requests=[]
  page.on('pageerror',err=>errors.push(err.message))
  page.on('request',req=>requests.push(req.url()))
  if(!live) await page.route('https://preview.local/**',r=>r.fulfill({path:path.resolve('release/space',new URL(r.request().url()).pathname.slice(1)||'index.html')}))
  await page.goto(url)
  const el=sel=>page.locator(sel)
  const snapshot=async(sel,name)=>{
    if(!capture) return
    await el(sel).scrollIntoViewIfNeeded()
    await page.waitForTimeout(520)
    await el(sel).screenshot({path:'work/'+(live?'online':'local')+'-'+name+'.png',scale:'css'})
  }
  await el('.tiles button').first().waitFor()
  assert(!requests.some(s=>/figures\.(js|json)/.test(s)))
  await el('#t-training').click()
  await el('#rewards').waitFor({timeout:12000})
  assert.equal(await el('#rewards li').count(),4)
  assert.equal(await el('#rewards .higher').count(),2)
  assert.equal(await el('#validation tbody tr').count(),2)
  await snapshot('#training .flow','flow')
  await snapshot('#learning','learning')
  await snapshot('#rewards','rewards')
  for(const [tab,id,stages] of [['training','learning',['sft2','abstract2']],['hyperparameters','policy',['grpo1','grpo2']]]){
    await el('#t-'+tab).click()
    const plot=el('#'+id), slider=plot.locator('input')
    for(const [index,key] of stages.entries()){
      await plot.locator('button').nth(index).click()
      const nums=data.curves[key][id==='learning'?'loss':'kl']
      assert.equal(await slider.inputValue(),String(nums.length))
      assert.equal((await plot.locator('.raw').getAttribute('points')).trim().split(/\s+/).length,nums.length)
      await slider.press('Home')
      assert.match(await slider.getAttribute('aria-valuetext'),/update 1 of /)
      await slider.press('ArrowRight')
      assert.match(await slider.getAttribute('aria-valuetext'),/update 2 of /)
      const box=await slider.boundingBox()
      await slider.tap({position:{x:box.width/2,y:box.height/2}})
      assert(Math.abs(Number(await slider.inputValue())-nums.length/2)<=1)
      await snapshot('#'+id,key)
    }
  }
  await snapshot('.architecture','architecture')
  await el('#t-evaluation').click()
  for (const key of ['all','matched','plain','patience']){
    await el('#cohort').selectOption(key)
    const grades=await el('.grades .grade').allTextContents()
    const expected=data.criteria.flatMap((_,i)=>data.grades[key].map(g=>g[i]))
    assert.deepEqual(grades.map(Number),expected)
    assert.equal(await el('#rubric .case').isVisible(),key==='patience')
    if(key==='all'||key==='patience')await snapshot('#rubric',key)
  }
  await page.emulateMedia({reducedMotion:'reduce'})
  for(const width of [320,390,660,810,820,1024,1440]){
    await page.setViewportSize({width,height:820})
    for(const tab of ['training','hyperparameters','evaluation']){
      await el('#t-'+tab).click()
      assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth),width,'overflow at '+width+' in '+tab)
      const over=await el('#'+tab+' .plate').evaluateAll(figs=>figs.filter(f=>f.scrollWidth>f.offsetWidth+2).map(f=>f.id||f.className))
      assert.deepEqual(over,[],tab+' at '+width+' overflow '+over)
      if(width===320)for(const fig of {training:['#learning','#rewards','#validation','.flow'],hyperparameters:['#policy','.architecture'],evaluation:['#rubric']}[tab]){
        await snapshot('#'+tab+' '+fig,'phone-'+fig.slice(1))
      }
    }
  }
  assert.equal(requests.filter(s=>s.includes('figures.json')).length,1)
  assert.deepEqual(errors,[])
  console.log('Passed lazy loading, four curves, keyboard and touch, 84 rubric values, GRPO rewards and 21 responsive layouts.')
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1})
