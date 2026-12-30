const el = id => document.getElementById(id)
const q = el('question'), send = el('send'), answer = el('answer')
const tabs = [...document.querySelectorAll('[role="tab"]')]
const reduced = matchMedia('(prefers-reduced-motion: reduce)')
let busy = false, examples = [], offset = 0, attempts = [], retryAt = 0
let savedDraft = null, finishTimer, copyTimer
const noMotion = () => reduced.matches || document.body.classList.contains('no-motion')
let figures
const prompts = [
  'What would change your mind?',
  'What do you risk by waiting?',
  'Which choice could you undo?',
  'Who else bears the cost?',
  'What do you want to protect?',
  'What could you try before you commit?',
  'Whose advice would you trust?',
  'What can you decide today?'
]
let nextPrompt = 0

function startWaiting() {
  // Only announce the wait once. The prompts belong to the page, not the reply.
  el('progress').textContent='Tzu-1.0 is writing your reply.'
  const lines=prompts.map(text=>{
    const line=document.createElement('span')
    line.textContent=text
    return line
  })
  function advance(){
    lines.forEach((line,i)=>line.classList.toggle('current',i===nextPrompt))
    nextPrompt=(nextPrompt+1)%lines.length
  }
  advance()
  el('message').replaceChildren(...lines)
  el('status').classList.add('thinking')
  el('status').scrollIntoView({block:'nearest',behavior:noMotion()?'instant':'smooth'})
  const timer=setInterval(()=>{
    if(!noMotion() && !document.hidden && !el('counsel').hidden) advance()
  },6000)
  return ()=>{
    clearInterval(timer)
    el('status').classList.remove('thinking')
    el('message').replaceChildren()
    el('progress').textContent=''
  }
}

function positionLine() {
  const current = tabs.find(t => t.ariaSelected === 'true')
  const line = document.querySelector('.line')
  line.style.width = current.offsetWidth+'px'
  line.style.transform = 'translateX('+current.offsetLeft+'px)'
}
function openTab(name, scroll = true) {
  const selected = tabs.find(t => t.id === 't-'+name) || tabs[0]
  // Leave the reading material off the initial question page.
  if (selected !== tabs[0] && !figures) {
    figures=import('./figures.js').then(m=>m.renderFigures()).catch(()=>{
      // Keep the article text and numeric tables usable if a file is offline.
      figures=null
    })
  }
  for (const tab of tabs) {
    const active = tab === selected
    tab.setAttribute('aria-selected', String(active))
    tab.tabIndex = active ? 0 : -1
    el(tab.getAttribute('aria-controls')).hidden = !active
  }
  positionLine()
  document.title = 'Sun TzAI · '+selected.textContent
  if (scroll) window.scrollTo(0,0)
}
function navigate(tab) {
  const name = tab.getAttribute('aria-controls')
  if (location.hash !== '#'+name) history.pushState(null,'','#'+name)
  openTab(name)
  tab.focus({preventScroll:true})
}
for (const [i,tab] of tabs.entries()) {
  tab.onclick = () => navigate(tab)
  tab.onkeydown = event => {
    const next = {ArrowRight:i+1,ArrowLeft:i-1,Home:0,End:tabs.length-1}[event.key]
    if (next === undefined) return
    event.preventDefault()
    navigate(tabs[(next+tabs.length)%tabs.length])
  }
}
for (const link of document.querySelectorAll('a[href^="#"]')) {
  link.onclick = event => {
    if (event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return
    event.preventDefault()
    navigate(el('t-'+link.hash.slice(1)))
  }
}
openTab(location.hash.slice(1),false)
window.addEventListener('popstate',()=>openTab(location.hash.slice(1)))
window.addEventListener('hashchange',()=>openTab(location.hash.slice(1)))
window.addEventListener('resize',positionLine)
document.fonts.ready.then(()=>{ positionLine(); document.body.classList.add('ready') })

function finish() {
  clearTimeout(finishTimer)
  if (!el('show').hidden && document.activeElement === el('show')) answer.focus({preventScroll:true})
  el('show').hidden = true
  if (answer.childElementCount) answer.textContent = answer.textContent
}
el('show').onclick = finish
el('motion').onclick = () => {
  const paused = document.body.classList.toggle('no-motion')
  el('motion').textContent = paused ? 'Resume motion' : 'Pause motion'
  if (paused) finish()
}
reduced.addEventListener('change',finish)

function fail(message) {
  el('error').textContent=message
  el('error').hidden=false
}
function change() {
  el('count').textContent=q.value.length+' / 550'
  el('error').hidden=true
  if (!busy) {
    finish()
    el('reply').hidden=true
    el('examples').hidden=false
  }
}
q.addEventListener('input',()=>{ savedDraft=null; change() })
q.onkeydown=e=>{
  if (e.key==='Enter' && (e.ctrlKey||e.metaKey) && !busy && !e.isComposing) {
    e.preventDefault()
    el('form').requestSubmit()
  }
}
function display(text, recorded = false) {
  finish()
  clearTimeout(copyTimer)
  el('copy').querySelector('span').textContent='Copy answer'
  el('reply').hidden=false
  el('source').textContent=recorded?'Recorded reply':'Live reply'
  el('examples').hidden=true
  el('reset').lastChild.textContent=savedDraft?'Return to question':'New question'
  const animate=!recorded && !noMotion() && !el('counsel').hidden
  // Only the complete, checked answer arrives from the server. Keep one stable
  // layout and expose the full text to assistive technology in a single change.
  if (!animate) answer.textContent=text
  else {
    const fragment=document.createDocumentFragment()
    let delay=0
    for (const piece of text.split(/(\s+)/)) {
      if (!piece.trim()) { fragment.append(piece); continue }
      const span=document.createElement('span')
      span.className='word'
      span.style.animationDelay=delay+'ms'
      span.textContent=piece
      fragment.append(span)
      delay+=50+Math.min(36,piece.length*3)+(/[.!?]$/.test(piece)?165:/[,;]$/.test(piece)?72:0)
    }
    answer.replaceChildren(fragment)
    el('show').hidden=false
    finishTimer=setTimeout(finish,delay+350)
  }
  if (!el('counsel').hidden) {
    answer.focus({preventScroll:true})
    el('reply').scrollIntoView({block:'nearest',behavior:noMotion()?'instant':'smooth'})
  }
}
function tiles() {
  const area=document.querySelector('.tiles')
  area.replaceChildren()
  for(const x of examples.slice(offset,offset+3)){
    const b=document.createElement('button')
    b.type='button'
    b.innerHTML='<span></span><svg aria-hidden="true"><use href="#out"/></svg>'
    b.querySelector('span').textContent=x.question
    b.onclick=()=>{
      if(busy)return
      savedDraft=q.value
      q.value=x.question
      change()
      display(x.answer,true)
    }
    area.appendChild(b)
  }
}
el('more').onclick=()=>{
  if(!examples.length)return
  offset=(offset+3)%examples.length
  tiles()
  el('example-notice').textContent='Showing examples '+(offset+1)+' to '+(offset+3)+' of '+examples.length
}
el('reset').onclick=()=>{
  q.value=savedDraft||''
  savedDraft=null
  change()
  answer.textContent=''
  q.focus()
}
el('copy').onclick=async()=>{
  finish()
  const label=el('copy').querySelector('span')
  try {
    await navigator.clipboard.writeText(answer.textContent)
    label.textContent='Copied'
  } catch {
    const range=document.createRange(), selection=getSelection()
    range.selectNodeContents(answer)
    selection.removeAllRanges()
    selection.addRange(range)
    label.textContent='Selected for copying'
  }
  clearTimeout(copyTimer)
  copyTimer=setTimeout(()=>label.textContent='Copy answer',1800)
}
el('form').onsubmit=e=>{
 e.preventDefault();if(busy)return
 savedDraft=null
 change()
 if(q.value.trim().length<4||!/\p{L}/u.test(q.value)||/(\S)\1{24}/u.test(q.value)||/[<>|\x00-\x08]/.test(q.value)){fail('Write your question in plain text.');return}
 const now=Date.now()
 attempts=attempts.filter(t=>t>now-600000)
 if(attempts.length>=5)retryAt=Math.max(retryAt,attempts[0]+600000)
 if(retryAt>now){fail(waitMessage((retryAt-now)/1000));return}
 attempts.push(now)
 respond()
}
function waitMessage(seconds){
 const amount=Math.ceil(seconds>60?seconds/60:seconds)
 const unit=seconds>60?'minute':'second'
 return 'Try again in '+amount+' '+unit+(amount===1?'':'s')+'. You can read an example while you wait.'
}
async function respond(){
 busy=true;q.readOnly=true;send.disabled=true;el('examples').hidden=true;el('reply').hidden=true
 const stopWaiting=startWaiting()
 let reply
 try{
   const res=await fetch('https://art-of-war-inference.vercel.app/api/ask',{method:'POST',credentials:'omit',cache:'no-store',headers:{'Content-Type':'application/json'},body:JSON.stringify({question:q.value.trim()}),signal:AbortSignal.timeout(240000)})
   if(res.status===429){
     const info=await res.json().catch(()=>({}))
     const wait=info.retry||60
     retryAt=Date.now()+wait*1000
     return fail(waitMessage(wait))
   }
   if(res.status===400)return fail('Write a short question in plain text.')
   if(res.status===422)return fail('Try naming the choice you face. What are your options?')
   if(!res.ok)return fail('Tzu-1.0 can’t answer right now. Try again later or read an example.')
   const out=await res.json()
   if(typeof out.answer!=='string'||!out.answer.trim())return fail('Try asking another way.')
   reply=out.answer
 }catch{
   fail('We couldn’t reach Tzu-1.0. Try again in a few minutes or read an example.')
 }finally{
   stopWaiting()
   busy=false;q.readOnly=false;send.disabled=false
   if(!reply) el('examples').hidden=false
 }
 if(reply) display(reply)
}
fetch('./examples.json').then(r=>r.json()).then(data=>{
  examples=data
  tiles()
}).catch(()=>{el('example-title').textContent='We couldn’t load the examples.';el('more').hidden=true})
fetch('./edition.json').then(r=>r.json()).then(data=>{
  el('instruction').textContent=data.instruction
}).catch(()=>{el('instruction').textContent='We couldn’t load the style instruction.'})
