import { FormEvent, useEffect, useRef, useState } from 'react';
import { createRoot } from 'react-dom/client';
import './style.css';
import './brand.css';
import {MusicLayers} from './MusicLayers';
import {Combine} from './Combine';
import {PreparationStatus,requestPreparation} from './preparation';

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
  origin?: 'mixed'|'generated'|'fixture'|'simulated'|'local';
  target_duration_seconds?: number;
  prompt?: string;
};

type SavedState = {
  savedIds: string[];
  annotations: Record<string, string>;
  selectedIds: string[];
  generatedIds: string[];
  prompt: string;
  count: number;
  durationSeconds?: number;
};

const stages = ['Creative Brief', 'Sound Discovery', 'Moodboard', 'Combine', 'Music Layers', 'Add Instrument', 'Voice & Melody', 'Export'];
const symbols = ['✧', '◉', '▦', '⋈', '▷', '≋', '＋', '♩', '↗'];
const moods = ['Dreamy','Nostalgic','Warm acoustic','Dark cinematic','Late-night jazz','Ethereal','Playful groove','Raw & intimate','Driving drums','Soft piano','Lo-fi texture','Ambient synths'].map(phrase=>[phrase,phrase.toLowerCase()]);
const STORAGE = 'jamjar.moodboard.v1';
const demoMode = new URLSearchParams(window.location.search).get('demo') === '1';

function App() {
  const [layerSound,setLayerSound]=useState<Sound|null>(null);
  const [sounds, setSounds] = useState<Sound[]>([]);
  const [error, setError] = useState('');
  const [generationError, setGenerationError] = useState('');
  const [partialError, setPartialError] = useState('');
  const [active, setActive] = useState<Sound | null>(null);
  const [playing, setPlaying] = useState(false);
  const [time, setTime] = useState(0);
  const [page, setPage] = useState('Creative Brief');
  const [prompt, setPrompt] = useState('');
  const [count, setCount] = useState(2);
  const [durationSeconds,setDurationSeconds]=useState(15);
  const [submitted, setSubmitted] = useState<{ prompt: string; count: number } | null>(null);
  const [loading, setLoading] = useState(false);
  const [hydrated, setHydrated] = useState(false);
  const [savedIds, setSavedIds] = useState<string[]>([]);
  const [annotations, setAnnotations] = useState<Record<string, string>>({});
  const [selectedIds, setSelectedIds] = useState<string[]>([]);
  const [generatedIds, setGeneratedIds] = useState<string[]>([]);
  const audio = useRef<HTMLAudioElement>(null);

  useEffect(() => {
    try {
      const raw = localStorage.getItem(STORAGE);
      if (raw) {
        const state = JSON.parse(raw) as Partial<SavedState>;
        setSavedIds(state.savedIds || []);
        setAnnotations(state.annotations || {});
        setSelectedIds(state.selectedIds || []);
        // Older builds could hydrate every generated library item into the
        // current discovery batch. Keep only a plausible current batch and
        // discard an over-broad migrated value.
        const storedGeneratedIds = Array.isArray(state.generatedIds) ? state.generatedIds : [];
        const storedCount = state.count || 5;
        setGeneratedIds(storedGeneratedIds.length <= storedCount ? storedGeneratedIds : []);
        setPrompt(state.prompt || '');
        setCount(state.count || 5);
        if(state.durationSeconds&&Number.isInteger(state.durationSeconds)&&state.durationSeconds>=12&&state.durationSeconds<=15)
          setDurationSeconds(state.durationSeconds);
        if (state.prompt) setSubmitted({ prompt: state.prompt, count: state.count || 5 });
      }
    } catch {
      setError('Saved JamJar state could not be read.');
    } finally {
      setHydrated(true);
    }
    fetch('/api/sounds')
      .then((response) => response.json())
      .then((items: Sound[]) => {
        setSounds(items);
      })
      .catch(() => setError('Could not reach the local audio library. Check that the backend is running.'));
  }, []);

  useEffect(() => {
    if (!hydrated) return;
    const state: SavedState = { savedIds, annotations, selectedIds, generatedIds, prompt, count, durationSeconds };
    localStorage.setItem(STORAGE, JSON.stringify(state));
  }, [hydrated, savedIds, annotations, selectedIds, generatedIds, prompt, count,durationSeconds]);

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
    if (!cleanPrompt) return;
    if (demoMode) {
      setGenerationError('');
      setPartialError('');
      setGeneratedIds([]);
      setSubmitted({ prompt: cleanPrompt, count });
      setPage('Sound Discovery');
      window.scrollTo(0, 0);
      return;
    }
    if (loading) return;
    setLoading(true);
    setGenerationError('');
    setPartialError('');
    try {
      const response = await fetch('/api/generate', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ prompt: cleanPrompt, count, duration: durationSeconds }),
      });
      const body = await response.json().catch(() => ({}));
      if (!response.ok) throw new Error(typeof body.detail === 'string' ? body.detail : 'Generation failed');
      const references = Array.isArray(body.references) ? body.references as Sound[] : [];
      if (!references.length) throw new Error('No references were returned.');
      setSounds((current) => [...current.filter((sound) => !references.some((item) => item.id === sound.id)), ...references]);
      // Discovery should show only the references returned by this request,
      // not every earlier batch in the local audio library.
      setGeneratedIds(references.map(sound=>sound.id));
      setSubmitted({ prompt: cleanPrompt, count });
      if (Array.isArray(body.errors) && body.errors.length) setPartialError(body.errors.join(' '));
      setPage('Sound Discovery');
      window.scrollTo(0, 0);
    } catch {
      setGenerationError('JamJar couldn’t create those sounds. Try again.');
    } finally {
      setLoading(false);
    }
  };

  const generated = sounds.filter((sound) => generatedIds.includes(sound.id));
  const discoverSounds = generated.length ? generated : sounds.filter((sound) => sound.fixture).slice(0, submitted?.count === 2 ? 2 : undefined);

  const renderCard = (sound: Sound, moodboard = false, index = 0) => (
    <article className={`card card-${index} reference-card`} key={sound.id}>
      <div className="art">
        <span className="art-index">0{index + 1} / SOUND STUDY</span>
        <div className="orb" />
        <span className="art-label">{String(index+1).padStart(2,'0')} / IDEA</span>
        <button className="play" aria-label={`${playing && active?.id === sound.id ? 'Pause' : 'Play'} ${sound.title}`} onClick={() => toggle(sound)}>{playing && active?.id === sound.id ? 'Ⅱ' : '▶'}</button>
      </div>
      <div className="card-content">
        <span className="tag">{sound.tags}</span>
        <h3>{sound.title}</h3><small>Reference · {sound.id.slice(-6)}</small>
        <p>{sound.description}</p>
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
        <div className="provenance">{sound.provenance}</div>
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
        <textarea id="vision" placeholder="Describe the music you're imagining..." value={prompt} onChange={(event) => setPrompt(event.target.value)} maxLength={2000} required rows={5} />
        <div className="mood-picker"><span>Need inspiration? Add a mood or texture.</span><div className="mood-chips">{moods.map(([label, value]) => <button type="button" key={label} onClick={() => { setPrompt(old=>old.toLowerCase().includes(value)?old:old.trim()?`${old.trim().replace(/[,;.]$/, '')}, ${value}`:value); setGenerationError(''); }}>{label}</button>)}</div></div>
        <fieldset><legend>How many ideas would you like to explore?</legend><div className="count-options">{[5, 10, 20, 2].map((value) => <label key={value} className={count === value ? 'chosen' : ''}><input type="radio" name="count" checked={count === value} onChange={() => { setCount(value); setGenerationError(''); }} />{value === 2 ? '2 ideas · Small batch (uses credits)' : `${value} ideas`}</label>)}</div></fieldset>
        <div className="explore-row"><p>{demoMode ? <>Demo mode · no generation or charges.<br />Explore the existing local references.</> : <>Real Stable Audio generation · usually around 15–30 seconds.<br />Two references are fastest. Larger batches take longer and use more credits.</>}</p><button className="explore-button" type="submit" disabled={!prompt.trim() || loading}>{loading ? <><span className="spinner" />Creating sound references…</> : generationError ? <>Try again <span>↗</span></> : <>Explore sounds <span>↗</span></>}</button></div>
        {generationError && <p className="generation-error" role="alert">{generationError}</p>}
      </form>
      <div className="journey">Creative Brief <span>→</span> Sound Discovery <span>→</span> Moodboard <span>→</span> Combine <span>→</span> Music Layers</div>
    </section>
  );

  const discovery = (
    <><div className="eyebrow">A LITTLE CURIOSITY. A NEW DIRECTION.</div><h1>Find the sound<br />of your <em>next idea.</em></h1><p className="intro">Listen, wander, and see what catches your ear.<br />Every great track starts with a small spark.</p><div className="brief"><div><span className="spark">✧</span><span><b>Your starting point</b><p>{submitted?.prompt || 'Browse our existing demo collection.'}</p></span></div><span className="subtle">{submitted ? `${submitted.count} references requested` : 'Demo collection'}</span></div>{partialError && <p className="error" role="alert">{partialError} Successful references are still available below.</p>}<p className="demo-notice">{generated.length ? 'Your audio library · See each card for its origin.' : `Existing demo references — these sounds were not generated from your prompt. Showing ${discoverSounds.length} available fixtures${submitted ? ` · Requested: ${submitted.count}` : ''}.`}</p><section aria-label="Sound discoveries"><div className="section-title"><h2>{generated.length ? 'Your generated sounds' : 'Sounds to explore'} <span>{discoverSounds.length}</span></h2><span>{generated.length ? 'Generated and locally mixed ideas' : 'Previously generated audio · 15-second ideas'}</span></div><div className="cards">{discoverSounds.map((sound, index) => renderCard(sound, false, index))}</div></section></>
  );

  const moodboard = savedIds.length === 0 ? <div className="empty-state"><span className="spark">✧</span><h1>Your Moodboard is empty.</h1><p>Save sounds you love while exploring and they'll appear here.</p><button onClick={() => setPage('Sound Discovery')}>Return to Sound Discovery →</button></div> : <><div className="eyebrow">YOUR EVOLVING COLLECTION</div><h1>Your <em>Moodboard.</em></h1><p className="intro">A collection of sounds and the details you want to carry forward.</p><div className="moodboard-toolbar"><span>{savedIds.length} saved {savedIds.length === 1 ? 'reference' : 'references'}</span>{selectedIds.length > 0 && <span className="selection-status">{selectedIds.length} sounds selected <button onClick={() => setPage('Combine')}>Combine selected sounds →</button></span>}</div><div className="cards">{sounds.filter((sound) => savedIds.includes(sound.id)).map((sound, index) => renderCard(sound, true, index))}</div></>;
  const placeholder = page==='Combine' ? <Combine projectDuration={durationSeconds} key={selectedIds.slice().sort().join(',')} sources={sounds.filter(s=>selectedIds.includes(s.id)&&savedIds.includes(s.id))} annotations={annotations} onSave={(sound:Sound)=>{setSounds(old=>[...old.filter(s=>s.id!==sound.id),sound]);save(sound.id);setPage('Moodboard')}}/> : page==='Music Layers' ? layerSound ? <MusicLayers key={layerSound.id} sound={layerSound} annotation={annotations[layerSound.id]||''}/> : <div className="placeholder"><h1>Music Layers</h1><p>Open a saved reference from your Moodboard to explore its instruments.</p><button onClick={()=>setPage('Moodboard')}>Open Moodboard</button></div> : <div className="placeholder"><h1>{page}</h1><p>This part of your creative workspace is coming in a later milestone.</p><button onClick={()=>setPage('Moodboard')}>Return to Moodboard</button></div>;

  return <div className="app"><aside><a className="brand" href="#" onClick={() => setPage('Creative Brief')} aria-label="JamJar home"><img src="/brand/jamjar-logo-transparent.png" alt="JamJar — unseal your sound." /></a><div className="workspace"><span className="workspace-icon">J</span><div>My first exploration<small>Local workspace</small></div></div><p className="nav-label">YOUR CREATIVE PROCESS</p><nav>{stages.map((stage, index) => <button key={stage} className={page === stage ? 'selected' : ''} onClick={() => setPage(stage)} aria-current={page === stage ? 'page' : undefined}><span className="nav-icon">{symbols[index]}</span>{stage}{!['Creative Brief', 'Sound Discovery', 'Moodboard', 'Music Layers', 'Combine'].includes(stage) && <span className="soon">Soon</span>}</button>)}</nav><div className="sidebar-bottom"><span className="dot" /> Local demo <small>Milestone 8 · Layers and duration</small></div></aside><div className="main"><header><div>Workspace <span>/</span> <strong>{page}</strong></div><span className="pill">✦ &nbsp; Preview edition</span></header><main>{page === 'Creative Brief' ? brief : page === 'Sound Discovery' ? discovery : page === 'Moodboard' ? moodboard : placeholder}</main><footer><span>JamJar · unseal your sound.</span><span>JAMJAR / EXPLORATION 001</span></footer></div><div className="transport"><div className="now"><span className="mini-art">♫</span><div><b>{active?.title || 'Your next idea is waiting'}</b><small>{active ? active.provenance : 'Choose a sound to start listening'}</small></div></div><button disabled={!active} className="transport-play" aria-label={playing ? 'Pause playback' : 'Resume playback'} onClick={() => active && toggle(active)}>{playing ? 'Ⅱ' : '▶'}</button><span className="clock">{fmt(time)}</span><input aria-label="Playback position" type="range" min="0" max={active?.duration || 15} step=".05" value={time} disabled={!active} onChange={(event) => { const value = +event.target.value; if (audio.current) audio.current.currentTime = value; setTime(value); }} /><span className="clock">{fmt(active?.duration || 0)}</span><span className="local-label">LOCAL AUDIO</span></div><audio ref={audio} onTimeUpdate={() => setTime(audio.current?.currentTime || 0)} onPlay={() => setPlaying(true)} onPause={() => setPlaying(false)} onEnded={() => setPlaying(false)} />{error && <div className="toast-error" role="alert">{error}<button onClick={() => setError('')}>Dismiss</button></div>}</div>;
}

function fmt(value: number) { return `${Math.floor(value / 60)}:${Math.floor(value % 60).toString().padStart(2, '0')}`; }

createRoot(document.getElementById('root')!).render(<App />);
