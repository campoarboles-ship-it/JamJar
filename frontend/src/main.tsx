import { FormEvent, useEffect, useRef, useState } from 'react';
import { createRoot } from 'react-dom/client';
import {MusicLayers} from './MusicLayers';
import {Combine} from './Combine';
import {PreparationStatus,requestPreparation} from './preparation';
import {AddInstrument} from './AddInstrument';
import {VoiceNotes} from './VoiceNotes';

type Sound = {
  id: string;
  title: string;
  description: string;
  tags: string;
  duration: number;
  peaks: number[];
  audio_url: string;
  provenance: string;
  fixture?: boolean;
  lineage?: {operation?:string;combination_id?:string};
  origin?: 'mixed'|'generated'|'fixture'|'simulated'|'local';
  target_duration_seconds?: number;
  duration_deviation_seconds?: number;
  prompt?: string;
};

type SavedState = {
  savedIds: string[];
  annotations: Record<string, string>;
  selectedIds: string[];
  generatedIds: string[];
  currentBatchId?: string;
  prompt: string;
  count: number;
  durationSeconds?: number;
};
type Batch={id:string;prompt:string;count:number;duration?:number;status:string;reference_ids:string[];errors:string[];created_at?:string;references?:Sound[]};

const stages = ['Creative Brief', 'Sound Discovery', 'Moodboard', 'Combine', 'Music Layers', 'Add Instrument', 'Voice & Melody', 'Export'];
const symbols = ['✧', '◉', '▦', '⋈', '▷', '≋', '＋', '♩', '↗'];
const moods = ['Dreamy','Nostalgic','Warm acoustic','Dark cinematic','Late-night jazz','Ethereal','Playful groove','Raw & intimate','Driving drums','Soft piano','Lo-fi texture','Ambient synths'].map(phrase=>[phrase,phrase.toLowerCase()]);
const STORAGE = 'jamjar.moodboard.v1';
const demoMode = new URLSearchParams(window.location.search).get('demo') === '1';
const batchDate=new Intl.DateTimeFormat(undefined,{month:'short',day:'numeric',hour:'numeric',minute:'2-digit'});

function initialDraft():{state:Partial<SavedState>;error:string}{
  try {
    return {state:JSON.parse(localStorage.getItem(STORAGE)||'{}')||{},error:''};
  } catch {
    return {state:{},error:'Saved JamJar state could not be read.'};
  }
}

function App() {
  const [{state:draft,error:initialError}]=useState(initialDraft);
  const [layerSound,setLayerSound]=useState<Sound|null>(null);
  const [sounds, setSounds] = useState<Sound[]>([]);
  const [error, setError] = useState(initialError);
  const [generationError, setGenerationError] = useState('');
  const [active, setActive] = useState<Sound | null>(null);
  const [playing, setPlaying] = useState(false);
  const [time, setTime] = useState(0);
  const [page, setPage] = useState('Creative Brief');
  const [prompt, setPrompt] = useState(draft.prompt||'');
  const [count, setCount] = useState(String(draft.count??2));
  const [durationSeconds,setDurationSeconds]=useState(String(draft.durationSeconds??15));
  const [submitted, setSubmitted] = useState<{ prompt: string; count: number } | null>(null);
  const [loading, setLoading] = useState(false);
  const [includeExportLayers,setIncludeExportLayers]=useState(false);
  const [savedIds, setSavedIds] = useState<string[]>(draft.savedIds||[]);
  const [annotations, setAnnotations] = useState<Record<string, string>>(draft.annotations||{});
  const [selectedIds, setSelectedIds] = useState<string[]>(draft.selectedIds||[]);
  const [batches,setBatches]=useState<Batch[]>([]);
  const [currentBatchId,setCurrentBatchId]=useState(draft.currentBatchId||'');
  const [showLibrary,setShowLibrary]=useState(false);
  const audio = useRef<HTMLAudioElement>(null);
  const requestedCount=Number(count),requestedDuration=Number(durationSeconds);
  const validCount=Number.isInteger(requestedCount)&&requestedCount>=1&&requestedCount<=20;
  const validDuration=/^\d+(?:\.\d{1,3})?$/.test(durationSeconds)&&requestedDuration>=1&&requestedDuration<=380;

  useEffect(() => {
    fetch('/api/sounds')
      .then((response) => response.json())
      .then((items: Sound[]) => {
        setSounds(items);
      })
      .catch(() => setError('Could not reach the local audio library. Check that the backend is running.'));
    if(!demoMode)fetch('/api/generation-batches').then(r=>r.ok?r.json():[]).then((items:Batch[])=>{
      setBatches(items);setCurrentBatchId(id=>id||items[0]?.id||'');
    }).catch(()=>{});
  }, []);

  useEffect(() => {
    const state: SavedState = { savedIds, annotations, selectedIds, generatedIds:[], currentBatchId, prompt, count:validCount?requestedCount:2, durationSeconds:validDuration?requestedDuration:15 };
    localStorage.setItem(STORAGE, JSON.stringify(state));
  }, [savedIds, annotations, selectedIds, currentBatchId, prompt, count,durationSeconds]);

  const currentBatch=batches.find(batch=>batch.id===currentBatchId);
  const needsBatchCheck=currentBatch?.status==='unconfirmed';
  useEffect(()=>{
    if(!currentBatchId||demoMode||(!loading&&currentBatch?.status!=='running'))return;
    let active=true;
    let timer:number|undefined;
    async function refresh(){
      try {
        const response=await fetch(`/api/generation-batches/${currentBatchId}?include_references=true`);
        if(!response.ok)return;
        const batch:Batch=await response.json();
        const items=batch.references||[];
        if(!active)return;
        setBatches(old=>[batch,...old.filter(item=>item.id!==batch.id)]);
        if(items.length)setSounds(old=>[...old.filter(x=>!items.some(item=>item.id===x.id)),...items]);
      }catch{/* Retain the last successful catalog while polling. */}
      finally{if(active)timer=window.setTimeout(refresh,1400)}
    }
    void refresh();
    return()=>{active=false;window.clearTimeout(timer)};
  },[currentBatchId,currentBatch?.status,loading]);

  const toggle = async (sound: Sound) => {
    const element = audio.current;
    if (!element) return;
    if (active?.id === sound.id && !element.paused) {
      element.pause();
      return;
    }
    if (active?.id !== sound.id) {
      element.pause();
      element.src = sound.audio_url;
      setActive(sound);
      setTime(0);
    }
    try {
      document.querySelectorAll('audio').forEach(other=>{if(other!==element)other.pause()});
      await element.play();
    } catch {
      setError('Playback could not start. Please try again.');
    }
  };

  const annotate = (id: string, value: string) => setAnnotations((current) => ({ ...current, [id]: value }));
  const save = (id: string) => {
    setSavedIds((ids) => (ids.includes(id) ? ids : [...ids, id]));
    void requestPreparation(id,annotations[id]||'').catch(()=>{/* The card offers a retry. */});
  };
  const remove = (id: string) => {
    setSavedIds((ids) => ids.filter((value) => value !== id));
    setSelectedIds((ids) => ids.filter((value) => value !== id));
  };
  const select = (id: string) => setSelectedIds((ids) => (ids.includes(id) ? ids.filter((value) => value !== id) : [...ids, id]));

  const submitBrief = async (event: FormEvent) => {
    event.preventDefault();
    const cleanPrompt = prompt.trim();
    if (!cleanPrompt||!validCount||!validDuration) return;
    if (demoMode) {
      setGenerationError('');
      setSubmitted({ prompt: cleanPrompt, count:requestedCount });
      setPage('Sound Discovery');
      window.scrollTo(0, 0);
      return;
    }
    if (loading||currentBatch?.status==="running"||needsBatchCheck) return;
    setLoading(true);
    const id=crypto.randomUUID();
    const key=id.replaceAll('-','');
    setCurrentBatchId(key);setShowLibrary(false);
    setBatches(old=>[{id:key,prompt:cleanPrompt,count:requestedCount,duration:requestedDuration,status:'running',reference_ids:[],errors:[]},...old]);
    setPage('Sound Discovery');
    setGenerationError('');
    try {
      const response = await fetch('/api/generate', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ prompt: cleanPrompt, count:requestedCount, duration:requestedDuration,batch_id:id }),
      });
      const body = await response.json().catch(() => ({}));
      if (!response.ok) throw new Error(typeof body.detail === 'string' ? body.detail : 'Generation failed');
      const references = Array.isArray(body.references) ? body.references as Sound[] : [];
      if (!references.length) throw new Error('No references were returned.');
      setSounds((current) => [...current.filter((sound) => !references.some((item) => item.id === sound.id)), ...references]);
      setBatches(old=>[body.batch,...old.filter(item=>item.id!==key)]);
    } catch {
      setGenerationError('JamJar couldn’t finish this request. Check the batch before starting another.');
      try {
        const saved=await fetch(`/api/generation-batches/${key}`);
        if(saved.ok){const batch:Batch=await saved.json();setBatches(old=>[batch,...old.filter(item=>item.id!==key)])}
        else setBatches(old=>old.map(item=>item.id===key?{...item,status:'unconfirmed'}:item));
      }catch{setBatches(old=>old.map(item=>item.id===key?{...item,status:'unconfirmed'}:item))}
    } finally {
      setLoading(false);
    }
  };

  async function checkSubmittedBatch(){
    if(!currentBatchId)return;
    try{
      const response=await fetch(`/api/generation-batches/${currentBatchId}?include_references=true`);
      if(!response.ok)throw Error();
      const batch:Batch=await response.json();
      setBatches(old=>[batch,...old.filter(item=>item.id!==batch.id)]);
      const items=batch.references||[];
      setSounds(old=>[...old.filter(sound=>!items.some(item=>item.id===sound.id)),...items]);
      setGenerationError('');
    }catch{setGenerationError('The batch could not be confirmed. Check provider history before dismissing it.')}
  }

  function dismissUnconfirmedBatch(){
    setCurrentBatchId('');
    setGenerationError('');
  }

  const discoverSounds = demoMode?sounds.filter(sound=>sound.fixture).slice(0,submitted?.count===2?2:undefined):
    showLibrary?sounds:currentBatch?.reference_ids.flatMap(id=>sounds.filter(sound=>sound.id===id))||[];

  const renderCard = (sound: Sound, moodboard = false, index = 0) => (
    <article className={`card card-${index} reference-card`} key={sound.id}>
      <div className="art">
        <div className="orb" />
        <button className="play" aria-label={`${playing && active?.id === sound.id ? 'Pause' : 'Play'} ${sound.title}`} onClick={() => toggle(sound)}>{playing && active?.id === sound.id ? 'Ⅱ' : '▶'}</button>
      </div>
      <div className="card-content">
        <span className="tag">{sound.tags}</span>
        <h3>{sound.title}</h3><small>Reference · {sound.id.slice(-6)}</small>
        <p>{sound.description}</p>{sound.duration_deviation_seconds!=null&&Math.abs(sound.duration_deviation_seconds)>.005&&<p>Requested {sound.target_duration_seconds} s. Stable Audio returned {Number(sound.duration.toFixed(3))} s.</p>}
        <div className="wave">{sound.peaks.map((peak, position) => <i key={position} className={active?.id === sound.id && position / sound.peaks.length < time / sound.duration ? 'heard' : ''} style={{ height: `${Math.max(5, peak * 65)}px` }} />)}</div>
        <div className="card-meta"><span>{active?.id === sound.id ? fmt(time) : '0:00'} <span className="dim">/ {fmt(sound.duration)}</span></span><span>{sound.origin==='mixed'?'WAV · Mixed locally':sound.origin==='simulated'?'WAV · Simulated':sound.fixture?'WAV · Local fixture':sound.origin==='generated'?'WAV · Stable Audio':'WAV · Local audio'}</span></div>
        <label className="annotation-label" htmlFor={`annotation-${moodboard ? 'mood-' : ''}${sound.id}`}>What do you like about this?</label>
        <textarea id={`annotation-${moodboard ? 'mood-' : ''}${sound.id}`} className="annotation" value={annotations[sound.id] || ''} onChange={(event) => annotate(sound.id, event.target.value)} placeholder="e.g. I love the warm guitar rhythm and the soft piano, but not the drums." rows={3} />
        <div className="reference-actions">
          {moodboard && <button onClick={()=>{audio.current?.pause();setLayerSound(sound);setPage('Music Layers')}}>Open Music Layers</button>}
          {moodboard && <label className={`select-reference ${selectedIds.includes(sound.id) ? 'selected' : ''}`}><input type="checkbox" checked={selectedIds.includes(sound.id)} onChange={() => select(sound.id)} />{selectedIds.includes(sound.id) ? 'Selected' : 'Select for combination'}</label>}
          <button className={`save-button ${savedIds.includes(sound.id) ? 'saved' : ''}`} onClick={() => savedIds.includes(sound.id) ? undefined : save(sound.id)}>{savedIds.includes(sound.id) ? '✓ Saved' : 'Save to Moodboard'}</button>
          {moodboard && <button className="remove-button" onClick={() => remove(sound.id)}>Remove</button>}
        </div>
        <div className="provenance">{sound.provenance}{sound.lineage?.operation==='recording'&&<> · <a href={`/api/voice-notes/${sound.id}/original`}>Original recording</a></>}</div>
        {moodboard&&!sound.lineage?.combination_id&&<div className="reference-downloads">
          <a href={sound.audio_url} download={sound.title+'.wav'}>Download original WAV</a>
          <a href={`/api/sounds/${sound.id}/export?include_layers=true`}>Download with layers</a>
        </div>}
        {moodboard&&sound.lineage?.combination_id&&<div className="provenance"><a href={`/api/combinations/${sound.lineage.combination_id}/export`}>Download mix and aligned WAVs</a></div>}
        {moodboard&&<PreparationStatus id={sound.id} annotation={annotations[sound.id]||''}/>}
      </div>
    </article>
  );

  const brief = (
    <section className="creative-hero">
      <div className="eyebrow">JAMJAR · UNSEAL YOUR SOUND.</div>
      <h1>What's your <em>sound?</em></h1>
      <p className="intro">Describe a feeling, a sound, an instrument, or anything that inspires you.</p>
      <form className="vibe-form" onSubmit={submitBrief}>
        <label htmlFor="vision">Your creative brief <span>A few words can open a whole world.</span></label>
        <textarea id="vision" placeholder="Describe the music you're imagining..." value={prompt} onChange={(event) => setPrompt(event.target.value)} maxLength={2000} required rows={4} />
        <div className="mood-picker"><span>Need inspiration? Add a mood or texture.</span><div className="mood-chips">{moods.map(([label, value]) => <button type="button" key={label} onClick={() => { setPrompt(old=>old.toLowerCase().includes(value)?old:old.trim()?`${old.trim().replace(/[,;.]$/, '')}, ${value}`:value); setGenerationError(''); }}>{label}</button>)}</div></div>
        <fieldset><legend>How many ideas would you like to explore?</legend><div className="count-options">{[5, 10, 20, 2].map((value) => <label key={value} className={requestedCount === value ? 'chosen' : ''}><input type="radio" name="count" checked={requestedCount === value} onChange={() => { setCount(String(value)); setGenerationError(''); }} />{value === 2 ? '2 ideas · Small batch (uses credits)' : `${value} ideas`}</label>)}</div></fieldset>
        <div className="generation-fields">
          <label>Number of soundtracks <input type="number" min="1" max="20" step="1" required value={count} onChange={e=>setCount(e.target.value)}/></label>
          <label>Duration per soundtrack (seconds) <input type="number" min="1" max="380" step=".001" required value={durationSeconds} onChange={e=>setDurationSeconds(e.target.value)}/></label>
        </div>
        <p className="generation-limits">Choose 1–20 soundtracks, each 1–380 seconds. Use up to three decimal places.{!demoMode&&validCount&&<> Maximum {requestedCount*8} credits.</>}</p>
        {!validCount&&<p className="generation-error" role="status">Choose a whole number from 1 to 20 before submitting.</p>}
        {!validDuration&&<p className="generation-error" role="status">Enter a duration from 1 to 380 seconds with up to three decimal places.</p>}
        <div className="explore-row"><p>{demoMode ? <>Demo mode · no generation or charges.<br />Explore the existing local references.</> : <>Stable Audio results arrive as each reference is ready.<br />Larger batches take longer and use more credits.</>}</p><button className="explore-button" type="submit" disabled={!validCount||!validDuration||!prompt.trim() || loading || currentBatch?.status==="running" || needsBatchCheck}>{loading ? <><span className="spinner" />Creating sound references…</> : generationError&&!needsBatchCheck ? <>Start a new batch <span>↗</span></> : <>Explore sounds <span>↗</span></>}</button></div>
        {needsBatchCheck&&<div className="batch-actions"><button type="button" onClick={()=>void checkSubmittedBatch()}>Check submitted batch</button><button type="button" onClick={dismissUnconfirmedBatch}>Dismiss after checking provider history</button></div>}
        {generationError && <p className="generation-error" role="alert">{generationError}</p>}
      </form>
      <div className="journey">Creative Brief <span>→</span> Sound Discovery <span>→</span> Moodboard <span>→</span> Combine <span>→</span> Music Layers</div>
    </section>
  );

  const discovery = (
    <><h1>Find the sound<br />of your <em>next idea.</em></h1>
    {demoMode?<p className="demo-notice">Existing demo references · {submitted?.prompt||'Demo collection'}</p>:
      <div className="moodboard-toolbar"><label>Generation batches <select aria-label="Generation batches" value={showLibrary?'library':currentBatchId} onChange={e=>{
        setShowLibrary(e.target.value==='library');
        if(e.target.value!=='library')setCurrentBatchId(e.target.value);
      }}><option value="">Choose a batch</option>{batches.map(batch=><option key={batch.id} value={batch.id}>{batch.prompt.length>72?batch.prompt.slice(0,71)+"…":batch.prompt} · {batch.count} ideas{batch.created_at?' · '+batchDate.format(new Date(batch.created_at)):''}</option>)}<option value="library">Existing library</option></select></label></div>}
    {!demoMode&&!showLibrary&&currentBatch&&<div className="brief"><p>{currentBatch.prompt}</p><p role="status">{currentBatch.reference_ids.length} of {currentBatch.count} ready · {currentBatch.status}{currentBatch.duration&&<> · {currentBatch.duration} s requested per soundtrack</>}</p><details><summary>Batch details</summary><code>{currentBatch.id}</code></details></div>}
    {needsBatchCheck&&!showLibrary&&<div className="batch-actions"><button type="button" onClick={()=>void checkSubmittedBatch()}>Check submitted batch</button><button type="button" onClick={dismissUnconfirmedBatch}>Dismiss after checking provider history</button></div>}
    {!showLibrary&&!demoMode&&currentBatch?.errors.map(message=><p key={message} className="status-panel" role="alert">{message}</p>)}
    {!showLibrary&&!demoMode&&generationError&&currentBatch?.status!=='running'&&<p className="status-panel" role="alert">{generationError}</p>}
    <section aria-label="Sound discoveries"><div className="section-title"><h2>{showLibrary?'Existing library':demoMode?'Demo references':'Batch results'} <span>{discoverSounds.length}</span></h2></div><div className="cards">{discoverSounds.map((sound,index)=>renderCard(sound,false,index))}</div></section></>
  );

  const moodboard = savedIds.length === 0 ? <div className="empty-state"><span className="spark">✧</span><h1>Your Moodboard is empty.</h1><p>Save sounds you love while exploring and they'll appear here.</p><button onClick={() => setPage('Sound Discovery')}>Return to Sound Discovery →</button></div> : <><div className="eyebrow">YOUR EVOLVING COLLECTION</div><h1>Your <em>Moodboard.</em></h1><p className="intro">A collection of sounds and the details you want to carry forward.</p><div className="moodboard-toolbar"><span>{savedIds.length} saved {savedIds.length === 1 ? 'reference' : 'references'}</span>{selectedIds.length > 0 && <span className="selection-status">{selectedIds.length} sounds selected <button onClick={() => setPage('Combine')}>Combine selected sounds →</button></span>}</div><div className="cards">{sounds.filter((sound) => savedIds.includes(sound.id)).map((sound, index) => renderCard(sound, true, index))}</div></>;
  const exports=sounds.filter(sound=>savedIds.includes(sound.id));
  const selectedExports=exports.filter(sound=>selectedIds.includes(sound.id));
  const batchExports=selectedExports.length?selectedExports:exports;
  const exportOptions=new URLSearchParams(batchExports.map(sound=>['ids',sound.id]));
  if(includeExportLayers)exportOptions.set('include_layers','true');
  const exportPage=<section className="combine-workspace export-workspace">
    <h1>Export</h1>
    <p className="intro">Take your original recordings and combinations into your next session.</p>
    {exports.length?<>
      <section className="export-batch" aria-label="Batch download">
        <div><h2>{selectedExports.length?'Selected references':'Saved Moodboard references'}</h2>
          <p>{batchExports.length} {batchExports.length===1?'soundtrack':'soundtracks'} · separate folders and WAV manifests</p></div>
        <label><input type="checkbox" checked={includeExportLayers} onChange={event=>setIncludeExportLayers(event.target.checked)}/> Include available Music Layers</label>
        {batchExports.length<=30?<a className="export-primary" href={`/api/moodboard/export?${exportOptions}`}>Download Moodboard ZIP</a>:<p>Choose up to 30 references in Moodboard to export together.</p>}
      </section>
      <div className="export-list">{exports.map(sound=><article className="export-entry" key={sound.id}>
        <div><h2>{sound.title}</h2><p>{sound.id.slice(-6)} · {Number(sound.duration.toFixed(2))} s · {sound.origin==='mixed'?'Combination':'Soundtrack'}</p></div>
        {sound.lineage?.combination_id
         ?<a href={`/api/combinations/${sound.lineage.combination_id}/export`}>Download mix and aligned WAVs</a>
         :<div className="reference-downloads"><a href={sound.audio_url} download={sound.title+'.wav'}>Download original WAV</a>
           <a href={`/api/sounds/${sound.id}/export?include_layers=true`}>Download with layers</a></div>}
      </article>)}</div>
    </>:<div className="combination-preview"><p>Save a soundtrack or combination to your Moodboard to see it here.</p><button onClick={()=>setPage('Moodboard')}>Open Moodboard</button></div>}
  </section>;
  const placeholder = page==='Voice & Melody' ? <VoiceNotes<Sound> onSave={sound=>{setSounds(old=>[...old,sound]);setSavedIds(ids=>[...ids,sound.id])}}/> : page==='Add Instrument' ? <AddInstrument sources={sounds.filter(sound=>savedIds.includes(sound.id))} annotations={annotations} demoMode={demoMode} onSave={(sound:Sound)=>{setSounds(old=>[...old.filter(s=>s.id!==sound.id),sound]);save(sound.id);setPage('Moodboard')}}/> : page==='Combine' ? <Combine projectDuration={validDuration?requestedDuration:15} key={selectedIds.slice().sort().join(',')} sources={sounds.filter(s=>selectedIds.includes(s.id)&&savedIds.includes(s.id))} annotations={annotations} onSave={(sound:Sound)=>{setSounds(old=>[...old.filter(s=>s.id!==sound.id),sound]);save(sound.id);setPage('Moodboard')}}/> : page==='Music Layers' ? layerSound ? <MusicLayers key={layerSound.id} sound={layerSound} annotation={annotations[layerSound.id]||''}/> : <div className="placeholder"><h1>Music Layers</h1><p>Open a saved reference from your Moodboard to explore its instruments.</p><button onClick={()=>setPage('Moodboard')}>Open Moodboard</button></div> : <div className="placeholder"><h1>{page}</h1><p>This part of your creative workspace is coming in a later milestone.</p><button onClick={()=>setPage('Moodboard')}>Return to Moodboard</button></div>;

  return <div className="app"><aside><a className="brand" href="#" onClick={() => setPage('Creative Brief')} aria-label="JamJar home"><img src="/brand/jamjar-logo-transparent.png" alt="JamJar — unseal your sound." /></a><div className="workspace"><span className="workspace-icon">J</span><div>My first exploration<small>Local workspace</small></div></div><p className="nav-label">YOUR CREATIVE PROCESS</p><nav>{stages.map((stage, index) => <button key={stage} className={page === stage ? 'selected' : ''} onClick={() => setPage(stage)} aria-current={page === stage ? 'page' : undefined}><span className="nav-icon">{symbols[index]}</span>{stage}</button>)}</nav><div className="sidebar-bottom"><span className="dot" /> Local demo <small>Local music workspace</small></div></aside><div className="main"><header><div>Workspace <span>/</span> <strong>{page}</strong></div><span className="pill">✦ &nbsp; Preview edition</span></header><main>{page === 'Creative Brief' ? brief : page === 'Sound Discovery' ? discovery : page === 'Moodboard' ? moodboard : page === 'Export' ? exportPage : placeholder}</main><footer><span>JamJar · unseal your sound.</span><span>JAMJAR / EXPLORATION 001</span></footer></div><div className="transport"><div className="now"><span className="mini-art">♫</span><div><b>{active?.title || 'Your next idea is waiting'}</b><small>{active ? active.provenance : 'Choose a sound to start listening'}</small></div></div><button disabled={!active} className="transport-play" aria-label={playing ? 'Pause playback' : 'Resume playback'} onClick={() => active && toggle(active)}>{playing ? 'Ⅱ' : '▶'}</button><span className="clock">{fmt(time)}</span><input aria-label="Playback position" type="range" min="0" max={active?.duration || 15} step=".05" value={time} disabled={!active} onChange={(event) => { const value = +event.target.value; if (audio.current) audio.current.currentTime = value; setTime(value); }} /><span className="clock">{fmt(active?.duration || 0)}</span><span className="local-label">LOCAL AUDIO</span></div><audio ref={audio} onTimeUpdate={() => setTime(audio.current?.currentTime || 0)} onPlay={() => setPlaying(true)} onPause={() => setPlaying(false)} onEnded={() => setPlaying(false)} />{error && <div className="toast-error" role="alert">{error}<button onClick={() => setError('')}>Dismiss</button></div>}</div>;
}

function fmt(value: number) { return `${Math.floor(value / 60)}:${Math.floor(value % 60).toString().padStart(2, '0')}`; }

createRoot(document.getElementById('root')!).render(<App />);
