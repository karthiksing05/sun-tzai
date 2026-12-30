// Owner-only reader. This script is never deployed to the site or the API.
import {readFile} from 'node:fs/promises'
import {existsSync} from 'node:fs'
import {fileURLToPath, pathToFileURL} from 'node:url'
import {resolve} from 'node:path'
import {createRequire} from 'node:module'
import {execFileSync} from 'node:child_process'
import {createServer} from 'node:http'
import {randomBytes} from 'node:crypto'

const labels={work:'Work & leadership',relationships:'Friends & family',learning:'Learning & practice',
  habits:'Habits & focus',conflict:'Conflict & boundaries',confidence:'Confidence & fear',
  decisions:'Decisions & timing',other:'Other or unclear'}
const day=t=>new Date(t).toISOString().slice(0,10)

export function authorize(user,team,link){
  if(user?.username!=='karthiksing05'||team?.slug!=='karthiksing05s-projects'||
    team?.membership?.role!=='OWNER'||team.membership.confirmed!==true||
    !link?.orgId||team.id!==link.orgId||link.projectName!=='art-of-war-inference'||
    !link.projectId||team.billing?.plan!=='hobby') throw Error('Linked Hobby project owner required.')
}
async function load(){
  const root=fileURLToPath(new URL('../',import.meta.url))
  const dir=['work/host','release/space/server'].map(k=>resolve(root,k))
    .find(k=>existsSync(resolve(k,'.vercel/project.json')))
  if(!dir)throw Error('Link the inference project with the Vercel CLI first.')
  // Refresh an expired local session through the CLI. No credentials reach the browser.
  execFileSync('vercel',['whoami'],{cwd:dir,stdio:'ignore',timeout:30000})
  const require=createRequire(resolve(dir,'package.json'))
  const {token}=require('@vercel/sandbox/dist/auth/index.js').getAuth()
  if(!token)throw Error('Sign in to Vercel first.')
  const link=JSON.parse(await readFile(resolve(dir,'.vercel/project.json'),'utf8'))
  async function api(path){
    const r=await fetch('https://api.vercel.com/v2/'+path,{headers:{Authorization:'Bearer '+token},redirect:'error'})
    if(!r.ok)throw Error('Vercel authentication required.')
    return r.json()
  }
  const [{user},{teams}]=await Promise.all([api('user'),api('teams')])
  const team=teams.find(t=>t.id===link.orgId)
  authorize(user,team,link)
  const {Sandbox}=require('@vercel/sandbox')
  const vm=await Sandbox.get({name:'strategist-cpu',teamId:team.id,projectId:link.projectId,token,resume:true})
  const buf=await vm.readFileToBuffer({path:'counsel/topics.json'})
  return buf?JSON.parse(buf):{}
}

export function report(data,now=Date.now()){
  const dates=Array.from({length:30},(_,i)=>day(now-(29-i)*86400000))
  const rows=Object.keys(labels).map(key=>{
    const counts=dates.map(d=>{
      const n=data[d]?.[key]
      return Number.isSafeInteger(n)&&n>=0?n:0
    })
    return {label:labels[key],total:counts.reduce((a,b)=>a+b),week:counts.slice(-7).reduce((a,b)=>a+b)}
  }).sort((a,b)=>b.total-a.total)
  return {from:dates[0],to:dates.at(-1),total:rows.reduce((sum,r)=>sum+r.total,0),week:rows.reduce((sum,r)=>sum+r.week,0),rows}
}
export function html(result){
  const bars=result.rows.map(({label,total,week})=>{
    const pct=Math.round(total*100/Math.max(1,result.total))
    return '<tr><th scope="row">'+label+'</th><td>'+week+'</td><td>'+total+'</td><td><div><i style="width:'+pct+'%"></i></div>'+pct+'%</td></tr>'
  }).join('')
  return '<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Sun TzAI · Private report</title><style>'+
  '*{box-sizing:border-box}body{max-width:790px;margin:5vh auto;padding:4%;color:#212c28;background:#f6f2e9;font:15px/1.6 system-ui}b{font:600 12px system-ui;letter-spacing:.16em;color:#9e331f}h1{font:normal clamp(34px,6vw,52px) Georgia;letter-spacing:-.04em;margin:14px 0}table{width:100%;border-collapse:collapse;font-variant-numeric:tabular-nums}th,td{border-bottom:1px solid #d5ccbb;padding:10px 3px;text-align:right}th:first-child{text-align:left}tbody th{font:normal 19px Georgia}thead{font-size:12px}td:last-child{width:34%}div,i{display:inline-block;height:6px;background:#ded7c8;width:60%;margin-right:12px;vertical-align:middle;text-align:left}i{display:block;background:#9e331f}p{color:#5b5b50}@media(max-width:520px){div{display:none}td:last-child{width:16%}tbody th{font-size:15px}}'+
  '</style><main><b>SUN TzAI &nbsp; / &nbsp; OWNER REPORT</b><h1>What people ask about</h1><p>'+result.from+' through '+result.to+' · UTC</p><p><strong>'+result.total+' replies in 30 days</strong> · '+result.week+' in the last 7 days</p><table><thead><tr><th>Topic</th><th>7 days</th><th>30 days</th><th>Share</th></tr></thead><tbody>'+bars+'</tbody></table><p>Each checked live reply counts once. Recorded examples are excluded. A keyword match estimates the main topic and can miss context. Only daily totals are kept. Run the viewer again for a fresh report.</p></main></html>'
}

// Bind only to loopback. One unguessable link, one successful read, then close.
export async function serve(result){
  const key='/'+randomBytes(32).toString('hex')
  let served=false
  const server=createServer((req,res)=>{
    res.setHeader('Cache-Control','private, no-store')
    res.setHeader('Content-Security-Policy',"default-src 'none'; style-src 'unsafe-inline'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'")
    res.setHeader('Referrer-Policy','no-referrer')
    if(served||req.method!=='GET'||req.headers.host!==host||req.url!==key)return res.writeHead(404).end()
    served=true
    res.writeHead(200,{'Content-Type':'text/html; charset=utf-8','Connection':'close'}).end(html(result))
    server.close()
  })
  let host
  await new Promise((ok,fail)=>server.once('error',fail).listen(0,'127.0.0.1',ok))
  host='127.0.0.1:'+server.address().port
  setTimeout(()=>server.close(),60000).unref()
  return {server,url:'http://'+host+key}
}
if(process.argv[1]&&import.meta.url===pathToFileURL(process.argv[1]).href){
  try{
    const result=report(await load())
    if(process.argv.includes('--summary'))console.table(result.rows)
    else{
      const {url}=await serve(result)
      if(process.platform==='darwin')execFileSync('open',[url],{stdio:'ignore'})
      else console.log('Open once on this computer within 60 seconds',url)
    }
  }catch{console.error('Could not open the report. Check Vercel CLI sign-in, project ownership and Sandbox availability.');process.exitCode=1}
}
