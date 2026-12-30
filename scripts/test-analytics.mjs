import assert from 'node:assert/strict'
import {authorize,report,html,serve} from './analytics.mjs'
const team={slug:'karthiksing05s-projects',id:'team',membership:{confirmed:true,role:'OWNER'},billing:{plan:'hobby'}}
const owner={username:'karthiksing05'}
const link={orgId:'team',projectName:'art-of-war-inference',projectId:'project'}
authorize(owner,team,link)
for (const bad of [[null,team,link],[{username:'someone'},team,link],[owner,{...team,membership:{role:'MEMBER',confirmed:true}},link],[owner,team,{...link,orgId:'different'}],[owner,team,{...link,projectName:'different'}],[owner,{...team,billing:{plan:'pro'}},link]])
  assert.throws(()=>authorize(...bad),/owner/)
const results=report({'2026-12-30':{learning:3,query:'NO_RAW_TEXT',work:'<script>'},'2026-12-20':{work:1},'2026-11-30':{work:4}},Date.parse('2026-12-30'))
assert.deepEqual([results.total,results.week],[4,3])
assert(!html(results).includes('NO_RAW_TEXT'))
const {url,server}=await serve(results)
try{
 assert.equal((await fetch(new URL('/',url))).status,404)
 assert.equal((await fetch(url,{method:'POST'})).status,404)
 const res=await fetch(url)
 assert.equal(res.status,200)
 assert.match(res.headers.get('cache-control'),/no-store/)
 assert.match(await res.text(),/4 replies/)
 assert(!server.listening)
 console.log('Owner check, aggregate windows, single-use report and access restrictions passed')
}finally{server.close()}
