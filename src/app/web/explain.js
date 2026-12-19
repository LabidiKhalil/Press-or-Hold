// Home explainer: a drawn pitch that plays "Close down" or "Hold shape" once per toggle.
// Pure illustration: positions are drawn by hand, not taken from the data.
// Motion is CSS only (transform, opacity); 09-home.css shows the final frame under reduced motion.
const exResult={
 close:'The defender closes down the receiver, who plays back in this example.',
 hold:'The defender protects the space behind. Here the receiver turns and plays forward.'
}
function explainer(){
 return `<figure class="exPanel" aria-labelledby="exTitle">
   <div class="between"><h2 id="exTitle">On the pitch</h2>
   <div class="row" role="group" aria-label="Defending option">
     ${btn('exMode','Close down','','data-mode="close" aria-pressed="true"')}
     ${btn('exMode','Hold shape','','data-mode="hold" aria-pressed="false"')}
     ${btn('exReplay',icon('reset',18)+'Replay','bare')}
   </div></div>
   <div class="frame">
      <svg class="ex run" data-mode="close" viewBox="0 -228 1200 792" role="img" aria-labelledby="diagram">
        <title id="diagram">Illustration. The opponent passes left towards the receiver. The green defender can step out or stay in line with teammates.</title>
        <defs>
          <pattern id="grass" x="44" width="185.33" height="720" patternUnits="userSpaceOnUse"><rect width="92.67" height="720" opacity=".035" fill="white"/></pattern>
          <g id="end">
            <path d="M44 -46h175v428H44M44 71h58v194H44M44 129H24v78h20M219 91a97 97 0 0 1 0 154"/>
            <path d="M44 -181a11 11 0 0 0 11 -11M44 517a11 11 0 0 1 11 11"/>
            <circle cx="161" cy="168" r="3" fill="var(--green)"/>
          </g>
          <marker id="tip" markerWidth="5" markerHeight="5" refX="4" refY="2.5" orient="auto"><path fill="var(--green)" d="M0 0 5 2.5 0 5Z"/></marker>
          <circle id="rival" r="16" fill="var(--black)" stroke="white" stroke-width="4"/>
          <circle id="exTeam" r="18" fill="var(--green)" stroke="var(--black)" stroke-width="3"/>
        </defs>
        <rect x="44" y="-192" width="1112" height="720" fill="url(#grass)"/>
        <g fill="none" stroke="var(--green)" stroke-width="2.5" opacity=".52">
          <path d="M44 -192h1112v720H44ZM600 -192v720"/>
          <use href="#end"/><use href="#end" transform="translate(1200 0) scale(-1 1)"/>
          <circle cx="600" cy="168" r="97"/>
        </g>
        <path class="line" d="M435 -64V402" stroke="var(--green)" stroke-width="3" stroke-dasharray="5 6" opacity=".6"/>
        <use href="#exTeam" x="260" y="44"/><use href="#exTeam" x="270" y="335"/>
        <g class="backLine"><use href="#exTeam" x="435" y="-64"/><use href="#exTeam" x="435" y="402"/></g>
        <use href="#rival" x="336" y="205"/><use href="#rival" x="795" y="-42"/>
        <use href="#rival" x="641" y="148"/><use href="#rival" x="848" y="266"/>
        <path d="M825 255 662 160" fill="none" stroke="white" stroke-width="3" stroke-dasharray="8 7"/>
        <g class="close-only">
          <circle cx="435" cy="192" r="18" fill="var(--charcoal)" stroke="var(--green)" stroke-dasharray="4 3" stroke-width="3"/>
          <path d="M460 190Q510 184 564 160" fill="none" stroke="var(--green)" marker-end="url(#tip)" stroke-width="5"/>
          <circle cx="641" cy="148" r="54" fill="var(--green)" fill-opacity=".09" stroke="var(--green)" stroke-width="3" stroke-dasharray="6 6"/>
        </g>
        <g class="defender">
          <circle cx="435" cy="192" r="30" fill="var(--green)" opacity=".2"/>
          <use href="#exTeam" x="435" y="192"/>
        </g>
        <circle class="ball" cx="669" cy="164" r="10" fill="white" stroke="var(--black)" stroke-width="2"/>
        <path class="arrow close-only" d="M667 117 778 -21"/>
        <path class="arrow hold-only" d="M618 148Q471 121 353 196"/>
        <text x="615" y="60">Receiver</text>
        <text x="470" y="275">Nearest defender</text>
      </svg>
    </div>
   <figcaption class="between">
     <p class="exResult" aria-live="polite">${exResult.close}</p>
     <div class="exKey row"><span>Defence</span><span>Opposition</span><span>Pass</span></div>
   </figcaption>
 </figure>`
}
function exPlay(mode){
 const svg=$('.ex')
 if(mode){svg.dataset.mode=mode;$('.exResult').textContent=exResult[mode];$$('[data-act=exMode]').forEach(b=>b.setAttribute('aria-pressed',b.dataset.mode===mode))}
 svg.classList.remove('run');svg.getBoundingClientRect();svg.classList.add('run')  // reflow restarts the CSS animations
}
