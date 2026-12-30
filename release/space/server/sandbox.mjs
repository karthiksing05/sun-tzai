// Operator CLI. Never deploy this file with the public API.
import {getAuth} from '@vercel/sandbox/dist/auth/index.js'
import {Sandbox} from '@vercel/sandbox'
import {readFile} from 'node:fs/promises'
import assert from 'node:assert/strict'

const action = process.argv[2]
assert(['init','sync','stop','status'].includes(action), 'Choose init, sync, stop or status')
const {orgId, projectId} = JSON.parse(await readFile('.vercel/project.json','utf8'))
const {token} = getAuth()
const r = await fetch('https://api.vercel.com/v2/teams', {
  headers:{Authorization:'Bearer '+token}, redirect:'error'
})
assert.equal(r.status,200)
const team = (await r.json()).teams.find(t=>t.id===orgId)
assert.equal(team?.billing?.plan,'hobby','Expected a linked Hobby project')
const args = {teamId:orgId,projectId,token,name:'strategist-cpu'}
const vm = action==='init' ? await Sandbox.create({
  ...args,persistent:true,snapshotExpiration:0,keepLastSnapshots:{count:1,expiration:0},
  timeout:1200000,resources:{vcpus:4}
}) : await Sandbox.get({...args,resume:action==='sync'})

async function run(command, args) {
  const c = await vm.runCommand(command,args)
  if (c.exitCode!==0) throw Error((await c.stderr()).slice(-700))
  console.log(await c.stdout())
}
async function sync() {
  const files = [['topics.py','topics.py'],['answer.py','answer.py'],['../adapter.py','adapter.py'],
                 ['../edition.json','new.json'],['sync.py','sync.py']]
  await vm.writeFiles(await Promise.all(files.map(async ([src,dst])=>({
    path:'counsel/'+dst,content:await readFile(src)
  }))))
  await run('flock',['counsel/request.lock','python3','counsel/sync.py'])
}
if(action==='status') console.log(vm.name,vm.vcpus,vm.status,vm.timeout)
if(action==='stop') await vm.stop()
if(action==='sync') await sync()
if(action==='init') {
  await vm.writeFiles([{path:'install.sh',content:await readFile('install.sh')}])
  await run('bash',['install.sh'])
  await sync()
  await vm.update({timeout:300000})
  await vm.stop()
}
