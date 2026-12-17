// Display only the saved call and its exact group. No fallback to a stronger result.
const names=['PRESS','HOLD','NO CLEAR EDGE','NOT ENOUGH EVIDENCE']
const mark=(kind,size=16)=>`<span class="shape">${icon(tones[kind],size)}</span><span class="callName">${calls[kind]}</span>`
const turnover=id=>id.split('|').includes('after_turnover')&&!study.sample&&study.checks.turnover==='DROP'
const check=id=>turnover(id)?`<p class="warn">Turnover · ${warning}</p>`:''
function group(id){
 const [label,m,lo,hi,a,b]=study.decisions[presets[f.preset]][id]||[names[3],null,null,null,0,0]
 const kind=turnover(id)?3:names.indexOf(label)
 return {id,a,b,m,lo,hi,kind,strength:kind<2?Math.min(3,Math.ceil(Math.abs(m)/.07)):0}
}
function reason(g){
 if(turnover(g.id))return 'Failed a check, discussion only.'
 if(!g.a&&!g.b)return 'No saved comparison.'
 if(Math.min(g.a,g.b)<study.rules.min_cases)return 'Too few cases in at least one group.'
 return ['The range favours pressing.','The range favours holding shape.',
 'The range does not clear the minimum margin.','Too much uncertainty for a call.'][g.kind]
}
const fmt=(n,d=1)=>n==null?'—':(n>0?'+':'')+n.toFixed(d).replace('-','−')
const signed=n=>fmt(n,3)
const outcomes={regain_5s:'5 s regains',ladder_regain_5_15s:'5–15 s regains',forced_loss_indirect:'indirect losses',
 forced_back_or_long:'back or long passes',pushed_wide:'wide endings',ladder_advanced:'advances or shots¹',
 shot_15s:'shots in 15 s',dangerous_pass:'dangerous passes',epv_delta:'opponent EPV'}
function tradeoffs(g){
 const sign=g.kind===1?-1:1, weights=study.weights[presets[f.preset]]
 const results=[]
 if(!turnover(g.id)&&Math.min(g.a,g.b)>=study.rules.min_cases){
  for(const [key,[value,lo,hi,good]] of Object.entries(study.effects[g.id]||{})){
   if(!weights[key]||[value,lo,hi].includes(null)||lo*hi<=0||key==='epv_delta')continue
   const range=[lo*sign,hi*sign].sort((a,b)=>a-b)
   results.push({key,value:value*sign,benefit:value*sign*good,range})
  }
 }
 const list=positive=>results.filter(r=>(r.benefit>0)===positive)
  .sort((a,b)=>Math.abs(b.value)-Math.abs(a.value)).slice(0,2).map(r=>
   `<div class="metric" title="95% range per 100: ${r.range.map(n=>fmt(n*100)).join(' to ')}"><b>${fmt(r.value*100)}</b> ${outcomes[r.key]}</div>`
  ).join('')||'<p class="note">No clear difference shown</p>'
 return `<div class="gains"><div class="small"><strong>${sign===1?'Pressing vs holding':'Holding vs pressing'}</strong> · per 100 similar cases</div>
 <div class="columns"><div><h3>What you gain</h3>${list(true)}</div><div><h3>What it costs</h3>${list(false)}</div></div>
 <p class="note">Group averages only. See How sure? for ranges and exclusions.</p></div>`
}
function card(id,old=null,hero=false,band=null){
 const g=group(id),scale=Math.max(.30,Math.abs(g.lo||0),Math.abs(g.hi||0),Math.abs(g.m||0))
 const present=!turnover(id)&&[g.lo,g.hi,g.m].every(Number.isFinite)
 const number=n=>50+48*n/scale+'%'
 const sure=btn('how',icon('info')+'How sure?','how',`data-id="${id}"`)
 const range=`<div><div class="rail" role="img" aria-label="${present?'95% range '+signed(g.lo)+' to '+signed(g.hi):'Range unavailable'}">
 <span class="interval" style="opacity:${+present};left:${number(g.lo)};width:${(g.hi-g.lo)*48/scale}%"></span>
 <span class="midpoint" style="opacity:${+present};left:${number(g.m)}"></span></div>
 <div class="scale"><span>Hold</span><span>Even</span><span>Press</span></div></div>`
 const gains=tradeoffs(g)
 const html=hero?`<div class="decision">
 <h1 class="situation">${context(id)}</h1>
 <div class="verdict" aria-live="polite"><span class="badge">${mark(g.kind,g.kind===3?24:32)}</span></div>
 <p class="explain ${turnover(id)?'warn':''}"><strong>${presets[f.preset]}.</strong> ${turnover(id)?warning:priorities[presets[f.preset]]}</p></div>
 <div class="support"><div class="between"><h3>95% range</h3>${sure}</div>${range}
 <p class="reason">${reason(g)}</p>
 <div class="sample"><b>${num(g.a+g.b)} cases¹</b><span>${num(g.a)} pressed · ${num(g.b)} held</span></div></div>${gains}`:
 `<div class="left"><div class="between"><span class="small">${presets[f.preset]} · ${band} line</span>${sure}</div>
 <div class="verdict" aria-live="polite"><span>${context(id)}:</span><span class="badge">${mark(g.kind,20)}</span></div>
 ${check(id)}<div class="between small"><b>95% range</b><span>${reason(g)}</span></div>${range}
 <div class="small"><strong>${num(g.a+g.b)} cases¹</strong> &nbsp; · &nbsp; ${g.a} pressed &nbsp; / &nbsp; ${g.b} held</div></div>${gains}`
 if(!old)return `<section aria-label="Group call" class="summary glass ${tones[g.kind]}">${html}</section>`
 const bar=old.querySelector('.rail')
 old.className='summary glass '+tones[g.kind];old.innerHTML=html
 const fresh=old.querySelector('.rail')
 bar.setAttribute('aria-label',fresh.getAttribute('aria-label'))
 const targets=[...fresh.children].map(c=>c.style.cssText)
 fresh.replaceWith(bar)
 void bar.offsetWidth
 ;[...bar.children].forEach((el,i)=>el.style.cssText=targets[i])
}

function detail(id){
 const g=group(id),ws=study.weights[presets[f.preset]]
 const rows=Object.entries(study.effects[id]||{}).filter(([k])=>ws[k]).map(([k,[v,l,h]])=>{
  const format=n=>n===null?'—':k==='epv_delta'?fmt(n,4):fmt(n*100)
  return `<tr><td>${outcomes[k]}</td><td>${(100*ws[k]).toFixed(1)}%</td><td>${format(v)}</td><td>${format(l)} to ${format(h)}</td></tr>`
 }).join('')
 return `<div class="flow"><h2>${context(id)}</h2>${check(id)}
 <p>${presets[f.preset]} · ${reason(g)}</p>
 ${turnover(id)?'':`<div class="event">Weighted edge ${signed(g.m)} SD · 95% range ${signed(g.lo)} to ${signed(g.hi)}</div>
 <p>Positive favours pressing. Each outcome is standardised using its standard deviation (SD). The profile combines them within each match bootstrap draw.</p>
 <h3>Press minus hold · per 100 cases except EPV</h3>
 <table><thead><tr><th>Outcome</th><th>Weight</th><th>Change</th><th>95% range</th></tr></thead><tbody>${rows}</tbody></table>`}
 <p>¹ Counts use the smaller available sample for each action across weighted goals. EPV means expected possession value. Advances or shots count when there was no regain by 15 seconds.</p>
 <p>Gains and costs show up to two largest weighted-in outcomes per side by absolute frequency difference when the range excludes zero. EPV uses another scale. An empty column does not mean zero risk.</p>
 <p>At least ${study.rules.min_cases} cases per arm. The entire range must clear ±${study.rules.min_edge} SD for a direction. Otherwise a width above ${study.rules.max_width} SD means insufficient evidence.</p></div>`
}
