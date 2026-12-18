// Home explainer: a drawn pitch that plays "Close down" or "Hold shape" once per toggle.
// Pure illustration: positions are drawn by hand, not taken from the data.
// Motion is CSS only (transform, opacity); 09-home.css shows the final frame under reduced motion.
const dot=(x,y,c='')=>`<circle class="${c}" cx="${x}" cy="${y}" r="8"/>`
const exResult={close:'Receiver forced back or long',hold:'Receiver turns and plays forward'}
function explainer(){
 return `<section class="panel exPanel flow" aria-labelledby="exTitle"><div class="between"><h2 id="exTitle">Press or hold, in 10 seconds</h2>
 <div class="row" role="group" aria-label="Defending option">${btn('exMode','Close down','','data-mode="close" aria-pressed="true"')}${btn('exMode','Hold shape','','data-mode="hold" aria-pressed="false"')}
 ${btn('exReplay',icon('reset')+'Replay','bare')}</div></div>
 <svg class="ex run" data-mode="close" viewBox="0 0 640 360" role="img" aria-labelledby="exDesc"><desc id="exDesc">Drawn example. A pass goes to a receiver. Close down: the nearest defender steps out to the receiver. Hold shape: the defenders slide together and keep their line.</desc>
 <g class="lines"><rect x="1" y="1" width="638" height="358"/><path d="M110 1v358M540 70h99v220h-99M605 130h34v100h-34M540 140a40 40 0 0 0 0 80"/><circle cx="110" cy="180" r="60"/></g>
 <path class="arrow close-only" d="M310 184 205 102"/><path class="arrow hold-only" d="M330 196l88 80"/>
 <g class="att">${dot(130,250)}${dot(190,90)}${dot(320,190)}${dot(430,290)}</g>
 <g class="line">${[80,150,220,290].map(y=>dot(500,y,'def')).join('')}</g><g class="near">${dot(400,150,'def')}</g>
 <circle class="window close-only" cx="320" cy="190" r="22"/>
 <g class="b1"><circle class="ball" cx="130" cy="250" r="5"/></g>
 <text class="lab l1" x="130" y="282" text-anchor="middle">Pass leaves the passer</text>
 <text class="lab l2 close-only" x="320" y="232" text-anchor="middle">Within 1 s of the reception</text></svg>
 <p class="exResult" aria-live="polite">${exResult.close}</p>
 <p class="note">Pressed = a defender engages the receiver within 1 s of the ball arriving. It measures one player closing down, not a whole-team press.</p></section>`
}
function exPlay(mode){
 const svg=$('.ex')
 if(mode){svg.dataset.mode=mode;$('.exResult').textContent=exResult[mode];$$('[data-act=exMode]').forEach(b=>b.setAttribute('aria-pressed',b.dataset.mode===mode))}
 svg.classList.remove('run');svg.getBoundingClientRect();svg.classList.add('run')  // reflow restarts the CSS animations
}
