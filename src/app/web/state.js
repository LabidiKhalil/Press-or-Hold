// Decode the study once and only expand replay frames for the selected match.
// Data sent by Python is JSON. Escape names before inserting them in any markup.
const $=s=>document.querySelector(s), $$=s=>[...document.querySelectorAll(s)]
const main=$('main'), dialog=$('dialog'), reduced=matchMedia('(prefers-reduced-motion: reduce)')
const tabs=['Find','Team meeting','Player review','Evidence']

const escapeText=value=>String(value).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]))
const thirds=['Defensive','Middle','Attacking']
const triggers=['Back pass','Wide reception','Centre-back','Turnover','Throw-in','Goal kick']
const lines=['Low','Mid','High']
const modes=['third','line']
const priorities={
 'Gegenpress':'Quick regains carry the most weight.',
 'Balanced':'The profile balances recovery, territory and chances conceded.',
 'Compact':'The priority is limiting shots, dangerous passes and advances.',
 'Stop-the-build-up':'Backward or long passes carry the most weight.'
}
// UI names only; the saved labels stay PRESS / HOLD / NO CLEAR EDGE / NOT ENOUGH EVIDENCE.
const calls=['Press','Hold','Too close to call','Not enough cases','Discussion only'], tones=['Press','Hold','Even','Thin','Thin']
const warning='failed a check, discussion only'
const disclaimer='The call describes similar situations across matches, never one press.'
const timing='A press starts during the pass or up to 1 second after the ball arrives.'
const paths={
 search:'M18 10a8 8 0 1 1-16 0 8 8 0 1 1 16 0m-2.5 5.5L22 22',
 meeting:'M3 4h18v13H3zM12 17v4M7 21h10M7 12l3-3 3 2 4-4',
 player:'M16 7a4 4 0 1 1-8 0 4 4 0 1 1 8 0M4 21a8 7 0 0 1 16 0z',
 evidence:'M3 3v18h18M8 16v-5m5 5V6m5 10V9',
 chevron:'M6 9l6 6 6-6',prev:'M15 5l-7 7 7 7',more:'M9 5l7 7-7 7',
 crest:'M3 4l9-2 9 2v7c0 5-6 10-9 11-3-1-9-6-9-11zM8 8l4 7 4-7',
 pitch:'M2 5h20v14H2zM12 5v14M2 9h3v6H2m20 0h-3V9h3M15 12a3 3 0 1 1-6 0 3 3 0 1 1 6 0',
 Press:'M4 5l7 7-7 7m9-14 7 7-7 7',Hold:'M8 5v14M16 5v14',Even:'M4 9h16M4 15h16',Thin:'M5 12h1m5 0h1m5 0h1',play:'M6 4v16l13-8z',reset:'M4 4v6h6M4 10a8 8 0 1 1 2 8',close:'M5 5l14 14m0-14L5 19',right:'M5 12h14m-6-6 6 6-6 6',info:'M12 11v6m0-10v.5M22 12a10 10 0 1 1-20 0 10 10 0 1 1 20 0',filter:'M3 7h8m4 0h6M3 17h4m4 0h10M11 5v4h4V5zM7 15v4h4v-4z',back:'M19 12H5m6-6-6 6 6 6'}
const icon=(name,size=16)=>`<svg aria-hidden="true" width="${size}" height="${size}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.85" stroke-linecap="round" stroke-linejoin="round"><path d="${paths[name]}"/></svg>`
const btn=(a,t,c='',props='')=>`<button data-act="${a}" class="${c}" ${props}>${t}</button>`
const select=(key,label,options,value,all='')=>`<label>${label}<select id="${key}">${all?`<option value="-1">${all}</option>`:''}${options.map((t,i)=>`<option value="${i}" ${value===i?'selected':''}>${t}</option>`).join('')}</select></label>`

let study, matches, heights, presets, stamp, games, events, player, players
let page=0, vote=-1, revealed=false, moment, cell, axis='third'
// Opens on Middle third · all triggers: a group that passes the balance check.
const start={match:0,preset:1,third:1,trigger:-1,height:-1,action:-1}
let f={...start}
const keys=['mid','team','event','minute','x','y','third','line','tags','action','who','regain',
 'advanced','kept','period','decision','arrival','receiver','fallback','shot']
async function unpack(name){
 const bytes=packets?Uint8Array.from(atob(packets[name]),c=>c.charCodeAt(0)):await fetch(name+'.bin').then(r=>r.arrayBuffer())
 const stream=new Blob([bytes]).stream().pipeThrough(new DecompressionStream('gzip'))
 return new Response(stream).json()
}
function eventRow(row,key){
 const m=Object.fromEntries(keys.map((k,i)=>[k,row[i]]))
 m.key=key
 m.time=(m.period?'H'+m.period+' · ':'')+(m.minute+1)+'′'
 m.person=escapeText(study.players[m.who]||'Player '+m.who)
 m.outcome=m.regain?'Regained within 5 s.':'No regain within 5 s.'
 if(m.shot)m.outcome+=' Shot within 15 s.'
 else if(m.advanced)m.outcome+=' Attack advanced 10 m or shot without a regain by 15 s.'
 return m
}
const teamEvents=()=>events.filter(m=>m.mid===games[f.match][0]&&m.team===games[f.match][1])
function visible(){
 return teamEvents().filter(m=>(f.third<0||m.third===study.thirds[f.third])&&
 (f.trigger<0||m.tags.includes(study.triggers[f.trigger]))&&
 (f.height<0||m.line===lines[f.height].toLowerCase())&&(f.action<0||m.action===f.action))
}
function selectedCell(){
 const t=study.triggers[f.trigger],h=lines[f.height]?.toLowerCase(),z=study.thirds[f.third]
 if(!t)return z?'third|'+z:'overall'
 if(axis==='line'&&h)return 'trigger_x_line|'+t+'|'+h
 return z?'third_x_trigger|'+z+'|'+t:'trigger|'+t
}
function belongs(m,id){
 const [level,x,y]=id.split('|')
 if(level==='third_x_trigger')return m.third===x&&m.tags.includes(y)
 if(level==='trigger_x_line')return m.tags.includes(x)&&m.line===y
 if(level==='trigger')return m.tags.includes(x)
 return level==='overall'||m.third===x
}
function eventCell(m){
 if(page!==2&&belongs(m,cell))return cell
 return m.tags.length?'third_x_trigger|'+m.third+'|'+m.tags[0]:'third|'+m.third
}
const trigger=id=>triggers[study.triggers.indexOf(id)]||'Other'
const third=id=>thirds[study.thirds.indexOf(id)]
function context(id){
 const [level,x,y]=id.split('|')
 if(level==='third_x_trigger')return trigger(y)+' · '+third(x)+' third'
 if(level==='trigger_x_line')return trigger(x)+' · '+y+' line'
 if(level==='trigger')return trigger(x)+' · all thirds'
 if(level==='third')return third(x)+' third · all triggers'
 return 'All receptions'
}
const num=n=>n.toLocaleString('en-US')
async function init(){
 study=await unpack('study')
 games=study.games
 stamp=study.sample?'SAMPLE DATA, NOT RESULTS':'Study · Provisional'
 $('.chip').textContent=stamp
 matches=games.map(([mid,id,team,opp,date])=>escapeText(team+' vs '+opp+' · '+date))
 presets=Object.keys(study.decisions)
 heights=['Low · < '+study.bands[0]+' m','Mid · '+study.bands.join('–')+' m','High · > '+study.bands[1]+' m']
 events=study.events.map(eventRow)
 render()
}
