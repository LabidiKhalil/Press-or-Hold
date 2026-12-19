// Display only the saved call and its exact group. No fallback to a stronger result.
// Show balance checks and ranges alongside the comparison.
// Both the plan and the replay drawer use this rendering.
const names=['PRESS','HOLD','NO CLEAR EDGE','NOT ENOUGH EVIDENCE']
const mark=(kind,size=16)=>`<span class="shape">${icon(tones[kind],size)}</span><span class="callName">${kind===4?'<span class="long">'+calls[4]+'</span><span class="short">Discuss</span>':calls[kind]}</span>`
const turnover=id=>id.split('|').includes('after_turnover')&&!study.sample&&study.checks.turnover==='DROP'
// Same balance rule for every group (scripts/run_balance.py). No balance row = fails (safe default).
const balanced=id=>study.sample||!!study.balance[id]?.[1]
// 3 decimals: 0.0994 must not read as the 0.10 limit.
const smd=id=>Number.isFinite(study.balance[id]?.[0])?study.balance[id][0].toFixed(3):'not available'
const unfair=id=>'Pressed and held moments were too different before the pass (balance '+smd(id)+')'
const discussion=id=>turnover(id)||!balanced(id)
const check=id=>turnover(id)?`<p class="warn">Turnover, ${warning}</p>`:!balanced(id)?`<p class="warn">Discussion only, ${unfair(id)}</p>`:''
function fair(id){
 if(study.sample||discussion(id))return ''
 const limit=study.rules.balance_limit,close=study.balance[id][0]>=.95*limit
 return `<p class="fair">${close?`Balance ${smd(id)}, just inside the ${limit.toFixed(2)} rule.`:`Fair comparison, balance ${smd(id)}`}</p>`
}
function group(id){
 const [label,m,lo,hi,a,b]=study.decisions[presets[f.preset]][id]||[names[3],null,null,null,0,0]
 const kind=discussion(id)?4:names.indexOf(label)
 return {id,a,b,m,lo,hi,kind,strength:kind<2?Math.min(3,Math.ceil(Math.abs(m)/.07)):0}
}
function reason(g){
 if(turnover(g.id))return 'Failed a check, discussion only.'
 if(!balanced(g.id))return unfair(g.id)+'.'
 if(!g.a&&!g.b)return 'No saved comparison.'
 if(Math.min(g.a,g.b)<study.rules.min_cases)return 'Too few cases in at least one group.'
 return ['The range favours pressing.','The range favours holding shape.',
 'The range does not clear the minimum margin.','Too much uncertainty for a call.'][g.kind]
}
const fmt=(n,d=1)=>n==null?'—':(n>0?'+':'')+n.toFixed(d).replace('-','−')
const signed=n=>fmt(n,3)
const outcomes={regain_2s:'ball won back within 2 s',regain_5s:'ball won back within 5 s',regain_10s:'ball won back within 10 s',
 ladder_regain_5_15s:'ball won back between 5 and 15 s',forced_loss_indirect:'lost the ball without a tackle',
 forced_back_or_long:'back or long passes',pushed_wide:'wide endings',ladder_advanced:'attacks moving 10 m forward or shooting',
 shot_15s:'shots in 15 s',dangerous_pass:'dangerous passes',epv_delta:'opponent EPV'}
// Always pressing compared with holding, as counts out of 100 similar cases. Never % or points.
const clear=(lo,hi)=>lo*hi>0
const verdict=(lo,hi)=>clear(lo,hi)?'Clear':'No real difference'
function per100(v,lo,hi,range=true){
 if([v,lo,hi].some(n=>!Number.isFinite(n)))return '—'
 if(!clear(lo,hi))return 'No real difference'
 const n=Math.round(Math.abs(v)*100),[a,b]=[lo,hi].map(x=>Math.round(Math.abs(x)*100)).sort((x,y)=>x-y)
 return `${n||'under 1'} ${v<0?'fewer':'more'} in 100`+(range?` (${a} to ${b})`:'')
}
function why(g){
 if(g.kind>1)return ''
 const w=study.weights[presets[f.preset]],dir=g.kind===0?1:-1
 let best=null
 for(const [k,[v,lo,hi,good,sd]] of Object.entries(study.effects[g.id]||{})){
  if(!w[k]||!sd||!Number.isFinite(v))continue
  const part=w[k]*v*good/sd*dir   // same sign/SD scaling as the saved call score
  if(!best||part>best.part)best={k,v,lo,hi,part}
 }
 if(!best||best.part<=0)return ''
 const size=best.k==='epv_delta'?verdict(best.lo,best.hi):per100(best.v,best.lo,best.hi,false)
 return `<p class="why">Why: ${outcomes[best.k]} (${size})</p>`
}
function tradeoffs(g){
 const weights=study.weights[presets[f.preset]]
 const results=[]
 if(!discussion(g.id)&&Math.min(g.a,g.b)>=study.rules.min_cases){
  for(const [key,[value,lo,hi,good]] of Object.entries(study.effects[g.id]||{})){
   if(!weights[key]||[value,lo,hi].includes(null)||!clear(lo,hi)||key==='epv_delta')continue
   results.push({key,value,lo,hi,benefit:value*good})
  }
 }
 if(!study.sample&&!balanced(g.id))return `<div class="gains"><p class="noCall">No call: comparison not fair (balance ${smd(g.id)})</p></div>`
 const list=positive=>results.filter(r=>(r.benefit>0)===positive)
  .sort((a,b)=>Math.abs(b.value)-Math.abs(a.value)).slice(0,2).map(r=>
   `<div class="metric"><b>${per100(r.value,r.lo,r.hi,false)}</b><span>${outcomes[r.key]} (${per100(r.value,r.lo,r.hi).split(' (')[1]}</span></div>`
  ).join('')||'<p class="note">No clear difference shown</p>'
 return `<div class="gains"><div class="small"><strong>Pressing compared with holding</strong>, out of 100 similar cases</div>
 <div class="columns"><div><h3>What you gain</h3>${list(true)}</div><div><h3>What it costs</h3>${list(false)}</div></div>
 <p class="note">Group averages only. See How sure? for ranges and exclusions.</p></div>`
}
function card(id,old=null,hero=false,band=null){
 const g=group(id),scale=Math.max(.30,Math.abs(g.lo||0),Math.abs(g.hi||0),Math.abs(g.m||0))
 const present=!discussion(id)&&[g.lo,g.hi,g.m].every(Number.isFinite)
 const number=n=>50+48*n/scale+'%'
 const sure=btn('how',icon('info')+'How sure?','how',`data-id="${id}"`)
 const range=`<div><div class="rail" role="img" aria-label="${present?'95% range. '+reason(g):'Range unavailable'}">
 <span class="interval" style="opacity:${+present};left:${number(g.lo)};width:${(g.hi-g.lo)*48/scale}%"></span>
 <span class="midpoint" style="opacity:${+present};left:${number(g.m)}"></span></div>
 <div class="scale"><span>Hold</span><span>Even</span><span>Press</span></div></div>`
 const gains=tradeoffs(g)
 const html=hero?`<div class="decision">
 <h2 class="situation">${context(id)}</h2>
 <div class="verdict" aria-live="polite"><span class="badge">${mark(g.kind,g.kind===3?24:32)}</span></div>
 <p class="explain ${discussion(id)?'warn':''}"><strong>${presets[f.preset]}.</strong> ${turnover(id)?warning:!balanced(id)?unfair(id):priorities[presets[f.preset]]}</p>${why(g)}${fair(id)}</div>
 <div class="support"><div class="between"><h3>95% range</h3>${sure}</div>${range}
 <p class="reason">${reason(g)}</p>
 <div class="sample"><b>${num(g.a+g.b)} cases¹</b><span>${num(g.a)} pressed, ${num(g.b)} held</span></div></div>${gains}${coachNote(id)}`:
 `<div class="left"><div class="between"><span class="small">${presets[f.preset]}, ${band} line</span>${sure}</div>
 <div class="verdict" aria-live="polite"><span>${context(id)}:</span><span class="badge">${mark(g.kind,20)}</span></div>
 ${check(id)}${why(g)}${fair(id)}<div class="between small"><b>95% range</b><span>${reason(g)}</span></div>${range}
 <div class="small"><strong>${num(g.a+g.b)} cases¹</strong> , ${g.a} pressed &nbsp; / &nbsp; ${g.b} held</div></div>${gains}`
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
  const change=k==='epv_delta'?`${fmt(v,4)} (${fmt(l,4)} to ${fmt(h,4)})`:per100(v,l,h)
  return `<tr><td>${outcomes[k]}</td><td>${Math.round(100*ws[k])}%</td><td>${change}</td><td>${verdict(l,h)}</td></tr>`
 }).join('')
 return `<div class="flow"><h2>${context(id)}</h2>${check(id)}
 <p>${presets[f.preset]}, ${reason(g)}</p>
 ${discussion(id)?'':`<div class="event">Weighted edge ${signed(g.m)} SD, 95% range ${signed(g.lo)} to ${signed(g.hi)}</div>
 <p>Positive favours pressing. Each outcome is standardised using its standard deviation (SD). The profile combines them within each match bootstrap draw.</p>
 <h3>Pressing compared with holding, out of 100 similar cases (EPV on its own scale)</h3>
 <table><thead><tr><th>Outcome</th><th>Weight</th><th>Change (95% range)</th><th>Verdict</th></tr></thead><tbody>${rows}</tbody></table>`}
 <p>¹ Counts use the smaller available sample for each action across weighted goals. EPV means expected possession value. Attacks moving 10 m forward or shooting count only when there was no regain by 15 seconds.</p>
 <p>Gains and costs show up to two largest weighted-in outcomes per side by absolute frequency difference when the range excludes zero. EPV uses another scale. An empty column does not mean zero risk.</p>
 <p>At least ${study.rules.min_cases} cases per arm. The entire range must clear ±${study.rules.min_edge} SD for a direction. Otherwise a width above ${study.rules.max_width} SD means not enough cases. Every group with a call also passed the balance check: weighted differences below 0.10 before the pass.</p></div>`
}
