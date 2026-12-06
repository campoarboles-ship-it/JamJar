import {useEffect,useRef,useState} from 'react';
import {LayerPlayer,type Controls} from './LayerPlayer';

type AuditionLayer = {id:string;audio_url:string};
export function useIngredientAudition(layers:AuditionLayer[],delays:Record<string,number>,referenceTrack?:string){
 const player=useRef<LayerPlayer|null>(null);
 const controls=useRef<Record<string,Controls>>({});
 const [mix,setMix]=useState<Record<string,Controls>>({});
 const [position,setPosition]=useState(0),[playing,setPlaying]=useState(false),[loading,setLoading]=useState(false);
 const [error,setError]=useState('');
 const ids=layers.map(layer=>layer.id).join(',');
 const defaultControls={volume:1,mute:true,solo:false,removed:false};
 function update(next:Record<string,Controls>){
  controls.current=next;setMix(next);player.current?.update(next);
 }
 function change(id:string,patch:Partial<Controls>){
  update({...controls.current,[id]:{...(controls.current[id]||defaultControls),...patch}});
 }
 function toggleMute(id:string){
  const current=controls.current[id];
  if(!current)return;
  if(!current.mute){change(id,{mute:true,solo:false});return;}
  // Unmask always joins the mix, including after a previous solo.
  update(Object.fromEntries(Object.entries(controls.current).map(([key,value])=>
   [key,{...value,solo:false,mute:key===id?false:value.mute}])));
 }
 useEffect(()=>{
  const pause=()=>{player.current?.pause();setPlaying(false)};
  const another=(event:Event)=>{if((event as CustomEvent).detail!==player.current)pause()};
  document.addEventListener('play',pause,true);
  document.addEventListener('jamjar:audition',another);
  const timer=setInterval(()=>{
   const engine=player.current;if(!engine)return;
   const current=engine.position();setPosition(current);
   if(engine.playing&&current>=engine.duration)pause();
  },60);
  return()=>{document.removeEventListener('play',pause,true);document.removeEventListener('jamjar:audition',another);clearInterval(timer);player.current?.close();player.current=null};
 },[]);
 useEffect(()=>{
  const engine=player.current;
  if(!engine)return;
  for(const layer of layers)engine.setDelay(layer.id,delays[layer.id]||0,controls.current);
 },[delays,ids]);
 async function play(id:string){
  if(loading)return;
  setError('');setLoading(true);
  const engine=player.current??(player.current=new LayerPlayer(referenceTrack));
  try{
   await engine.context.resume();
   engine.pause();
   await engine.load(layers);
   if(engine!==player.current)return;
   for(const layer of layers)engine.setDelay(layer.id,delays[layer.id]||0,controls.current);
   document.querySelectorAll('audio').forEach(audio=>audio.pause());
   document.dispatchEvent(new CustomEvent('jamjar:audition',{detail:engine}));
   const next=Object.fromEntries(layers.map(layer=>[layer.id,{
    ...(controls.current[layer.id]||defaultControls),solo:false,mute:layer.id!==id,
   }]));
   update(next);await engine.seek(0,next);await engine.play(next);setPlaying(true);
  }catch{setError('Could not play these layers. Check that their audio files are available.');setPlaying(false)}
  finally{setLoading(false)}
 }
 function switchTo(id:string){
  if(!player.current?.playing){void play(id);return}
  update(Object.fromEntries(Object.entries(controls.current).map(([key,value])=>
   [key,{...value,solo:false,mute:key!==id}])));
 }
 async function resume(){
  const engine=player.current;
  if(!engine||loading||engine.playing)return;
  setError('');
  try{
   document.querySelectorAll('audio').forEach(audio=>audio.pause());
   document.dispatchEvent(new CustomEvent('jamjar:audition',{detail:engine}));
   await engine.play(controls.current);setPlaying(true);
  }catch{setError('Could not resume the shared timeline.')}
 }
 return {mix,change,toggleMute,play,switchTo,resume,position,playing,loading,error,duration:player.current?.duration||0,
  pause:()=>{player.current?.pause();setPlaying(false)},
  seek:(value:number)=>{void player.current?.seek(value,controls.current);setPosition(value)},
 };
}
