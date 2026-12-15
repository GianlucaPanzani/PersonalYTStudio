import {$,api,node,button,toast,copy,ask} from './api.js'
import {clock,now,seek} from './player.js'
function parse(value){
  if(!/^(?:\d{1,3}:)?[0-5]?\d:[0-5]\d$/.test(value))return NaN
  return value.split(':').reduce((n,t)=>60*n+Number(t),0)*1000
}
export function editorial(s,changed,launch,tab){
  const d=s.draft
  function title(value){
    if(!s.customHeadline)s.headline=value
    s.title=value;$('title').value=value;$('length').textContent=value.length+' / 100'
    Array.from($('titles').children).forEach((el,i)=>el.firstChild.setAttribute('aria-pressed',d.titles[i]===value))
  }
  $('titles').replaceChildren()
  for(const text of d.titles){
    const row=node('div',null,'suggestion')
    row.append(button(text,()=>{title(text);changed()}),button('Copia '+text,()=>copy(text),'copy','icon'))
    $('titles').append(row)
  }
  title(s.title)
  $('title').oninput=e=>{title(e.target.value);changed()}
  $('summary').value=d.summary
  $('chars').textContent=d.summary.length+' / 5000'
  $('summary').oninput=e=>{
    d.summary=e.target.value;$('chars').textContent=d.summary.length+' / 5000';changed()
  }
  $('copyTitle').onclick=()=>copy(s.title)
  $('warnings').textContent=d.warnings.join(' ')
  function chapters(){
    $('chapters').replaceChildren()
    d.chapters.forEach((c,i)=>{
      const row=node('div',null,'chapter'),t=node('input'),label=node('input')
      t.value=c.time??clock(c.start_ms);t.setAttribute('aria-label','Inizio capitolo '+(i+1))
      t.oninput=()=>{c.time=t.value;c.start_ms=parse(t.value);changed()}
      t.onchange=()=>{if(i>0)$('chapters').children[i-1].querySelector('small').textContent=Number.isFinite(c.start_ms)?'→ '+clock(c.start_ms):'—'}
      label.value=c.label;label.placeholder='Nome capitolo';label.setAttribute('aria-label','Nome capitolo '+(i+1))
      label.oninput=()=>{c.label=label.value;changed()}
      const stamp=node("div",null,"stamp");stamp.append(t,node("small","→ "+clock(d.chapters[i+1]?.start_ms??s.duration??0)))
      row.append(button('Vai al capitolo '+(i+1),()=>seek(c.start_ms),'play','icon'),stamp,label,
        button('Elimina capitolo '+(i+1),()=>{d.chapters.splice(i,1);chapters();changed()},'close','icon'))
      $('chapters').append(row)
    })
  }
  chapters()
  $('add').onclick=$('mark').onclick=()=>{
    tab(false)
    const start=now()
    d.chapters.push({segment_id:'manual-'+Date.now(),start_ms:start,label:''})
    chapters();changed();$('chapters').lastChild.querySelectorAll('input')[1].focus()
  }
  $('copy').onclick=async()=>{
    try{
      const data={...d,chapters:d.chapters.map(({time,...rest})=>rest)}
      if(data.chapters.some(c=>!Number.isFinite(c.start_ms)||!c.label.trim()))return toast('Completa i nomi e usa tempi come 01:20.')
      const result=await api('draft/validate',{draft:data,duration_ms:s.duration||null})
      await copy(result.clipboard)
    }catch(e){toast(e.message)}
  }
  $('part').value=s.part||''
  $('part').onchange=()=>{s.part=$('part').value}
  $('generate').onclick=async()=>{
    const part=s.part
    const changes={
      titles:[s.title||d.titles.length,'Il titolo e le proposte saranno sostituiti.'],
      description:[d.summary,'Verrà sostituita soltanto la descrizione.'],
      chapters:[d.chapters.length,'Verranno sostituiti soltanto i capitoli.']
    }
    const [existing,message]=changes[part]||[s.title||d.titles.length||d.summary||d.chapters.length,
      'La nuova bozza sostituirà titolo, descrizione e capitoli.']
    if(existing&&!await ask('Rigenerare i testi?',message+' In caso di errore la bozza resterà intatta.','Genera'))return
    launch('editorial',part?{part}:{},Boolean(s.generated||part))
  }
}
