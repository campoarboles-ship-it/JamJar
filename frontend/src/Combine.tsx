import {useEffect,useRef,useState} from 'react';
import {preparationLabel,requestPreparation,type Preparation} from './preparation';
import {useIngredientAudition} from './IngredientAudition';
import {AppliedRecipe,excerptLabel} from './AppliedRecipe';
type Reference={id:string;title:string;audio_url:string;origin?:string;target_duration_seconds?:number};
type Layer={id:string;name:string;audio_url:string;residual:boolean;silent?:boolean;suggested:boolean;suggestion_reason?:string;visible?:boolean;usable?:boolean;status?:string;manual_review?:{kind:string;replaced_layer_id?:string;replaced_layer_ids?:string[]};quality?:{accepted:boolean}};
function readDraft(key:string){try{return JSON.parse(localStorage.getItem(key)||'{}')}catch{return {}}}
const DEFAULT_SETTINGS={timing_anchor:null,harmonic_anchor:null,bpm:{},time_factors:{},offsets:{},region_start:0,region_seconds:null};
export function Combine({sources,annotations,onSave,projectDuration}:{sources:Reference[];annotations:Record<string,string>;onSave:(sound:any)=>void;projectDuration:number}){
 const draftKey='jamjar.combine.'+sources.map(s=>s.id).sort().join(',');
 const [draft]=useState(()=>readDraft(draftKey));
 const touched=useRef(new Set<string>(draft.touched??Object.keys(draft.selected||{})));
 const [layers,setLayers]=useState<Record<string,Layer[]>>({}),[selected,setSelected]=useState<Record<string,string[]>>(draft.selected||{});
 const [busy,setBusy]=useState(''),[error,setError]=useState(''),[mode,setMode]=useState(draft.mode||'balanced'),[preview,setPreview]=useState<any>(draft.preview||null);
 const [settings,setSettings]=useState<any>(draft.settings||DEFAULT_SETTINGS);
 const [estimates,setEstimates]=useState<Record<string,any>>({}),[diagnostics,setDiagnostics]=useState<Record<string,string[]>>({});
 const [jobs,setJobs]=useState<Record<string,Preparation>>({}),[all,setAll]=useState(false);
 const [refresh,setRefresh]=useState(0);
 const [compatibility,setCompatibility]=useState<any>(null),[checkedRecipe,setCheckedRecipe]=useState('');
 const [name,setName]=useState(draft.name||'New combination'),[loop,setLoop]=useState(false),[builtRecipe,setBuiltRecipe]=useState(draft.builtRecipe||''),[sameMode,setSameMode]=useState('');
 const layerKey=(source:string,layer:string)=>source+':'+layer;
 const delays:Record<string,number>=settings.layer_delays||{};
 const audition=useIngredientAudition(Object.entries(layers).flatMap(([source,items])=>items
  .filter(l=>l.audio_url&&l.status!=='rejected'&&l.status!=='silent')
  .map(l=>({id:layerKey(source,l.id),audio_url:l.audio_url}))),delays);
 const contributors=sources.filter(s=>selected[s.id]?.length);
 const inheritedTarget=[...contributors].sort((a,b)=>a.id===settings.timing_anchor?-1:b.id===settings.timing_anchor?1:a.id.localeCompare(b.id))
  .find(s=>s.target_duration_seconds!=null)?.target_duration_seconds;
 const target=settings.target_duration_seconds??inheritedTarget??projectDuration;
 const {layer_delays: _draftDelays,...renderSettings}=settings;
 const repeatByDefault=settings.extend_loop==null&&(settings.target_duration_seconds!=null||inheritedTarget!=null&&!draft.builtRecipe);
 const repeat=!!settings.extend_loop||repeatByDefault;
 const recipe={components:Object.entries(selected).filter(([id])=>sources.some(s=>s.id===id)).flatMap(([sound_id,ls])=>ls.map(layer_id=>({sound_id,layer_id,delay_seconds:delays[layerKey(sound_id,layer_id)]||0,desync:Object.hasOwn(delays,layerKey(sound_id,layer_id))}))),mode,annotations,project_duration_seconds:projectDuration,...renderSettings,...(repeatByDefault?{extend_loop:true}:{})};
 const adaptationLabels:Record<string,string>={close:'Keep close',balanced:'Balanced',creative:'Creative'};
 const setDelay=(id:string,delay?:number)=>setSettings((old:any)=>{
  const next={...old.layer_delays};if(delay===undefined)delete next[id];else next[id]=delay;
  return {...old,layer_delays:next};
 });
 const fingerprint=JSON.stringify(recipe),stale=!!preview&&builtRecipe!==fingerprint;
 useEffect(()=>{try{localStorage.setItem(draftKey,JSON.stringify({selected,mode,settings,preview,builtRecipe,name,touched:[...touched.current]}))}catch{}},[draftKey,selected,mode,settings,preview,builtRecipe,name]);
 const update=(key:string,id:string,value:number)=>setSettings((old:any)=>({...old,[key]:{...old[key],[id]:value}}));
 const ids=sources.map(s=>s.id).join(',');
 useEffect(()=>{let live=true;setError('');
  if(sources.length<2)return;
  async function prepare(s:Reference){
   let next:Preparation={status:'queued'};
   while(live){
    const r=await fetch(`/api/combinations/prepare/${s.id}?show_all=true&include_estimates=${next.status==='completed'}`,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({annotation:(annotations[s.id]||'').slice(0,10000)})});
    if(!r.ok)throw Error('Layer preparation is unavailable. Reopen Combine to retry.');
    const data=await r.json();if(!live)return;
    const inspected=next.status==='completed';
    next=data.preparation||{status:'completed'};
    setJobs(old=>({...old,[s.id]:next}));
    setLayers(old=>({...old,[s.id]:data.layers}));setDiagnostics(old=>({...old,[s.id]:data.diagnostics||[]}));
    if(data.estimates)setEstimates(old=>({...old,[s.id]:data.estimates}));
    if(next.status==='completed'||data.layers.some((l:Layer)=>l.usable)){
     setSelected(old=>{
      if(!touched.current.has(s.id))return {...old,[s.id]:data.layers.filter((l:Layer)=>l.suggested).map((l:Layer)=>l.id)};
      if(next.status!=='completed')return old;
      const available=data.layers.filter((layer:Layer)=>layer.usable);
      const retained=(old[s.id]||[]).flatMap(id=>{
       if(available.some((layer:Layer)=>layer.id===id))return [id];
       const replacement=available.find((layer:Layer)=>(layer.id.endsWith('_residual')&&layer.manual_review?.replaced_layer_id===id)||layer.manual_review?.replaced_layer_ids?.includes(id));
       return replacement?[replacement.id]:[];
      });
      return {...old,[s.id]:[...new Set(retained)]};
     });
    }
    if(next.status==='failed'||inspected||!data.preparation)return;
    if(next.status!=='completed')await new Promise(resolve=>setTimeout(resolve,1000));
   }
  }
  sources.forEach(s=>void prepare(s).catch(e=>{if(live)setError(e.message)}));
  return()=>{live=false};
 },[ids,refresh]);
 async function combine(){setBusy('Checking the parts before adapting them…');setError('');
  if(checkedRecipe!==fingerprint){try{const r=await fetch('/api/combinations?preview_only=true',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(recipe)});const data=await r.json();if(!r.ok)throw Error(typeof data.detail==='string'?data.detail:'Check your recipe settings.');setCompatibility(data);setCheckedRecipe(fingerprint)}catch(e){setError((e as Error).message)}finally{setBusy('')}return;}
  try{const r=await fetch('/api/combinations',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(recipe)});const data=await r.json();if(!r.ok)throw Error(typeof data.detail==='string'?data.detail:'Check the timing settings.');
   const applied=(p:any)=>JSON.stringify([p.duration,p.region_start,p.mix_gain,p.components.map((c:any)=>[c.layer_id,c.tempo_ratio,c.semitones,c.crop_seconds,c.gain,c.delay_seconds,c.loop_count,c.crossfade_seconds])]);
   setSameMode(preview&&preview.mode!==data.mode&&applied(preview)===applied(data)?'These two modes applied the same transformations. A larger allowance did not improve the match.':'');
   setPreview(data);setBuiltRecipe(fingerprint)}catch(e){setError((e as Error).message)}finally{setBusy('')}
 }
 async function save(){if(stale)return;setBusy('Saving your combination…');try{const r=await fetch(`/api/combinations/${preview.id}/save`,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({name})});if(!r.ok)throw Error('Could not save. Please try again.');onSave(await r.json())}catch(e){setError((e as Error).message)}finally{setBusy('')}}
 const play=(e:React.SyntheticEvent<HTMLAudioElement>)=>document.querySelectorAll('audio').forEach(a=>{if(a!==e.currentTarget)a.pause()});
 return <section className="combine-workspace"><div className="eyebrow">COMBINE REFERENCES</div><h1>Build your combination</h1><p className="intro">Choose what you want to keep from each sound. JamJar will gently adapt the parts to fit together.</p>
 {sources.length<2?<p>Select at least two saved Moodboard references to begin.</p>:<>
 <section className="current-recipe" aria-label="Current recipe">
  <strong>Current recipe</strong>
  <p>{recipe.components.length} layers from {contributors.length} references · {adaptationLabels[mode]} · {target} s target · {repeat?'Repeat selected region':'Play one pass'}{recipe.components.some((p:any)=>p.desync)?' · Desync enabled':''}</p>
 </section>
 <label><input type="checkbox" checked={all} onChange={e=>setAll(e.target.checked)}/> Show all layers</label>
 <p>Play starts a fresh audition. Unmask adds a layer at the current position. Compare each estimated stem with the original before mixing.</p>
 <div className="layer-transport">
  <button type="button" disabled={!audition.playing} onClick={audition.pause}>Pause audition</button>
  <button type="button" className="secondary" disabled={!audition.duration} onClick={()=>audition.seek(0)}>Restart audition</button>
  <input type="range" aria-label="Ingredient playhead" min="0" max={audition.duration||15} step=".01" value={audition.position} disabled={!audition.duration} onChange={e=>audition.seek(+e.target.value)}/>
  <span>{audition.position.toFixed(2)} s</span>
 </div>
 {audition.error&&<p role="alert">{audition.error}</p>}
 <details><summary>Advanced alignment</summary><p>BPM describes beat speed, not groove. Key corrections express your judgment; they cannot repair conflicting melodies. Preserve original pitch disables automatic transposition.</p><label><input type="checkbox" checked={!!settings.preserve_pitch} onChange={e=>setSettings((o:any)=>({...o,preserve_pitch:e.target.checked}))}/> Preserve original pitch</label>{sources.map(s=><label key={s.id}>{s.title} · {s.id.slice(-6)} — key correction<select aria-label={`Key ${s.id}`} value={settings.keys?.[s.id]?`${settings.keys[s.id].tonic}:${settings.keys[s.id].mode}`:''} onChange={e=>setSettings((o:any)=>{const keys={...(o.keys||{})};if(!e.target.value)delete keys[s.id];else{const [tonic,mode]=e.target.value.split(':');keys[s.id]={tonic:+tonic,mode}}return {...o,keys}})}><option value="">Use uncertain estimate</option>{['C','C♯','D','E♭','E','F','F♯','G','A♭','A','B♭','B'].flatMap((key,i)=>['major','minor'].map(mode=><option key={`${i}:${mode}`} value={`${i}:${mode}`}>{key} {mode}</option>))}</select></label>)}</details>
 <div className="combine-sources">{sources.map(s=><article key={s.id} className="combine-source"><h2>{s.title} · {s.id.slice(-6)}</h2><audio aria-label={`Original ${s.title}`} controls src={s.audio_url} onPlay={play}/><p>{annotations[s.id]||'No annotation yet. Choose the parts you want to keep.'}</p>
 {(jobs[s.id]?.status!=='completed')&&<p className="status-panel" role="status">{preparationLabel(jobs[s.id]||{status:"queued"})}</p>}
 {jobs[s.id]?.status==='failed'&&<button type="button" className="secondary" onClick={()=>void requestPreparation(s.id,annotations[s.id]||'',true).then(job=>{setJobs(old=>({...old,[s.id]:job}));setRefresh(n=>n+1)}).catch(()=>setError('Could not retry layer preparation.'))}>Retry layers</button>}
 {estimates[s.id]&&<p>Estimated {estimates[s.id].bpm.toFixed(1)} BPM · {estimates[s.id].key_label} · {estimates[s.id].key_confidence>=.7?'tentative':'low confidence'}.</p>}
 {(diagnostics[s.id]||[]).map(d=><p key={d}>{d}</p>)}
 <div className="ingredient-list">{(layers[s.id]||[]).filter(l=>all||l.visible!==false||(selected[s.id]||[]).includes(l.id)).map(l=>{
  const id=layerKey(s.id,l.id), label=`${l.name} ${s.id.slice(-6)}`, controls=audition.mix[id];
  const selectedHere=(selected[s.id]||[]).includes(l.id);
  return <div key={l.id}>
   <label><input type="checkbox" disabled={!!busy||l.usable===false&&!selectedHere} checked={selectedHere} onChange={e=>{touched.current.add(s.id);setSelected(old=>({...old,[s.id]:e.target.checked?[...(old[s.id]||[]),l.id]:(old[s.id]||[]).filter(id=>id!==l.id)}))}}/><span>♫ {l.name}{l.status&&<small>{l.status}{l.quality?l.quality.accepted?' · passed signal checks':' · failed signal checks':''}</small>}{l.suggested&&<small>{l.suggestion_reason||'Suggested from your notes'}</small>}{l.residual&&<small>Mixed background; may contain other instruments</small>}</span></label>
   {l.audio_url && l.visible!==false ? <div className="ingredient-transport">
    <button disabled={audition.loading} aria-label={`Play ${label}`} onClick={()=>void audition.play(id)}>Play</button>
    <button className="secondary" disabled={!audition.playing||!controls} aria-label={`${controls?.mute!==false?'Unmask':'Mute'} ${label}`} onClick={()=>audition.toggleMute(id)}>{controls?.mute!==false?'Unmask':'Mute'}</button>
    <button className="secondary" disabled={!audition.playing||!controls} aria-pressed={!!controls?.solo} aria-label={`Solo ${label}`} onClick={()=>audition.change(id,{solo:!controls?.solo,mute:false})}>Solo</button>
    <label>Volume<input type="range" aria-label={`Volume ${label}`} min="0" max="1.5" step=".01" value={controls?.volume??1} onChange={e=>audition.change(id,{volume:+e.target.value})}/></label>
    {l.usable&&<details><summary>Layer timing</summary><label><input type="checkbox" checked={Object.hasOwn(delays,id)} onChange={e=>setDelay(id,e.target.checked?0:undefined)}/> Desync {l.name}</label>
     {Object.hasOwn(delays,id)&&<label>Delay in seconds (negative starts ahead)<input type="number" min="-2" max="2" step=".05" aria-label={`Delay ${label}`} value={delays[id]} onChange={e=>setDelay(id,+e.target.value)}/></label>}
    </details>}
   </div>:l.audio_url&&<audio controls preload="none" src={l.audio_url} onPlay={play}/>}
  </div>;
 })}</div>
 <details><summary>Correct timing for this reference</summary><label>BPM override <input aria-label={`BPM ${s.id}`} type="number" min="40" max="240" value={settings.bpm[s.id]??''} placeholder="Use estimate" onChange={e=>{if(e.target.value)update('bpm',s.id,+e.target.value);else setSettings((o:any)=>({...o,bpm:Object.fromEntries(Object.entries(o.bpm).filter(([id])=>id!==s.id))}))}}/></label><label>Tempo interpretation <select value={settings.time_factors[s.id]||1} onChange={e=>update('time_factors',s.id,+e.target.value)}><option value="0.5">Half time</option><option value="1">As estimated</option><option value="2">Double time</option></select></label><label>Start offset (seconds; positive skips ahead) <input aria-label={`Offset ${s.id}`} type="number" min="-2" max="2" step=".05" value={settings.offsets[s.id]||0} onChange={e=>update('offsets',s.id,+e.target.value)}/></label></details>
 </article>)}</div>
 <details><summary>Advanced alignment: leaders and preview region</summary><p>The timing leader sets the beat speed. The harmony leader sets a tentative pitch reference. Region start is measured after alignment; offsets move every stem from a reference together.</p><div className="recipe-controls">{[['timing_anchor','Timing leader'],['harmonic_anchor','Harmony leader']].map(([key,label])=><label key={key}>{label}<select aria-label={label} value={settings[key]||''} onChange={e=>setSettings((o:any)=>({...o,[key]:e.target.value||null}))}><option value="">Automatic</option>{sources.filter(s=>selected[s.id]?.length).map(s=><option key={s.id} value={s.id}>{s.title} · {s.id.slice(-6)}</option>)}</select></label>)}<label>Region start (seconds)<input aria-label="Region start" type="number" min="0" max="10" step=".25" value={settings.region_start} onChange={e=>setSettings((o:any)=>({...o,region_start:+e.target.value}))}/></label><label>Output duration (seconds)<input aria-label="Output duration" type="number" min="1" max="380" step=".001" value={settings.target_duration_seconds??""} placeholder={String(target)} onChange={e=>{const number=Number(e.target.value);if(!e.target.value||number>=1&&number<=380)setSettings((o:any)=>({...o,target_duration_seconds:e.target.value?number:null}))}}/></label><label>Region length (seconds)<input aria-label="Region length" type="number" min="1" max={target} step=".001" value={settings.region_seconds??""} placeholder={String(target)} onChange={e=>setSettings((o:any)=>({...o,region_seconds:e.target.value?+e.target.value:null}))}/></label> </div><label><input type="checkbox" checked={repeat} onChange={e=>setSettings((o:any)=>({...o,extend_loop:e.target.checked}))}/> Repeat this region to reach {target} seconds</label><small>Choose a region with a natural musical join and audition it. Choose a boundary away from strong drum hits. Repeats use a 25 ms crossfade.</small></details>
 <fieldset className="adaptation"><legend>How freely should the parts adapt?</legend>{[['close','Keep close','Preserve the original feel.'],['balanced','Balanced','Gently bring the ideas together.'],['creative','Creative','Allow more room for change.']].map(([v,label,desc])=><label key={v}><input type="radio" name="adaptation" value={v} checked={mode===v} onChange={()=>setMode(v)} disabled={!!busy}/><span>{label}<small>{desc}</small></span></label>)}</fieldset>
 <button disabled={!!busy||Object.values(selected).filter(x=>x.length).length<2} onClick={combine}>Combine selected layers</button>
 {compatibility&&checkedRecipe===fingerprint&&<section className="combination-preview"><h2>What will change?</h2>
  <div className={compatibility.rhythm_conflicts?.length?'rhythm-advice':undefined}>
   <p>{compatibility.phrase_compatibility}</p>
   {compatibility.rhythm_conflicts?.length>0&&(repeat||settings.region_seconds==null||settings.region_seconds>6)&&
    <button className="secondary" onClick={()=>setSettings((old:any)=>({...old,extend_loop:false,region_seconds:Math.min(target,6)}))}>Use a short one-pass region</button>}
  </div>
  {compatibility.warnings.map((w:string)=><p key={w}>{w}</p>)}<p>{compatibility.separation_quality}</p><button disabled={!!busy} onClick={combine}>Render conservative preview</button></section>}
 <p>Keep close allows up to 5% tempo change and no pitch shift; Balanced allows 15% and 2 semitones; Creative allows 25% and 4. Uncertain or major/minor conflicts retain pitch. More adaptation is not necessarily a better match.</p>
 <button className="secondary" disabled={!!busy} onClick={()=>{
  touched.current.clear();setSelected(Object.fromEntries(Object.entries(layers).map(([id,items])=>[id,items.filter(l=>l.suggested).map(l=>l.id)])));
  setMode('balanced');setSettings(DEFAULT_SETTINGS);setPreview(null);setBuiltRecipe('');setCompatibility(null);setCheckedRecipe('');setSameMode('');
 }}>Reset recipe</button>
 <small>Reset restores suggested layers and default render settings.</small>
 </>}{busy&&<p role="status">{busy}</p>}{error&&<p role="alert">{error}</p>}
 {preview&&<article className="combination-preview">
  <h2>Your combination</h2>
  {stale&&<p role="status">Preview outdated — rebuild to hear and save your current recipe.</p>}
  <p>{excerptLabel(preview)} · {preview.duration.toFixed(2)} s · {adaptationLabels[preview.mode]}</p>
  <p>{preview.components.map((x:any)=>`${x.name} from ${x.parent_title} · ${x.sound_id.slice(-6)}`).join(' + ')}</p>
  <audio aria-label="Combination preview" controls loop={loop} src={preview.audio_url} onPlay={play}/>
  <label><input type="checkbox" checked={loop} onChange={e=>setLoop(e.target.checked)}/> Loop playback only</label>
  <AppliedRecipe result={preview}/>
  {[...new Set<string>(preview.warnings)].map(w=><p key={w}>{w}</p>)}
  {sameMode&&<p>{sameMode}</p>}
  {settings.extend_loop&&<button className="secondary" disabled={!!busy} onClick={()=>setSettings((o:any)=>({...o,extend_loop:false}))}>Use a single pass instead</button>}
  <label>Combination name<input aria-label="Combination name" value={name} maxLength={100} onChange={e=>setName(e.target.value)}/></label>
  <button disabled={!!busy||stale||!name.trim()} onClick={save}>Save to Moodboard</button> <button className="secondary" onClick={()=>setPreview(null)}>Try another combination</button>
  {!stale&&<p><a href={`/api/combinations/${preview.id}/export`}>Download mix and aligned WAVs</a></p>}
 </article>}
 </section>
}
