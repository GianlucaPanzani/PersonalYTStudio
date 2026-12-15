import {$,api,icon,node,run,ask,toast} from './api.js'
import {play} from './player.js'
import {explorer} from './explorer.js'
import {editorial} from './editorial.js'
import {thumbnails} from './thumbnails.js'

for(const el of document.querySelectorAll('[data-icon]'))el.replaceWith(icon(el.dataset.icon))
const sessions=new Map()
let current,health,images=false
const refresh=explorer(select,()=>current)
function tab(value){
  images=value
  $('textsTab').setAttribute('aria-pressed',!images);$('imagesTab').setAttribute('aria-pressed',images)
  $('texts').hidden=images;$('images').hidden=!images
  if(images && current)$('headline').value=current.headline
  status()
}
$('textsTab').onclick=()=>tab(false);$('imagesTab').onclick=()=>tab(true)
function select(asset){
  const key=asset.id+':'+asset.version
  if(current?.dirty && current!==sessions.get(key))toast('Bozza conservata fino alla chiusura della pagina.')
  if(!sessions.has(key))sessions.set(key,{asset,title:'',draft:{titles:[],summary:'',chapters:[],warnings:[]},
    refs:[],candidates:[],insert:false,prompt:'',headline:'',color:'',position:'',emphasis:'',cx:50,cy:50})
  current=sessions.get(key);play(current);render()
}
function showProgress(s){
  const job=s?.job,stage=job?.stage||'preparazione'
  const steps=$('steps')
  steps.hidden=!s?.busy||s.task!=='editorial'
  $('stage').textContent='In corso · '+stage
  if(steps.hidden)return
  const phases=[
    ['analisi','Analisi video'],['trascrizione','Trascrizione'],['riassunto','Riassunto'],
    ['titoli','Titoli','titles'],['descrizione','Descrizione','description'],['capitoli','Capitoli','chapters']
  ].filter(([, ,part])=>!part||!s.part||part===s.part)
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
  const video=current?.asset.kind==='video'
  const busy=!!current?.busy
  $('texts').disabled=$('images').disabled=$('mark').disabled=!video||busy||!health
  $('part').disabled=$('generate').disabled=!health?.features.editorial
  $('make').disabled=!health?.features.thumbnails
  $('running').hidden=!busy
  showProgress(current)
  $('cancel').disabled=!current?.job
  $('draftState').textContent=current?.dirty?'Bozza in memoria':''
  const note=current?.error||(!video?'Seleziona un video per iniziare.':
     !images&&!health?.features.editorial?'Generazione automatica non disponibile. Puoi scrivere i testi o controllare i motori in alto.':
     images&&!health?.features.thumbnails?'Per generare le miniature servono FFmpeg e ffprobe.':'')
  $('notice').textContent=note;$('notice').hidden=!note
}
function render(){
  const s=current
  function changed(){s.dirty=true;status()}
  if(s){
    editorial(s,changed,(...args)=>launch(s,...args),tab)
    thumbnails(s,changed,(...args)=>launch(s,...args),refresh)
  }
  status()
}
async function launch(s,task,options,refresh){
  if(s.busy)return
  s.error='';s.task=task;s.busy=true;status()
  try{
    const params=typeof options==='function'?await options():options
    const result=await run({task,asset_id:s.asset.id,version:s.asset.version,refresh,...params},job=>{
      s.job=job;if(current===s)status()
    })
    if(result.draft){
      const part=params.part,draft=result.draft
      if(!part)s.draft=draft
      else{
        const key=part==='description'?'summary':part
        if(part!=='chapters'||draft.chapters.length)s.draft[key]=draft[key]
        s.draft.warnings=draft.warnings
      }
      if(!part||part==='titles'){
        s.title=s.draft.titles[0]||''
        if(!s.customHeadline)s.headline=s.title
      }
      s.generated=true
    }else s.candidates=result.candidates
    s.dirty=true
  }catch(e){s.error=e.message}
  finally{
    s.busy=false;s.job=null
    if(current===s)render()
    else toast((s.error||'Elaborazione completata')+' · '+s.asset.relative_path)
  }
}
$('cancel').onclick=async()=>{
  try{await api('jobs/'+current.job.id+'/cancel',{})}catch(e){toast(e.message)}
}
async function check(){
  health=(await api('health')).components
  const ready=health.features.editorial
  $('engine').textContent=ready?'Motori attivi':'Stato motori'
  document.querySelector('.dot').classList.toggle('ok',ready)
  status()
}
$('health').onclick=async()=>{
  try{
    await check()
    const lines=Object.entries({...health.tools,'Pesi Whisper':health.whisper_weights,'Ollama · Qwen':health.ollama_model})
      .map(([k,v])=>k+'   ·   '+(v?'disponibile':'da configurare'))
    const text=[...lines,...health.suggestions,'','In cache locale rimangono riferimenti, testi e miniature generate.'].join('\n')
    if(await ask('Stato dei motori',text,'Svuota cache') && await ask('Svuotare la cache?','Rimuove anche cronologia e proposte. I video e le miniature esportate rimangono nella raccolta.','Svuota')){
      await api('cache?confirm=true',undefined,'DELETE')
      for(const s of sessions.values()){s.candidates=[];for(const f of s.refs)delete f.id}
      render();toast('Cache svuotata')
    }
  }catch(e){toast(e.message)}
}
window.addEventListener('beforeunload',event=>{
  if([...sessions.values()].some(s=>s.dirty||s.busy)){event.preventDefault();event.returnValue=true}
})
status()
Promise.all([check(),refresh()]).catch(e=>toast(e.message))
