import {useEffect,useRef,useState} from 'react';
import {Controls,LayerPlayer} from './LayerPlayer';
import {preparationLabel,requestPreparation} from './preparation';
import {AppliedRecipe} from './AppliedRecipe';
type Layer={id:string;name:string;audio_url:string;peaks:number[];silent:boolean;custom:boolean;residual:boolean;audition?:boolean;visible?:boolean;usable?:boolean;status?:string;review_id?:string;manual_review?:{kind:string;provider_request?:string;sam_run?:string;candidate?:string;method?:string;replaced_names?:string[];original_decision?:{reason?:string}}};
type Attempt={instrument:string;status:string;run?:string;input_asset?:string;input_url?:string;source_label?:string;
 cached?:boolean;reason?:string;quality?:{reason:string;failure_code?:string};model?:string};
type Result={layers:Layer[];revision?:string;analysis?:{attempts:Attempt[];manual_attempts?:Attempt[]};extraction?:Attempt;cached?:boolean;search_additions?:string[]};
const emptyTarget=(attempt:Attempt)=>attempt.status==='rejected'&&(attempt.quality?.failure_code==='empty_target'||attempt.quality?.reason==='Negligible target energy');
const emptyTargetMessage='SAM did not extract the requested instrument; it remains in the background';
export function MusicLayers({sound,annotation}:{sound:{id:string;title:string;description:string;lineage?:any};annotation:string}){
 const [layers,setLayers]=useState<Layer[]>([]),[controls,setControls]=useState<Record<string,Controls>>(()=>{try{return JSON.parse(localStorage.getItem('jamjar.layers.'+sound.id)||'{}')}catch{return {}}});
 const [busy,setBusy]=useState(''),[error,setError]=useState(''),[prompt,setPrompt]=useState(''),[all,setAll]=useState(false),[time,setTime]=useState(0),[playing,setPlaying]=useState(false);
 const [added,setAdded]=useState<string[]>([]),[naming,setNaming]=useState<{id:string;value:string}|null>(null);
 const [attempts,setAttempts]=useState<Attempt[]>([]);
 const [inputSource,setInputSource]=useState('residual'),[notice,setNotice]=useState(''),[retry,setRetry]=useState(0);
 const engine=useRef<LayerPlayer|null>(null),mounted=useRef(true);
 const controlsRef=useRef(controls);
 controlsRef.current=controls;
 const revision=useRef<string|undefined>(undefined),deferred=useRef<Result|null>(null);
 const defaults=(l:Layer):Controls=>({volume:1,mute:!!l.audition,solo:false,removed:false});
 const install=async(data:Result,immediate=false)=>{
   setAdded(data.search_additions||[]);
   if(data.analysis)setAttempts([...data.analysis.attempts,...(data.analysis.manual_attempts||[])]);
   if(!mounted.current||data.revision&&data.revision===revision.current)return;
   const player=engine.current!;
   if(player.playing&&!immediate){deferred.current=data;return}
   const resume=player.playing,position=player.position();
   if(resume)player.pause();
   deferred.current=null;
   const playable=data.layers.filter(l=>l.audio_url&&l.status!=='rejected'&&!l.audition);
   await player.load(playable);if(!mounted.current)return;setLayers(data.layers);revision.current=data.revision;
   const next=Object.fromEntries(playable.map(l=>[l.id,controlsRef.current[l.id]||defaults(l)]));
   setControls(next);
   if(resume){await player.seek(Math.min(position,player.duration),next);await player.play(next)}

 };
 useEffect(()=>{engine.current=new LayerPlayer();let live=true;mounted.current=true;revision.current=undefined;deferred.current=null;
   const stopForPreview=(event:Event)=>{
    engine.current?.pause();setPlaying(false);
    document.querySelectorAll('audio').forEach(audio=>{if(audio!==event.target)audio.pause()});
   };
   document.addEventListener('play',stopForPreview,true);
   document.addEventListener('jamjar:audition',stopForPreview);
   const analyze=async()=>{
    setBusy('Finding the layers in your sound…');setError('');
    try{
     let job=await requestPreparation(sound.id,annotation,retry>0);
     while(live){
      const response=await fetch(`/api/references/${sound.id}/layers?show_all=true`);
      if(!response.ok)throw Error();const data:Result=await response.json();if(!live)return;
      if(data.layers.length)await install(data);
      if(job.status==='failed'||job.status==='cancelled'){setError(preparationLabel(job));break}
      if(job.status==='completed')break;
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
   return()=>{live=false;mounted.current=false;clearInterval(timer);document.removeEventListener('play',stopForPreview,true);document.removeEventListener('jamjar:audition',stopForPreview);engine.current?.close()};
 },[sound.id,retry]);
 useEffect(()=>{engine.current?.update(controls);try{localStorage.setItem('jamjar.layers.'+sound.id,JSON.stringify(controls))}catch{}},[controls,sound.id]);
 const change=(id:string,patch:Partial<Controls>)=>setControls(c=>({...c,[id]:{...c[id],...patch}}));
 async function extract(){
  if(busy)return;
  setBusy(`Looking for ${prompt}…`);setError('');setNotice('');
  try{
   const layerId=inputSource.startsWith('stem:')?inputSource.slice(5):undefined;
   const response=await fetch(`/api/references/${sound.id}/extract`,{method:'POST',headers:{'Content-Type':'application/json'},
    body:JSON.stringify({prompt,input_source:layerId?'stem':inputSource,layer_id:layerId})});
   const data:Result&{detail?:string}=await response.json();
   if(!response.ok)throw Error(data.detail);
   if(!mounted.current)return;
   await install(data);
   const attempt=data.extraction;
   if(attempt){
    setAttempts(old=>[...old.filter(item=>item.run!==attempt.run||!attempt.run),attempt]);
    if(attempt.status==='audition')setNotice(data.cached?'Reopened a cached audition.':'An audition is ready.');
    else if(attempt.status==='accepted')setNotice(data.cached?'Reused a cached layer.':'A layer is ready to review.');
   }else if(data.cached)setNotice('This layer is already available.');
  }catch(error){if(mounted.current)setError(error instanceof Error&&error.message?error.message:"JamJar couldn't process this sound. Your original is safe.")}
  finally{if(mounted.current)setBusy('')}
 }
 async function undoInstrument(id:string){
  setBusy('Restoring the previous arrangement…');setError('');
  try{
   const response=await fetch(`/api/references/${sound.id}/layer-review/${id}`,{method:'DELETE'});
   const value=await response.json();
   if(!response.ok)throw Error(value.detail);
   await install(value,true);
  }catch(e){setError((e as Error).message)}
  finally{setBusy('')}
 }
 const outcomes=attempts.filter(a=>a.status!=='running');
 const last=outcomes.at(-1);
 async function addSearchAudio(run:string,choice:string){
  setBusy('Adding search audio…');setError('');setNotice('');
  try{
   const response=await fetch(`/api/references/${sound.id}/search-audio/${run}/${choice}`,{method:'POST'});
   const data=await response.json();
   if(!response.ok)throw Error(data.detail);
   await install(data,true);setNotice('Added to Music Layers');
  }catch(e){setError((e as Error).message)}
  finally{setBusy('')}
 }
 async function rename(){
  if(!naming?.value.trim())return;
  setBusy('Saving the layer name…');setError('');
  try{
   const response=await fetch(`/api/references/${sound.id}/layer-name/${naming.id}`,{method:'PATCH',
    headers:{'Content-Type':'application/json'},body:JSON.stringify({name:naming.value})});
   const data=await response.json();if(!response.ok)throw Error(data.detail);
   await install(data,true);setNaming(null);
  }catch(e){setError((e as Error).message)}
  finally{setBusy('')}
 }
 return <section className="layers-workspace"><div className="eyebrow">MUSIC LAYERS</div><h1>{sound.title}</h1><p className="intro">{sound.description}</p><p>{annotation}</p><label>Original sound<audio controls src={`/api/sounds/${sound.id}/audio`} onPlay={()=>{engine.current?.pause();setPlaying(false)}}/></label>
 {busy&&<p className="status-panel" role="status">{busy}</p>}{error&&<p className="status-panel" role="alert">{error} <button disabled={!!busy} onClick={()=>setRetry(v=>v+1)}>Retry analysis</button></p>}
 <p>Instrument names are extraction estimates, not confirmed detections. Listen for bleed before keeping a layer.</p>
 {sound.lineage?.components&&<AppliedRecipe result={sound.lineage} label="Recorded combination recipe"/>}
 {notice&&<p role="status">{notice}</p>}
 {!!layers.length&&<><div className="layer-transport"><button onClick={async()=>{try{if(engine.current!.playing){engine.current!.pause();setPlaying(false)}else{document.querySelectorAll('audio').forEach(a=>a.pause());await engine.current!.play(controls);setPlaying(true)}}catch{setError('Could not start layer playback.')}}}>{playing?'Pause layers':'Play layers'}</button><input aria-label="Layer playback position" type="range" min="0" max={engine.current?.duration||15} step=".05" value={time} onChange={e=>{void engine.current?.seek(+e.target.value,controls);setTime(+e.target.value)}}/><span>{time.toFixed(1)}s</span><button onClick={()=>setControls(Object.fromEntries(layers.filter(l=>l.audio_url&&l.status!=='rejected'&&!l.audition).map(l=>[l.id,defaults(l)])))}>Reset mix</button></div>
 <label><input type="checkbox" checked={all} onChange={e=>setAll(e.target.checked)}/> Show all layers (including quiet stems)</label>
 {layers.filter(l=>all||l.visible!==false).map(l=>{const c=controls[l.id];if(!c||l.status==='rejected')return <article key={l.id} className="layer-row"><strong>{l.name} · {l.status}</strong>{l.audio_url&&<audio controls preload="none" src={l.audio_url}/>}</article>;return <article className="layer-row" key={l.id}><strong>♫ {l.name} <small>{l.manual_review?.candidate==='residual'?'Mixed background audio':l.manual_review?'Experimental · may contain bleed':l.status}</small></strong><div className="wave" aria-hidden="true">{l.peaks.map((v,i)=><i key={i} style={{height:Math.max(3,v*35)}}/>)}</div><input aria-label={`${l.name} volume`} type="range" min="0" max="1.5" step=".01" value={c.volume} disabled={c.removed} onChange={e=>change(l.id,{volume:+e.target.value})}/><button aria-pressed={c.mute} onClick={()=>change(l.id,{mute:!c.mute})}>Mute {l.name}</button><button aria-pressed={c.solo} onClick={()=>change(l.id,{solo:!c.solo,mute:false})}>Solo {l.name}</button><button onClick={()=>change(l.id,{removed:!c.removed})}>{c.removed?'Restore':'Remove'} {l.name}</button>{l.manual_review&&l.review_id&&<button disabled={!!busy} onClick={()=>void undoInstrument(l.review_id!)}>{l.manual_review.provider_request?'Undo added instrument':'Restore previous arrangement'}</button>}
 <button type="button" onClick={()=>setNaming({id:l.id,value:l.name})}>Rename</button>
 {naming?.id===l.id&&<div className="layer-name"><label>Layer name <input value={naming.value} maxLength={120} onChange={e=>setNaming({...naming,value:e.target.value})}/></label> <button disabled={!!busy||!naming.value.trim()} onClick={()=>void rename()}>Save name</button></div>}
 {l.manual_review?.replaced_names&&<details className="layer-warning"><summary>Search audio details</summary><p>Replaces {l.manual_review.replaced_names.join(', ')||'the related source'} in this arrangement. The file may contain several instruments.</p>{l.manual_review.original_decision?.reason&&<p>Original signal check · {l.manual_review.original_decision.reason}</p>}</details>}
</article>})}</>}
 <form onSubmit={e=>{e.preventDefault();void extract()}}><h2>Find another instrument</h2><p>Start with Background / Other. Searches of the original or a dedicated layer are available as separate auditions.</p>
 <div className="search-fields"><label>Search in <select aria-label="Search in" value={inputSource} onChange={e=>setInputSource(e.target.value)}>
 <option value="residual">Background / Other</option><option value="original">Original mix (audition)</option>
 {layers.filter(l=>l.usable&&!l.custom&&!l.residual).map(l=><option key={l.id} value={'stem:'+l.id}>{l.name} (audition)</option>)}
 </select></label><input aria-label="Instrument description" placeholder="Saxophone, ambient synthesizer…" value={prompt} maxLength={200} onChange={e=>setPrompt(e.target.value)}/><button disabled={!!busy||!prompt.trim()}>Extract instrument</button></div></form>
 {last&&<div className="extraction-outcome"><p role="status">{emptyTarget(last)?emptyTargetMessage:last.status==='rejected'?`We couldn’t isolate ${last.instrument} cleanly.`:last.status==='failed'?`The ${last.instrument} search could not finish.`:last.status==='accepted'?`A ${last.instrument} layer is ready to audition.`:`Audition ${last.instrument} separately.`}</p>
 <details><summary>Search details and audio</summary>
 {outcomes.map((attempt,index)=><div className="attempt-review" key={`${attempt.run||attempt.instrument}-${index}`}>
 <strong>{attempt.instrument} · {attempt.source_label||'Background / Other'}</strong>
 <p>{attempt.cached===true?'Cached result':attempt.cached===false?'Fresh search':'Recorded search'}{attempt.model&&` · SAM ${attempt.model}`} · {attempt.quality?.reason||attempt.reason||attempt.status}</p>
 {attempt!==last&&emptyTarget(attempt)&&<p>{emptyTargetMessage}</p>}
 {attempt.run&&[['input','Search input'],['target','Estimated target'],['residual','Remaining audio']].map(([choice,label])=>{
  const saved=added.includes(attempt.run+'/'+choice);
  const unavailable=choice==='target'&&emptyTarget(attempt);
  return <div className="search-audio-row" key={choice}>
   <label>{label}{choice==='residual'&&<small className="search-audio-type"> · Mixed background audio</small>}<audio controls preload="metadata" src={`/api/references/${sound.id}/search-audio/${attempt.run}/${choice}`}/></label>
   <button type="button" disabled={!!busy||saved||unavailable} onClick={()=>void addSearchAudio(attempt.run!,choice)}>{unavailable?'Target too quiet to add':saved?'Added to Music Layers':'Add to Music Layers'}</button>
  </div>;
 })}
 {attempt.source_label!=='Original mix'&&<button type="button" onClick={()=>{setInputSource('original');setPrompt(attempt.instrument)}}>Search original for {attempt.instrument}</button>}
 </div>)}
 </details></div>}</section>;
}
