// The camera is rotated to put the selected team's goal on the left.
// Frames are sampled from tracking. No positions are invented when a frame is missing.
// A clip is frozen before the vote and playable after reveal or in the drawer.
let clock=0,frame=0,playing=false,clip,drawerType,lastFocus,closing,sequence=[],request=0,loaded
function movie(m,locked=false){
 return `<div class="film flow"><div class="between small"><span>${games[f.match].slice(2,4).map(escapeText).join(', green / ')}, white</span><span>← Opponent attacks</span></div>
 <div id="film">${pitch('<g id="actors"></g>')}</div>
 <div class="small" id="phase" role="status">Loading tracking…</div>
 ${locked?'':`<div class="row control" hidden>${btn('play',icon('play')+'Play')}<input type="range" min="0" step=".01" value="0" aria-label="Seconds since decision"><output>0.0 s</output>${btn('release',m.fallback?'Start':'Release')}${btn('arrival','Arrival')}${btn('limit','+1 sec')}</div>`}
 <small>${m.fallback?'Estimated start, 0.5 s before reception':'Start, previous possession ended'}, ${m.time}, #${escapeText(m.event)}</small></div>`
}
const arrival=()=> (clip.arrival-clip.decision)/study.fps
const duration=()=>sequence.at(-1)?.t||0
function decode(value,rotate){
 const bytes=atob(value),points=new Map()
 for(let i=0;i<bytes.length;i+=3){
  const pos=j=>(rotate?255-bytes.charCodeAt(j):bytes.charCodeAt(j))/255
  points.set(bytes.charCodeAt(i),[105*pos(i+1),68*pos(i+2)])
 }
 return points
}
async function setupClip(m){
 stop();clip=m;sequence=[]
 const token=++request,stage=$('#actors'),phase=$('#phase')
 try{
  if(study.sample)throw Error()
  if(loaded?.mid!==m.mid){
   const packet=await unpack(m.mid)
   if(request!==token)return
   loaded={...packet,mid:m.mid}
  }
  for(let n=m.decision;n<=m.arrival+3*study.fps;n++){
   const row=loaded.frames[n]
   if(row&&row[0]===m.period)sequence.push({t:(n-m.decision)/study.fps,points:decode(row[2],m.team!==loaded.home)})
  }
  if(!sequence.length||sequence[0].t!==0)throw Error()
  if($('.control')){
   $('.control').hidden=false
   $('.control input').max=duration()
   stop()
  }
  paint(0)
 }catch{
  if(request!==token)return
  stage.innerHTML=`<circle cx="${m.x}" cy="${m.y}" r="2" fill="white" stroke="var(--black)" stroke-width=".4"/>`
  phase.textContent='Receiver location only, no tracking clip available.'
 }
}
function paint(t){
 if(!sequence.length)return
 clock=Math.min(t,duration())
 const right=sequence.findIndex(x=>x.t>=clock),q=sequence[right],p=sequence[Math.max(0,right-1)]
 const k=(clock-p.t)/(q.t-p.t||1)
 const {roster,home}=loaded
 let html=''
 for(const [code,[x0,y0]] of p.points){
  const [x1,y1]=q.points.get(code)||[x0,y0]
  const x=x0+(x1-x0)*k,y=y0+(y1-y0)*k
  if(code===255){html+=`<circle cx="${x}" cy="${y}" r="1.1" fill="var(--black)" stroke="white" stroke-width=".4"/>`;continue}
  const us=(code<128)===(clip.team===home)
  if(code===roster[clip.receiver]||code===roster[clip.who])
   html+=`<circle cx="${x}" cy="${y}" r="3.1" fill="none" stroke="white" stroke-width=".36" stroke-dasharray="${us?'1 1':'0'}"/>`
  html+=`<circle class="p" cx="${x}" cy="${y}" r="2" stroke="var(--black)" stroke-width=".3" fill="${us?'var(--green)':'white'}"/><text x="${x}" y="${y+.8}" text-anchor="middle" fill="var(--black)" font-size="2.25" font-weight="700">${code%128}</text>`
 }
 $('#actors').innerHTML=html
 const slider=$('.control input')
 if(slider){slider.value=clock;$('output').value=clock.toFixed(1)+' s'}
 const cue=clock===0?'Decision':clock<arrival()?'Before reception':clock<arrival()+study.window?'Received, press window open':'Press cutoff reached'
 $('#phase').textContent=cue+', redrawn from tracking, ring on receiver, dashed ring on nearest defender'
}
function stop(){
 cancelAnimationFrame(frame);playing=false
 const play=$('[data-act=play]')
 if(play)play.innerHTML=icon('play')+(reduced.matches?'Step':'Play')
}
function play(){
 if(playing)return stop()
 if(clock>=duration())paint(0)
 if(reduced.matches)return paint(Math.min(duration(),clock+.2))
 playing=true
 $('[data-act=play]').innerHTML=icon('Hold')+'Pause'
 const start=performance.now()-clock*1000
 function tick(n){
  paint(Math.min(duration(),Math.max(0,(n-start)/1000)))
  if(clock>=duration())stop()
  else frame=requestAnimationFrame(tick)
 }
 frame=requestAnimationFrame(tick)
}

function show(title,contents,type){
 clearTimeout(closing);stop()
 drawerType=type
 if(!dialog.open)lastFocus=document.activeElement
 dialog.innerHTML=`<div class="drawer"><div class="between"><h2 id="dialogTitle">${title}</h2>${study.sample?`<span class="chip">${stamp}</span>`:''}${btn('close',icon('close',20),'close','aria-label="Close panel"')}</div>${contents}</div>`
 if(!dialog.open)dialog.showModal()
 dialog.scrollTop=0;void dialog.offsetWidth;dialog.classList.add('open');$('.close').focus()
}
function close(){
 if(drawerType==='replay')stop()
 dialog.classList.remove('open')
 closing=setTimeout(()=>{dialog.close();dialog.innerHTML='';lastFocus?.focus({preventScroll:true})},reduced.matches?0:180)
}
dialog.addEventListener('cancel',e=>{e.preventDefault();close()})
dialog.addEventListener('click',e=>{if(e.target===dialog&&e.clientX<dialog.getBoundingClientRect().left)close()})
let playlist=[]
function replay(m,newList=true,focusAction=''){

 if(page===0){moment=m.key;showSelection(m.key)}
 if(newList)playlist=page===0?visible():playerRows()
 const i=playlist.indexOf(m)
 const controls=playlist.length>1?`<div class="row clipNav">${btn('prevClip',icon('prev'),'close','aria-label="Previous moment"')}<span>${i+1} / ${playlist.length}</span>${btn('nextClip',icon('more'),'close','aria-label="Next moment"')}</div>`:''
 show('Moment replay',`<div class="between"><b>${escapeText(games[f.match][2])}, ${m.time}</b>${tag(m)}${controls}</div>${movie(m)}<div class="event">${m.outcome} ${m.kept?'':'Not counted in the estimates: too few similar moments to compare.'}</div>${card(eventCell(m),null,false,m.line)}`,'replay')
 setupClip(m)
 if(focusAction)dialog.querySelector(`[data-act="${focusAction}"]`)?.focus({preventScroll:true})
}
function skipClip(a){
 const next=(playlist.indexOf(clip)+(a==='nextClip'?1:-1)+playlist.length)%playlist.length
 replay(playlist[next],false,a)
}
