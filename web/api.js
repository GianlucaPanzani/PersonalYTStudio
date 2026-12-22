export const $=id=>document.getElementById(id)
export function node(tag,text,cls){
  const n=document.createElement(tag)
  if(text!=null)n.textContent=text
  if(cls)n.className=cls
  return n
}
const shapes={
 timeline:'M2 12h20M6 8v8M12 3v18M18 8v8',
 link:'M14 3h7v7M21 3L10 14M10 5H5a2 2 0 0 0-2 2v12a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-5',
 disk:'M5 4h14l3 11v5H2v-5L5 4ZM2 14h20M6 17h1m3 0h1',
 settings:'M3 6h5m5 0h8M3 12h10m5 0h3M3 18h3m5 0h10M8 4h5v4H8zM13 10h5v4h-5zM6 16h5v4H6z',
 refresh:'M20 5v6h-6M4 19v-6h6M4 9a8 8 0 0 1 15-1l1 3M4 13l1 3a8 8 0 0 0 15-1',
 lock:'M5 10h14v11H5zM8 10V7a4 4 0 0 1 8 0v3M12 14v3',
 back:'M19 12H5m6-6-6 6 6 6',next:'M5 12h14m-6-6 6 6-6 6',
 plus:'M12 5v14M5 12h14', search:'M18 10a7.5 7.5 0 1 1-15 0 7.5 7.5 0 1 1 15 0ZM16 16l5 5',
 text:'M4 6V4h16v2M12 4v16M8 20h8',image:'M3 4h18v16H3zM3 17l5-5 4 4 4-6 5 6M10 8a1 1 0 1 0-2 0 1 1 0 0 0 2 0',
 spark:'M10 3c1 7 2 8 8 9-6 1-7 2-8 9-1-7-2-8-8-9 6-1 7-2 8-9ZM19 2v5m-2.5-2.5h5M19 17v4m-2-2h4',
 copy:'M9 9h11v12H9zM15 6V3H4v12h2',folder:'M2 6V4h7l3 3h10v13H2V6ZM2 10h20',
 video:'M3 5h13v14H3zM16 10l5-3v10l-5-3',audio:'M9 17V5l11-2v12M9 17a3 3 0 1 1-3-3h3m11 1a3 3 0 1 1-3-3h3',
 monitor:'M2 4h20v13H2zM12 17v4m-5 0h10',play:'M6 4l13 8-13 8z', close:'M6 6l12 12M6 18 18 6',
 archive:'M3 4h18v5H3zM5 9v11h14V9M10 13h4'
}
export function icon(name){
  const ns='http://www.w3.org/2000/svg',svg=document.createElementNS(ns,'svg'),path=document.createElementNS(ns,'path')
  for(const [k,v] of Object.entries({viewBox:'0 0 24 24',fill:'none',stroke:'currentColor','stroke-width':'1.7','stroke-linejoin':'round','stroke-linecap':'round','aria-hidden':'true'}))svg.setAttribute(k,v)
  path.setAttribute('d',shapes[name]||shapes.folder);svg.append(path);return svg
}
export function button(text,action,symbol,cls=''){
  const b=node('button',cls==='icon'?'':text,cls)
  b.type='button'; b.title=text;b.setAttribute('aria-label',text)
  if(symbol)b.prepend(icon(symbol))
  b.onclick=action;return b
}
export function picture(url,alt){const im=node('img');im.alt=alt;im.src=url;return im}
let token, timer
export const url=a=>'/api/v1/assets/'+a.id+'/content'
async function readReview(response, onProgress) {
  const reader = response.body.pipeThrough(new TextDecoderStream()).getReader();
  let partialLine = "";

  try {
    while (true) {
      const { done, value } = await reader.read();
      if (done) break;

      partialLine += value;
      const lines = partialLine.split("\n");
      partialLine = lines.pop();

      for (const line of lines) {
        if (!line.trim()) continue;
        const event = JSON.parse(line);
        if (Array.isArray(event.items)) return event;
        onProgress(event);
      }
    }

    if (partialLine.trim()) {
      const event = JSON.parse(partialLine);
      if (Array.isArray(event.items)) return event;
    }
    throw new Error("Risultato non ricevuto");
  } finally {
    reader.releaseLock();
  }
}

export async function api(path,body,method=body===undefined?'GET':'POST',options={}){
  if (method !== 'GET' && !token) await api('health')
  const headers={}
  if(method!=='GET')headers['X-Studio-Token']=token
  if(body!==undefined && !(body instanceof FormData)){
    headers['Content-Type']='application/json';body=JSON.stringify(body)
  }
  const r=await fetch('/api/v1/'+path,{method,headers,body,signal:options.signal})
  if (r.ok && options.onProgress) return readReview(r, options.onProgress)
  if (r.ok && r.headers.get('content-type')?.startsWith('video/mp4')) return r.blob()
  const data=await r.json()
  if(!r.ok)throw Object.assign(new Error(data.message||'Errore del server'),data)
  if(path==='health')token=data.token
  return data
}
export function toast(message){
  clearTimeout(timer);$('toast').hidden=false;$('toast').textContent=message
  timer=setTimeout(()=>$('toast').hidden=true,4200)
}
export function ask(title,content,yes='Conferma'){
  const d=$('modal')
  $('modalTitle').textContent=title;$('body').replaceChildren(content)
  $('no').textContent=yes?'Annulla':'Chiudi';$('yes').hidden=!yes;$('yes').textContent=yes
  d.returnValue='no';d.showModal()
  return new Promise(resolve=>d.onclose=()=>resolve(d.returnValue==='yes'))
}
export async function copy(value){
  if(!value.trim())return toast('Inserisci del testo da copiare.')
  try{await navigator.clipboard.writeText(value);toast('Copiato negli appunti')}
  catch{
    const t=node('textarea');t.value=value;t.rows=8
    ask('Copia con ⌘C o Ctrl+C',t,'');t.select()
  }
}
export async function run(body,progress){
  let j=await api('jobs',body),delay=500
  while(['queued','running'].includes(j.state)){
    progress(j); await new Promise(resolve=>setTimeout(resolve,delay))
    j=await api('jobs/'+j.id);delay=j.stage==='trascrizione'?750:Math.min(2000,delay*1.35)
  }
  if(j.state!=='succeeded')throw new Error(j.error?.message||'Operazione annullata.')
  return j.result
}
