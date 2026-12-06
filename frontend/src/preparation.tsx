import {useEffect,useState} from 'react';

export type Preparation = {status:'idle'|'queued'|'running'|'completed'|'failed';detail?:string};

export async function requestPreparation(id:string,annotation:string,retry=false):Promise<Preparation> {
 const response=await fetch(`/api/references/${id}/preparation?retry=${retry}`,{
  method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({annotation:annotation.slice(0,10000)}),
 });
 if(!response.ok)throw new Error('Layer preparation could not be requested.');
 return response.json();
}

export function PreparationStatus({id,annotation}:{id:string;annotation:string}) {
 const [job,setJob]=useState<Preparation>({status:'idle'});
 useEffect(()=>{
  let active=true;
  async function refresh(){
   try {
    const response=await fetch(`/api/references/${id}/preparation`);
    if(!response.ok)throw new Error();
    const next=await response.json();
    if(active)setJob(next);
   } catch {if(active)setJob({status:'failed',detail:'Layer status is unavailable.'})}
  }
  void refresh();const timer=setInterval(refresh,1800);
  return()=>{active=false;clearInterval(timer)};
 },[id]);
 const labels={idle:'Layers not prepared',queued:'Layers queued',running:'Preparing layers…',completed:'Layers ready',failed:'Layer preparation failed'};
 return <p className="provenance"><span role="status">{job.detail||labels[job.status]}</span>{(job.status==='failed'||job.status==='idle')&&
  <> <button onClick={()=>void requestPreparation(id,annotation,true).then(setJob).catch(()=>setJob({status:'failed'}))}>{job.status==='failed'?'Retry layers':'Prepare layers'}</button></>}</p>;
}
