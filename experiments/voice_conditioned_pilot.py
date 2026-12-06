"""Run or recover a single explicitly approved audio-conditioned voice comparison."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import wave

from experiments.add_instrument_pilot import AudioPilot
from experiments.test_generation import ExperimentError, PROJECT_ROOT, now, read_api_key, validate_key

AUDIT=PROJECT_ROOT/'data/musical-fit-audit'
OUTPUT=AUDIT/'conditioned-piano'
PROMPT=('Keep the supplied voice note, with its melody, phrasing, pauses and ending audible at their existing times. '
        'Add only sparse, soft felt piano chords under the recording. Follow its rhythm by ear and leave space for the voice. '
        'Use a dry acoustic sound with gentle attacks and no other instruments, backing voices or effects.')


def analyze(folder, source, baseline):
    return subprocess.run([str(PROJECT_ROOT/'backend/.combine-venv/bin/python'),'-m',
                           'experiments.voice_fit',str(source),str(baseline),str(folder)],
                          cwd=PROJECT_ROOT,check=True,timeout=45)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    modes=parser.add_mutually_exclusive_group(required=True)
    modes.add_argument('--plan',action='store_true')
    modes.add_argument('--approved-one-call',action='store_true')
    modes.add_argument('--resume-retrieval',action='store_true')
    modes.add_argument('--analyze-existing',action='store_true')
    args=parser.parse_args()
    plan_path=AUDIT/'voice-plan.json'
    if not plan_path.is_file():
        parser.error('The approved local voice plan is missing.')
    plan=json.loads(plan_path.read_text())
    source_id=plan['source_id']
    source=PROJECT_ROOT/'data/voice'/source_id/'playback.wav'
    text_pilot=PROJECT_ROOT/'data/add_instrument'/plan['text_only_request']
    source_hash=sha256(source.read_bytes()).hexdigest()
    baseline=text_pilot/'preview.wav'
    prior=json.loads((text_pilot/'job.json').read_text())
    if source_hash!=plan['source_sha256'] or prior['source_sha256']!=source_hash or sha256(baseline.read_bytes()).hexdigest()!=prior['audio_sha256']:
        parser.error('The planned voice or saved text-only comparison changed.')
    with wave.open(str(source)) as wav:
        length=wav.getnframes()/wav.getframerate()
    if not 6<=length<=380 or source.stat().st_size>99_000_000:
        parser.error('The planned voice file is outside the provider upload bounds.')
    settings=dict(model='stable-audio-3',duration=round(length,3),output_format='wav',strength=.35,prompt=PROMPT)
    if args.plan:
        print(json.dumps(dict(source=str(source),source_bytes=source.stat().st_size,sha256=source_hash,
                    text_only=str(baseline),settings=settings,maximum_calls=1,maximum_credits=8),indent=2))
        return 0
    if args.analyze_existing:
        analyze(OUTPUT,source,baseline)
        return 0
    key=read_api_key()
    if not validate_key(key):
        parser.error('A valid Stability credential is not available.')
    report_path=OUTPUT/'provider.json'
    if args.resume_retrieval:
        report=json.loads(report_path.read_text())
        if report['source_sha256']!=source_hash or not report['sounds']['conditioned'].get('generation_id'):
            parser.error('A confirmed provider result ID for this recording is required.')
        if (OUTPUT/'conditioned-full-mix.wav').exists():
            parser.error('The original provider result is already saved. Use --analyze-existing.')
    else:
        OUTPUT.mkdir(parents=True,exist_ok=False)
        shutil.copyfile(baseline,OUTPUT/'text-only-piano.wav')
        report=dict(created_at=now(),source_id=source_id,source_sha256=source_hash,
                    max_calls=1,max_credits=8,text_only_request=prior['id'],
                    sounds={'conditioned':dict(parameters=settings,status='not_submitted',events=[],retain_duration_deviation=True,
                        parent_sound_ids=[source_id],target_path=str(OUTPUT/'conditioned-full-mix.wav'))})
    client=AudioPilot(key,report_path,report,source=source,timeout=180)
    try:
        client.run_sound('conditioned',resume=args.resume_retrieval)
    except ExperimentError as error:
        print(str(error))
        return 1
    finally:
        client.session.close()
    if sha256(source.read_bytes()).hexdigest()!=source_hash:
        raise RuntimeError('The source changed during the comparison.')
    analyze(OUTPUT,source,baseline)
    return 0


if __name__=='__main__':
    raise SystemExit(main())
