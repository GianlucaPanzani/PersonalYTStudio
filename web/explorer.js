import {$,api,node,button,picture,url,icon,toast} from './api.js'
const groups=[
  ['Registrazioni',['Videos/Screen','Schermo','monitor'],['Videos/Face','Videocamera','video']],
  ['Risorse',['Videos/intro.mp4','Intro','play'],['Videos/outro.mp4','Outro','play'],['Music','Musica','audio'],['Images/Miniatures','Miniature','image']],
  ['Archivio',['Videos/Uploaded','Video pubblicati','archive']],
  ['Web',['Links','Collegamenti','link']]
]
function linkRow(file,name){
  const label=name.replace(/\.(url|webloc)$/i,'')
  let site
  try{
    const url=new URL(file.href)
    if(['https:','http:'].includes(url.protocol)&&!url.username&&!url.password)site=url
  }catch{}
  const row=node(site?'a':'div',null,'file shortcut')
  const tile=node('span',null,'tile')
  tile.append(icon('link'))
  const details=node('span',null,'name')
  details.append(node('span',label),node('small',site?.host||'Collegamento non valido'))
  row.append(tile,details)
  if(site){
    row.href=site.href
    row.target='_blank'
    row.rel='noopener noreferrer'
    row.title=site.href
    row.setAttribute('aria-label',label+' · '+site.host+' · Apri in una nuova scheda')
  }else row.setAttribute('aria-disabled','true')
  return row
}
export function explorer(select,active){
  let stack=[],entries=[],serial=0,roots=[]
  function paint(){
    const a=active()?.asset
    const list=entries.filter(x=>x.relative_path.split('/').pop().toLowerCase().includes($('filter').value.toLowerCase()))
    $('count').textContent=list.length
    $('list').replaceChildren()
    if(!list.length)$('list').append(node('p',$('filter').value?'Nessun risultato.':'Nessun file in questa cartella.'))
    for(const f of list){
      const name=f.relative_path.split('/').pop()
      if(f.kind==='link'){
        $('list').append(linkRow(f,name))
        continue
      }
      const b=button(name,()=>f.kind==='folder'?open([...stack,f]):choose(f),'','file')
      b.replaceChildren();b.setAttribute('aria-current',f.id===a?.id && f.version===a.version)
      let tile=node('span',null,'tile');tile.append(icon(f.kind))
      if(f.kind==='image')tile=picture(url(f),name)
      if(f.kind==='video' && $('list').childElementCount<12){
        tile=node('video');tile.muted=true;tile.preload='metadata';tile.playsInline=true
        tile.src=url(f)+'#t=0.1';tile.setAttribute('aria-hidden','true')
      }
      b.append(tile,node('span',name,'name'),node('small',f.kind==='folder'?'›':name.split('.').pop().toUpperCase().slice(0,6)))
      b.disabled=f.kind==='other';$('list').append(b)
    }
  }
  function choose(f){select(f);paint();nav()}
  function nav(){
    $('folders').replaceChildren()
    for(const [group,...items] of groups){
      $('folders').append(node('h3',group))
      for(const [path,name,symbol] of items){
        const f=roots.find(x=>x.relative_path===path)
        const b=button(name,()=>f.kind==='folder'?open([f]):open([f],true),symbol)
        b.disabled=!f;b.title=f?path:path+' · non disponibile'
        b.setAttribute('aria-current',path===stack[0]?.relative_path)
        $('folders').append(b)
      }
    }
  }
  async function open(path,first=false,keep=false){
    const id=++serial,f=path.at(-1),items=[]
    try{
      if(f?.kind==='folder'){
        for(;;){
          const page=await api('assets?limit=500&offset='+items.length+'&parent_id='+f.id)
          if(id!==serial)return
          items.push(...page.items)
          if(!page.items.length||items.length>=page.total)break
        }
      }else if(f)items.push(f)
      stack=path;entries=items
      if(!keep)$('filter').value=''
      $('up').hidden=path.length<2
      $('dir').textContent=path.length>1?f.relative_path.split('/').pop():groups.flat().find(i=>Array.isArray(i)&&i[0]===f?.relative_path)?.[1]||'File'
      nav();paint()
      if(first){
        const initial=items.find(i=>['video','audio','image'].includes(i.kind))
        if(initial)choose(initial)
      }
    }catch(e){toast(e.message)}
  }
  async function refresh(){
    roots=(await api('assets')).items
    const old=stack[0]
    const path=old && roots.some(f=>f.id===old.id)?stack:[roots.find(f=>f.relative_path==='Videos/Screen')||roots[0]].filter(Boolean)
    await open(path,!active(),true)
  }
  $('filter').oninput=paint
  $('up').onclick=()=>open(stack.slice(0,-1))
  $('reload').onclick=()=>refresh().catch(e=>toast(e.message))
  return refresh
}
