import {test,expect} from '@playwright/test';
const origin=process.env.JAMJAR_CONDITIONED_TEST_URL;
test.use({launchOptions:{executablePath:'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'}});
test('normal button sends selected original voice and soundtrack through backend multipart upload',async({page})=>{
 test.skip(!origin,'Requires the isolated provider-mocked backend.conditioned_test_server.');
 const initialCalls=await page.request.get(origin+'/api/test-conditioned-receipt').then(r=>r.json()).then(r=>r.calls.length);
 await page.addInitScript(()=>{
  const saved=AudioBufferSourceNode.prototype.start;
  (window as any).__scheduled=[];
  AudioBufferSourceNode.prototype.start=function(...args:Parameters<typeof saved>){(window as any).__scheduled.push(args);return saved.apply(this,args)};
 });
 await page.route('**/api/**',async route=>{
  const path=new URL(route.request().url());
  const response=await route.fetch({url:origin+path.pathname+path.search});
  await route.fulfill({response});
 });
 await page.addInitScript(()=>localStorage.setItem('jamjar.moodboard.v1',JSON.stringify({savedIds:['test-music','test-voice'],annotations:{},count:2})));
 await page.goto('/');
 await page.locator('nav').getByRole('button',{name:'Add Instrument'}).click();
 for(const id of ['test-music','test-voice']){
  await page.getByLabel('Source soundtrack or voice note').selectOption(id);
  await page.getByRole('button',{name:'Piano',exact:true}).click();
  await page.getByLabel('Role (optional)').fill('soft replies');
  await page.getByLabel('I approve uploading this source audio and one audio-to-audio generation.').check();
  const response=page.waitForResponse(r=>r.url().endsWith('/api/add-instrument')&&r.request().method()==='POST');
  await page.getByRole('button',{name:'Generate instrument candidate'}).click();
  const job=await (await response).json();
  expect(job.kind).toBe('source_conditioned');
  await expect(page.getByRole('heading',{name:'Experimental instrument candidate'})).toBeVisible();
  const timeline=page.getByRole('region',{name:'Synchronized audition'});
  const source=id==='test-voice'?'Source voice note':'Source soundtrack';
  await timeline.getByRole('button',{name:'Play '+source,exact:true}).click();
  await expect(timeline.getByRole('button',{name:'Unmask Instrument candidate',exact:true})).toBeEnabled();
  const before=await page.evaluate(()=>(window as any).__scheduled.length);
  await timeline.getByRole('button',{name:'Unmask Instrument candidate',exact:true}).click();
  expect(await page.evaluate(()=>(window as any).__scheduled.length)).toBe(before);
  const starts=await page.evaluate(()=>(window as any).__scheduled.slice(-2));
  expect(starts).toHaveLength(2);expect(starts[0][0]).toBe(starts[1][0]);expect(starts[0][1]).toBe(starts[1][1]);
  await timeline.getByRole('button',{name:'Pause audition',exact:true}).click();
  await timeline.getByRole('slider',{name:'Review playhead'}).fill('1.4');
  await timeline.getByRole('button',{name:'Resume audition',exact:true}).click();
  await expect.poll(async()=>Number(await timeline.getByRole('slider',{name:'Review playhead'}).inputValue())).toBeGreaterThan(1.4);
  await timeline.getByRole('button',{name:'Pause audition',exact:true}).click();
  const render=page.waitForResponse(r=>r.url().endsWith('/render-audition'));
  await timeline.getByRole('button',{name:'Render current audition'}).click();
  expect((await render).ok()).toBe(true);
  const receipt=await page.request.get(origin+'/api/test-conditioned-receipt').then(r=>r.json());
  expect(receipt.calls.at(-1).sha256).toBe(receipt.sources[id]);
  expect(receipt.calls.at(-1).endpoint).toContain('/audio-to-audio');
  expect(receipt.calls.at(-1).mime).toBe(id==='test-voice'?'audio/mpeg':'audio/wav');
  expect(receipt.calls.at(-1).parameters.prompt).toContain('soft replies');
  expect(receipt.calls.at(-1).parameters.strength).toBe('0.35');
  await page.getByRole('button',{name:'Discard preview'}).click();
 }
 const receipt=await page.request.get(origin+'/api/test-conditioned-receipt').then(r=>r.json());
 expect(receipt.calls).toHaveLength(initialCalls+2);
});


test('a transformed full mix stays comparison-only and cannot be overlaid or accepted',async({page})=>{
 const job={id:'comparison-fixture',kind:'source_conditioned',status:'ready',output_kind:'transformed_mix',
  provider_mode:'audio-to-audio',source_audio_uploaded:true,source_title:'Cached source',instruments:['piano'],duration:15,
  source_url:'/api/sounds/jazz/audio',audio_url:'/api/sounds/jazz/audio',candidate_url:'/api/sounds/jazz/audio',
  detail:'The requested dedicated stem is negligible: piano.'};
 await page.addInitScript(()=>localStorage.setItem('jamjar.instrument-request','comparison-fixture'));
 await page.route('**/api/add-instrument/comparison-fixture',r=>r.fulfill({json:job}));
 await page.route('**/api/add-instrument',r=>r.fulfill({json:[job]}));
 await page.goto('/');
 await page.locator('nav').getByRole('button',{name:'Add Instrument'}).click();
 await expect(page.getByRole('heading',{name:'Transformed full mix · comparison only'})).toBeVisible();
 await expect(page.getByRole('button',{name:'Accept as experimental instrument layer'})).toBeDisabled();
 await expect(page.getByRole('button',{name:/^Unmask/})).toHaveCount(0);
 await expect(page.getByRole('button',{name:'Render current audition'})).toHaveCount(0);
 await expect(page.getByRole('button',{name:'Play Rejected extraction · comparison only',exact:true})).toBeVisible();
});
