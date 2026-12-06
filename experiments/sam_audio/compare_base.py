import hashlib,json,resource,time
from pathlib import Path
import mlx.core as mx
from mlx_audio.sts.models.sam_audio import SAMAudio,save_audio
ROOT=Path(__file__).resolve().parents[2]
SRC=ROOT/'experiments/open_vocab/input/generated_jazz_trio.wav'
SMALL=ROOT/'experiments/sam_audio/models/sam-audio-small-fp16'
BASE=ROOT/'experiments/sam_audio/models/sam-audio-base-fp16'
OUT=ROOT/'experiments/sam_audio/runs/base_jazz_trio'
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def run(model,path):
 start=time.perf_counter(); m=SAMAudio.from_pretrained(str(model)); loaded=time.perf_counter()-start
 report={'model':model.name,'load_seconds':loaded,'source_sha256':sha(SRC),'results':[]}
 for prompt in ('saxophone','acoustic guitar'):
  folder=OUT/prompt.replace(' ','_'); folder.mkdir(parents=True,exist_ok=False)
  mx.random.seed(42); mx.reset_peak_memory(); st=time.perf_counter()
  res=m.separate(audios=[str(SRC)],descriptions=[prompt],ode_decode_chunk_size=50,ode_opt={'method':'midpoint','step_size':1/16})
  mx.eval(res.target,res.residual); sec=time.perf_counter()-st
  for key in ('target','residual'): save_audio(getattr(res,key)[0],str(folder/f'{key}.wav'),sample_rate=m.sample_rate)
  report['results'].append({'prompt':prompt,'inference_seconds':sec,'metal_peak_bytes':mx.get_peak_memory(),'process_peak_rss_bytes':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,'folder':str(folder.relative_to(ROOT))})
  print(json.dumps(report['results'][-1]),flush=True)
 (OUT/f'{model.name}_report.json').write_text(json.dumps(report,indent=2))
if __name__=='__main__':
 OUT.mkdir(parents=True,exist_ok=True)
 # Each process keeps one model resident to keep peak memory representative.
 import sys
 run(BASE if sys.argv[1]=='base' else SMALL,OUT)
