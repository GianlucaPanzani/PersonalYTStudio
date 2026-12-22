import {$,api,icon,node,copy,picture,run,ask,toast} from './api.js'
import {play} from './player.js'
import {setupSilence} from './silence.js'
import {explorer} from './explorer.js'

for(const el of document.querySelectorAll('[data-icon]'))el.replaceWith(icon(el.dataset.icon))
const sessions=new Map()
let current,health
const refresh=explorer(select,()=>current)
function select(asset){
  const key=asset.id+':'+asset.version
  if(!sessions.has(key))sessions.set(key,{asset,refs:[],instructions:'',screenshots:true})
  current=sessions.get(key);play(current);setupSilence(current);render()
}
function showProgress(s){
  const job=s?.job,stage=job?.stage||'preparazione'
  const steps=$('steps')
  steps.hidden=!s?.busy
  $('stage').textContent='In corso · '+stage
  if(steps.hidden)return
  const phases=[
    ['analisi','Analisi video'],['trascrizione','Trascrizione'],
    ...(s.screenshots||s.refs.length?[['immagini','Immagini']]:[]),['documento','Creazione PDF']
  ]
  const index=phases.findIndex(([id])=>id===stage)
  if(index>=0)$('stage').textContent='Fase '+(index+1)+' di '+phases.length
  steps.replaceChildren()
  phases.forEach(([id,label],i)=>{
    const row=node('li',null,i<index?'done':'')
    row.append(node('span',i<index?'✓':i+1,'stepNumber'),node('span',label))
    if(i===index){
      row.setAttribute('aria-current','step')
      if(id==='trascrizione' && job.progress!=null){
        const percent=Math.round(job.progress*100)
        const bar=node('progress')
        bar.max=100;bar.value=percent;bar.setAttribute('aria-label','Trascrizione')
        row.append(node('strong',percent+'%'),bar)
      }
    }
    steps.append(row)
  })
}
function status(){
  const s=current,video=s?.asset.kind==='video',busy=!!s?.busy
  $('options').disabled=!video||busy
  $('generate').disabled=!health?.features.speech
  $('running').hidden=!busy
  showProgress(s)
  $('cancel').disabled=!s?.job
  const note=s?.error||(!video?'Seleziona un video per iniziare.':
    health&&!health.features.speech?'Controlla FFmpeg, ffprobe e Whisper in Stato motori.':'')
  $('notice').textContent=note;$('notice').hidden=!note
  $('result').hidden=!s?.result||busy
  if(s?.result){
    const count=s.result.image_count
    $('ready').textContent='PDF pronto · '+(count===1?'1 immagine':count+' immagini')
    $('download').href='/api/v1/jobs/'+s.result.document_id+'/pdf'
    $('download').download=s.asset.relative_path.split('/').pop().replace(/\.[^.]+$/,'')+' - prompt.pdf'
  }
}
function changed(){
  current.result=null;current.error='';current.dirty=true;status()
}
function render(){
  const s=current
  $('refs').value=''
  $('refList').replaceChildren()
  $('refCount').textContent=(s?.refs.length||0)+' / 5'
  $('refs').disabled=s?.refs.length===5
  $('instructions').value=s?.instructions||''
  $('screenshots').checked=s?.screenshots??true
  for(const item of s?.refs||[]){
    const row=node('div',null,'ref row'),role=node('select')
    role.setAttribute('aria-label','Uso di '+item.file.name)
    role.add(new Option('Ispirazione','style'))
    role.add(new Option('Persona da mostrare','person'))
    role.value=item.role
    role.onchange=()=>{item.role=role.value;changed()}
    const remove=node('button','×','icon')
    remove.setAttribute('aria-label','Rimuovi '+item.file.name)
    remove.onclick=()=>{
      URL.revokeObjectURL(item.url)
      s.refs.splice(s.refs.indexOf(item),1);changed();render()
    }
    const preview=picture(item.url,item.file.name)
    preview.title=item.file.name
    row.append(preview,role,remove);$('refList').append(row)
  }
  status()
}
$('instructions').oninput=e=>{current.instructions=e.target.value;changed()}
$('screenshots').onchange=e=>{current.screenshots=e.target.checked;changed()}
$('refs').onchange=e=>{
  const files=[...e.target.files]
  e.target.value=''
  if(files.length+current.refs.length>5)return toast('Scegli al massimo cinque immagini.')
  if(files.some(f=>!['image/png','image/jpeg'].includes(f.type)||f.size>20000000))
    return toast('Usa immagini JPG o PNG fino a 20 MB.')
  for(const file of files)current.refs.push({file,url:URL.createObjectURL(file),role:'style'})
  changed();render()
}
$('generate').onclick=async()=>{
  const s=current
  if(s.busy)return
  s.error='';s.busy=true;status()
  try{
    for(const item of s.refs){
      if(item.id)continue
      const form=new FormData()
      form.append('file',item.file)
      item.id=(await api('references',form)).id
    }
    const ids=s.refs.map(f=>f.id)
    if(new Set(ids).size!==ids.length)throw new Error('Rimuovi le immagini duplicate.')
    s.result=await run({task:'prompt',asset_id:s.asset.id,version:s.asset.version,
      prompt:s.instructions,screenshots:s.screenshots,reference_ids:ids,
      person_ids:s.refs.filter(f=>f.role==='person').map(f=>f.id)},job=>{
      s.job=job;if(current===s)status()
    })
    s.dirty=false
  }catch(e){s.error=e.message}
  finally{
    s.busy=false;s.job=null
    if(current===s)render()
    else toast((s.error||'PDF pronto')+' · '+s.asset.relative_path)
  }
}
$('copy').onclick=async()=>{
  const s=current,result=s.result
  try{
    const {text}=await api('jobs/'+result.document_id+'/prompt')
    if(s===current&&result===s.result)await copy(text)
  }catch(e){toast(e.message)}
}
$('cancel').onclick=async()=>{
  try{await api('jobs/'+current.job.id+'/cancel',{})}catch(e){toast(e.message)}
}
async function check(){
  health=(await api('health')).components
  const ready=health.features.speech
  $('engine').textContent=ready?'Motori attivi':'Stato motori'
  document.querySelector('.dot').classList.toggle('ok',ready)
  status()
}
$('health').onclick=async()=>{
  try{
    await check()
    const lines=Object.entries({...health.tools,'Pesi Whisper':health.whisper_weights})
      .map(([k,v])=>k+'   ·   '+(v?'disponibile':'da configurare'))
    const text=[...lines,'','In cache locale rimangono trascrizioni, immagini e PDF.'].join('\n')
    if(await ask('Stato dei motori',text,'Svuota cache') && await ask('Svuotare la cache?','Rimuove anche cronologia e proposte. I video e le miniature esportate rimangono nella raccolta.','Svuota')){
      if([...sessions.values()].some(s=>s.busy))return toast('Attendi la conclusione dei lavori.')
      await api('cache?confirm=true',undefined,'DELETE')
      for(const s of sessions.values()){s.result=null;for(const f of s.refs)delete f.id}
      render();toast('Cache svuotata')
    }
  }catch(e){toast(e.message)}
}
window.addEventListener('beforeunload',event=>{
  if([...sessions.values()].some(s=>s.dirty||s.busy)){event.preventDefault();event.returnValue=true}
})
status()
Promise.all([check(),refresh()]).catch(e=>toast(e.message))
