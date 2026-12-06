import {createHash} from 'node:crypto';
import {test,expect} from '@playwright/test';

test.use({launchOptions:{executablePath:'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
 args:['--use-fake-device-for-media-stream','--use-fake-ui-for-media-stream']}});

const reviewCases=['generated_1fc44ac2bf82','generated_3c72db6a5e55'];
for(const id of reviewCases){
 test('add each exact cached SAM file and use it in Combine '+id,async({page})=>{
  test.skip(!process.env.JAMJAR_REVIEW_FIXTURES,'Requires cached reconstructed-jazz audio in the isolated catalog.');
  test.setTimeout(25_000);
  await page.addInitScript(id=>{
   if(sessionStorage.getItem('search-test-seeded'))return;
   sessionStorage.setItem('search-test-seeded','1');
   localStorage.setItem('jamjar.moodboard.v1',JSON.stringify({
    savedIds:[id,'controlled_cc0'],selectedIds:[id,'controlled_cc0'],annotations:{[id]:'Keep saxophone',controlled_cc0:'Keep saxophone'},count:2
   }));
  },id);
  await page.goto('/');
  const nav=(name:string)=>page.locator('nav').getByRole('button',{name}).click();
  const catalog=()=>page.request.get('/api/references/'+id+'/layers?show_all=true').then(r=>r.json());
  async function openLayers(){
   await nav('Moodboard');
   await page.locator('article').filter({has:page.getByRole('heading',{name:/Sound Idea/})}).getByRole('button',{name:'Open Music Layers'}).click();
   await page.getByText('Search details and audio',{exact:true}).click();
  }
  await openLayers();
  const before=await catalog();
  const attempt=page.locator('.attempt-review').filter({has:page.getByText('saxophone · Background / Other',{exact:true})}).first();
  const original=(await page.request.get('/api/sounds/'+id+'/audio').then(r=>r.body()));
  const undo=page.getByRole('button',{name:'Restore previous arrangement',exact:true});
  for(const label of ['Search input','Estimated target','Remaining audio']){
   const choice=attempt.locator('.search-audio-row').filter({hasText:label});
   const path=(await choice.locator('audio').getAttribute('src'))!;
   const response=await page.request.get(path);
   expect(response.ok()).toBe(true);
   const bytes=await response.body();
   const addedButton=choice.getByRole('button',{name:'Added to Music Layers',exact:true});
   if(!await addedButton.count()){
    await choice.getByRole('button',{name:'Add to Music Layers',exact:true}).click();
   }
   await expect(addedButton).toBeDisabled();
   const result=await catalog();
   const matching=result.layers.filter((l:any)=>l.usable&&l.sha256===createHash('sha256').update(bytes).digest('hex'));
   expect(matching).toHaveLength(1);
   const layer=matching[0];
   expect(layer.duration).toBeGreaterThan(14);
   const layerBytes=await page.request.get(layer.audio_url).then(r=>r.body());
   expect(layerBytes.equals(bytes)).toBe(true);
   const duplicate=await page.request.post(path).then(r=>r.json());
   expect(duplicate.revision).toBe(result.revision);
   if(layer.review_id?.startsWith('search_')){
    for(const replaced of layer.manual_review.replaced_layer_ids){
     expect(result.layers.some((item:any)=>item.id===replaced&&item.usable)).toBe(false);
    }
    if(label!=='Remaining audio'){
     await undo.click();
     await expect(undo).toHaveCount(0);
    }
   }
  }
  await page.reload();
  await openLayers();
  await expect(attempt.locator('.search-audio-row').filter({hasText:'Remaining audio'})
   .getByRole('button',{name:'Added to Music Layers',exact:true})).toBeDisabled();
  const added=page.locator('.layer-row').filter({has:page.getByRole('button',{name:/Mute Saxophone search.*remaining audio/i})});
  await added.getByRole('button',{name:'Rename',exact:true}).click();
  await added.getByLabel('Layer name').fill('Jazz residual audition');
  await added.getByRole('button',{name:'Save name'}).click();
  await expect(page.getByRole('button',{name:'Solo Jazz residual audition'})).toBeVisible();
  await page.evaluate(()=>{
   const writes: number[]=[];
   (window as any).gainWrites=writes;
   const target=AudioParam.prototype.setTargetAtTime;
   AudioParam.prototype.setTargetAtTime=function(value,...args){
    writes.push(value);return target.call(this,value,...args);
   };
  });
  await page.getByRole('button',{name:'Play layers',exact:true}).click();
  await expect(page.getByRole('button',{name:'Pause layers',exact:true})).toBeVisible();
  await expect.poll(()=>page.evaluate(()=>(window as any).gainWrites.filter((value:number)=>value>0).length)).toBeGreaterThanOrEqual(2);
  await nav('Combine');
  await page.getByRole('checkbox',{name:/Jazz residual audition/}).check();
  await page.getByRole('button',{name:/Play Saxophone/}).first().click();
  await page.getByRole('button',{name:/Unmask Jazz residual audition/}).click();
  await expect(page.getByRole('button',{name:/Mute Jazz residual audition/})).toBeVisible();
  await page.getByRole('button',{name:/Play Jazz residual audition/}).click();
  await expect(page.getByRole('button',{name:'Pause audition',exact:true})).toBeEnabled();
  await nav('Music Layers');
  await undo.click();
  await expect(undo).toHaveCount(0);
  expect((await catalog()).revision).toBe(before.revision);
  expect((await page.request.get('/api/sounds/'+id+'/audio').then(r=>r.body())).equals(original)).toBe(true);
 });
}

test('record locally and audition a saved voice note in Combine',async({page,context})=>{
 test.skip(!process.env.JAMJAR_REVIEW_FIXTURES,'Requires an isolated catalog.');
 await context.grantPermissions(['microphone']);
 await page.addInitScript(()=>{
  if(sessionStorage.getItem('voice-seeded'))return;
  sessionStorage.setItem('voice-seeded','1');
  localStorage.setItem('jamjar.moodboard.v1',JSON.stringify({savedIds:['controlled_cc0'],selectedIds:['controlled_cc0'],annotations:{controlled_cc0:'Keep saxophone'},count:2}));
 });
 await page.goto('/');
 const nav=(name:string)=>page.locator('nav').getByRole('button',{name}).click();
 await nav('Voice & Melody');
 await page.getByRole('button',{name:'Start microphone'}).click();
 await expect(page.getByRole('button',{name:'Stop recording'})).toBeVisible();
 await page.waitForTimeout(1250);
 await page.getByRole('button',{name:'Stop recording'}).click();
 await page.getByLabel('Voice note name').fill('Local microphone rehearsal');
 await page.getByRole('button',{name:'Save voice note to Moodboard'}).click();
 await expect(page.getByText(/Saved to Moodboard. You can select the voice note/)).toBeVisible();
 await nav('Moodboard');
 await page.getByRole('article').filter({has:page.getByRole('heading',{name:'Local microphone rehearsal'})})
  .getByRole('checkbox',{name:'Select for combination'}).check();
 await nav('Combine');
 await expect(page.getByRole('heading',{name:/Local microphone rehearsal/})).toBeVisible();
 await page.getByRole('checkbox',{name:/♫ Voice note/}).check();
 await page.getByRole('button',{name:/Play Voice note/}).click();
 await expect(page.getByRole('button',{name:'Pause audition',exact:true})).toBeEnabled();
});

test('compare the approved text-only candidate on a synchronized timeline',async({page})=>{
 const job=process.env.JAMJAR_PIANO_JOB;
 test.skip(!job,'Requires the archived, approved pilot in the isolated catalog.');
 await page.addInitScript(job=>localStorage.setItem('jamjar.instrument-request',job!),job);
 await page.goto('/');
 await page.locator('nav').getByRole('button',{name:'Add Instrument'}).click();
 await expect(page.getByRole('heading',{name:'Experimental instrument candidate'})).toBeVisible();
 const timeline=page.getByRole('region',{name:'Synchronized audition'});
 const fit=await page.request.get('/api/add-instrument/'+job+'/alignment').then(r=>r.json());
 if(fit.fit?.partial){
  await expect(page.getByText('Partial accompaniment',{exact:true})).toBeVisible();
  await expect(page.getByRole('button',{name:'Save as partial layer'})).toBeDisabled();
 }
 await timeline.getByRole('button',{name:/^Play Source (soundtrack|voice note)$/}).click();
 await timeline.getByRole('button',{name:'Unmask Instrument candidate',exact:true}).click();
 await expect(timeline.getByRole('button',{name:'Mute Instrument candidate',exact:true})).toBeEnabled();
 await timeline.getByRole('checkbox',{name:'Desync'}).check();
 await timeline.getByRole('spinbutton',{name:'Candidate offset'}).fill('0.139');
 await expect(timeline.getByRole('button',{name:'Pause audition'})).toBeEnabled();
 const save=page.getByRole('button',{name:/^(Accept as experimental instrument layer|Save as partial layer)$/});
 await expect(save).toBeDisabled();
 await timeline.getByRole('button',{name:'Pause audition'}).click();
 const playhead=timeline.getByRole('slider',{name:'Review playhead'});
 await playhead.fill('1.4');
 await timeline.getByRole('button',{name:'Resume audition'}).click();
 await expect.poll(async()=>+(await playhead.inputValue())).toBeGreaterThan(1.4);
 await timeline.getByRole('button',{name:'Pause audition'}).click();
 const rendering=page.waitForResponse(r=>r.url().endsWith('/render-audition'));
 await timeline.getByRole('button',{name:'Render current audition'}).click();
 expect((await rendering).ok()).toBe(true);
 await expect.poll(()=>page.locator('audio[src^="blob:"]').evaluate((audio:HTMLAudioElement)=>audio.duration)).toBeGreaterThan(1);
 await timeline.getByRole('checkbox',{name:'Desync'}).uncheck();
 await timeline.getByRole('button',{name:'Play Instrument candidate',exact:true}).click();
 await timeline.getByRole('button',{name:/^Unmask Source (soundtrack|voice note)$/}).click();
 await expect(timeline.getByRole('button',{name:/^Mute Source (soundtrack|voice note)$/})).toBeVisible();
 await page.setViewportSize({width:390,height:900});
 await expect.poll(()=>page.evaluate(()=>document.documentElement.scrollWidth)).toBeLessThanOrEqual(390);
});

test('submit an exact typed count and duration and retain batch settings on reload',async({page})=>{
 let batch:any=null;
 await page.route('**/api/sounds',r=>r.fulfill({json:[]}));
 await page.route('**/api/generation-batches',r=>r.fulfill({json:batch?[batch]:[]}));
 await page.route('**/api/generation-batches/*',r=>r.fulfill(batch?{json:batch}:{status:404,json:{}}));
 await page.route('**/api/generate',r=>{
  const request=r.request().postDataJSON();
  expect(request).toMatchObject({count:3,duration:12.345});
  batch={id:request.batch_id.replaceAll('-',''),count:3,duration:12.345,prompt:request.prompt,status:'failed',errors:[],reference_ids:[]};
  return r.fulfill({status:502,json:{detail:'Mock provider failure'}});
 });
 await page.goto('/');
 await page.getByLabel('Your creative brief').fill('Late evening guitar');
 await page.getByLabel('Number of soundtracks').fill('21');
 await expect(page.getByRole('button',{name:/Explore sounds/})).toBeDisabled();
 await page.getByLabel('Number of soundtracks').fill('3');
 await page.getByLabel('Duration per soundtrack (seconds)').fill('12.345');
 await expect(page.getByText('Maximum 24 credits.',{exact:false})).toBeVisible();
 await page.getByRole('button',{name:/Explore sounds/}).click();
 await expect(page.getByText(/12.345 s requested per soundtrack/)).toBeVisible();
 await page.reload();
 await expect(page.getByLabel('Number of soundtracks')).toHaveValue('3');
 await expect(page.getByLabel('Duration per soundtrack (seconds)')).toHaveValue('12.345');
 await page.locator('nav').getByRole('button',{name:'Sound Discovery'}).click();
 await expect(page.getByText(/12.345 s requested per soundtrack/)).toBeVisible();
});

test('offers the three add actions for a non-saxophone search',async({page})=>{
 test.skip(!process.env.JAMJAR_REVIEW_FIXTURES,'Requires the archived flute search.');
 await page.addInitScript(()=>localStorage.setItem('jamjar.moodboard.v1',JSON.stringify({savedIds:['jazz'],annotations:{jazz:'Listen for flute'},count:2})));
 await page.goto('/');
 await page.locator('nav').getByRole('button',{name:'Moodboard'}).click();
 await page.getByRole('button',{name:'Open Music Layers'}).click();
 await page.getByText('Search details and audio',{exact:true}).click();
 const flute=page.locator('.attempt-review').filter({has:page.getByText('flute · Background / Other',{exact:true})});
 await expect(flute.getByRole('button',{name:'Add to Music Layers',exact:true})).toHaveCount(3);
 await expect(flute.locator('audio')).toHaveCount(3);
});
