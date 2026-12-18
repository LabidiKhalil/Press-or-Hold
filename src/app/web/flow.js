// Guided flow: Home -> Setup -> Match plan (find) -> Review (meeting, player), plus Evidence.
// page numbers: 0 Match plan, 1 Team meeting, 2 Player review, 3 Evidence, 4 Home, 5 Setup.
// Every number comes from the saved study packet; nothing here is typed in by hand.
const steps=[[4,'Home'],[5,'Setup'],[0,'Match plan'],[1,'Review']]
function navHtml(){
 const on=id=>page===id||(id===1&&page===2)
 return `<ol class="steps">${steps.map(([id,t],n)=>`<li>${btn('tab',`<span class="step" aria-hidden="true">${n+1}</span>${t}`,'',
  `data-id="${id===1&&page===2?2:id}" ${on(id)?'aria-current="step"':''}`)}</li>`).join('')}</ol>
 ${btn('tab',icon('evidence',17)+'Evidence','evidenceTab',`data-id="3" ${page===3?'aria-current="page"':''}`)}`
}
const reviewTabs=()=>`<div class="subtabs row" role="group" aria-label="Review views">${[[1,'Team meeting'],[2,'Player review']]
 .map(([id,t])=>btn('tab',t,'',`data-id="${id}" aria-pressed="${page===id}"`)).join('')}</div>`
const findingRows=[['ladder_advanced','Attacks moving 10 m forward or shooting'],['regain_10s','Ball won back within 10 s'],['regain_2s','Ball won back within 2 s']]
const finding='Closing down stops attacks. It rarely wins the ball straight away.'
function findingCard(){
 const o=study.effects.overall||{},vals=findingRows.map(([k])=>o[k]||[])
 const scale=1.15*Math.max(.05,...vals.flatMap(r=>r.slice(0,3).filter(Number.isFinite).map(Math.abs)))
 const at=n=>(50+50*n/scale).toFixed(1)+'%'
 const bar=([v,lo,hi])=>[v,lo,hi].every(Number.isFinite)?`<div class="range ${clear(lo,hi)?'isClear':''}" aria-hidden="true">
  <span class="span" style="left:${at(lo)};right:calc(100% - ${at(hi)})"></span><span class="dot" style="left:${at(v)}"></span></div>`:''
 return `<section class="panel finding flow" aria-labelledby="findingTitle"><span class="eyebrow">Main finding · all receptions · pressing compared with holding</span>
 <h2 id="findingTitle" class="heading-5">${finding}</h2>
 <div class="findingRows">${findingRows.map(([k,t],i)=>`<div class="findingRow"><span>${t}</span><b>${per100(...vals[i].slice(0,3))}</b>${bar(vals[i])}</div>`).join('')}</div>
 <div class="findingRow" aria-hidden="true"><span></span><span></span><div class="rangeKey"><span>Fewer</span><span>0</span><span>More</span></div></div>
 <p class="note">${callsLine()}</p>${study.notes.map(n=>`<p class="warn">${escapeText(n)}</p>`).join('')}</section>`
}
function home(){
 const teams=new Set(games.map(g=>g[1])).size,fairN=Object.values(study.balance).filter(b=>b[1]).length
 const tiles=[[num(events.length),'receptions'],[games.length/2+' matches',teams+' teams'],[study.sample?'—':fairN,'fair situations get a call'],['Adjusted estimate','not proof']]
 main.innerHTML=`<div class="home stack"><div class="hero flow"><span class="eyebrow">Press or hold · A-League 2024/25</span>
 <h1 class="heading-3">The pass is on its way. Close down the receiver, or hold shape?</h1>
 <p class="lead body-2">xPress compares ${num(events.length)} receptions from ${games.length/2} matches where the defending team either closed down the receiver or held its shape. It shows what tended to happen next, adjusted for the situation.</p>
 <div class="row actions">${btn('tab','Plan a match '+icon('right'),'primary','data-id="5"')}${btn('tab','See the evidence','link','data-id="3"')}</div></div>
 ${study.sample?'<section class="panel"><p class="warn">Sample data: fictional practice examples, no findings.</p></section>':findingCard()}
 <div class="tiles">${tiles.map(([a,b])=>`<div class="tile"><b>${a}</b><span>${b}</span></div>`).join('')}</div>
 <p class="note rule">Only completed receptions are counted. Coach instructions and fatigue are not in the data. Source: SkillCorner open data.</p></div>`
}
function strip(){
 if(study.sample)return ''
 const [v,lo,hi]=study.effects.overall?.ladder_advanced||[]
 return `<p class="strip body-4"><b>Main finding:</b> closing down stops attacks (${per100(v,lo,hi,false)} attacks moving 10 m forward or shooting). It rarely wins the ball straight away. ${btn('tab','Details','link','data-id="4"')}</p>`
}
// Setup writes straight into f.match (a games row: our team defending vs that opponent) and f.preset.
const styles={'Gegenpress':'Win it back fast, high up the pitch.','Balanced':'Every outcome counts the same.',
 'Compact':'Protect the box first.','Stop-the-build-up':'Force them back or long.'}
function weighsMost(p){
 const w=Object.entries(study.weights[p]||{}).filter(([,v])=>v>0),top=Math.max(...w.map(([,v])=>v))
 const best=w.filter(([,v])=>v>=top-1e-9).map(([k])=>outcomes[k])
 return best.length===w.length&&w.length>1?'all outcomes equally':best.join(', ')
}
const pick=(key,label,pairs,value)=>`<label>${label}<select id="${key}">${pairs.map(([v,t])=>`<option value="${v}" ${v===value?'selected':''}>${t}</option>`).join('')}</select></label>`
function setup(){
 const [,,team,opp]=games[f.match],gameOf=(t,o)=>games.findIndex(g=>g[2]===t&&g[3]===o)
 const rivals=t=>[...new Set(games.filter(g=>g[2]===t).map(g=>g[3]))].sort()
 const teams=[...new Set(games.map(g=>g[2]))].sort()
 const count=o=>games.filter(g=>g[2]===team&&g[3]===o).length
 const fixtures=games.map((g,i)=>[g,i]).filter(([g])=>g[2]===team&&g[3]===opp)
 const own=teams.map(t=>[gameOf(t,rivals(t)[0]),escapeText(t)]),them=rivals(team).map(o=>[gameOf(team,o),escapeText(o)+' · '+count(o)+(count(o)>1?' matches':' match')])
 const style=presets.map((p,i)=>btn('style',`<b>${p}</b><span>${styles[p]||''}</span><small>Weighs most: ${weighsMost(p)}</small>`,'styleCard',`data-id="${i}" aria-pressed="${f.preset===i}"`)).join('')
 main.innerHTML=`<div class="setup stack"><div class="flow"><span class="eyebrow">Step 2 of 4</span><h1 class="heading-4">Set up your match</h1></div>
 <section class="panel flow"><h2>Who are you playing?</h2><div class="pairs">${pick('team','Your team',own,gameOf(team,rivals(team)[0]))}
 ${pick('opp','Opponent',them,gameOf(team,opp))}${fixtures.length>1?pick('fixture','Fixture',fixtures.map(([g,i])=>[i,g[4]]),f.match):''}</div>
 <p class="note">Clips come from your matches against this opponent. Calls come from the whole league: no team has enough matches for its own estimate.</p></section>
 <section class="panel flow"><h2>How do you want to defend?</h2><div class="styles" role="group" aria-label="Coaching style">${style}</div>
 <p class="note">The style changes how outcomes are weighed. It never changes the data.</p></section>
 <div class="row">${btn('tab','Build match plan '+icon('right'),'primary','data-id="0"')}</div></div>`
}
const planTitle=()=>{const [,,team,opp]=games[f.match];return team+' vs '+opp+' · '+presets[f.preset]}
function planHead(){
 const [v,lo,hi]=study.effects.overall?.ladder_advanced||[],example=per100(v,lo,hi,false)
 const guide=!study.sample&&example.includes(' in 100')?`${example} = out of every 100 receptions like this, compared with holding shape. `:''
 return `<div class="planHead flow"><div class="row"><h1 class="heading-5">${escapeText(planTitle())}</h1>${btn('tab','Change','link','data-id="5"')}</div>
 <p class="note"><b>How to read this:</b> ${guide}Clear = the whole 95% range is on one side of zero.</p></div>`
}
// Coaching notes: football text from configs/playbook.yaml. Shown apart from the evidence; never changes a number.
function coachNote(id){
 const key=id.split('|').find(k=>study.triggers.includes(k)),n=study.playbook?.[key]
 if(!n)return ''
 return `<aside class="coach flow" aria-label="Coaching note"><div class="between"><span class="caption-5">Coaching note · ${escapeText(n.name)}</span><span class="caption-3">${escapeText(n.status||'')}</span></div>
 <p class="body-4">${escapeText(n.football)} <b>Risk:</b> ${escapeText(n.risk)}</p>
 <p class="body-6"><b>Watch:</b> ${(n.watch||[]).map(escapeText).join(' · ')}</p>
 <p class="body-4"><b>Ask:</b> ${escapeText(n.meeting_question)}</p>
 <p class="note">Coaching notes are football knowledge, not results from the data.</p></aside>`
}
