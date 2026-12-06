import {useMemo,useState} from 'react';
import {useIngredientAudition} from './IngredientAudition';

export type AuditionTrack={id:string;label:string;audio_url:string;duration?:number};
export type AuditionRender={offset:number;source_level:number;candidate_level:number};

export function SharedAudition({tracks,mixable=false,offset=0,onOffset,render}:{
 tracks:AuditionTrack[];mixable?:boolean;offset?:number;onOffset?:(amount:number)=>void;
 render?:(settings:AuditionRender)=>Promise<void>
}){
 const [manual,setManual]=useState(offset!==0);
 const [rendering,setRendering]=useState(false);
 const desync=manual||offset!==0;
 const delays=useMemo(()=>({candidate:offset}),[offset]);
 const player=useIngredientAudition(tracks,delays,'source');
 const knownDuration=player.duration||tracks.find(track=>track.id==='source')?.duration;
 const duration=knownDuration||1;
 const playhead=Math.min(100,player.position/duration*100);
 const audibleLevel=(id:string)=>{
  const level=player.mix[id];
  return level?.mute?0:level?.volume??1;
 };

 async function renderMix(){
  setRendering(true);
  try{await render?.({offset,source_level:audibleLevel('source'),candidate_level:audibleLevel('candidate')})}
  finally{setRendering(false)}
 }

 return <section className="shared-audition" aria-label="Synchronized audition">
  <div className="ingredient-transport shared-transport">
   <button type="button" disabled={!player.duration||player.loading}
    onClick={()=>{if(player.playing)player.pause();else void player.resume()}}>
    {player.playing?'Pause audition':'Resume audition'}
   </button>
   <input type="range" aria-label="Review playhead" value={Math.min(player.position,duration)} min="0" max={duration} step=".001"
    disabled={!player.duration} onChange={e=>player.seek(+e.target.value)}/>
   <span>{player.position.toFixed(2)} / {knownDuration?.toFixed(2)??'—'} s</span>
  </div>
  {player.error&&<p role="alert">{player.error}</p>}
  {tracks.map(track=>{
   const state=player.mix[track.id];
   const shift=track.id==='candidate'?offset:0;
   const clipStart=Math.max(0,shift);
   const clipEnd=Math.min(duration,(track.duration||duration)+shift);
   return <article className="audition-track" aria-label={track.label+' timeline'} key={track.id}>
    <header><strong>{track.label}</strong><span>{state?.mute===false?'Audible':player.playing?'Muted · following playhead':'Ready'}</span></header>
    <div className="track-lane" aria-hidden="true">
     <div className="track-clip" style={{left:`${clipStart/duration*100}%`,width:`${Math.max(0,clipEnd-clipStart)/duration*100}%`}}/>
     <div className="track-playhead" style={{left:`${playhead}%`}}/>
    </div>
    <div className="ingredient-transport">
     <button type="button" disabled={player.loading} onClick={()=>player.playing?player.switchTo(track.id):void player.play(track.id)}>Play {track.label}</button>
     {mixable
      ?<button type="button" className="secondary" disabled={!player.playing} onClick={()=>player.toggleMute(track.id)}>{state?.mute===false?'Mute':'Unmask'} {track.label}</button>
      :<button type="button" className="secondary" disabled={!player.playing} onClick={()=>player.switchTo(track.id)}>Switch to {track.label}</button>}
     <label>Level <input type="range" aria-label={track.label+' level'} min="0" max="1.5" step=".01"
      value={state?.volume??1} onChange={e=>player.change(track.id,{volume:+e.target.value})}/></label>
     {mixable&&track.id==='candidate'&&onOffset&&<label className="candidate-timing">
      <input type="checkbox" checked={desync} onChange={e=>{setManual(e.target.checked);if(!e.target.checked)onOffset(0)}}/> Desync
      {desync&&<><input aria-label="Candidate offset" type="number" min="-2" max="2" step=".001" value={offset}
       onChange={e=>{const value=Number(e.target.value);if(value>=-2&&value<=2)onOffset(value)}}/><span>seconds</span></>}
     </label>}
    </div>
   </article>;
  })}
  {mixable&&render&&<button type="button" className="secondary" disabled={!player.duration||rendering||(!audibleLevel('source')&&!audibleLevel('candidate'))}
   onClick={()=>void renderMix()}>{rendering?'Rendering audition…':'Render current audition'}</button>}
 </section>;
}
