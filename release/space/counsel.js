const el=id=>document.getElementById(id),q=el('question'),send=el('send'),answer=el('answer')
let busy=false,edition,examples=[],offset=0,attempts=[],retryAt=0
function statusMsg(t,s){el('status').textContent=t;el('status').dataset.state=s}
function fail(t){el('error').textContent=t;el('error').hidden=false}
function change(){
 el('count').textContent=q.value.length+' / 550';el('error').hidden=true;
 if(!busy){el('reply').hidden=true;el('examples').hidden=false}
}
q.addEventListener('input',change)
q.onkeydown=e=>{if(e.key==='Enter'&&(e.ctrlKey||e.metaKey)&&!busy){e.preventDefault();el('form').requestSubmit()}}
function display(text,source){
 answer.textContent=text;el('copy').textContent='Copy answer';el('reply').hidden=false;el('source').textContent=source;el('examples').hidden=true
 answer.focus({preventScroll:true});el('reply').scrollIntoView({block:'nearest'})
}
function tiles(){
 const area=document.querySelector('.tiles');area.replaceChildren()
 for(const x of examples.slice(offset,offset+3)){
   const b=document.createElement('button'),a=document.createElement('span')
   a.textContent='↗';a.setAttribute('aria-hidden','true');b.append(document.createTextNode(x.question),a)
   b.onclick=()=>{if(busy)return;q.value=x.question;change();display(x.answer,'Recorded model reply')}
   area.appendChild(b)
 }
}
el('more').onclick=()=>{offset=(offset+3)%examples.length;tiles()}
el('reset').onclick=()=>{q.value='';answer.textContent='';change();q.focus()}
el('copy').onclick=async()=>{try{await navigator.clipboard.writeText(answer.textContent);el('copy').textContent='Copied';setTimeout(()=>el('copy').textContent='Copy answer',1800)}catch{const r=document.createRange();r.selectNodeContents(answer);const sel=getSelection();sel.removeAllRanges();sel.addRange(r);el('copy').textContent='Selected for copying'}}
el('form').onsubmit=e=>{
 e.preventDefault();if(busy)return
 change()
 if(q.value.trim().length<4||!/\p{L}/u.test(q.value)||/(\S)\1{24}/u.test(q.value)||/[<>|\x00-\x08]/.test(q.value)){fail('Please enter your question in plain text.');return}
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
 return 'The shared model is at its limit. Try again in '+amount+' '+unit+(amount===1?'':'s')+', or read a sample reply below.'
}
async function respond(){
 busy=true;q.readOnly=true;send.disabled=true;el('examples').hidden=true;el('reply').hidden=true
 const start=Date.now();statusMsg('Composing…','busy')
 const timer=setInterval(()=>statusMsg('Composing · '+Math.floor((Date.now()-start)/1000)+'s','busy'),1000)
 try{
   const res=await fetch('https://art-of-war-inference.vercel.app/api/ask',{method:'POST',credentials:'omit',cache:'no-store',headers:{'Content-Type':'application/json'},body:JSON.stringify({question:q.value.trim()}),signal:AbortSignal.timeout(240000)})
   if(res.status===429){
     const info=await res.json().catch(()=>({}))
     const wait=info.retry||60
     retryAt=Date.now()+wait*1000
     throw Error(waitMessage(wait))
   }
   if(res.status===400)throw Error('Please ask a short question in plain text.')
   if(res.status===422)throw Error('Please rephrase your question around the choice you face.')
   if(!res.ok)throw Error('The cloud model is unavailable. Try again later or read a sample reply below.')
   const out=await res.json()
   if(!out.answer)throw Error('Please try a different question.')
   display(out.answer,'Live model reply')
 }catch(err){
   el('examples').hidden=false
   fail(err.message.startsWith('The ')||err.message.startsWith('Please ')?err.message:'Could not reach the model. Check your connection or try again in a few minutes. Sample replies are still available.')
 }finally{
   clearInterval(timer);busy=false;q.readOnly=false;send.disabled=false;statusMsg('Cloud model','ready')
 }
}
try{
 [edition,examples]=await Promise.all(['edition.json','examples.json'].map(k=>fetch('./'+k).then(r=>r.json())))
 tiles()
}catch{fail('Please reload the page to fetch the model details.')}
