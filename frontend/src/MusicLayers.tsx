import {useEffect,useRef,useState} from 'react';
import {Controls,LayerPlayer} from './LayerPlayer';
import {preparationLabel,requestPreparation} from './preparation';
import {AppliedRecipe} from './AppliedRecipe';
import './layers.css';
type Layer={id:string;name:string;audio_url:string;peaks:number[];silent:boolean;custom:boolean;residual:boolean;audition?:boolean;visible?:boolean;usable?:boolean;status?:string};
type Result={layers:Layer[];revision?:string;analysis?:{complete:boolean;next_candidate?:{instrument:string};attempts:{instrument:string;status:string}[]};extraction?:{status:string}};
export function MusicLayers({sound,annotation}:{sound:{id:string;title:string;description:string;lineage?:any};annotation:string}){
 const [layers,setLayers]=useState<Layer[]>([]),[controls,setControls]=useState<Record<string,Controls>>(()=>{try{return JSON.parse(localStorage.getItem('jamjar.layers.'+sound.id)||'{}')}catch{return {}}});
 const [busy,setBusy]=useState(''),[error,setError]=useState(''),[prompt,setPrompt]=useState(''),[all,setAll]=useState(false),[time,setTime]=useState(0),[playing,setPlaying]=useState(false);
 const [inputSource,setInputSource]=useState('residual'),[notice,setNotice]=useState(''),[retry,setRetry]=useState(0);
 const engine=useRef<LayerPlayer|null>(null),mounted=useRef(true);
 const revision=useRef<string|undefined>(undefined),deferred=useRef<Result|null>(null);
 const defaults=(l:Layer):Controls=>({volume:1,mute:!!l.audition,solo:false,removed:false});
 const install=async(data:Result)=>{
   if(!mounted.current||data.revision&&data.revision===revision.current)return;
   if(engine.current!.playing){deferred.current=data;return}
   const playable=data.layers.filter(l=>l.audio_url&&l.status!=='rejected');
   await engine.current!.load(playable);if(!mounted.current)return;setLayers(data.layers);revision.current=data.revision;
   setControls(old=>Object.fromEntries(playable.map(l=>[l.id,old[l.id]||defaults(l)])));
 };
 useEffect(()=>{engine.current=new LayerPlayer();let live=true;mounted.current=true;revision.current=undefined;deferred.current=null;
   const stopForPreview=()=>{engine.current?.pause();setPlaying(false)};
   document.addEventListener('play',stopForPreview,true);
   const analyze=async()=>{
    setBusy('Finding the layers in your sound…');setError('');
    try{
     let job=await requestPreparation(sound.id,annotation,retry>0);
     while(live){
      const response=await fetch(`/api/references/${sound.id}/layers?show_all=true`);
      if(!response.ok)throw Error();const data:Result=await response.json();if(!live)return;
      if(data.layers.length)await install(data);
      if(job.status==='failed'){setError(preparationLabel(job));break}
      if(job.status==='completed'){
       const rejected=data.analysis?.attempts.filter(a=>a.status==='rejected')||[];
       setNotice(rejected.length?`No usable layer found for ${rejected.map(a=>a.instrument).join(', ')}.`:'');break;
      }
      setBusy(preparationLabel(job));
      await new Promise(resolve=>setTimeout(resolve,1000));if(!live)return;
      const status=await fetch(`/api/references/${sound.id}/preparation`);
      if(!status.ok)throw Error();
      job=await status.json();
     }
    }catch{if(live)setError('Could not finish analysis. Your original and existing layers are safe.')}
    finally{if(live)setBusy('')}
   };void analyze();
   const timer=setInterval(()=>{const p=engine.current;if(p){setTime(p.position());if(p.playing&&p.position()>=p.duration){p.pause();setPlaying(false)}
    if(!p.playing&&deferred.current){const next=deferred.current;deferred.current=null;void install(next).catch(()=>setError('A new layer could not be loaded. Retry analysis.'))}
   }},100);
   return()=>{live=false;mounted.current=false;clearInterval(timer);document.removeEventListener('play',stopForPreview,true);engine.current?.close()};
 },[sound.id,retry]);
 useEffect(()=>{engine.current?.update(controls);try{localStorage.setItem('jamjar.layers.'+sound.id,JSON.stringify(controls))}catch{}},[controls,sound.id]);
 const change=(id:string,patch:Partial<Controls>)=>setControls(c=>({...c,[id]:{...c[id],...patch}}));
 async function process(kind:string){if(busy)return;setBusy(kind==='separate'?'Separating your sound into layers…':`Finding ${prompt}…`);setError('');
  try{const r=await fetch(`/api/references/${sound.id}/${kind}`,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({prompt,input_source:inputSource})});const data=await r.json();if(!r.ok)throw Error(data.detail);await install(data);if(mounted.current)setNotice(data.extraction&&data.extraction.status!=='accepted'?'No usable layer found. Background / Other is unchanged.':inputSource==='original'?'Original-mix extraction is available as an audition only.':'')}
  catch(error){setError(error instanceof Error&&error.message?error.message:"JamJar couldn't process this sound. Your original is safe.")}finally{setBusy('')}
 }
 return <section className="layers-workspace"><div className="eyebrow">MUSIC LAYERS</div><h1>{sound.title}</h1><p className="intro">{sound.description}</p><p>{annotation}</p><label>Original sound<audio controls src={`/api/sounds/${sound.id}/audio`} onPlay={()=>{engine.current?.pause();setPlaying(false)}}/></label>
 {busy&&<p role="status">{busy} Each extra search may take around 20–40 seconds.</p>}{error&&<p role="alert">{error} <button disabled={!!busy} onClick={()=>setRetry(v=>v+1)}>Retry analysis</button></p>}
 <p>Instrument names are extraction estimates, not confirmed detections. Listen for bleed before keeping a layer.</p>
 {sound.lineage?.components&&<AppliedRecipe result={sound.lineage} label="Recorded combination recipe"/>}
 {notice&&<p role="status">{notice}</p>}
 {!!layers.length&&<><div className="layer-transport"><button onClick={async()=>{try{if(engine.current!.playing){engine.current!.pause();setPlaying(false)}else{document.querySelectorAll('audio').forEach(a=>a.pause());await engine.current!.play(controls);setPlaying(true)}}catch{setError('Could not start layer playback.')}}}>{playing?'Pause layers':'Play layers'}</button><input aria-label="Layer playback position" type="range" min="0" max={engine.current?.duration||15} step=".05" value={time} onChange={e=>{void engine.current?.seek(+e.target.value,controls);setTime(+e.target.value)}}/><span>{time.toFixed(1)}s</span><button onClick={()=>setControls(Object.fromEntries(layers.filter(l=>l.audio_url&&l.status!=='rejected').map(l=>[l.id,defaults(l)])))}>Reset mix</button></div>
 <label><input type="checkbox" checked={all} onChange={e=>setAll(e.target.checked)}/> Show all layers (including quiet stems)</label>
 {layers.filter(l=>all||l.visible!==false).map(l=>{const c=controls[l.id];if(!c||l.status==='rejected')return <article key={l.id} className="layer-row"><strong>{l.name} · {l.status}</strong>{l.audio_url&&<audio controls preload="none" src={l.audio_url}/>}</article>;return <article className="layer-row" key={l.id}><strong>♫ {l.name} <small>{l.status}</small></strong><div className="wave" aria-hidden="true">{l.peaks.map((v,i)=><i key={i} style={{height:Math.max(3,v*35)}}/>)}</div><input aria-label={`${l.name} volume`} type="range" min="0" max="1.5" step=".01" value={c.volume} disabled={c.removed} onChange={e=>change(l.id,{volume:+e.target.value})}/><button aria-pressed={c.mute} onClick={()=>change(l.id,{mute:!c.mute})}>Mute {l.name}</button><button aria-pressed={c.solo} onClick={()=>change(l.id,{solo:!c.solo,mute:false})}>Solo {l.name}</button><button onClick={()=>change(l.id,{removed:!c.removed})}>{c.removed?'Restore':'Remove'} {l.name}</button></article>})}</>}
 <form onSubmit={e=>{e.preventDefault();void process('extract')}}><h2>Find another instrument</h2><p>Search the remaining background first. Useful targets replace that part of the background. Searching the original can recover missing content; its target and residual start muted as separate auditions.</p><label>Search in <select aria-label="Search in" value={inputSource} onChange={e=>setInputSource(e.target.value)}><option value="residual">Background / Other</option><option value="original">Original mix (audition)</option></select></label><input aria-label="Instrument description" placeholder="Saxophone, ambient synthesizer…" value={prompt} maxLength={200} onChange={e=>setPrompt(e.target.value)}/><button disabled={!!busy||!prompt.trim()}>Extract instrument</button></form></section>;
}
