import {useEffect,useState} from 'react';

type Source={id:string;title:string};
type Pilot={source_id:string;source_url:string;audio_url:string;kind:'transformed_mix';
 duration:number;settings:{prompt:string;model:string;strength:number}};

export function AddInstrument({sources}:{sources:Source[]}){
 const [pilot,setPilot]=useState<Pilot|null>(null),[unavailable,setUnavailable]=useState(false);
 const [source,setSource]=useState(''),[description,setDescription]=useState(''),[role,setRole]=useState('');
 const [preview,setPreview]=useState(false),[message,setMessage]=useState('');
 const [level,setLevel]=useState(1),[muted,setMuted]=useState(false);
 useEffect(()=>{
  let live=true;
  fetch('/api/experiments/add-instrument').then(r=>{if(!r.ok)throw Error();return r.json()}).then((result:Pilot)=>{
   if(live){setPilot(result);setSource(result.source_id);setDescription('Soft felt piano chords');setRole('Subtle accompaniment')}
  }).catch(()=>{if(live)setUnavailable(true)});
  return()=>{live=false};
 },[]);
 const stopOther=(event:React.SyntheticEvent<HTMLAudioElement>)=>{
  document.querySelectorAll('audio').forEach(audio=>{if(audio!==event.currentTarget)audio.pause()});
 };
 const choices=[...sources];
 if(pilot&&!choices.some(item=>item.id===pilot.source_id))choices.push({id:pilot.source_id,title:'Jazz trio · pilot reference'});
 function review(event:React.FormEvent){
  event.preventDefault();
  if(pilot&&source===pilot.source_id&&description.trim().toLowerCase()==='soft felt piano chords'&&
      role.trim().toLowerCase()==='subtle accompaniment'){setPreview(true);setMessage('');return}
  setPreview(false);setMessage('This experimental workspace can review the approved piano pilot. New requests are unavailable until an independent instrument can be verified.');
 }
 return <section className="combine-workspace">
  <h1>Add Instrument</h1>
  <p>Experimental generation preview. Use Find another instrument in Music Layers to extract audio already in a soundtrack.</p>
  {unavailable&&<p role="status">The recorded piano pilot is unavailable on this machine.</p>}
  <form className="recipe-controls" onSubmit={review}>
   <label>Soundtrack<select value={source} onChange={e=>{setSource(e.target.value);setPreview(false)}}>
    <option value="">Choose a soundtrack</option>{choices.map(s=><option key={s.id} value={s.id}>{s.title}</option>)}
   </select></label>
   <label>Instrument description<input required value={description} maxLength={200} onChange={e=>{setDescription(e.target.value);setPreview(false)}}/></label>
   <label>Role (optional)<input value={role} maxLength={200} onChange={e=>{setRole(e.target.value);setPreview(false)}}/></label>
   <button disabled={!source}>Review experiment</button>
  </form>
  {message&&<p role="status">{message}</p>}
  {preview&&pilot&&<article className="combination-preview">
   <h2>Transformed full mix</h2>
   <p>The preview retains the source performance. It is available for comparison as a separate mix.</p>
   <details><summary>Recorded prompt and settings</summary><p>{pilot.settings.prompt}</p><p>{pilot.settings.model} · strength {pilot.settings.strength} · {pilot.duration} s</p></details>
   <label>Original soundtrack<audio controls src={pilot.source_url} onPlay={stopOther}/></label>
   <label>Transformed preview<audio ref={audio=>{if(audio)audio.volume=level}} controls muted={muted} src={pilot.audio_url} onPlay={stopOther}/></label>
   <label>Preview level <input type="range" min="0" max="1" step=".01" value={level} onChange={e=>setLevel(+e.target.value)}/></label>
   <button type="button" onClick={()=>setMuted(m=>!m)}>{muted?'Unmute preview':'Mute preview'}</button>{' '}
   <button type="button" className="secondary" onClick={()=>setPreview(false)}>Discard preview</button>
  </article>}
 </section>;
}
