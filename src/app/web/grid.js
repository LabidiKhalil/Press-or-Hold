function filters(){
 return `<section class="glass filters" aria-label="Match and situation">
 <div class="pair">${select('match','Match',matches,f.match)}${select('preset','Coach profile',presets,f.preset)}</div>
 ${btn('filters',icon('filter')+'Situation filters','filtersToggle','aria-expanded="false" aria-controls="third trigger height action"')}
 ${select('third','Pitch third',thirds,f.third,'All thirds')}${select('trigger','Trigger',triggers,f.trigger,'All triggers')}${select('height','Line height',heights,f.height,'All lines')}${select('action','Team action',['Pressed','Held'],f.action,'Both actions') }${btn('reset',icon('reset')+'Reset filters','reset')}</section>`
}
function grid(){
 const byLine=axis==='line',cols=byLine?lines:thirds
 const chips=[['third|middle_third',1,'Middle third · all triggers'],['overall',-1,'Overall']].map(([id,j,name])=>btn('call',name,'callChip',`data-id="${id}" data-j="${j}" aria-pressed="${id===cell}"`)).join('')
 const summary=byLine?'':`<div class="trigger"><span>All triggers</span></div>${cols.map((_,j)=>`<button data-act="cell" data-i="-1" data-j="${j}" class="cell"></button>`).join('')}`
 return `<section class="panel gridBox flow">${study.sample?'':`<div class="calls row"><span class="small">Calls</span>${chips}</div>`}<div class="between"><h2>Situation grid</h2>
 <div class="row">${modes.map(m=>btn('axis',m==='third'?'By third':'By line','',`data-mode="${m}" aria-pressed="${m===axis}"`)).join('')}</div></div>
 <div class="grid"><span class="small">All zones</span>${cols.map(t=>`<span class="small">${t} ${axis}</span>`).join('')}${summary}
 ${triggers.map((name,i)=>`<div class="trigger">${btn('trigger',name,'bare',`data-i="${i}" title="Compare all ${name.toLowerCase()} situations"`)}
 ${i===3&&turnover('trigger|after_turnover')?'<span class="warn">failed a check, discussion only</span>':''}</div>
 ${cols.map((_,j)=>`<button data-act="cell" data-i="${i}" data-j="${j}" class="cell"></button>`).join('')}`).join('')}</div>
 ${study.sample?'':'<p class="legend">No call here: pressed and held moments were too different before the pass. Watch the clips and discuss.</p>'}
 <div class="note">Select a trigger name for all zones. Numbers count comparison cases¹. More bars mean a larger difference. Tags can overlap.</div></section>`
}
function gridId(t,j){
 if(!t)return 'third|'+study.thirds[j]          // the "All triggers" summary row
 return axis==='third'?'third_x_trigger|'+study.thirds[j]+'|'+t:'trigger_x_line|'+t+'|'+lines[j].toLowerCase()
}
function updateGrid(){
 $$('.trigger button').forEach(el=>{
  const id='trigger|'+study.triggers[el.dataset.i]
  el.dataset.active=id===cell
  el.title=trigger(study.triggers[el.dataset.i])+' · all zones · '+calls[group(id).kind]
 })
 $$('.cell').forEach(el=>{
  const id=gridId(study.triggers[el.dataset.i],+el.dataset.j),g=group(id),value=g.a+g.b
  el.dataset.id=id
  el.className='cell '+(discussion(id)?'Clip':tones[g.kind]);el.dataset.active=id===cell
  el.setAttribute('aria-label',context(id)+', '+calls[g.kind]+', '+value+' cases. '+(discussion(id)?calls[4]+'. ':'')+(id===cell?' Selected':''))
  el.title=context(id)+' · '+g.a+' pressed, '+g.b+' held. '+reason(g)+(turnover(id)?' '+warning:'')
  if(discussion(id)){el.innerHTML=`<span class="row">${num(value)} cases</span><span class="small">clips</span>`;return}
  el.innerHTML=`<span class="row">${mark(g.kind)}</span><span class="small"><span title="${value} comparison cases">${num(value)}</span><span aria-label="${g.strength} of 3 strength bars" class="meter">${[1,2,3].map(n=>`<i class="${n<=g.strength?'on':''}"></i>`).join('')}</span></span>`
 })
}
function pitch(extra='',zones=false){
 return `<svg class="field" role="img" aria-label="Our goal is on the left. Opponents attack to the left." viewBox="-4 -3 113 74">
 ${Array.from({length:6},(_,i)=>`<rect x="${17.5*i}" width="8.75" height="68" fill="#ffffff07"/>`).join('')}
 <g stroke="#d4e5db99" stroke-width=".34" fill="none">
 <path d="M0 0h105v68H0zM52.5 0v68"/><circle cx="52.5" cy="34" r="9.15"/><circle cx="52.5" cy="34" r=".45" fill="#eee"/>
 ${['','translate(105) scale(-1 1)'].map(t=>`<g transform="${t}"><path d="M0 13.84h16.5v40.32H0M0 24.84h5.5v18.32H0M0 30.34h-1.6v7.32H0M16.5 26.69a9.15 9.15 0 0 1 0 14.62M1 0q0 1-1 1M1 68q0-1-1-1"/><circle cx="11" cy="34" r=".35" fill="white"/></g>`).join('')}
 ${zones?'<path stroke-dasharray="1 1" stroke="#fff9" d="M35 0v68M70 0v68"/>':''}</g>${extra}</svg>`
}
const act=m=>m.action?'Held':'Pressed'
const tag=m=>`<span class="row"><i class="key ${tones[m.action]}"></i>${act(m)}</span>`

function matchesHere(){return visible().filter(m=>belongs(m,cell))}
function pitchHeading(list){
 const n=list.filter(m=>belongs(m,cell)).length
 return `<div class="between pitchHeading" data-id="${cell}"><div><h2>Match moments</h2><p class="small">${escapeText(games[f.match][2])} defending · ${list.length} shown</p></div>
 ${n?btn('watch',icon('play',15)+'Watch '+n+(n===1?' moment':' moments'),'primary'):''}</div>`
}
// Count receptions in non-overlapping pitch zones. Replays retain exact locations.
function zones(list){
 const bins=new Map()
 for(const m of list){
  // Keep rounded boundary coordinates inside their recorded third.
  const first=study.thirds.indexOf(m.third)*3
  const col=Math.max(first,Math.min(first+2,Math.floor(m.x/105*9)))
  const row=Math.max(0,Math.min(5,Math.floor(m.y/68*6)))
  const i=row*9+col
  if(!bins.has(i))bins.set(i,[])
  bins.get(i).push(m)
 }
 return [...bins].map(([i,rows])=>{
  const x=4+105*(i%9+.5)/9,y=3+68*(Math.floor(i/9)+.5)/6
  const p=rows.filter(m=>!m.action).length
  const tip=p+' pressed · '+(rows.length-p)+' held'
  return `<button class="zone" style="left:${x/113*100}%;top:${y/74*100}%;--share:${100*p/rows.length}%"
   data-act="zone" data-keys="${rows.map(m=>m.key)}" aria-label="Review zone, ${tip}" title="${tip}"><b>${rows.length}</b></button>`
 }).join('')
}
function showSelection(key){
 $$('.moment').forEach(el=>el.classList.toggle('current',+el.dataset.key===key))
 $$('.zone').forEach(el=>el.classList.toggle('current',el.dataset.keys.split(',').includes(String(key))))
}
function examples(list){
 if(!list.length)return `<div class="panel empty"><h2>No moments match these filters</h2><p class="muted">Try both team actions or another third. The group comparison still covers other matches.</p>${btn('reset',icon('reset')+'Reset filters')}</div>`
 return `<div class="panel flow pitchBox">${page===0?pitchHeading(list):`<div class="between"><h2>${list.length} match moments</h2><span class="small">${players[player]?.person}</span></div>`}
 <div class="map">${pitch('',true)}${zones(list)}</div>
 <div class="between"><div class="legend">${tag({action:0})}${tag({action:1})}</div><span class="small row">Count by zone · ${icon('back',15)} Opponent attacks</span></div></div>
 <div class="panel flow log"><div class="between"><h2>Moment log</h2><span class="small">${timing}</span></div><div class="tableWrap"><table><thead><tr><th>Time</th><th>Trigger</th><th>Third</th><th>Action</th>${page===0?'<th class="extra">Nearest defender</th><th class="extra">What happened</th>':''}</tr></thead><tbody>
 ${list.map(m=>`<tr class="moment" data-act="replay" data-key="${m.key}" data-id="${eventCell(m)}"><td>${btn('replay',icon('play',14)+m.time,'',`aria-label="Replay at ${m.time}" data-key="${m.key}"`)}</td><td>${m.tags.map(trigger).join(' · ')||'Other'}${check(eventCell(m))}</td><td>${third(m.third)} · ${m.line} line</td><td>${tag(m)}</td>${page===0?`<td class="extra">${m.person}</td><td class="extra">${m.outcome}</td>`:''}</tr>`).join('')}</tbody></table></div></div>`
}
// Which groups give calls comes from balance.csv; the plain sentence is used when it matches.
function callsLine(){
 const ok=Object.keys(study.balance).filter(id=>study.balance[id][1]).sort()
 if(ok.join()==='overall,third|middle_third')return 'Calls are given only where pressed and held moments were comparable before the pass: overall and receptions in midfield. Other situations are shown as clips for discussion.'
 return `Calls are given only where pressed and held moments were comparable before the pass: ${ok.map(context).join(', ')||'no situation'}. Other situations are shown as clips for discussion.`
}
function banner(){
 if(study.sample)return ''
 const o=study.effects.overall||{},b=Object.values(study.balance)
 const rows=[['ladder_advanced','Attacks moving 10 m forward or shooting'],['regain_10s','Ball won back within 10 s'],['regain_2s','Ball won back within 2 s']]
 return `<section class="banner panel" aria-label="Main finding"><h2>Closing down stops attacks. It rarely wins the ball straight away.</h2>
 <div class="bannerRows">${rows.map(([k,t])=>{const [v,lo,hi]=o[k]||[];return `<div><span>${t}</span><b>${per100(v,lo,hi)}</b></div>`}).join('')}</div>
 <p class="note">Adjusted estimate from ${games.length/2} A-League matches, not proof. Only passes that reached the receiver are counted.</p>
 <p class="note">${callsLine()}</p>
 ${study.notes.map(n=>`<p class="warn">${escapeText(n)}</p>`).join('')}</section>`
}
function title(name,sub){return `<div class="title between"><h1>${name}</h1><p>${sub}</p></div>`}
function find(){
 cell=selectedCell();main.innerHTML=`<div class="find stack">${banner()}${filters()}${card(cell,null,true)}
 <div class="results">${grid()}<section class="examples stack"></section></div></div>
 <p class="note rule" style="margin-top:24px">Match and team action filter the examples. The grid always compares both actions. Thirds are measured from our goal.</p>`
 update(false)
}

function update(fade=true){
 const list=visible()
 cell=selectedCell()
 moment=(list.find(m=>belongs(m,cell))||list[0])?.key
 updateGrid()
 $$('.callChip').forEach(el=>el.setAttribute('aria-pressed',el.dataset.id===cell))
 card(cell,$('.summary'),true)
 $('.examples').innerHTML=examples(list)
 if(fade&&!reduced.matches)$$('.map,.cell .small,.metric b').forEach(el=>el.animate([{opacity:.5},{opacity:1}],{duration:180}))
}
function pickCall(id,j){
 axis='third';f.trigger=-1;f.third=j;f.height=-1
 $('.gridBox').outerHTML=grid()
 for(const field of ['trigger','third','height'])$('#'+field).value=f[field]
 update();$(`[data-act="call"][data-id="${id}"]`).focus({preventScroll:true})
}
function choose(i,j=-1){
 f.trigger=i
 f.third=axis==='third'?j:-1
 f.height=axis==='line'?j:-1
 for(const field of ['trigger','third','height'])$('#'+field).value=f[field]
 update()
}
function linked(el,on){
 const target=el.closest('.cell,.zone,.moment')
 if(!target)return
 const {id,key,keys}=target.dataset
 const selected=new Set(keys?keys.split(','):[key])
 const hit=k=>keys||key?selected.has(k):belongs(events[k],id)
 for(const node of $$('.moment'))if(hit(node.dataset.key))node.classList.toggle('linked',on)
 for(const node of $$('.zone'))if(node.dataset.keys.split(',').some(hit))node.classList.toggle('linked',on)
 if(key||keys)for(const node of $$('.cell')){
  if([...selected].some(k=>belongs(events[k],node.dataset.id)))node.classList.toggle('linked',on)
 }
}
for(const type of ['mouseover','mouseout','focusin','focusout'])main.addEventListener(type,e=>linked(e.target,type==='mouseover'||type==='focusin'))
