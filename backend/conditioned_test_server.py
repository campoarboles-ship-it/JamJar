"""Isolated browser-test server. Provider HTTP and extraction are deterministic fakes."""
import atexit
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
from unittest.mock import Mock

import requests
from backend import app as api, add_instrument as add
from backend.test_layer_workflow import tone
from backend.test_add_instrument_conditioned import candidate_fixture
from experiments.add_instrument_pilot import AudioPilot, ENDPOINT

if api.DATA_DIR == api.ROOT/'data':
    raise RuntimeError('Set JAMJAR_DATA_DIR to an isolated test folder.')
api.DATA_DIR.mkdir(parents=True,exist_ok=True)
root=Path(tempfile.mkdtemp(prefix='conditioned-browser-',dir=api.DATA_DIR))
atexit.register(shutil.rmtree,root,ignore_errors=True)
add.STORE=root/'jobs'
import backend.layers as layers
layers.STORE=root/'layers'
entries=[]
for id in ('test-music','test-voice'):
    audio=root/(id+'.wav');audio.write_bytes(tone(8,197))
    original=audio
    if id=='test-voice':
        original=root/'original.mp3'
        subprocess.run(['ffmpeg','-v','error','-i',str(audio),str(original)],check=True)
    entries.append(dict(id=id,title=id,description='Synthetic browser fixture',tags='Test fixture',provenance='Synthetic test only',duration=8,
        path=str(audio.relative_to(api.ROOT)),lineage=dict(operation='recording' if id=='test-voice' else 'generation',
        original_asset=str(original.relative_to(api.ROOT)),source_sha256=add.digest(original))))
api.GENERATED=entries
calls=[]

def post(session,endpoint,files,**options):
    assert endpoint==ENDPOINT
    content=files['audio'][1].read()
    import hashlib
    calls.append(dict(endpoint=endpoint,sha256=hashlib.sha256(content).hexdigest(),mime=files['audio'][2],
                      parameters={k:v[1] for k,v in files.items() if k!='audio'}))
    return Mock(status_code=202,headers={},json=lambda:{'id':'b'*64})

def poll(experiment,sound):
    item=experiment.report['sounds'][sound]
    path=Path(item['target_path']);path.write_bytes(tone(8,317))
    item.update(status='succeeded',sha256=add.digest(path),audio_metadata={'format':{'duration':'8'}})

# Fail closed: any unexpected network method remains prohibited in this server.
requests.Session.post=post
requests.Session.get=lambda *a,**kw: (_ for _ in ()).throw(RuntimeError('Network disabled'))
AudioPilot.poll=poll
add.read_api_key=lambda:'synthetic-key'
add.validate_key=lambda _:True
add.source_guidance=lambda *args:dict(duration=8,onset_seconds=0,last_activity_seconds=8,phrases=[[0,8]])
add.isolate=candidate_fixture
app=api.app

@app.get('/api/test-conditioned-receipt')
def receipt():
    return dict(calls=calls, sources={entry['id']:entry['lineage']['source_sha256'] for entry in entries})
