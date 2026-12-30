import {Sandbox} from '@vercel/sandbox'
import {Readable} from 'node:stream'
const origins=['https://karthiksing05-sun-tzai.static.hf.space','https://karthiksing05-sun-tzai.hf.space']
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
  if(req.headers['content-type']?.split(';')[0].trim().toLowerCase()!=='application/json'||Number(req.headers['content-length']||0)>4096)return res.status(400).end()
  const q=typeof req.body?.question==='string'?req.body.question.trim():''
  if(q.length<4||q.length>550||!/\p{L}/u.test(q)||/(\S)\1{24}/u.test(q)||/[<>|\x00-\x08]/.test(q))return res.status(400).json({error:'question'})
  try{
    const vm=await Sandbox.get({name:'strategist-cpu',resume:true})
    // Keep the question out of filenames, argument lists, and application logs.
    const c=await vm.runCommand({
      cmd:'timeout',args:['200','python3','counsel/answer.py'],
      stdin:Readable.from([Buffer.from(q,'utf8')])
    })
    if(c.exitCode!==0)return res.status(503).json({error:'unavailable'})
    const r=JSON.parse(await c.stdout())
    if(r.error==='capacity'||r.error==='busy'){
      const retry=r.error==='busy'?15:Math.max(1,Math.min(3600,r.retry||60))
      res.setHeader('Retry-After',String(retry))
      return res.status(429).json({error:r.error,retry})
    }
    if(r.answer&&r.revision)return res.status(200).json({answer:r.answer,revision:r.revision})
    return res.status(422).json({error:r.error})
  }catch(e){
    console.warn('Inference unavailable',e.name,e.statusCode||e.status||'')
    return res.status(503).json({error:'unavailable'})
  }
}
