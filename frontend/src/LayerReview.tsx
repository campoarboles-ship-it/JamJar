import {useEffect,useState} from 'react';
import {SharedAudition,type AuditionTrack} from './SharedAudition';

type Review={tracks:AuditionTrack[];revision:string;block?:string;review_id?:string;quality?:{accepted:boolean;reason:string};
 source_correlation?:number;other_correlations?:Record<string,number>};

export function LayerReview({soundId,run,instrument,onUpdate}:{
 soundId:string;run:string;instrument:string;onUpdate:(data:any)=>Promise<void>
}){
 const [candidate,setCandidate]=useState('target'),[result,setResult]=useState<Review|null>(null);
 const [name,setName]=useState(instrument),[confirmed,setConfirmed]=useState(false),[error,setError]=useState('');
 const [busy,setBusy]=useState(false),[version,setVersion]=useState(0);
 const endpoint=`/api/references/${soundId}/layer-review/${run}`;
 useEffect(()=>{
  const request=new AbortController();
  setResult(null);setError('');setConfirmed(false);
  fetch(endpoint+'?candidate='+candidate,{signal:request.signal}).then(async response=>{
   const value=await response.json();
   if(!response.ok)throw Error(value.detail);
   setResult(value);
  }).catch(e=>{if(!request.signal.aborted)setError(e.message||'The review is unavailable.')});
  return()=>request.abort();
 },[endpoint,candidate,version]);
 async function change(undo=false){
  setBusy(true);setError('');
  try{
   const response=await fetch(undo?endpoint.slice(0,-run.length)+result?.review_id:endpoint,{
    method:undo?'DELETE':'POST',headers:{'Content-Type':'application/json'},
    ...(undo?{}:{body:JSON.stringify({candidate,name,confirmed,revision:result?.revision})}),
   });
   const value=await response.json();
   if(!response.ok)throw Error(value.detail);
   await onUpdate(value);setVersion(v=>v+1);
  }catch(e){setError((e as Error).message)}
  finally{setBusy(false)}
 }
 return <section className="extraction-outcome">
  <h3>Review as layer</h3>
  <p>Switch between tracks at the same moment. The search input and returned residual may contain several instruments.</p>
  <label>Candidate <select value={candidate} onChange={e=>setCandidate(e.target.value)} disabled={busy}>
   <option value="target">Estimated target</option><option value="residual">Returned residual</option>
  </select></label>
  {!result&&!error&&<p role="status">Checking the candidate against the current layers…</p>}
  {result&&<>
   {result.quality?.reason&&<p>Original signal check · {result.quality.reason}</p>}
   <SharedAudition tracks={result.tracks}/>
   {result.block?<p role="status">{result.block}</p>:<>
    <p>This replaces the searched component with the candidate and its measured complement. The layer will be marked experimental and may contain bleed.</p>
    <label>Layer name <input value={name} maxLength={120} onChange={e=>setName(e.target.value)}/></label>{' '}
    <label><input type="checkbox" checked={confirmed} onChange={e=>setConfirmed(e.target.checked)}/> I listened and confirmed what this audio contains.</label>{' '}
    <button type="button" disabled={busy||!confirmed||!name.trim()} onClick={()=>void change()}>Accept experimental layer</button>
   </>}
   {result.review_id&&<button type="button" disabled={busy} onClick={()=>void change(true)}>Undo reviewed layer</button>}
  </>}
  {error&&<p role="alert">{error}</p>}
 </section>;
}
