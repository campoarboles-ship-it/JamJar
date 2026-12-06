import {useEffect,useRef,useState} from 'react';
import {SharedAudition,type AuditionRender} from './SharedAudition';

type Source={id:string;title:string;duration?:number;lineage?:{operation?:string}};
type Preview={source_url:string;audio_url:string;duration:number;settings:{prompt:string;model:string;strength?:number;duration?:number;}};
type Timing={duration:number;onset_seconds:number|null;last_activity_seconds:number|null};
type Alignment={source:Timing;candidate:Timing;suggested_offset:number|null;fit?:{minimum_candidate_end:number}};
type Job=Partial<Preview>&{id:string;status:'queued'|'running'|'ready'|'failed'|'interrupted'|'discarded'|'saved';detail?:string;source_title?:string;voice_source?:boolean;instruments?:string[];kind?:string;output_kind?:string;transformed_url?:string;candidate_url?:string;provider_mode?:string;source_audio_uploaded?:boolean;provider_request_id?:string;source_sha256?:string;source_id?:string;candidate_check?:{block?:string}};
const instruments=[['🎹','Piano'],['🎸','Guitar'],['🎷','Saxophone'],['🎺','Trumpet'],
 ['🎻','Strings'],['🥁','Drums'],['♫','Bass'],['∿','Synthesizer']];
const storageKey='jamjar.instrument-request';
const formatOnset=(track:Timing)=>track.onset_seconds===null?'unclear':track.onset_seconds.toFixed(2)+' s';
const supported=(job:Job)=>job.kind==='independent_candidate'||job.kind==='source_conditioned';
const independent=(job:Job)=>job.kind==='independent_candidate'||job.output_kind==='instrument_candidate';
const pending=(job:Job|null)=>job?.status==='queued'||job?.status==='running';
const stopOther=(event:React.SyntheticEvent<HTMLAudioElement>)=>{
 document.querySelectorAll('audio').forEach(audio=>{if(audio!==event.currentTarget)audio.pause()});
};
async function checked(response:Response){
 const data=await response.json();
 if(!response.ok)throw Error(typeof data.detail==='string'?data.detail:'The instrument request could not be completed.');
 return data;
}

export function AddInstrument({sources,annotations,demoMode,onSave}:{sources:Source[];annotations:Record<string,string>;demoMode:boolean;onSave:(sound:any)=>void}){
 const [source,setSource]=useState(''),[selected,setSelected]=useState<string[]>([]),[other,setOther]=useState(false);
 const [names,setNames]=useState(''),[role,setRole]=useState(''),[consent,setConsent]=useState(false);
 const [job,setJob]=useState<Job|null>(null);
 const [busy,setBusy]=useState(false),[error,setError]=useState('');
 const [confirmed,setConfirmed]=useState(false),[offset,setOffset]=useState(0);
 const [alignment,setAlignment]=useState<Alignment|null>(null);
 const [rendered,setRendered]=useState<Blob|null>(null),[renderUrl,setRenderUrl]=useState('');
 const [history,setHistory]=useState<Job[]>([]),[notice,setNotice]=useState('');
 const submitting=useRef(false),selectionEdited=useRef(false);
 const [requestId,setRequestId]=useState(()=>demoMode?'':localStorage.getItem(storageKey)||'');
 const requested=[...selected,...(other?names.split(',').map(name=>name.trim()).filter(Boolean):[])];
 const active=busy||pending(job);
 const checking=!!requestId&&!job&&!error;
 const savedSource=sources.find(item=>item.id===source);
 const note=annotations[source]||'';
 const candidateEnd=alignment?.candidate?.last_activity_seconds;
 const endingGap=alignment?.source?.last_activity_seconds!=null&&candidateEnd!=null
  ?Math.max(0,alignment.source.last_activity_seconds-candidateEnd-offset):null;
 const partial=alignment?.fit&&candidateEnd!=null
  &&Math.round((candidateEnd+offset)*1000)/1000<alignment.fit.minimum_candidate_end;
 function record(item:Job){
  setHistory(old=>[item,...old.filter(previous=>previous.id!==item.id)]);
 }
 useEffect(()=>{
  let live=true;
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
    if(!supported(next)&&!pending(next)){
     clear();setNotice('This archived request remains in the library. Choose a source for a new instrument candidate.');
     return;
    }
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
 const previewId=job&&supported(job)&&job.audio_url?job.id:null;
 const canMix=!!job&&independent(job)&&!job.candidate_check?.block;
 const conditioned=job?.kind==='source_conditioned';
 useEffect(()=>{
  setAlignment(null);setRendered(null);
  if(!previewId||!canMix)return;
  let live=true;
  fetch('/api/add-instrument/'+previewId+'/alignment').then(checked).then(value=>{if(live)setAlignment(value)}).catch(()=>{});
  return()=>{live=false};
 },[previewId,canMix]);
 useEffect(()=>{
  if(!rendered){setRenderUrl('');return;}
  const url=URL.createObjectURL(rendered);setRenderUrl(url);
  return()=>URL.revokeObjectURL(url);
 },[rendered]);
 function updateOffset(value:number){
  setOffset(value);setRendered(null);setConfirmed(false);
 }
 function clear(){
  setRequestId('');localStorage.removeItem(storageKey);setJob(null);setError('');setConsent(false);setConfirmed(false);setOffset(0);
 }
 function open(item:Job){
  if(active||checking)return;
  localStorage.setItem(storageKey,item.id);
  setRequestId(item.id);setJob(item);setConfirmed(false);setOffset(0);setError('');setConsent(false);
 }
 async function submit(event:React.FormEvent){
  event.preventDefault();
  if(!savedSource||!consent||!requested.length||requested.length>8||demoMode||requestId||active||submitting.current)return;
  const id=crypto.randomUUID();
  submitting.current=true;
  setBusy(true);setError('');setNotice('');localStorage.setItem(storageKey,id);
  try{
   const response=await fetch('/api/add-instrument',{method:'POST',headers:{'Content-Type':'application/json'},
    body:JSON.stringify({id,source_id:source,instruments:requested,role,mode:'source_conditioned',approve_upload_and_cost:true})});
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
 async function saveSoundtrack(){
  if(!job||busy)return;
  setBusy(true);setError('');
  try{
   const sound=await checked(await fetch('/api/add-instrument/'+job.id+'/save',{method:'POST'}));
   record({...job,status:'saved'});setJob({...job,status:'saved'});onSave(sound);
  }catch(failure){setError(failure instanceof Error?failure.message:'Could not save the soundtrack.')}
  finally{setBusy(false)}
 }
 async function discard(){
  if(!job||busy)return;
  setBusy(true);setError('');
  try{
   await checked(await fetch('/api/add-instrument/'+job.id,{method:'DELETE'}));
   record({...job,status:'discarded'});clear();
   setNotice('Preview discarded. You can start another request.');
  }catch(failure){setError(failure instanceof Error?failure.message:'The preview could not be discarded.')}
  finally{setBusy(false)}
 }
 async function renderAudition(settings:AuditionRender){
  if(!previewId)return;
  setRendered(null);setError('');
  try{
   const response=await fetch('/api/add-instrument/'+previewId+'/render-audition',
    {method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(settings)});
   if(!response.ok)await checked(response);
   setRendered(await response.blob());
  }catch(failure){setError(failure instanceof Error?failure.message:'The audition could not be rendered.')}
 }
 async function accept(){
  if(!job||busy||!confirmed)return;
  setBusy(true);setError('');
  try{
   await checked(await fetch('/api/add-instrument/'+job.id+'/accept',{method:'POST',headers:{'Content-Type':'application/json'},
    body:JSON.stringify({confirmed,offset,allow_partial:!!partial})}));
   record({...job,status:'saved'});clear();setNotice(partial?'Partial instrument layer saved.':'Experimental instrument layer saved. Open Music Layers or Combine to use it.');
  }catch(e){setError((e as Error).message)}
  finally{setBusy(false)}
 }
 return <section className="combine-workspace add-instrument">
  <h1>Add Instrument</h1>
  <p className="intro">Choose a source and ask Stability to add an instrument to the original audio.</p>
  {demoMode&&<p role="status">Instrument generation is available in the live workspace.</p>}
  {!previewId&&<form className="ingredient-form" onSubmit={submit}>
   <div className="instrument-source"><label className="stacked-field">Source soundtrack or voice note<select value={source} onChange={e=>{
    selectionEdited.current=false;setSelected([]);setNames('');setOther(false);setSource(e.target.value);setConsent(false);
   }} disabled={demoMode||!!requestId||active}>
    <option value="">{sources.length?'Choose a Moodboard reference':'Save a soundtrack to Moodboard first'}</option>
    {sources.map(s=><option key={s.id} value={s.id}>{s.title} · {s.lineage?.operation==='recording'&&s.title!=='Voice note'?'Voice note':s.id.slice(-6)}{s.duration?` · ${s.duration.toFixed(1)} s`:''}</option>)}
   </select></label>
   {savedSource&&!previewId&&<audio aria-label="Selected soundtrack preview" src={'/api/sounds/'+savedSource.id+'/audio'} controls preload="metadata" onPlay={stopOther}/>}
   </div>
   <fieldset disabled={demoMode||!!requestId||active}>
    <legend>Instruments</legend>
    <div className="instrument-grid">{instruments.map(([icon,name])=><button key={name} type="button" className="instrument-tile" aria-pressed={selected.includes(name)} onClick={()=>{
     selectionEdited.current=true;setSelected(old=>old.includes(name)?old.filter(item=>item!==name):[...old,name]);setConsent(false)
    }}><span aria-hidden="true">{icon}</span>{name}</button>)}
    <button type="button" className="instrument-tile" aria-pressed={other} onClick={()=>{selectionEdited.current=true;setOther(v=>!v);setConsent(false)}}><span aria-hidden="true">＋</span>Other</button></div>
    {other&&<label className="stacked-field">Other instruments, separated by commas<input value={names} maxLength={350} onChange={e=>{setNames(e.target.value);setConsent(false)}} placeholder="Muted horn, vibraphone"/></label>}
    <label className="stacked-field">Role (optional)<input value={role} maxLength={300} onChange={e=>{setRole(e.target.value);setConsent(false)}} placeholder="Soft accompaniment with space for the melody"/></label>
    <p>JamJar sends this exact original audio file and asks Stability AI for a complete mix with your new instrument clearly audible. Listen before saving: generation may still miss the instrument. A separate layer is available only if extraction succeeds. Up to 8 credits ($0.08).</p>
    <label className="upload-consent"><input type="checkbox" checked={consent} onChange={e=>setConsent(e.target.checked)}/> I approve uploading this source audio and one audio-to-audio generation.</label>
   </fieldset>
   <button disabled={!savedSource||!requested.length||requested.length>8||!consent||!!requestId||demoMode||active}>Generate mix with instrument</button>
  </form>}
  {(checking||pending(job))&&<p className="status-panel" role="status">{checking?'Checking your saved request…':job?.status==='queued'?'Generation queued…':'Generating an instrument candidate…'}</p>}
  {error&&<p className="status-panel" role="alert">{error}</p>}
  {(job?.detail||notice)&&<p className="status-panel" role="status">{job?.detail||notice}</p>}
  {requestId&&!checking&&!active&&<button type="button" className="secondary" onClick={clear}>Start another request</button>}
  {job&&supported(job)&&job.audio_url&&job.source_url&&(job.status==='ready'||job.status==='saved')&&<article className="combination-preview">
   <div className="candidate-header"><h2>{independent(job)?'Experimental instrument candidate':'Generated full mix'}</h2><span>{job.status==='saved'?(independent(job)?'Saved to Music Layers':'Saved soundtrack'):partial?'Partial accompaniment':independent(job)?'Ready to audition':'Check for the new instrument'}</span></div>
   <p>{independent(job)?'Audition each part, then both together. Check the requested instrument, source bleed, phrase changes and the ending.':'Compare the source and generated mix. Save only if you can hear the requested new instrument; a separate layer may still require extraction in Music Layers.'}</p>
   {job.candidate_check?.block&&<p role="status">{job.candidate_check.block}</p>}
   <p className="audition-source-name">{job.source_title} · {(job.instruments||[]).join(', ')}</p>
   <SharedAudition key={job.id} mixable={canMix} offset={offset} onOffset={updateOffset} render={renderAudition} tracks={[
    {id:'source',label:job.voice_source?'Source voice note':'Source soundtrack',audio_url:job.source_url,duration:alignment?.source.duration},
    {id:'candidate',label:independent(job)?'Instrument candidate':'Generated full mix',audio_url:job.audio_url,duration:alignment?.candidate.duration||job.duration},
    ...(!independent(job)&&job.candidate_url?[{id:'rejected',label:'Rejected extraction · comparison only',audio_url:job.candidate_url}]:[]),
   ]}/>
   {alignment&&<div className="audition-timing-note">
    <p>First sustained activity: source {formatOnset(alignment.source)} · candidate {formatOnset(alignment.candidate)}. Check that the phrases and ending fit.</p>
    {alignment.source.last_activity_seconds!==null&&alignment.candidate.last_activity_seconds!==null&&Math.abs(alignment.source.last_activity_seconds-alignment.candidate.last_activity_seconds)>1&&<p>Last sustained activity: source {alignment.source.last_activity_seconds.toFixed(2)} s · candidate {alignment.candidate.last_activity_seconds.toFixed(2)} s.</p>}
    {partial&&endingGap!==null&&<p role="status">The candidate falls quiet {endingGap.toFixed(2)} seconds before the source ending. {conditioned?'It cannot be accepted as a matched instrument.':'Save it as a partial layer if this section works for you.'}</p>}
    {alignment.suggested_offset!==null&&<button type="button" className="secondary" onClick={()=>updateOffset(alignment.suggested_offset!)}>
     Try onset offset {alignment.suggested_offset>0?'+':''}{alignment.suggested_offset.toFixed(2)} s
    </button>}
   </div>}
   {renderUrl&&<label className="stacked-field">Rendered audition snapshot<audio controls src={renderUrl} onPlay={stopOther}/></label>}
   <details><summary>Source guidance and prompt</summary><p>{job.settings?.prompt}</p>{conditioned&&<p>Source: {job.source_id} · SHA-256: {job.source_sha256}<br/>Provider duration: {job.settings?.duration} s · Strength: {job.settings?.strength}. Excess extracted tail is cropped to the source timeline; short results are rejected.</p>}</details>
   {job.transformed_url&&independent(job)&&<details><summary>Provider full mix · comparison only</summary><audio controls src={job.transformed_url} onPlay={stopOther}/></details>}
   {conditioned&&<p>Request mode: {job.provider_mode} · Source upload: {job.source_audio_uploaded?'accepted by provider':'not confirmed'} · Provider ID: {job.provider_request_id||'not returned'}</p>}
   {conditioned&&<button type="button" disabled={busy} onClick={()=>void saveSoundtrack()}>Save full mix to Moodboard</button>}
   {job.status==='ready'&&<>
    <label><input type="checkbox" disabled={!canMix||(conditioned&&!!partial)} checked={confirmed} onChange={e=>setConfirmed(e.target.checked)}/> {partial?'I listened and want to keep this shorter section as a partial layer.':'I heard the requested instrument, no substantial source duplication, matching attacks and phrase changes, and full ending coverage; Play, Unmask and seek stayed synchronized.'}</label>
    <div className="preview-actions">
     <button type="button" disabled={busy||!confirmed||!canMix||(conditioned&&!!partial)} onClick={()=>void accept()}>{partial?'Save as partial layer':'Accept as experimental instrument layer'}</button>
     <button type="button" disabled={busy} className="secondary" onClick={()=>void discard()}>Discard preview</button>
    </div>
   </>}
  </article>}
  {history.some(supported)&&<details className="combination-preview"><summary>Request history</summary>
   <ul>{history.filter(supported).map(item=><li key={item.id}><button type="button" className="secondary" disabled={active||checking||item.id===requestId} onClick={()=>open(item)}>
    {(item.instruments||[]).join(', ')} · {item.source_title||'Soundtrack'} · {item.status}
   </button></li>)}</ul>
  </details>}
 </section>;
}
