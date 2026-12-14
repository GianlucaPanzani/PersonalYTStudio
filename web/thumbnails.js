import {$,api,button,node,picture,toast,ask,url} from './api.js'

async function save(s,c,refresh){
  const path='images/miniatures/'+s.asset.relative_path.split('/').pop().replace(/\.[^.]*$/,'')+'.jpg'
  const body={asset_id:s.asset.id,version:s.asset.version}
  const submit=()=>api('candidates/'+c.id+'/save',body)
  try{
    let result
    try{result=await submit()}
    catch(e){
      if(e.code==='NOT_FOUND'){
        if(!await ask('Creare la cartella miniature?',path,'Crea e salva'))return
        body.create_dirs=true;result=await submit()
      }else if(e.code==='TARGET_EXISTS'){
        const panel=node('div',path),pair=node('div',null,'compare')
        for(const [text,src] of [['Esistente',url({id:e.details.target_id})],['Nuova',c.preview_url]]){
          const box=node('div',text);box.append(picture(src,text));pair.append(box)
        }
        panel.append(pair)
        if(!await ask('Sostituire la miniatura?',panel,'Sostituisci'))return
        body.expected_target_version=e.details.target_version;result=await submit()
      }else throw e
    }
    toast('Salvata in '+result.relative_path);await refresh()
  }catch(e){toast(e.message)}
}

export function thumbnails(s,changed,launch,refresh){
  for(const id of ['headline','prompt','color','position','emphasis','cx','cy']){
    $(id).value=s[id]
    $(id).oninput=()=>{
      s[id]=$(id).value
      if(id==='headline')s.customHeadline=true
      changed()
    }
  }
  $('insert').checked=s.insert
  $('insert').onchange=()=>{s.insert=$('insert').checked;changed()}
  $('refs').value=''
  function refs(){
    $('refList').replaceChildren()
    s.refs.forEach((f,i)=>{
      const row=node('div',null,'ref')
      row.append(picture(f.src,f.name),node('span',f.name),button('Rimuovi '+f.name,()=>{
        URL.revokeObjectURL(f.src);s.refs.splice(i,1);refs();changed()
      },'close','icon'))
      $('refList').append(row)
    })
    $('insert').disabled=!s.refs.length
    if(!s.refs.length)s.insert=$('insert').checked=false
  }
  refs()
  $('refs').onchange=e=>{
    const files=[...e.target.files];e.target.value=''
    if(files.length+s.refs.length>5||files.some(f=>f.size>20000000||!['image/png','image/jpeg'].includes(f.type)))
      return toast('Massimo 5 immagini JPG o PNG da 20 MB ciascuna.')
    for(const file of files)s.refs.push({name:file.name,src:URL.createObjectURL(file),file})
    refs();changed()
  }
  $('make').onclick=()=>launch('thumbnails',async()=>{
    const reference_ids=[]
    for(const f of s.refs){
      if(!f.id){
        const body=new FormData();body.append('file',f.file)
        f.id=(await api('references',body)).id
      }
      reference_ids.push(f.id)
    }
    const graphic={}
    for(const id of ['color','position','emphasis'])if(s[id])graphic[id]=s[id]
    return {selected_title:s.headline.trim()||null,prompt:s.prompt,graphic,reference_ids,insert_reference:s.insert,center:[s.cx/100,s.cy/100]}
  },!!s.candidates.length)
  $('choices').replaceChildren();$('selected').replaceChildren()
  function pick(c){
    s.chosen=c.id
    for(const b of $('choices').children)b.setAttribute('aria-pressed',b.dataset.uid===c.id)
    const path='images/miniatures/'+s.asset.relative_path.split('/').pop().replace(/\.[^.]*$/,'')+'.jpg'
    $('selected').replaceChildren(picture(c.preview_url,'Proposta '+c.layout),node('p',path,'hint'),
      node('p',c.warnings.join(' '),'hint'),button('Salva miniatura',()=>save(s,c,refresh),'image','wide'))
  }
  for(const c of s.candidates){
    const b=button('Variante '+c.layout,()=>pick(c));b.dataset.uid=c.id
    b.replaceChildren(picture(c.preview_url,c.layout));$('choices').append(b)
  }
  if(s.candidates.length)pick(s.candidates.find(c=>c.id===s.chosen)||s.candidates[0])
}
