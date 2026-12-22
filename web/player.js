import {$,node,picture,url,api} from './api.js'
export function clock(ms){
  const n=Math.floor(ms/1000),h=Math.floor(n/3600),pad=x=>String(x).padStart(2,'0')
  return (h?pad(h)+':':'')+pad(Math.floor(n/60)%60)+':'+pad(n%60)
}
export const now=()=>Math.round(($('media')?.currentTime||0)*1000)
export function seek(ms){
  const m=$('media')
  if(m && Number.isFinite(ms))m.currentTime=Math.max(0,ms/1000)
}
$('back').onclick=()=>seek(now()-5000)
$('next').onclick=()=>seek(now()+5000)
const speed = $('speed')
function applySpeed(media) {
  if (media) {
    const rate = parseFloat(speed.value)
    media.defaultPlaybackRate = rate
    media.playbackRate = rate
  }
}
speed.onchange = () => {
  const media = $('media')
  applySpeed(media)
}
export function play(s){
  const a=s.asset, title=a.relative_path.split('/').pop()
  $('filename').textContent=title;$('filename').title=a.relative_path
  $('resolution').textContent='';$('time').textContent=$('duration').textContent='00:00'
  $('media')?.pause()
  $('transport').hidden=!['audio','video'].includes(a.kind)
  if(a.kind==='image')return $('screen').replaceChildren(picture(url(a),title))
  const media=node(a.kind)
  media.id='media';media.controls=true;media.preload='auto';media.playsInline=true
  $('screen').replaceChildren(media)
  media.ontimeupdate=()=>{if(media.isConnected)$('time').textContent=clock(now())}
  media.onloadedmetadata=()=>{
    if(!media.isConnected)return
    if(Number.isFinite(media.duration)){
      s.duration??=Math.round(media.duration*1000)
      $('duration').textContent=clock(s.duration)
    }
  }
  media.onerror=()=>{
    if(media.isConnected)$('screen').replaceChildren(node('p','Anteprima non supportata dal browser.','hint'))
  }
  applySpeed(media)
  media.onratechange = () => {
    if (!media.isConnected) return
    const rate = media.playbackRate
    const optionExists = Array.from(speed.options).some(opt => parseFloat(opt.value) === rate)
    if (!optionExists) {
      const displayRate = rate.toString().replace('.', ',') + '×'
      speed.add(new Option(displayRate, String(rate)))
    }
    speed.value = String(rate)
  }
  media.src=url(a)
  if(a.kind==='video')api('assets/'+a.id).then(info=>{
    if(info.version!==a.version)return
    s.duration=info.duration_ms??s.duration
    if(media.isConnected){
      $('resolution').textContent=info.width+' × '+info.height
      $('duration').textContent=clock(s.duration||0)
    }
  }).catch(()=>{})
}
