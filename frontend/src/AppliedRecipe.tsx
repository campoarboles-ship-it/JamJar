export function excerptLabel(result:any) {
 const repeated=result.components?.some((part:any)=>part.loop_count>0);
 const desync=result.components?.some((part:any)=>part.desync||part.delay_seconds);
 const label=result.excerpt_type||(repeated?(desync?'repeated_desync':'repeated'):'trimmed');
 return ({natural:'Natural common excerpt',trimmed:'Trimmed excerpt',
          repeated:'Repeated region',repeated_desync:'Repeated region with desynchronized layers'} as Record<string,string>)[label];
}

export function AppliedRecipe({result,label='Applied recipe'}:{result:any;label?:string}) {
 const seconds=result.duration??result.render?.duration;
 const target=result.duration_target??result.render?.duration_target??seconds;
 const compatibility=result.compatibility;
 const timing=result.timing_anchor??result.render?.timing_anchor;
 const harmony=result.harmonic_anchor??result.render?.harmonic_anchor;
 const leaderName=(id?:string)=>id?(
  result.components.find((p:any)=>p.sound_id===id)?.parent_title??'Reference'
 )+' · '+id.slice(-6):'Automatic';
 return <details><summary>{label}</summary>
  <p>{excerptLabel({...result,excerpt_type:result.excerpt_type??result.render?.excerpt_type})} · {seconds?.toFixed(2)} s of {target?.toFixed(2)} s target</p>
  <p>Timing leader {leaderName(timing)}. Harmony leader {leaderName(harmony)}. Final mix gain ×{(result.mix_gain??result.render?.mix_gain??1).toFixed(2)}.</p>
  <p>Region starts {result.region_start??result.render?.region_start??0} s after alignment.</p>
  {result.components.map((part:any)=>{
   const analysis=part.analysis;
   const original=compatibility?.layers?.find((item:any)=>item.source===part.sound_id)?.estimated;
   const bpm=original?.bpm??analysis?.bpm;
   return <div className="applied-part" key={part.sound_id+':'+part.layer_id}>
    <strong>{part.name} · {part.parent_title} · {part.sound_id.slice(-6)}</strong>
    {analysis&&<p>{bpm>0?`${bpm.toFixed(1)} BPM (${(original??analysis).beat==null?'beat sequence unavailable':'estimated, downbeat unverified'})`:'BPM unavailable'}{analysis.bpm!==bpm&&` · used ${analysis.bpm.toFixed(1)} BPM`} · {analysis.key_label} ({analysis.user_corrected?'corrected by you':analysis.key_confidence>=.7?'tentative':'low confidence'}).</p>}
    <p>Speed ×{part.tempo_ratio.toFixed(3)} · pitch {part.semitones} semitones · crop {part.crop_seconds.toFixed(3)} s · reference offset {result.recipe?.offsets?.[part.sound_id]??0} s · gain ×{part.gain.toFixed(2)} · {part.desync||part.delay_seconds?`Desync ${part.delay_seconds??0} s`:'Synchronized'}.</p>
    {part.loop_count>0&&<p>{part.loop_count} repeats · region {part.loop_start_seconds??0} s, {(part.loop_region_seconds??seconds).toFixed(3)} s long · period {(part.loop_period_seconds??(part.loop_region_seconds-part.crossfade_seconds)).toFixed(3)} s · {Math.round((part.crossfade_seconds??0)*1000)} ms crossfade.</p>}
    {part.residual&&<p>Mixed background may contain other instruments.</p>}
   </div>
  })}
  {result.render?.warnings?.map((warning:string,index:number)=><p key={index}>{warning}</p>)}
 </details>;
}
