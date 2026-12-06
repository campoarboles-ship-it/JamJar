import {useEffect,useRef,useState} from 'react';

type Source={id:string;title:string};
type Preview={source_url:string;audio_url:string;duration:number;settings:{prompt:string;model:string;strength:number}};
type Job=Partial<Preview>&{id:string;status:'queued'|'running'|'ready'|'failed'|'interrupted'|'discarded'|'saved';detail?:string;source_title?:string;instruments?:string[]};
const instruments=[['🎹','Piano'],['🎸','Guitar'],['🎷','Saxophone'],['🎺','Trumpet'],
 ['🎻','Strings'],['🥁','Drums'],['♫','Bass'],['∿','Synthesizer']];
const storageKey='jamjar.instrument-request';
const pending=(job:Job|null)=>job?.status==='queued'||job?.status==='running';
const stopOther=(event:React.SyntheticEvent<HTMLAudioElement>)=>{
 document.querySelectorAll('audio').forEach(audio=>{if(audio!==event.currentTarget)audio.pause()});
};
async function checked(response:Response){
 const data=await response.json();
 if(!response.ok)throw Error(typeof data.detail==='string'?data.detail:'The instrument request could not be completed.');
 return data;
}

export function AddInstrument<T extends Source>({sources,annotations,demoMode,onSave}:{sources:Source[];annotations:Record<string,string>;demoMode:boolean;onSave:(sound:T)=>void}){
 const [source,setSource]=useState(''),[selected,setSelected]=useState<string[]>([]),[other,setOther]=useState(false);
 const [names,setNames]=useState(''),[role,setRole]=useState(''),[consent,setConsent]=useState(false);
 const [job,setJob]=useState<Job|null>(null),[pilot,setPilot]=useState<Preview|null>(null);
 const [busy,setBusy]=useState(false),[error,setError]=useState('');
 const [level,setLevel]=useState(1),[muted,setMuted]=useState(false);
 const [history,setHistory]=useState<Job[]>([]),[notice,setNotice]=useState('');
 const submitting=useRef(false),selectionEdited=useRef(false);
 const [requestId,setRequestId]=useState(()=>demoMode?'':localStorage.getItem(storageKey)||'');
 const requested=[...selected,...(other?names.split(',').map(name=>name.trim()).filter(Boolean):[])];
 const active=busy||pending(job);
 const checking=!!requestId&&!job&&!error;
 const savedSource=sources.find(item=>item.id===source);
 const note=annotations[source]||'';
 function record(item:Job){
  setHistory(old=>[item,...old.filter(previous=>previous.id!==item.id)]);
 }
 useEffect(()=>{
  let live=true;
  fetch('/api/experiments/add-instrument').then(checked).then(item=>{if(live)setPilot(item)}).catch(()=>{});
  if(!demoMode)fetch('/api/add-instrument').then(checked).then((items:Job[])=>{
   if(live&&Array.isArray(items))setHistory(old=>[...old,...items.filter(item=>!old.some(previous=>previous.id===item.id))]);
  }).catch(()=>{});
  return()=>{live=false};
 },[demoMode]);
 useEffect(()=>{
  if(!source||!note||demoMode)return;
  let live=true;
  fetch(`/api/references/${source}/instrument-suggestions`,{method:'POST',headers:{'Content-Type':'application/json'},
   body:JSON.stringify({annotation:note.slice(0,10000)})}).then(checked).then((suggestions:string[])=>{
    if(!live||selectionEdited.current||submitting.current||!Array.isArray(suggestions))return;
    const presets=instruments.map(([,name])=>name).filter(name=>suggestions.includes(name.toLowerCase()));
    const custom=suggestions.filter(name=>!presets.some(preset=>preset.toLowerCase()===name));
    setSelected(presets);setNames(custom.join(', '));setOther(custom.length>0);setConsent(false);
   }).catch(()=>{});
  return()=>{live=false};
 },[source,note,demoMode]);
 useEffect(()=>{
  if(!requestId)return;
  let live=true,timer:number|undefined;
  async function refresh(){
   try{
    const response=await fetch('/api/add-instrument/'+requestId);
    if(!live)return;
    if(response.status===404){
     setError('This request could not be found. Check provider history before starting another.');
     return;
    }
    const next:Job=await checked(response);
    if(!live)return;
    record(next);setJob(next);setError('');
    if(pending(next))timer=window.setTimeout(refresh,1200);
   }catch{
    if(live){setError('Status is unavailable. JamJar will check again without resubmitting.');timer=window.setTimeout(refresh,3500)}
   }
  }
  const ping=()=>{window.clearTimeout(timer);void refresh()};
  timer=window.setTimeout(ping,1200);
  return()=>{live=false;window.clearTimeout(timer)};
 },[requestId]);
 function clear(){
  setRequestId('');localStorage.removeItem(storageKey);setJob(null);setError('');setConsent(false);setLevel(1);setMuted(false);
 }
 function open(item:Job){
  if(active||checking)return;
  localStorage.setItem(storageKey,item.id);
  setRequestId(item.id);setJob(item);setLevel(1);setMuted(false);setError('');setConsent(false);
 }
 async function submit(event:React.FormEvent){
  event.preventDefault();
  if(!savedSource||!consent||!requested.length||requested.length>8||demoMode||requestId||active||submitting.current)return;
  const id=crypto.randomUUID();
  submitting.current=true;
  setBusy(true);setError('');setNotice('');localStorage.setItem(storageKey,id);
  try{
   const response=await fetch('/api/add-instrument',{method:'POST',headers:{'Content-Type':'application/json'},
    body:JSON.stringify({id,source_id:source,instruments:requested,role,approve_upload_and_cost:true})});
   if(response.status>=400&&response.status<500){
    localStorage.removeItem(storageKey);
    await checked(response);
   }
   setRequestId(id);
   const next:Job=await checked(response);
   setJob(next);record(next);
  }catch(failure){
   if(localStorage.getItem(storageKey)===id)setRequestId(id);
   setError(failure instanceof Error?failure.message:'Submission could not be confirmed.');
  }finally{submitting.current=false;setBusy(false)}
 }
 async function finish(save:boolean){
  if(!job||busy)return;
  setBusy(true);setError('');
  try{
   const url='/api/add-instrument/'+job.id+(save?'/save':'');
   const result=await checked(await fetch(url,{method:save?'POST':'DELETE'}));
   record({...job,status:save?'saved':'discarded'});
   clear();
   if(save){onSave(result);setNotice('Saved as a separate Moodboard reference. You can start another request.')}
   else setNotice('Preview discarded. You can start another request.');
  }catch(failure){setError(failure instanceof Error?failure.message:'The preview could not be updated.')}
  finally{setBusy(false)}
 }
 return <section className="combine-workspace add-instrument">
  <h1>Add Instrument</h1>
  <p className="intro">Generate an experimental new mix. To isolate instruments already in the recording, use Find another instrument in Music Layers.</p>
  {demoMode&&<p role="status">Demo mode uses the archived example below.</p>}
  <form className="ingredient-form" onSubmit={submit}>
   <label className="stacked-field">Source soundtrack<select value={source} onChange={e=>{
    selectionEdited.current=false;setSelected([]);setNames('');setOther(false);setSource(e.target.value);setConsent(false);
   }} disabled={demoMode||!!requestId||active}>
    <option value="">{sources.length?'Choose a Moodboard reference':'Save a soundtrack to Moodboard first'}</option>
    {sources.map(s=><option key={s.id} value={s.id}>{s.title}</option>)}
   </select></label>
   <fieldset disabled={demoMode||!!requestId||active}>
    <legend>Instruments</legend>
    <div className="instrument-grid">{instruments.map(([icon,name])=><button key={name} type="button" className="instrument-tile" aria-pressed={selected.includes(name)} onClick={()=>{
     selectionEdited.current=true;setSelected(old=>old.includes(name)?old.filter(item=>item!==name):[...old,name]);setConsent(false)
    }}><span aria-hidden="true">{icon}</span>{name}</button>)}
    <button type="button" className="instrument-tile" aria-pressed={other} onClick={()=>{selectionEdited.current=true;setOther(v=>!v);setConsent(false)}}><span aria-hidden="true">＋</span>Other</button></div>
    {other&&<label className="stacked-field">Other instruments, separated by commas<input value={names} maxLength={350} onChange={e=>{setNames(e.target.value);setConsent(false)}} placeholder="Muted horn, vibraphone"/></label>}
    <label className="stacked-field">Role (optional)<input value={role} maxLength={300} onChange={e=>{setRole(e.target.value);setConsent(false)}} placeholder="Soft accompaniment with space for the melody"/></label>
    <p>One Stable Audio request uploads the selected soundtrack and uses up to 8 credits. All selected instruments go in one request. The preview is a transformed full mix and can change the original performance. Independent accompaniment is experimental and unavailable in this flow.</p>
    <label className="upload-consent"><input type="checkbox" checked={consent} onChange={e=>setConsent(e.target.checked)}/> I approve the audio upload and one generation.</label>
   </fieldset>
   <button disabled={!savedSource||!requested.length||requested.length>8||!consent||!!requestId||demoMode||active}>Generate transformed mix</button>
  </form>
  {(checking||pending(job))&&<p className="status-panel" role="status">{checking?'Checking your saved request…':job?.status==='queued'?'Generation queued…':'Generating your transformed mix…'}</p>}
  {error&&<p className="status-panel" role="alert">{error}</p>}
  {(job?.detail||notice)&&<p className="status-panel" role="status">{job?.detail||notice}</p>}
  {requestId&&!checking&&!active&&<button type="button" className="secondary" onClick={clear}>Start another request</button>}
  {job&&(job.status==='ready'||job.status==='saved')&&<article className="combination-preview">
   <h2>Transformed full mix</h2>
   <p>Compare the two mixes one at a time. Save the transformation as a separate reference.</p>
   <details><summary>Prompt and settings</summary><p>{job.settings?.prompt}</p><p>{job.settings?.model} · strength {job.settings?.strength} · {job.duration} s</p></details>
   <label>Original soundtrack{job.source_title&&` · ${job.source_title}`}<audio controls src={job.source_url} onPlay={stopOther}/></label>
   <label>Transformed preview<audio ref={audio=>{if(audio)audio.volume=level}} controls muted={muted} src={job.audio_url} onPlay={stopOther}/></label>
   <label>Preview level <input type="range" min="0" max="1" step=".01" value={level} onChange={e=>setLevel(+e.target.value)}/></label>
   <div className="preview-actions">
    <button type="button" className="secondary" onClick={()=>setMuted(m=>!m)}>{muted?'Unmute preview':'Mute preview'}</button>
    {job.status==='ready'&&<>
     <button type="button" disabled={busy} onClick={()=>void finish(true)}>Save separate mix to Moodboard</button>
     <button type="button" disabled={busy} className="secondary" onClick={()=>void finish(false)}>Discard preview</button>
    </>}
   </div>
  </article>}
  {history.length>0&&<details className="combination-preview"><summary>Request history</summary>
   <ul>{history.map(item=><li key={item.id}><button type="button" className="secondary" disabled={active||checking||item.id===requestId} onClick={()=>open(item)}>
    {(item.instruments||[]).join(', ')} · {item.source_title||'Soundtrack'} · {item.status}
   </button></li>)}</ul>
  </details>}
  {pilot&&<details className="combination-preview"><summary>Hear the archived piano experiment</summary>
   <p>A separately generated transformed mix using the jazz trio soundtrack.</p>
   <label>Original jazz reference<audio controls preload="none" src={pilot.source_url} onPlay={stopOther}/></label>
   <label>Archived transformed mix<audio controls preload="none" src={pilot.audio_url} onPlay={stopOther}/></label>
  </details>}
 </section>;
}
