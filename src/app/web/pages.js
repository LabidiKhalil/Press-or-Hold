// Meeting hides the group comparison and event outcomes until the vote.
// Player review links by nearest defender at decision time in both arms.
// Evidence displays saved ranges and limits for the study.
function meeting(){
 const list=visible()
 if(!list.some(m=>m.key===moment)){cell=selectedCell();moment=(list.find(m=>belongs(m,cell))||list[0])?.key}  // Review can open before Match plan
 const m=events[moment]
 if(!m){main.innerHTML=reviewTabs()+title('Team meeting','')+'<section class="panel empty">No moments match. Return to Match plan to change the filters.</section>';return}
 const id=eventCell(m)
 main.innerHTML=reviewTabs()+title('Team meeting',timing)+`<div class="meeting"><section class="panel">
 ${movie(m,!revealed)}
 <div class="context flow"><div class="between"><h2>${matches[f.match]}, ${m.time}</h2>${btn('next','Next moment'+icon('right'))}</div>
 <div class="between"><b>${m.tags.map(trigger).join(', ')||'Other'}, ${third(m.third)} third</b><span class="small">${m.line+' line'}, ${presets[f.preset]}</span></div>
 ${check(id)}<p class="note">${disclaimer}</p>${coachNote(eventCell(m))}</div></section>
 ${!revealed?`<section class="panel question"> <h2 class="big">Do we press the receiver or hold our shape?</h2>
 <p class="muted">${priorities[presets[f.preset]]} Who covers the inside pass if we step out?</p>
 <div class="vote row">${['Press','Hold','Unsure'].map((t,i)=>btn('vote',i===2?t:icon(tones[i])+t,'',`data-id="${i}" aria-pressed="${vote===i}"`)).join('')}</div>
 ${btn('reveal','Reveal call and outcome','primary',vote<0?'disabled':'')}
 <p class="note">Pick one answer to reveal the group comparison and play this moment.</p></section>`:`<section class="glass reveal"><div class="between"><b>Vote, ${['Press','Hold','Unsure'][vote]}</b>${btn('again','Vote again')}</div><div class="event"><h3>What happened, ${act(m)}</h3><p>${m.outcome}</p></div>${card(id,null,false,m.line)}</section>`}</div>`
 setupClip(m)
}

function playerRows(){
 return teamEvents().filter(m=>m.who===players[player]?.who&&(f.height<0||m.line===lines[f.height].toLowerCase()))
}
function playerPage(){
 const previous=players?.[player]?.who
 players=[...new Map(teamEvents().map(m=>[m.who,m])).values()].sort((a,b)=>a.person.localeCompare(b.person))
 player=Math.max(0,players.findIndex(m=>m.who===previous))
 const who=players[player],list=playerRows(),n=list.length,p=list.filter(m=>!m.action).length
 const [v,lo,hi,a,b]=study.playerRanges[who.who]||[null,null,null,0,0]
 const limited=n<study.rules.min_cases||Math.min(a,b)<study.rules.min_cases||[v,lo,hi].includes(null)
 main.innerHTML=reviewTabs()+title('Player review',disclaimer)+`<div class="playerLayout">
 <div class="stack"><div class="filters glass columns">${select('player','Nearest defender',players.map(m=>m.person),player)}${select('height','Line height',heights,f.height,'All lines') }${select('match','Match',matches,f.match)}</div>
 <section class="panel flow"><h2 class="big">${who.person}, ${n} moments as nearest defender</h2>
 <div class="counts"><span class="Press" style="width:${100*p/(n||1)}%"></span><span class="Hold" style="width:${100*(n-p)/(n||1)}%"></span></div>
 <div class="between"><div class="row">${tag({action:0})} ${p}</div><div class="row">${tag({action:1})} ${n-p}</div></div>
 <p>The team may have sent a different player to press. These counts describe the team when ${who.person} was closest to the receiver.</p>
 ${limited?`<div class="Thin"><span class="badge">${mark(3)}</span></div><p class="note">Fewer than ${study.rules.min_cases} shown or too few cases per action across matches. No individual conclusion.</p>`:
 `<h3>Team regains in 5 s, all matches and line heights</h3><p>Pressing compared with holding: ${per100(v,lo,hi)}. ${a} pressed, ${b} held.</p>`}
 <div class="rule flow"><h3>Review together</h3><p>Who could cover the inside pass? What changed when the receiver took a first touch?</p>
 <p class="note">Replays use a situation group across all defenders. The first matching trigger in the grid is shown, or the third alone.</p></div></section></div>
 <section class="examples stack">${examples(list)}</section></div>`
}
function evidence(){
 // Home and Setup can open Evidence before Match plan has set a group.
 const comparison=selectedCell()
 const c=study.checks,rows=events.length,pressed=events.filter(m=>!m.action).length
 const checks=study.sample?`<p>Fictional practice examples. There are no tracking replays or research findings in this mode.</p><p>${study.notes.map(escapeText).join(' ')}</p>`:
 `<p>${num(rows)} receptions in ${games.length/2} matches. ${num(pressed)} pressed, ${num(rows-pressed)} held. ${c.trim} lacked comparable press probabilities and are excluded from estimates.</p>
 <p>Calibration ${c.calibration?'passed':'failed'}. With actions shuffled within matches, ${(100*c.placebo.pooled_false_positive_share).toFixed(1)}% of ranges missed zero. The pooled placebo rule ${c.placebo.ok?'passed':'failed'}.</p>
 <p class="warn">${c.turnover==='DROP'?'Turnovers failed a check. Discussion only.':'Turnovers are exploratory.'}</p>
 <p>Drop late presses instead and the 5 s regain difference is: ${per100(...c.sensitivity)}. The late rule and placebo criterion changed after seeing earlier results.</p>`
 main.innerHTML=title('Evidence','Provisional study. '+disclaimer)+`<div class="evidence">
 <div class="stack"><section class="panel flow"><h2>When does a press count?</h2><p>${timing}</p>
 <div class="timing"><div><b>Decision</b><small>End of previous possession.</small></div><div><b>Arrival</b><small>Opponent takes possession.</small></div><div><b>+1 second</b><small>Press window closes.</small></div></div>
 <p>Pressure already underway at the decision is excluded. A later start counts as held. If the preceding end was unavailable or more than 3 s earlier, the decision is set 0.5 s before reception. Restarts and recoveries may have no pass.</p>
 <p>Tracking is sampled and interpolated for replay. The receiver’s location at the decision defines the third. We defend the left goal. Low is below ${study.bands[0]} m and high is above ${study.bands[1]} m.</p></section>
 <section class="panel flow"><h2>Coverage and checks</h2>${checks}</section></div>
 <div class="stack"><section class="panel flow"><h2>What changed when teams pressed?</h2><p>How often each outcome happened after pressing, compared with holding shape, out of 100 similar receptions across all situations.</p>
 <table><thead><tr><th>Outcome</th><th>Change (95% range)</th><th>Verdict</th></tr></thead><tbody>${Object.entries(study.effects.overall).filter(([g])=>g in study.goals&&g!=='epv_delta').map(([g,[v,l,h]])=>`<tr><td>${outcomes[g]}</td><td>${per100(v,l,h)}</td><td>${verdict(l,h)}</td></tr>`).join('')}</tbody></table>
 <p class="note">Attacks moving 10 m forward or shooting: no regain by 15 seconds. “Lost the ball without a tackle” excludes a direct win by the presser. Wide endings and backward or long passes do not prove pressure forced the action.</p></section>
 <section class="panel flow"><h2>How to read a call</h2><p>We adjust for observed differences using press probabilities and separate outcome models. Five folds keep matches together. Ranges resample matches 200 times. The analysis is observational, from one league. Hidden cover, instructions and intent may explain part of a difference.</p>
 <p>Profiles are judgement calls. Only eligible outcomes with consistent evidence under at least four of five definitions carry weight. A call uses one group at a time. Filtering examples by another dimension does not create a three-way estimate.</p>
 ${btn('how',icon('info')+'How sure?, '+context(comparison),'',`data-id="${comparison}"`)}
 <p class="note">SkillCorner open data, Australian A-League 2024/25, xPress is an independent project.</p></section></div></div>`
}
