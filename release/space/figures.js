// All plotted numbers come from scripts/site_figures.py and the public Hub logs.
const node = (tag, cls, label) => {
  const element = document.createElement(tag)
  if (cls) element.className = cls
  if (label !== undefined) element.textContent = label
  return element
}
const mean = values => values.reduce((s,v)=>s+v,0)/values.length
const checkpoints = 'https://huggingface.co/karthiksing05/Tzu-1.0/blob/main/checkpoints/'

function plot(id, curves, stages) {
  const figure = document.getElementById(id)
  const container = figure.querySelector('.plot')
  const sft = id === 'learning'
  const metric = sft ? 'loss' : 'kl'
  const label = sft ? 'Loss' : 'KL'
  const ticks = sft ? [1,2,3,4,5,6] : [0,.002,.004,.006]
  const format = value => value.toFixed(sft ? 2 : 5)
  const width = sft ? 32 : 10
  const y = value => 100*(1-(value-ticks[0])/(ticks.at(-1)-ticks[0]))
  container.innerHTML = `
    <div class="switches" role="group" aria-label="Training run"></div>
    <div class="keys"><span>Per update</span><span>${width}-update average</span><small>Drag or use ← → to inspect</small></div>
    <div class="axes">
     <div class="traces" aria-hidden="true">
      <svg viewBox="0 0 1000 200" preserveAspectRatio="none">
       <polyline class="raw"></polyline>
       <polyline class="trend"></polyline>
      </svg>
      <div class="cursor"><i></i></div>
     </div>
     <input type="range" min="1" aria-label="Inspect ${label} by optimizer update">
    </div>
    <div class="readout" aria-hidden="true"></div>`
  const axes = container.querySelector('.axes')
  const field = axes.querySelector('input')
  const marker = axes.querySelector('.cursor')
  const readout = container.querySelector('.readout')
  const source = node('a','source-note','Training log ↗')
  source.target = '_blank'
  source.rel = 'noreferrer'
  figure.append(source)
  for (const tick of ticks) {
    const rule = node('span','y-tick', tick.toString())
    rule.style.top = y(tick)+'%'
    rule.setAttribute('aria-hidden','true')
    axes.prepend(rule)
  }
  const buttons = Object.keys(stages).map(key=>{
    const button = node('button','',stages[key])
    button.type = 'button'
    button.onclick = ()=>draw(key)
    container.querySelector('.switches').append(button)
    return button
  })
  function draw(key) {
    buttons.forEach(b=>b.setAttribute('aria-pressed',String(b.textContent===stages[key])))
    source.href = checkpoints+key+'/history.json'
    const values = curves[key][metric]
    const n = values.length
    const x = i => i/(n-1)*100
    // Start the trend at the first complete trailing window. Never pad the data.
    const avg = values.map((_,i)=>i<width-1 ? null : mean(values.slice(i+1-width,i+1)))
    const points = arr=>arr.map((v,i)=>v===null?'':(10*x(i)).toFixed(2)+','+(2*y(v)).toFixed(2)).join(' ')
    axes.querySelector('.raw').setAttribute('points',points(values))
    axes.querySelector('.trend').setAttribute('points',points(avg))
    axes.querySelectorAll('.x-tick').forEach(e=>e.remove())
    const marks = sft ? [1,n/4,n/2,3*n/4,n] : [1,Math.round(n/4),n/2,Math.round(3*n/4),n]
    for (const step of marks) {
      const tick = node('span','x-tick',step)
      tick.setAttribute('aria-hidden','true')
      if (sft && step===n/2) tick.classList.add('boundary')
      tick.style.left = x(step-1)+'%'
      axes.prepend(tick)
    }
    const first = format(avg[width-1]), last = format(avg.at(-1))
    const reading = figure.querySelector('.reading')
    if (sft) {
      const middle = format(avg[n/2-1])
      reading.textContent = 'Average loss fell from '+first+' over the first 32 updates to '+middle+
        ' at the end of epoch 1 (update '+n/2+') and '+last+' at the end of epoch 2. '+
        (key==='sft2'?'Most of the drop came early.':'This run used different examples, so compare the two epochs within this run.')
    } else {
      const fraction = (mean(curves[key].clip_fraction)*100).toFixed(2)
      reading.textContent = 'Mean KL rose from '+first+' in the first ten updates to '+last+
        ' in the last ten. Across the run, an average of '+fraction+'% of token probability ratios fell outside the 0.8–1.2 range.'
    }
    field.max = n
    function inspect(step) {
      const i = step-1
      const raw = format(values[i]), smooth = avg[i]===null ? '—' : format(avg[i])
      marker.style.left = x(i)+'%'
      marker.firstElementChild.style.top = y(values[i])+'%'
      const fields = ['Update '+step, label+' '+raw, 'Avg. '+smooth]
      readout.replaceChildren(...fields.map(text=>node('span','',text)))
      field.value = step
      field.setAttribute('aria-valuetext',stages[key]+', update '+step+' of '+n+', '+label+' '+raw+
        (avg[i]===null ? '' : ', trailing average '+smooth))
    }
    field.oninput = ()=>inspect(field.valueAsNumber)
    field.onpointermove = e=>{
      if (e.pointerType!=='mouse' || e.buttons) return
      const box = axes.getBoundingClientRect()
      const position = Math.max(0,Math.min(1,(e.clientX-box.left)/box.width))
      inspect(1+Math.round(position*(n-1)))
    }
    inspect(n)
  }
  draw(Object.keys(stages)[0])
  figure.hidden = false
}

function validation(rows) {
  const figure = document.getElementById('validation')
  ;['With','Without'].forEach((label,i)=>{
    const row = node('tr')
    const header = node('th','',label)
    header.scope = 'row'
    row.append(header)
    for (const scores of rows) {
      const total = i ? 24 : 64
      const cell = node('td','',scores[i]+' / '+total)
      cell.style.setProperty('--share',100*scores[i]/total+'%')
      row.append(cell)
    }
    figure.querySelector('tbody').append(row)
  })
  figure.hidden = false
}

function bar(value, limit, text) {
  const row = node('span','bar-row')
  const track = node('span','bar-track')
  track.setAttribute('aria-hidden','true')
  const fill = node('i')
  fill.style.width = (100*value/limit)+'%'
  track.append(fill)
  row.append(track,node('span','grade',text))
  return row
}

function rewardChart({question,answers}) {
  const figure = document.getElementById('rewards')
  const average = mean(answers.map(pair=>pair[1]))
  figure.querySelector('.case').textContent = question
  figure.style.setProperty('--average',average*100+'%')
  const key = figure.querySelector('.reward-key')
  key.append(node('span','','Reward · 0 to 1'),node('span','','Mean '+average.toFixed(5)))
  for (const [reply,score] of answers) {
    const item = node('li',score>average ? 'higher':'lower')
    item.append(node('span','sample',reply),bar(score,1,score.toFixed(4)))
    figure.querySelector('ol').append(item)
  }
  figure.hidden = false
}

function judgeChart({criteria, grades, example}) {
  const models = ['Tzu-1.0','Transfer SFT','GRPO 2']
  const figure = document.getElementById('rubric')
  const select = figure.querySelector('select')
  const chart = figure.querySelector('.grades')
  const sample = figure.querySelector('.case')
  sample.append(node('p','',example[0]))
  models.forEach((name,i)=>{
    const quote = node('blockquote','',example[i+1])
    sample.append(node('cite','',name),quote)
  })
  const key = node('div','keys')
  models.forEach(name=>key.append(node('span','',name)))
  chart.append(key)
  const scale = node('div','grade-scale')
  scale.setAttribute('aria-hidden','true')
  for(let n=0;n<=4;n++) scale.append(node('span','',n))
  chart.append(scale)
  const displays = criteria.map(criterion=>{
    const group = node('div','criterion')
    group.append(node('span','',criterion[0].toUpperCase()+criterion.slice(1)))
    const bars = node('div')
    const rows = models.map(model=>{
      const row = bar(0,4,'')
      row.prepend(node('span','sr',model+' '))
      bars.append(row)
      return row
    })
    group.append(bars)
    chart.append(group)
    return rows
  })
  const captions = {
    all:'The judge scored Tzu-1.0 highest on all seven averages. It gave directness 3.55 out of 4 and distinction just 2.19.',
    matched:'These 64 questions also appear in the run without a style instruction. Switch between the two to compare the same questions.',
    plain:'Without the instruction, Tzu-1.0’s voice score fell from 2.44 to 1.89 on the same 64 questions.',
    patience:'On this question, the judge gave GRPO 2 full marks. It gave Tzu-1.0 just 1 for relevance and scored the five-word transfer answer zero throughout.'
  }
  function update() {
    const cohort = select.value
    sample.hidden = cohort!=='patience'
    displays.forEach((rows,i)=>rows.forEach((row,j)=>{
      const value = grades[cohort][j][i]
      row.querySelector('i').style.width = 25*value+'%'
      row.querySelector('.grade').textContent = value.toFixed(cohort==='patience'?0:2)
    }))
    figure.querySelector('.reading').textContent = captions[cohort]
  }
  select.onchange = update
  update()
  figure.hidden = false
}

export async function renderFigures() {
  const response = await fetch('./figures.json')
  if (!response.ok) throw Error('Figure data unavailable')
  const data = await response.json()
  plot('learning',data.curves,{sft2:'Initial SFT', abstract2:'Transfer SFT'})
  validation(data.validation)
  rewardChart(data.rollout)
  plot('policy',data.curves,{grpo1:'GRPO 1', grpo2:'GRPO 2'})
  judgeChart(data)
}
