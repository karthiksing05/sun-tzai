// Local operator command. Only "apply" can insert a new rule.
import {getAuth} from '@vercel/sandbox/dist/auth/index.js'
import {readFile} from 'node:fs/promises'
import assert from 'node:assert/strict'
const {orgId, projectId} = JSON.parse(await readFile('.vercel/project.json','utf8'))
const {token} = getAuth()
const r = await fetch('https://api.vercel.com/v2/teams', {
  headers:{Authorization:'Bearer '+token}, redirect:'error'
})
assert.equal(r.status,200)
const team = (await r.json()).teams.find(t=>t.id===orgId)
assert.equal(team?.billing?.plan,'hobby','Expected a linked Hobby project')
const url='https://api.vercel.com/v1/security/firewall/config'
const auth={Authorization:'Bearer '+token,'Content-Type':'application/json'}
async function call(method='GET',body){
 const r=await fetch(url+(method==='GET'?'/active':'')+'?projectId='+projectId+'&teamId='+orgId,{method,headers:auth,body:body?JSON.stringify(body):undefined,redirect:'error'})
 const data=await r.json()
 if(method==='GET' && r.status===404 && data.error?.message==='Config not found')return {rules:[]}
 if(!r.ok){console.error(r.status,data.error?.code,data.error?.message?.slice(0,280));process.exit(1)}
 return data
}
const config=await call()

const rule=JSON.parse(await readFile('rate-limit.json','utf8'))
const rules=config.rules||[]
const existing=rules.find(r=>r.name===rule.name)
if(process.argv[2]==='apply'&&!existing){
 assert(!rules.some(r=>r.action?.mitigate?.action==='rate_limit'))
 assert(rules.length<3)
 await call('PATCH',{action:'rules.insert',value:rule})

}
const status=await call()
const installed=status.rules?.find(r=>r.name===rule.name)
console.log('active rule',installed?.active,installed?.conditionGroup?.[0].conditions,installed?.action?.mitigate)
if(process.argv[2]==='apply')assert(installed?.active)
