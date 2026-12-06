"""Export immutable reference WAVs and local, usable layers without running separation."""
import json
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import FileResponse
from starlette.background import BackgroundTask

from backend.layer_review import asset
from backend.layers import digest
from backend.storage import DATA_DIR


def wav_info(path):
    args = ['ffprobe','-v','error','-select_streams','a:0','-show_entries',
            'stream=sample_rate,channels,duration_ts,time_base,codec_name:format=format_name',
            '-of','json',str(path)]
    try:
        data=json.loads(subprocess.check_output(args,timeout=15,stderr=subprocess.DEVNULL))
        stream=data['streams'][0]
        rate=int(stream['sample_rate'])
        frames=int(stream['duration_ts'])
        if data['format']['format_name']!='wav' or stream['time_base']!=f'1/{rate}' or frames<=0:
            raise ValueError('Unexpected WAV sample count')
        return dict(sample_rate=rate,frames=frames,duration_seconds=frames/rate,
                    channels=stream['channels'],encoding=stream['codec_name'])
    except (OSError, subprocess.SubprocessError, IndexError, KeyError, ValueError):
        raise HTTPException(422,'A saved WAV could not be read.') from None


def filename(name):
    return re.sub(r'[^a-z0-9]+','-',name.lower()).strip('-')[:55] or 'soundtrack'


def aligned_copy(path, output, target):
    rate=target['sample_rate']
    frames=target['frames']
    try:
        subprocess.run(['ffmpeg','-nostdin','-v','error','-i',str(path),'-af',
                        f'aresample={rate},apad=whole_len={frames},atrim=end_sample={frames}',
                        '-c:a','pcm_f32le',str(output)],timeout=60,check=True,capture_output=True)
    except (OSError, subprocess.SubprocessError):
        raise HTTPException(422,'A layer could not be prepared at the original soundtrack’s sample rate.') from None


def router(row, service):
    api=APIRouter()

    def build(ids, include_layers):
        workspace=TemporaryDirectory(prefix='jamjar-reference-export-')
        directory=Path(workspace.name)
        archive=directory/'jamjar-references.zip'
        references=[]
        try:
            with ZipFile(archive,'w') as zip_file:
                for position,id in enumerate(ids,1):
                    item=row(id)
                    source=service.source(id)
                    original=wav_info(source)
                    original_hash=digest(source)
                    prefix=f'{position:02d}-{filename(item["title"])}-{id[-8:]}'
                    source_file=f'{prefix}/original.wav'
                    zip_file.write(source,source_file)
                    layers=[]
                    if include_layers:
                        for layer in service.catalog(id,show_all=False)['layers']:
                            if not layer['usable'] or layer.get('silent'):
                                continue
                            layer_run, file=layer['audio_url'].split('/')[-2:]
                            path=asset(id,dict(run=layer_run,file=file))
                            original_layer_hash=digest(path)
                            if layer.get('sha256') and original_layer_hash!=layer['sha256']:
                                raise HTTPException(409,'A cached layer has changed. Reopen Music Layers before exporting.')
                            info=wav_info(path)
                            normalized=(info['sample_rate'],info['frames'])!=(original['sample_rate'],original['frames'])
                            if normalized:
                                converted=directory/'aligned.wav'
                                aligned_copy(path,converted,original)
                                path=converted
                                info=wav_info(path)
                            export_name=f'{prefix}/layers/{len(layers)+1:02d}-{filename(layer["name"])}.wav'
                            zip_file.write(path,export_name)
                            review=layer.get('manual_review') or {}
                            quality=layer.get('quality') or {}
                            layers.append(dict(**info,id=layer['id'],name=layer['name'],file=export_name,
                                               sha256=digest(path),input_sha256=original_layer_hash,start_seconds=0,
                                               status=layer['status'],asset_run=layer_run,quality_status=quality.get('reason'),
                                               provenance=review or {'kind':layer['status']},resampled_or_fitted=normalized))
                            if normalized:
                                converted.unlink()
                    analysis=DATA_DIR/'combinations/analysis'/f'{original_hash}.json'
                    estimate=json.loads(analysis.read_text()) if analysis.is_file() else {}
                    lineage=item.get('lineage') or {}
                    reference=dict(**original,id=id,title=item['title'],file=source_file,sha256=original_hash,
                                   start_seconds=0,tempo_estimate_bpm=estimate.get('bpm') or None,
                                   provenance=item['provenance'],operation=lineage.get('operation'),
                                   simulated=bool(item.get('simulated') or lineage.get('simulated')),
                                   layers_requested=include_layers,layers=layers)
                    references.append(reference)
                    zip_file.writestr(f'{prefix}/manifest.json',json.dumps(reference,indent=2))
                zip_file.writestr('manifest.json',json.dumps(dict(references=references,
                    import_note='Within each soundtrack folder, put the WAV tracks at the same zero point. Disable auto-warp to preserve timing.'),indent=2))
        except Exception:
            workspace.cleanup()
            raise
        name=f'jamjar-{filename(references[0]["title"])}.zip' if len(ids)==1 else 'jamjar-moodboard.zip'
        return FileResponse(archive,media_type='application/zip',filename=name,background=BackgroundTask(workspace.cleanup))

    @api.get('/api/sounds/{sound_id}/export')
    def export(sound_id:str, include_layers:bool=False):
        return build([sound_id],include_layers)

    @api.get('/api/moodboard/export')
    def export_batch(ids:list[str]=Query(min_length=1,max_length=30), include_layers:bool=False):
        return build(list(dict.fromkeys(ids)),include_layers)

    return api
