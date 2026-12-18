function render(){
 request++;stop()
 $('nav').innerHTML=navHtml()
 ;[find,meeting,playerPage,evidence,home,setup][page]()
}
document.addEventListener('change',e=>{
 const el=e.target
 if(el.tagName!=='SELECT')return
 if(page===5){f.match=+el.value;setup();$('#'+el.id).focus({preventScroll:true});return}  // Setup: option values are games rows
 if(el.id==='player')player=+el.value
 else f[el.id]=+el.value
 vote=-1;revealed=false
 if(el.id==='third'||el.id==='height'){
  axis=f.height>=0&&(el.id==='height'||f.third<0)?'line':'third'
  if(page===0)$('.gridBox').outerHTML=grid()
 }
 if(page===0)update()
 else{cell=selectedCell();moment=visible()[0]?.key;playerPage();$('#'+el.id).focus({preventScroll:true})}
})
document.addEventListener('input',e=>{if(e.target.type==='range'){stop();paint(+e.target.value)}})
document.addEventListener('click',e=>{
 const el=e.target.closest('[data-act]')
 if(!el)return
 const {act:a,id,key}=el.dataset
 switch(a){
 case 'tab':
  page=+id;window.scrollTo(0,0);vote=-1;revealed=false;render();$('[aria-current]').focus({preventScroll:true});break
 case 'filters':
  el.setAttribute('aria-expanded',String($('.find .filters').classList.toggle('expanded')));break
 case 'reset':
  if(page===2){f.height=-1;playerPage();break}
  f={...start};axis='third';$('.gridBox').outerHTML=grid()
  for(const name in f)$('#'+name).value=f[name]
  update();$('.reset').focus({preventScroll:true});break
 case 'axis':
  axis=el.dataset.mode
  f.third=f.height=-1
  $('#third').value=$('#height').value=-1
  $('.gridBox').outerHTML=grid();update();$(`[data-mode="${axis}"]`).focus({preventScroll:true});break
 case 'style':
  f.preset=+id;$$('[data-act=style]').forEach((b,i)=>b.setAttribute('aria-pressed',f.preset===i));break
 case 'exMode':exPlay(el.dataset.mode);break
 case 'exReplay':exPlay();break
 case 'trigger':choose(+el.dataset.i);break
 case 'cell':choose(+el.dataset.i,+el.dataset.j);break
 case 'call':pickCall(id,+el.dataset.j);break
 case 'zone':
  playlist=el.dataset.keys.split(',').map(k=>events[k]);replay(playlist[0],false);break
 case 'watch':replay(matchesHere()[0]);break
 case 'prevClip':case 'nextClip':skipClip(a);break
 case 'how':
  if(dialog.open){
   show('How sure?',btn('replay',icon('back')+'Back to replay','',`data-key="${clip.key}"`)+detail(id),'detail')
  }else show('How sure?',detail(id),'detail')
  break
 case 'replay':replay(events[+key],!dialog.open);break
 case 'close':close();break
 case 'play':play();break
 case 'release':case 'arrival':case 'limit':stop();paint({release:0,arrival:arrival(),limit:arrival()+study.window}[a]);break
 case 'vote':
  vote=+id;$$('[data-act=vote]').forEach((b,i)=>b.setAttribute('aria-pressed',vote===i));$('[data-act=reveal]').disabled=false;break
 case 'again':case 'reveal':case 'next':
  if(a==='next'){
   const same=visible()
   moment=same[(same.findIndex(m=>m.key===moment)+1)%same.length].key
  }
  revealed=a==='reveal'
  if(!revealed)vote=-1
  meeting();$(revealed?'[data-act=again]':'[data-act=vote]').focus({preventScroll:true});break
 }
})
init().catch(error=>{console.error(error);main.textContent='Cannot read the study. Rebuild the saved files and open in a current browser.'})
