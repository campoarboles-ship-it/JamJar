import {useEffect,useRef,useState} from 'react';

const LIMIT=20*1024*1024;

export function VoiceNotes<T>({onSave}:{onSave:(sound:T)=>void}){
 const [capture,setCapture]=useState(false),[starting,setStarting]=useState(false);
 const [blob,setBlob]=useState<Blob|null>(null),[preview,setPreview]=useState('');
 const [method,setMethod]=useState('upload'),[name,setName]=useState('Voice note');
 const [error,setError]=useState(''),[notice,setNotice]=useState(''),[saving,setSaving]=useState(false);
 const recorder=useRef<MediaRecorder|null>(null),stream=useRef<MediaStream|null>(null);
 const timer=useRef<number|undefined>(undefined),mounted=useRef(true);
 const file=useRef<HTMLInputElement>(null);

 useEffect(()=>{
  mounted.current=true;
  return()=>{
   mounted.current=false;
   window.clearTimeout(timer.current);
   const current=recorder.current;
   if(current&&current.state!=='inactive')current.stop();
   stream.current?.getTracks().forEach(track=>track.stop());
  };
 },[]);
 useEffect(()=>{
  if(!blob){setPreview('');return}
  const url=URL.createObjectURL(blob);setPreview(url);
  return()=>URL.revokeObjectURL(url);
 },[blob]);

 function stop(){
  window.clearTimeout(timer.current);
  if(recorder.current?.state==='recording')recorder.current.stop();
 }
 async function start(){
  setError('');setNotice('');
  if(!navigator.mediaDevices?.getUserMedia||typeof MediaRecorder==='undefined'){
   setError('This browser cannot record here. You can upload a voice note.');return;
  }
  setStarting(true);
  try {
   const input=await navigator.mediaDevices.getUserMedia({audio:true});
   if(!mounted.current){input.getTracks().forEach(track=>track.stop());return}
   stream.current=input;
   const active=new MediaRecorder(input);
   recorder.current=active;
   const chunks:Blob[]=[];
   let bytes=0,valid=true;
   active.ondataavailable=e=>{
    bytes+=e.data.size;
    if(bytes>LIMIT){valid=false;setError('Recording exceeded 20 MB. Try a shorter take.');stop()}
    else if(e.data.size)chunks.push(e.data);
   };
   active.onerror=()=>{valid=false;if(mounted.current)setError('The microphone recording was interrupted.');stop()};
   active.onstop=()=>{
    window.clearTimeout(timer.current);
    input.getTracks().forEach(track=>track.stop());
    if(!mounted.current)return;
    setCapture(false);
    if(valid&&chunks.length){
     setMethod('microphone');setBlob(new Blob(chunks,{type:active.mimeType||chunks[0].type}));
    }else if(valid)setError('No audio was recorded. Try again or upload a voice note.');
   };
   input.getAudioTracks().forEach(track=>track.addEventListener('ended',()=>{if(active.state==='recording'){
    if(mounted.current)setNotice('Microphone disconnected. Review the audio recorded so far.');stop();
   }}));
   active.start(250);setCapture(true);
   timer.current=window.setTimeout(stop,89000);
  }catch{
   stream.current?.getTracks().forEach(track=>track.stop());
   if(mounted.current)setError('Microphone access is unavailable. Check permission or upload a voice note.');
  }finally{if(mounted.current)setStarting(false)}
 }

 async function save(){
  if(!blob||saving)return;
  setSaving(true);setError('');setNotice('');
  try {
   const response=await fetch('/api/voice-notes?'+new URLSearchParams({name,method}),{method:'POST',body:blob});
   const sound=await response.json();
   if(!response.ok)throw Error(sound.detail);
   onSave(sound as T);setBlob(null);setNotice('Saved to Moodboard. You can select the voice note for Combine or Add Instrument.');
  }catch(e){setError(e instanceof Error?e.message:'Could not save this voice note.')}
  finally{setSaving(false)}
 }

 return <section className="combine-workspace">
  <h1>Voice &amp; Melody</h1>
  <p className="intro">Capture an idea or upload a recording. Voice notes stay local when saved. Record up to 90 seconds and 20 MB.</p>
  <div className="ingredient-form">
   <div className="preview-actions">
    {capture?<button type="button" onClick={stop}>Stop recording</button>:
     <button type="button" disabled={starting||saving||!!blob} onClick={()=>void start()}>Start microphone</button>}
    <button type="button" className="secondary" disabled={capture||starting||saving} onClick={()=>file.current?.click()}>Upload voice note</button>
   </div>
   <input ref={file} hidden type="file" accept="audio/*" aria-label="Voice note file" onChange={e=>{
    const chosen=e.target.files?.[0];e.target.value='';
    if(!chosen)return;
    if(chosen.size>LIMIT){setError('Choose an audio file smaller than 20 MB.');return}
    setError('');setNotice('');setMethod('upload');setBlob(chosen);
   }}/>
   {starting&&<p role="status">Waiting for microphone permission…</p>}
   {capture&&<p role="status">Recording…</p>}
   {preview&&<>
    <label className="stacked-field">Voice note name <input maxLength={100} value={name} onChange={e=>setName(e.target.value)}/></label>
    <label>Replay voice note<audio src={preview} controls onPlay={e=>document.querySelectorAll('audio').forEach(player=>{if(player!==e.currentTarget)player.pause()})}/></label>
    <div className="preview-actions">
     <button type="button" disabled={saving||!name.trim()} onClick={()=>void save()}>Save voice note to Moodboard</button>
     <button type="button" className="secondary" disabled={saving} onClick={()=>{setBlob(null);setNotice('Voice note discarded.')}}>Discard voice note</button>
    </div>
   </>}
   {notice&&<p role="status">{notice}</p>}
   {error&&<p role="alert">{error}</p>}
  </div>
 </section>;
}
