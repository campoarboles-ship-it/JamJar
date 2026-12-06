"""Bounded two-by-two comparison of independently sampled Stable Audio batches."""
import argparse
import json
from pathlib import Path
import subprocess

from backend.batch_plan import plan_batch
from backend.compatibility import assess
from experiments.add_instrument_pilot import AudioPilot
from experiments.test_generation import ExperimentError, PROJECT_ROOT, now, read_api_key, validate_key

BRIEF='An upbeat Christmas rock instrumental with punchy drums, warm electric bass and melodic saxophone.'
OUT=PROJECT_ROOT/'data/musical-fit-audit/batch-ab'
SEEDS=(271318,383517)


def prepare():
    shared=plan_batch(BRIEF,2)
    sounds={}
    for group,prompts in (('independent',[BRIEF]*2),('coordinated',shared['provider_prompts'])):
        for index,prompt in enumerate(prompts):
            name=f'{group}-{index+1}'
            sounds[name]=dict(status='not_submitted',events=[],retain_duration_deviation=True,target_path=str(OUT/f'{name}.wav'),
                parameters=dict(model='stable-audio-3',output_format='wav',duration=15,steps=8,cfg_scale=1,
                                prompt=prompt,seed=SEEDS[index]))
    return dict(created_at=now(),brief=BRIEF,plan=shared,max_calls=4,max_credits=32,sounds=sounds)


def inspect(report):
    runner=PROJECT_ROOT/'backend/combine_runner.py'
    python=PROJECT_ROOT/'backend/.combine-venv/bin/python'
    comparison={}
    for group in ('independent','coordinated'):
        parts=[]
        for index in (1,2):
            name=f'{group}-{index}'
            item=report['sounds'][name]
            if item['status']!='succeeded' or not Path(item['target_path']).is_file():
                continue
            path=item['target_path']
            parts.append(dict(sound_id=name,path=path,source_path=path,name='Full mix',residual=False,delay_seconds=0))
        if len(parts)!=2:
            continue
        output=OUT/(group+'-one-pass')
        output.mkdir(exist_ok=True)
        job=dict(components=parts,parents=[part['sound_id'] for part in parts],mode='balanced',
                 recipe=dict(region_seconds=6,target_duration_seconds=6,extend_loop=False,preserve_pitch=True))
        (output/'job.json').write_text(json.dumps(job,indent=2))
        subprocess.run([str(python),str(runner),str(output)],cwd=PROJECT_ROOT,check=True,timeout=60)
        result=json.loads((output/'result.json').read_text())
        estimates={part['sound_id']:part['analysis'] for part in result['components']}
        tempos=[track['bpm'] for track in estimates.values()]
        comparison[group]=dict(tracks=[dict(id=part['sound_id'],**part['analysis'],tempo_ratio=part['tempo_ratio'])
                                      for part in result['components']],
                               tempo_spread_bpm=max(tempos)-min(tempos),mixed_duration=result['duration'],
                               preview=str(output/'mix.wav'),advice=assess(parts,estimates,dict(mode='balanced')))
    (OUT/'comparison.json').write_text(json.dumps(comparison,indent=2))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    modes=parser.add_mutually_exclusive_group(required=True)
    modes.add_argument('--plan',action='store_true')
    modes.add_argument('--approved-four-calls',action='store_true')
    modes.add_argument('--resume-retrieval',action='store_true')
    modes.add_argument('--analyze-existing',action='store_true')
    args=parser.parse_args()
    report_path=OUT/'provider.json'
    if args.plan:
        print(json.dumps(prepare(),indent=2))
        return 0
    if args.analyze_existing:
        inspect(json.loads(report_path.read_text()))
        return 0
    key=read_api_key()
    if not validate_key(key):
        parser.error('A valid Stability credential is not available.')
    if args.resume_retrieval:
        report=json.loads(report_path.read_text())
        names=[name for name,item in report['sounds'].items() if item.get('generation_id') and not Path(item['target_path']).exists()]
    else:
        OUT.mkdir(parents=True,exist_ok=False)
        report=prepare()
        names=list(report['sounds'])
    client=AudioPilot(key,report_path,report,source=None,timeout=150)
    try:
        for name in names:
            try:
                client.run_sound(name,resume=args.resume_retrieval)
            except ExperimentError as error:
                print(f'{name}: {error}')
                if not report['sounds'][name].get('generation_id'):
                    print('Submission was not confirmed. Remaining requests were not attempted.')
                    break
    finally:
        client.session.close()
    inspect(report)
    return 0


if __name__=='__main__':
    raise SystemExit(main())
