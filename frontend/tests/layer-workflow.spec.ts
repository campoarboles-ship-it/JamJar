import {test,expect} from '@playwright/test';

test.use({launchOptions:{executablePath:'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
 args:['--use-fake-device-for-media-stream','--use-fake-ui-for-media-stream']}});

const reviewCases=['generated_1fc44ac2bf82','generated_3c72db6a5e55'];
for(const id of reviewCases){
 test('review, publish and undo archived SAM candidate '+id,async({page})=>{
  test.skip(!process.env.JAMJAR_REVIEW_FIXTURES,'Requires cached reconstructed-jazz audio in the isolated catalog.');
  await page.addInitScript(id=>localStorage.setItem('jamjar.moodboard.v1',JSON.stringify({
   savedIds:[id,'controlled_cc0'],selectedIds:[id,'controlled_cc0'],annotations:{[id]:'Keep saxophone',controlled_cc0:'Keep saxophone'},count:2
  })),id);
  await page.goto('/');
  const nav=(name:string)=>page.locator('nav').getByRole('button',{name}).click();
  await nav('Moodboard');
  await page.locator('article').filter({has:page.getByRole('heading',{name:/Sound Idea/})}).getByRole('button',{name:'Open Music Layers'}).click();
  await page.getByText('Search details and audio',{exact:true}).click();
  const attempt=page.locator('.attempt-review').filter({has:page.getByText('saxophone · Background / Other',{exact:true})});
  await attempt.getByRole('button',{name:'Review as layer',exact:true}).click();
  const review=page.getByRole('region',{name:'Synchronized audition'});
  await review.getByRole('button',{name:'Play Estimated target',exact:true}).click();
  await expect(review.getByRole('button',{name:'Switch to Original soundtrack',exact:true})).toBeEnabled();
  await review.getByRole('button',{name:'Switch to Original soundtrack',exact:true}).click();
  await expect(page.getByText(/Original signal check.*poorly reconstruct/)).toBeVisible();
  await page.getByLabel('Layer name').fill('Reviewed saxophone candidate');
  await page.getByRole('checkbox',{name:/listened and confirmed/}).check();
  await page.getByRole('button',{name:'Accept experimental layer',exact:true}).click();
  await expect(page.getByRole('button',{name:'Solo Reviewed saxophone candidate',exact:true})).toBeVisible();
  const layers=await page.request.get('/api/references/'+id+'/layers').then(r=>r.json());
  const candidate=layers.layers.find((layer:any)=>layer.name==='Reviewed saxophone candidate');
  expect(candidate).toMatchObject({status:'experimental',usable:true,quality:{accepted:false}});
  expect(layers.layers.filter((layer:any)=>layer.residual)).toHaveLength(1);
  await nav('Combine');
  await expect(page.getByText('♫ Reviewed saxophone candidate',{exact:false})).toBeVisible();
  await page.getByRole('checkbox',{name:/Reviewed saxophone candidate/}).check();
  await page.getByRole('button',{name:/Play Reviewed saxophone candidate/}).click();
  await expect(page.getByRole('button',{name:'Pause audition',exact:true})).toBeEnabled();
  await nav('Music Layers');
  await page.getByText('Search details and audio',{exact:true}).click();
  await attempt.getByRole('button',{name:'Review as layer',exact:true}).click();
  await page.getByRole('button',{name:'Undo reviewed layer',exact:true}).click();
  await expect(page.getByRole('button',{name:'Solo Reviewed saxophone candidate',exact:true})).toHaveCount(0);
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
 await timeline.getByRole('button',{name:'Play Source soundtrack',exact:true}).click();
 await timeline.getByRole('button',{name:'Unmask Instrument candidate',exact:true}).click();
 await expect(timeline.getByRole('button',{name:'Mute Instrument candidate',exact:true})).toBeEnabled();
 await timeline.getByRole('checkbox',{name:'Desync'}).check();
 await timeline.getByRole('spinbutton',{name:'Candidate offset'}).fill('0.139');
 await expect(timeline.getByRole('button',{name:'Pause audition'})).toBeEnabled();
 await expect(page.getByRole('button',{name:'Accept as experimental instrument layer'})).toBeDisabled();
 await timeline.getByRole('button',{name:'Pause audition'}).click();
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

test('offers the same synchronized review for a non-saxophone search',async({page})=>{
 test.skip(!process.env.JAMJAR_REVIEW_FIXTURES,'Requires the archived flute search.');
 await page.addInitScript(()=>localStorage.setItem('jamjar.moodboard.v1',JSON.stringify({savedIds:['jazz'],annotations:{jazz:'Listen for flute'},count:2})));
 await page.goto('/');
 await page.locator('nav').getByRole('button',{name:'Moodboard'}).click();
 await page.getByRole('button',{name:'Open Music Layers'}).click();
 await page.getByText('Search details and audio',{exact:true}).click();
 const flute=page.locator('.attempt-review').filter({has:page.getByText('flute · Background / Other',{exact:true})});
 await flute.getByRole('button',{name:'Review as layer',exact:true}).click();
 await expect(flute.getByRole('region',{name:'Synchronized audition'})).toBeVisible();
 await expect(flute.getByText(/Original signal check/)).toBeVisible();
});
