"""CC0 sampled-instrument fixture and offline SAM comparison."""
import os, json, time, hashlib, subprocess, urllib.request, urllib.parse
from pathlib import Path
import numpy as np
from scipy.io import wavfile
ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'experiments/sam_audio/runs/controlled_cc0'
SR=48000
SOURCES={
 'saxophone':('sgossner/VCSL','master','Aerophones/Reed Aerophones/Tenor Saxophone/Non-Vibrato/BrettTenor_NV_Main_C3_vl2_rr1.wav','LICENSE'),
 'flute':('sgossner/VSCO-2-CE','master','Woodwinds/Flute/susNV/LDFlute_susNV_A4_v1_1.wav','LICENSE'),
 'guitar':('facebookincubator/Meta-open-sound','main','systems/instruments/meta-nylon-guitar/ogg/INSGuitarNylon_StringA_Vel01Finger_C3_01.ogg','systems/instruments/meta-nylon-guitar/LICENSE')}
def decode(p):
 return np.frombuffer(subprocess.check_output(['ffmpeg','-v','error','-i',str(p),'-ac','1','-ar',str(SR),'-f','f32le','-']),dtype=np.float32).copy()
def prepare():
 OUT.mkdir(parents=True,exist_ok=False)
 raw=OUT/'sources'; raw.mkdir()
 manifest={}; stems=[]
 for name,(repo,branch,path,lic) in SOURCES.items():
  url='https://raw.githubusercontent.com/'+repo+'/'+branch+'/'
  p=raw/(name+Path(path).suffix)
  urllib.request.urlretrieve(url+urllib.parse.quote(path),p)
  urllib.request.urlretrieve(url+urllib.parse.quote(lic),raw/(name+'_LICENSE'))
  y=decode(p); active=np.flatnonzero(np.abs(y)>np.max(np.abs(y))*.02); y=y[active[0]:]
  stem=np.zeros(SR*15)
  interval={'saxophone':3.,'flute':2.5,'guitar':.75}[name]
  for k,start in enumerate(np.arange(0,15,interval)):
   ratio=2**([0,2,4,2,0,-2][k%6]/12)
   note=np.interp(np.arange(0,len(y),ratio),np.arange(len(y)),y)
   note=note[:int(interval*SR)]
   fade=min(960,len(note)//2); note[:fade]*=np.linspace(0,1,fade); note[-fade:]*=np.linspace(1,0,fade)
   pos=int(start*SR); n=min(len(note),len(stem)-pos); stem[pos:pos+n]+=note[:n]
  stem*=.08/np.sqrt(np.mean(stem**2)); stems.append(stem)
  manifest[name]={'source_url':url+urllib.parse.quote(path),'licence_url':url+urllib.parse.quote(lic),'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'licence':'CC0; see retained licence','processing':'trim leading silence, resample for pitch sequence, repeat with fades, equal RMS'}
 stems=np.array(stems); gain=min(1,.9/np.max(np.abs(stems.sum(axis=0)))); stems*=gain
 for name,y in zip(SOURCES,stems): wavfile.write(OUT/(name+'_truth.wav'),SR,y.astype(np.float32))
 wavfile.write(OUT/'mix.wav',SR,stems.sum(axis=0).astype(np.float32))
 (OUT/'sources.json').write_text(json.dumps(manifest,indent=2))
def run():
 os.environ.update(HF_HUB_CACHE=str(ROOT/'experiments/sam_audio/hf-cache/hub'),HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1')
 import mlx.core as mx
 from mlx_audio.sts.models.sam_audio import SAMAudio,save_audio
 m=SAMAudio.from_pretrained(str(ROOT/'experiments/sam_audio/models/sam-audio-small-fp16'))
 refs=np.array([decode(OUT/(n+'_truth.wav')) for n in SOURCES]).T.astype(float)
 rows=[]
 for i,name in enumerate(SOURCES):
  dest=OUT/name; dest.mkdir(exist_ok=False); mx.random.seed(42); mx.reset_peak_memory(); t=time.perf_counter()
  r=m.separate(audios=[str(OUT/'mix.wav')],descriptions=[{'guitar':'acoustic guitar'}.get(name,name)],ode_decode_chunk_size=50,ode_opt={'method':'midpoint','step_size':1/16})
  mx.eval(r.target,r.residual); elapsed=time.perf_counter()-t
  for key in ('target','residual'): save_audio(getattr(r,key)[0],str(dest/(key+'.wav')),sample_rate=SR)
  y=decode(dest/'target.wav').astype(float); s=refs[:,i]; proj=s*np.dot(y,s)/np.dot(s,s)
  sisdr=10*np.log10((np.dot(proj,proj)+1e-12)/(np.sum((y-proj)**2)+1e-12))
  coef=np.linalg.lstsq(refs,y,rcond=None)[0]
  row={'instrument':name,'seconds':elapsed,'metal_peak_GB':mx.get_peak_memory()/1e9,'si_sdr_db':sisdr,'reference_gains_sax_flute_guitar':coef.tolist(),'target_rms':float(np.sqrt(np.mean(y*y))),'duration':len(y)/SR}
  rows.append(row); print(row,flush=True); (OUT/'report.json').write_text(json.dumps(rows,indent=2))
if __name__=='__main__':
 import sys
 prepare() if sys.argv[1]=='prepare' else run()
