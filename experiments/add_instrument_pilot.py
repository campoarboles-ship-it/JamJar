"""Approved one-submission pilot. Retrieval can be resumed without another POST."""
import argparse
import hashlib
import json
import re
import time

import requests
if __package__:
    from .test_generation import Experiment, ExperimentError, PROJECT_ROOT, SUBMIT, now, read_api_key, validate_key
else:
    from test_generation import Experiment, ExperimentError, PROJECT_ROOT, SUBMIT, now, read_api_key, validate_key

SOURCE=PROJECT_ROOT/'experiments/open_vocab/input/generated_jazz_trio.wav'
OUTPUT=PROJECT_ROOT/'data/add_instrument_pilot/jazz-soft-piano'
ENDPOINT='https://api.stability.ai/v2beta/audio/stable-audio/audio-to-audio'

class AudioPilot(Experiment):
    def __init__(self, *args, source=SOURCE, source_filename=None, source_mime="audio/wav", **kwargs):
        super().__init__(*args, **kwargs)
        self.source = source
        self.source_filename = source_filename
        self.source_mime = source_mime

    def submit(self,sound):
        item=self.report['sounds'][sound]
        item.update(status='submitting',started_at=now());self.save()
        fields={k:(None,str(v)) for k,v in item['parameters'].items()}
        started=time.monotonic()
        try:
            if self.source is None:
                response=self.session.post(SUBMIT,files=fields,timeout=(10,60),allow_redirects=False)
            else:
                with self.source.open('rb') as audio:
                    response=self.session.post(ENDPOINT,files=dict(fields,audio=(self.source_filename or self.source.name,audio,self.source_mime)),
                                               timeout=(10,60),allow_redirects=False)
        except requests.RequestException as error:
            self.event(sound,'submit',error=type(error).__name__,elapsed=time.monotonic()-started)
            raise ExperimentError('Submission outcome unknown. The pilot will not resubmit.') from None
        self.event(sound,'submit',response,elapsed=time.monotonic()-started)
        if response.status_code!=202:
            raise ExperimentError(f'Submission returned HTTP {response.status_code}. The pilot will not resubmit.')
        try:
            generation_id=response.json()['id']
        except (KeyError,ValueError,TypeError):
            raise ExperimentError('Submission returned no usable ID. Check the saved report.') from None
        if not isinstance(generation_id,str) or not re.fullmatch(r'[a-zA-Z0-9]{64}',generation_id):
            raise ExperimentError('Submission returned an unexpected ID. Check the saved report.')
        item.update(generation_id=generation_id,status='waiting',accepted_at=now());self.save()

def main():
    cli=argparse.ArgumentParser(description=__doc__)
    action=cli.add_mutually_exclusive_group(required=True)
    action.add_argument('--approved-one-call',action='store_true')
    action.add_argument('--resume-retrieval',action='store_true')
    args=cli.parse_args()
    key=read_api_key()
    if not validate_key(key):cli.error('Stability credential is missing or has invalid formatting')
    report_path=OUTPUT/'report.json'
    if args.resume_retrieval:
        report=json.loads(report_path.read_text())
        if (OUTPUT/'transformed-preview.wav').exists():cli.error('Result audio is already retained')
    else:
        source_hash=hashlib.sha256(SOURCE.read_bytes()).hexdigest()
        OUTPUT.mkdir(parents=True,exist_ok=False)
        params=dict(model='stable-audio-3',duration=15,output_format='wav',strength=.35,
                    prompt='Add soft felt piano chords as subtle accompaniment to this intimate acoustic jazz trio. '
                           'Follow the existing timing and harmony. Keep the existing tenor saxophone and fingerpicked guitar. No vocals.')
        report=dict(experiment='Audio-to-audio transformed mix pilot',created_at=now(),max_calls=1,
                    source_asset=str(SOURCE.relative_to(PROJECT_ROOT)),source_sha256=source_hash,
                    sounds={'pilot':dict(parameters=params,parent_sound_ids=['jazz'],
                        target_path=str(OUTPUT/'transformed-preview.wav'),status='not_submitted',events=[])})
    pilot=AudioPilot(key,report_path,report,timeout=120)
    try:
        pilot.run_sound('pilot',resume=args.resume_retrieval)
    except ExperimentError as error:
        print(error)
        return 1
    finally:
        pilot.session.close()
    if hashlib.sha256(SOURCE.read_bytes()).hexdigest()!=report['source_sha256']:
        raise RuntimeError('Source checksum changed')
    print('Saved transformed preview and report at data/add_instrument_pilot/jazz-soft-piano/')
    return 0

if __name__=='__main__':raise SystemExit(main())
