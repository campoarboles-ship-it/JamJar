import {useMemo,useState} from 'react';
import {useIngredientAudition} from './IngredientAudition';

export type AuditionTrack={id:string;label:string;audio_url:string};

export function SharedAudition({tracks,mixable=false,offset=0,onOffset}:{
 tracks:AuditionTrack[];mixable?:boolean;offset?:number;onOffset?:(amount:number)=>void
}){
 const [desync,setDesync]=useState(offset!==0);
 const delays=useMemo(()=>({candidate:offset}),[offset]);
 const player=useIngredientAudition(tracks,delays);
 return <section className="shared-audition" aria-label="Synchronized audition">
  <div className="ingredient-transport">
   <button type="button" disabled={!player.playing} onClick={player.pause}>Pause audition</button>
   <input type="range" aria-label="Review playhead" value={player.position} min="0" max={player.duration||1} step=".01"
    disabled={!player.duration} onChange={e=>player.seek(+e.target.value)}/>
   <span>{player.position.toFixed(2)} s</span>
  </div>
  {player.error&&<p role="alert">{player.error}</p>}
  {tracks.map(track=>{
   const state=player.mix[track.id];
   return <div className="ingredient-transport" key={track.id}>
    <strong>{track.label}</strong>
    <button type="button" disabled={player.loading} onClick={()=>void player.play(track.id)}>Play {track.label}</button>
    {mixable
     ?<button type="button" disabled={!player.playing} onClick={()=>player.toggleMute(track.id)}>{state?.mute===false?'Mute':'Unmask'} {track.label}</button>
     :<button type="button" disabled={!player.playing} onClick={()=>player.switchTo(track.id)}>Switch to {track.label}</button>}
    <label>Level <input type="range" aria-label={track.label+' level'} min="0" max="1.5" step=".01"
     value={state?.volume??1} onChange={e=>player.change(track.id,{volume:+e.target.value})}/></label>
    {mixable&&track.id==='candidate'&&onOffset&&<label>
     <input type="checkbox" checked={desync} onChange={e=>{setDesync(e.target.checked);if(!e.target.checked)onOffset(0)}}/> Desync
     {desync&&<input aria-label="Candidate offset" type="number" min="-2" max="2" step=".01" value={offset}
      onChange={e=>{const value=Number(e.target.value);if(value>=-2&&value<=2)onOffset(value)}}/>}
    </label>}
   </div>;
  })}
 </section>;
}
