// Home explainer: a drawn pitch that plays "Close down" or "Hold shape" once per toggle, plus the 3 method steps.
// Pure illustration: positions are drawn by hand, not taken from the data. Counts in the steps come from the saved study.
// Motion is CSS only (transform, opacity); 09-home.css shows the final frame under reduced motion.
Object.assign(paths,{rows:'M4 6h16M4 12h16M4 18h10',swap:'M7 7h13l-4-4M17 17H4l4 4',check:'M20 6 9 17l-5-5'})
const dot=(x,y,c='')=>`<circle class="${c}" cx="${x}" cy="${y}" r="9"/>`
const label=(x,y,c,a,b='')=>`<text class="lab ${c}" x="${x}" y="${y}" text-anchor="middle"><tspan x="${x}">${a}</tspan>${b&&`<tspan x="${x}" dy="1.25em">${b}</tspan>`}</text>`
function explainer(){
 const lines=[80,150,220,290].map(y=>dot(500,y,'def')).join('')
 return `<section class="panel exPanel flow" aria-labelledby="exTitle"><div class="between"><h2 id="exTitle" class="heading-6">Press or hold, in 10 seconds</h2>
 <div class="row" role="group" aria-label="Defending option">${btn('exMode','Close down','','data-mode="close" aria-pressed="true"')}${btn('exMode','Hold shape','','data-mode="hold" aria-pressed="false"')}
 ${btn('exReplay',icon('reset')+'Replay','bare')}</div></div>
 <svg class="ex run" data-mode="close" viewBox="0 0 640 360" role="img" aria-labelledby="exDesc"><desc id="exDesc">Drawn example. A pass goes to a receiver. Close down: the nearest defender steps out and the receiver plays backward. Hold shape: the defenders slide together and the receiver plays forward.</desc>
 <g class="lines"><rect x="1" y="1" width="638" height="358"/><path d="M110 1v358M540 70h99v220h-99M605 130h34v100h-34M540 140a40 40 0 0 0 0 80"/><circle cx="110" cy="180" r="60"/></g>
 <path class="arrow close-only" d="M312 182 202 98"/><path class="arrow hold-only" d="M328 198l92 82"/>
 <circle class="window" cx="320" cy="190" r="22"/>
 <g class="att">${dot(130,250)}${dot(190,90)}${dot(320,190)}${dot(430,290)}</g>
 <g class="line">${lines}</g><g class="near">${dot(400,150,'def')}</g>
 <g class="b1"><g class="b2"><circle class="ball" cx="130" cy="250" r="5"/></g></g>
 ${label(150,288,'l1','Pass leaves the passer','= decision moment')}${label(380,100,'l2','Within 1 s after the reception','= counted as pressed')}
 <text class="lab end close-only" x="24" y="44">Attack slowed down</text><text class="lab end hold-only" x="24" y="44">Attack moves forward</text></svg>
 <p class="note">xPress counts a reception as pressed when a defender engages the receiver by 1 second after the ball arrives. Everything else counts as holding. It measures one player closing down, not a full team press.</p></section>`
}
function exPlay(mode){
 const svg=$('.ex')
 if(mode){svg.dataset.mode=mode;$$('[data-act=exMode]').forEach(b=>b.setAttribute('aria-pressed',b.dataset.mode===mode))}
 svg.classList.remove('run');svg.getBoundingClientRect();svg.classList.add('run')  // reflow restarts the CSS animations
}
const compareSteps=()=>`<section class="compare" aria-labelledby="cmpTitle"><h2 id="cmpTitle" class="heading-6">How xPress compares them</h2><ol class="cmpSteps">${[
 ['rows',`${num(events.length)} receptions from ${games.length/2} A-League matches`],
 ['swap','Each one compared with similar moments where the defence did the opposite.'],
 ['check','A call only where the comparison is fair. Everything else is shown as clips.']]
 .map(([i,t])=>`<li class="flow">${icon(i,24)}<p class="body-4">${t}</p></li>`).join('')}</ol></section>`
// Faint half pitch with a back four and a midfield four sliding side to side, behind the hero only.
const heroBg=()=>`<div class="heroBg" aria-hidden="true"><svg viewBox="0 0 720 360" preserveAspectRatio="xMidYMid slice"><g class="lines">
 <path d="M360 0v360M0 0h720M0 360h720M560 90h160v180H560M660 140h60v80h-60"/><circle cx="360" cy="180" r="70"/></g>
 <g class="slideA">${[60,140,220,300].map(y=>`<circle cx="520" cy="${y}" r="6"/>`).join('')}</g>
 <g class="slideB">${[70,145,215,290].map(y=>`<circle cx="430" cy="${y}" r="6"/>`).join('')}<circle cx="340" cy="180" r="6"/></g></svg></div>`
document.addEventListener('visibilitychange',()=>document.body.classList.toggle('tabHidden',document.hidden))
