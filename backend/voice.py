"""Save an immutable local recording and a playable PCM view."""
import shutil
import subprocess
import uuid
import wave

from fastapi import APIRouter, HTTPException, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import FileResponse

from backend.layers import MODEL_LOCK, digest, write_json
from backend.storage import DATA_DIR, ROOT
import backend.layers as storage

LIMIT_BYTES = 20 * 1024 * 1024
LIMIT_SECONDS = 90


def base_layer(service,sound_id,source,duration,peaks,name):
    # Caller holds MODEL_LOCK. Prepared references retain their current composition.
    state=service.state(sound_id)
    if state:
        return state
    run='original'
    folder=storage.STORE/sound_id/run
    folder.mkdir(parents=True,exist_ok=True)
    copy=folder/'whole.wav'
    if not copy.exists():
        shutil.copyfile(source,copy)
    checksum=digest(source)
    layer=dict(id='whole',name=name,file=copy.name,duration=duration,peaks=peaks,sha256=digest(copy),
               silent=False,residual=False,relative_db=0,custom=False)
    write_json(folder/'manifest.json',dict(source_sha256=checksum,model='local-audio',operation='original audio',processing_seconds=0,layers=[layer]))
    state=dict(source_sha256=checksum,composition=[dict(run=run,file=copy.name,automatic=True)],
               auditions=[],attempts=[],manual_attempts=[],meaningful=[],complete=True,next_candidate=None)
    service.save(sound_id,state)
    return state


def router(row,public,register,metadata,service):
    api=APIRouter()

    def save(folder,sound_id,label,source_kind):
        original=folder/'original.upload'
        preview=folder/'playback.wav'
        try:
            subprocess.run(['ffmpeg','-nostdin','-v','error','-protocol_whitelist','file,pipe',
                           '-i',str(original),'-vn','-t','90.1','-ac','1','-ar','44100',
                           '-c:a','pcm_s16le',str(preview)],capture_output=True,check=True,timeout=30)
            with wave.open(str(preview),'rb') as audio:
                duration=audio.getnframes()/audio.getframerate()
        except (OSError, subprocess.SubprocessError, wave.Error):
            raise HTTPException(422,'Choose a recording that can be decoded as audio.') from None
        if not .25<=duration<=LIMIT_SECONDS:
            raise HTTPException(422,'Voice notes must last between 0.25 and 90 seconds.')
        checksum=digest(original)
        entry=dict(id=sound_id,title=label,description='Voice note saved locally.',
                   tags='Voice note',path=str(preview.relative_to(ROOT)),provenance='Local voice note · '+source_kind,
                   target_duration_seconds=max(1,round(duration,3)),
                   lineage=dict(operation='recording',method=source_kind,duration=duration,
                                original_asset=str(original.relative_to(ROOT)),source_sha256=checksum,playback_sha256=digest(preview)))
        register(entry)
        with MODEL_LOCK:
            _,peaks=metadata(sound_id)
            base_layer(service,sound_id,preview,duration,peaks,'Voice note')
        return public(entry)

    @api.post('/api/voice-notes',status_code=201)
    async def create(request:Request,name:str='Voice note',method:str='upload'):
        if method not in ('upload','microphone') or not name.strip() or len(name)>100:
            raise HTTPException(422,'Choose a name of up to 100 characters and a valid recording method.')
        sound_id='voice_'+uuid.uuid4().hex
        folder=DATA_DIR/'voice'/sound_id
        folder.mkdir(parents=True,exist_ok=False)
        written=0
        try:
            with (folder/'original.upload').open('xb') as handle:
                async for chunk in request.stream():
                    written+=len(chunk)
                    if written>LIMIT_BYTES:
                        raise HTTPException(413,'Voice notes are limited to 20 MB.')
                    handle.write(chunk)
            if not written:
                raise HTTPException(422,'Record or choose an audio file first.')
            return await run_in_threadpool(save,folder,sound_id,name.strip(),method)
        except BaseException:
            try:
                row(sound_id)
            except HTTPException as error:
                if error.status_code==404:
                    shutil.rmtree(folder)
            raise

    @api.get('/api/voice-notes/{sound_id}/original')
    def original(sound_id:str):
        lineage=row(sound_id).get('lineage') or {}
        if lineage.get('operation')!='recording':
            raise HTTPException(404,'Unknown voice note.')
        path=ROOT/lineage['original_asset']
        return FileResponse(path,media_type='application/octet-stream',filename=sound_id+'-original')

    return api
