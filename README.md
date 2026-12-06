# JamJar

Download untouched WAVs or available layers from each saved reference, or group your Moodboard selection in a ZIP from Export. Combine flags large tempo differences and offers a short first pass for listening. Multi-idea generation sends shared musical guidance to Stability AI in the background to encourage closer tempos while keeping distinct arrangements. Set `JAMJAR_COORDINATED_BATCH=0` when launching the backend to disable it. Add Instrument now sends the exact selected original WAV/MP3 and instrument direction to Stability audio-to-audio. Transformed mixes remain comparison-only; extracted candidates require listening before saving. Both cached conditioned tests failed acceptance. [Current Add Instrument evidence](docs/evidence/add-instrument-conditioned.md) [Musical-fit evidence](docs/evidence/jamjar-musical-fit.md)

Open **Search details and audio** in Music Layers and use **Add to Music Layers** beside any playable SAM result. JamJar keeps the exact WAV, retires overlapping layers in the current arrangement and offers **Restore previous arrangement**. The layer also appears in Combine. Add Instrument provides shared playback, a manual offset and local audition rendering for extracted candidates. New requests explicitly upload the selected original to Stability; historical text-only candidates remain available. See the [audition and export milestone evidence](docs/evidence/jamjar-audition-export.md).

Milestone 8 prepares layers locally when a reference is saved. In Combine, Play starts a shared audition and Unmask adds another layer at its current position. Layer timing provides independent offsets. Advanced alignment can repeat a chosen region to 15 seconds. See [listening results and controls](docs/evidence/milestone8.md).

Milestone 7 adds compatibility review before rendering, key/mode corrections and Preserve original pitch in Advanced alignment. Review [findings](docs/evidence/milestone7.md) and [local listening pairs](data/milestone7/listen.html). Startup commands are unchanged. Default musical matching is not demonstrated to improve; use warnings and auditions to guide correction.

Milestone 6: audition individual ingredients, select timing/harmony leaders and adjust short preview regions in Combine. Recipe edits mark the preview outdated until rebuilt; drafts and layer controls survive navigation. Review [the findings](docs/evidence/milestone6.md) and [local A/B listening page](data/milestone6/listen.html). Existing startup commands and dependencies are unchanged. No claim of automatic chord/downbeat matching is made.

Milestone 5: select 2+ Moodboard references → Combine → choose ingredients and adaptation → preview → Save to Moodboard. Combination is local and makes no Stability calls. Install its isolated dependencies once: `python3.11 -m venv backend/.combine-venv`, then `backend/.combine-venv/bin/pip install -r backend/combine-requirements.txt`. Existing frontend/backend startup commands remain unchanged. See [combination evidence](docs/evidence/milestone5.md).

Milestone 4.1 adds automatic Music Layers discovery. Open a saved reference to see cached Demucs stems; JamJar uses the annotation, then the original generation prompt, to search for up to two missing instruments in Background / Other with the existing SAM Base model. Prompt mentions are search evidence, not proof of an audible instrument. Failed signal checks leave the residual unchanged. Manual “Find another instrument” remains available.

Milestone 4 adds **Open Music Layers** on saved Moodboard cards. Separate with Demucs, then use shared play/pause/seek, volume, mute, solo, remove/restore and reset. **Find another instrument** invokes installed SAM Base; original-mix and dedicated-stem extractions are separate auditions. Quiet stems are hidden until **Show all layers** is checked. Outputs cache under `data/separated/`. Set `JAMJAR_SAM_MODEL=small` before starting the backend for the optional existing Small model. Existing startup commands are unchanged. Generation now accepts 2/5/10/20 with at most two requests running concurrently; `/?demo=1` spends no credits. See [Milestone 4 evidence](docs/evidence/milestone4.md).

**Current brand and Milestone 3:** JamJar — "unseal your sound." Official logo: `frontend/public/brand/jamjar-logo.png`. Creative Brief → real Stable Audio generation → Sound Discovery → Moodboard is functional locally. Use `/?demo=1` for fixture-only rehearsal without API charges.

JamJar is an AI-powered creative exploration and music pre-production web application. Start with a written vision, explore musical interpretations, collect favourite ideas, and develop a layered sketch with reusable creative lineage.

Creative Brief, Discovery, Moodboard, Music Layers, Combine, experimental Add Instrument and local voice notes are available. Download the mix, aligned ingredient WAVs and render manifest from a current Combine preview or a saved combination. In a DAW, place the ingredient WAVs on individual tracks at the same start point. Use the mix WAV as a reference with its track muted during stem playback. For Live, disable automatic warping when importing. [Ableton's stem import instructions](https://help.ableton.com/hc/en-us/articles/360000843404-Importing-and-exporting-stems)

## Run the local application

From this project directory, open two terminals.

Terminal 1 — backend:

```sh
cd "/Users/santiagocampo/Documents/ChatGPT/Music Tech Hackathon"
backend/.venv/bin/uvicorn backend.app:app --host 127.0.0.1 --port 8000
```

Terminal 2 — frontend:

```sh
cd "/Users/santiagocampo/Documents/ChatGPT/Music Tech Hackathon"
npm --prefix frontend run dev
```

Open [JamJar](http://127.0.0.1:5173). Stop each server with Ctrl+C. Vite proxies `/api` to FastAPI. Live generation reads `STABILITY_API_KEY` from the project-root `.env`. The [demo](http://127.0.0.1:5173/?demo=1) uses local audio without charges.

Dependencies are installed in isolated `backend/.venv` and `frontend/node_modules`. On a fresh checkout, use Python 3.11 and Node 22.12+:

```sh
python3.11 -m venv backend/.venv
backend/.venv/bin/pip install -r backend/requirements.txt
npm --prefix frontend ci
npm --prefix frontend run build
```

Keep the original three WAVs at the paths listed in `backend/app.py`; audio is deliberately not copied or committed. Generated WAVs are stored in ignored `data/generated_audio/`. The interface offers play/pause, one preview at a time, actual waveform peaks, seek/progress, generated/demo provenance, responsive navigation, annotations, Moodboard save/remove/multi-select and browser-local persistence. Separation, combination, database persistence and exports remain outside this milestone.

Browser test (uses installed macOS Google Chrome): `cd frontend && npx playwright test --workers=1`, with both servers running. Screenshots are in `docs/evidence/`. Browser playback tests verify media progress, not subjective listening quality.

See [experiments/README.md](experiments/README.md) for the separate completed feasibility experiments and their commands. Application playback uses existing results; no paid generation was run for Milestone 1.

## Planning documents

| Document | Purpose |
| --- | --- |
| [PRODUCT_SPEC.md](PRODUCT_SPEC.md) | Product workflows, interaction semantics, design baseline, requirements, and acceptance criteria. |
| [ARCHITECTURE.md](ARCHITECTURE.md) | Proposed components, data model, immutable audio storage, jobs, API boundaries, and audio pipelines. |
| [TASKS.md](TASKS.md) | Implementation sequence, dependencies, feasibility gates, and tests for every milestone. |
| [AGENTS.md](AGENTS.md) | Instructions for future engineering work, including the current prohibition on implementation. |

## Intended experience

1. Describe a creative vision and generate 5, 10, or 20 audio interpretations.
2. Audition and annotate results in Discover, save favourites, and generate more.
3. Curate a persistent central moodboard with editable notes and multi-selection.
4. Combine complete sounds or annotated favourite elements with adjustable musical adaptation.
5. Preview and save new creations with parent IDs and reusable lineage.
6. Develop synchronized Music Layers with volume, mute, solo, delete, undo, reset, and non-destructive versions.
7. Request any instrument with instructions, matching, prominence, and alternative independent takes.
8. Record/upload Voice & Melody ideas, adapt voice to music or music to voice, and optionally apply engineering.
9. Export project references, sketches, stems, and a creative brief.

The interface is a premium minimalist creative workspace with charcoal navigation, plum, magenta, pink and coral accents, waveform cards, and instrument icons. It is not a traditional DAW. Finalised design changes require user approval; detailed screen assets have not yet been supplied.

## Proposed stack

| Area | Technology |
| --- | --- |
| Interface | React, TypeScript, Vite, Tailwind CSS |
| API and durable metadata | FastAPI, SQLite |
| Local persistence | Backend-managed audio files; browser local storage for preferences/drafts |
| Generation | Stable Audio 3 API through the backend |
| Audio processing | Demucs, Librosa, FFmpeg |
| Browser playback | Web Audio API |

The proposed first release runs locally for one user. Generation needs internet access and backend-held provider credentials. Provider capabilities, dependency versions, hardware limits, and musical quality must be validated before promising advanced matching or isolation.

## Engineering commitments

- Never overwrite original audio; every transformation creates a derivative.
- Preserve parent sound IDs, operation settings, annotation snapshots, and immutable saved versions.
- Keep API credentials out of frontend bundles, browser storage, logs, and exports.
- Distinguish extraction, recreation, transformation, and mixing; label simulations throughout their descendants and exports.
- Test every milestone, including listening checks where musical quality matters.
- Preserve the approved product design and obtain approval before changing it.

## Implementation path

Current authorization covers Milestones 1–3 only. Stop for review before separation/layers, combination and optional enhancements. [TASKS.md](TASKS.md) retains the full product plan.

Advanced favourite-element reuse, isolated arbitrary instruments, and precise melody adaptation are feasibility gates, not assumed capabilities of the stack. A blocked capability requires an explicit decision; a simulated demo cannot satisfy its real acceptance criteria.

Database, processing integrations, production job infrastructure, and deployment remain outside Milestone 1. Chargeable API requests require explicit user approval.
