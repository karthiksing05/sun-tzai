import {Sandbox} from '@vercel/sandbox'
import {randomUUID} from 'node:crypto'
const origins=['https://karthiksing05-the-art-of-when.static.hf.space','https://karthiksing05-the-art-of-when.hf.space']
export default async function ask(req,res){
  const origin=req.headers.origin
  res.setHeader('Cache-Control','private, no-store')
  res.setHeader('Vary','Origin')
  if(!origins.includes(origin))return res.status(403).end()
  res.setHeader('Access-Control-Allow-Origin',origin)
  res.setHeader('Access-Control-Allow-Methods','POST, OPTIONS')
  res.setHeader('Access-Control-Allow-Headers','Content-Type')
  res.setHeader('Access-Control-Max-Age','600')
  if(req.method==='OPTIONS')return res.status(204).end()
  if(req.method!=='POST')return res.status(405).end()
  if(!req.headers['content-type']?.startsWith('application/json')||Number(req.headers['content-length']||0)>4096)return res.status(400).end()
  const q=typeof req.body?.question==='string'?req.body.question.trim():''
  if(q.length<4||q.length>550||/[<>|\x00-\x08]/.test(q))return res.status(400).json({error:'question'})
  try{
    const vm=await Sandbox.get({name:'strategist-cpu',resume:true})
    const id=randomUUID().replaceAll('-','')
    await vm.writeFiles([{path:'/tmp/'+id+'.txt',content:Buffer.from(q),mode:0o600}])
    const c=await vm.runCommand('timeout',['200','python3','counsel/answer.py',id])
    if(c.exitCode!==0)return res.status(503).json({error:'unavailable'})
    const r=JSON.parse(await c.stdout())
    if(r.answer&&r.revision)return res.status(200).json({answer:r.answer,revision:r.revision})
    return res.status(r.error==='busy'?429:422).json({error:r.error})
  }catch(e){
    console.warn('Inference unavailable',e.name,e.statusCode||e.status||'')
    return res.status(503).json({error:'unavailable'})
  }
}
