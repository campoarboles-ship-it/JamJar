export type Controls = {volume:number; mute:boolean; solo:boolean; removed:boolean};
export class LayerPlayer {
  context = new AudioContext();
  buffers = new Map<string,AudioBuffer>();
  gains = new Map<string,GainNode>();
  nodes: AudioBufferSourceNode[] = [];
  private scheduled = new Map<string,AudioBufferSourceNode>();
  private delays = new Map<string,number>();
  constructor(private readonly referenceTrack?:string){}
  offset=0; started=0; playing=false; duration=0;
  position(){return Math.min(this.duration,this.offset+(this.playing?Math.max(0,this.context.currentTime-this.started):0))}
  pause(){this.offset=this.position();this.nodes.forEach(n=>n.stop());this.nodes=[];this.scheduled.clear();this.playing=false}
  private refreshDuration(){
    const reference=this.referenceTrack?this.buffers.get(this.referenceTrack):undefined;
    this.duration=reference?.duration??Math.max(0,...[...this.buffers].map(([id,b])=>b.duration+(this.delays.get(id)||0)));
  }
  async load(layers:{id:string;audio_url:string}[]){
    const active=new Set(layers.map(l=>l.id));
    this.buffers.forEach((_,id)=>{if(!active.has(id)){this.buffers.delete(id);this.gains.get(id)?.disconnect();this.gains.delete(id)}});
    await Promise.all(layers.map(async l=>{if(!this.buffers.has(l.id)){
      const r=await fetch(l.audio_url);if(!r.ok)throw Error('Audio unavailable');
      this.buffers.set(l.id,await this.context.decodeAudioData(await r.arrayBuffer()));
    }}));
    this.refreshDuration();
  }
  private schedule(id:string,when:number,position:number){
    const buffer=this.buffers.get(id);
    if(!buffer)return;
    const localPosition=position-(this.delays.get(id)||0);
    const tail=this.duration-position-Math.max(0,-localPosition);
    if(localPosition>=buffer.duration||tail<=0)return;
    const source=this.context.createBufferSource();
    const gain=this.context.createGain();
    source.buffer=buffer;source.connect(gain);gain.connect(this.context.destination);gain.gain.value=0;
    this.gains.get(id)?.disconnect();this.gains.set(id,gain);
    this.nodes.push(source);this.scheduled.set(id,source);
    const start=when+Math.max(0,-localPosition), offset=Math.max(0,localPosition);
    if(this.referenceTrack)source.start(start,offset,Math.min(tail,buffer.duration-offset));
    else source.start(start,offset);
  }
  setDelay(id:string,delay:number,controls:Record<string,Controls>){
    if((this.delays.get(id)||0)===delay)return;
    this.delays.set(id,delay);this.refreshDuration();
    if(!this.playing)return;
    const old=this.scheduled.get(id);
    if(old){old.stop();this.nodes=this.nodes.filter(node=>node!==old);this.scheduled.delete(id)}
    this.schedule(id,Math.max(this.started,this.context.currentTime),this.position());
    this.update(controls);
  }
  update(controls:Record<string,Controls>){
    const solo=Object.values(controls).some(c=>c.solo&&!c.removed);
    this.gains.forEach((g,id)=>{const c=controls[id];g.gain.setTargetAtTime(c&&!c.removed&&!c.mute&&(!solo||c.solo)?c.volume:0,this.context.currentTime,.008)});
  }
  async play(controls:Record<string,Controls>){
    await this.context.resume(); if(this.playing)return;
    if(this.offset>=this.duration)this.offset=0;
    this.started=this.context.currentTime+.04;this.playing=true;
    this.buffers.forEach((_,id)=>this.schedule(id,this.started,this.offset));
    this.update(controls);
  }
  async seek(value:number,controls:Record<string,Controls>){const resume=this.playing;this.pause();this.offset=value;if(resume)await this.play(controls)}
  close(){this.pause();void this.context.close()}
}
