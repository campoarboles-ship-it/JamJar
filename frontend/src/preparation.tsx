import {useEffect,useState} from 'react';

export type Preparation = {status:'idle'|'queued'|'running'|'completed'|'failed'|'cancelled';stage?:'basic'|'additional';candidate?:string;detail?:string};
export function preparationLabel(job:Preparation){
 if(job.stage==='additional')return job.candidate?`Looking for ${job.candidate}…`:'Looking for additional instruments…';
 const labels={idle:'Layers not prepared',queued:'Layers queued',running:'Preparing basic layers…',completed:'Layers ready',failed:'Layer preparation failed',cancelled:'Layer preparation cancelled'};
 return job.detail||labels[job.status];
}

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
 return <p className="provenance"><span role="status">{preparationLabel(job)}</span>{(job.status==='failed'||job.status==='idle'||job.status==='cancelled')&&
  <> <button onClick={()=>void requestPreparation(id,annotation,true).then(setJob).catch(()=>setJob({status:'failed'}))}>{job.status==='failed'?'Retry layers':'Prepare layers'}</button></>}
  {job.status==='queued'&&<> <button onClick={()=>void fetch(`/api/references/${id}/preparation`,{method:'DELETE'}).then(async response=>{
   if(response.ok)setJob(await response.json());
  }).catch(()=>{})}>Cancel queued preparation</button></>}</p>;
}
