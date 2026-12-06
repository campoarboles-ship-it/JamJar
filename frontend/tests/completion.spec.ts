import {test,expect} from '@playwright/test';

test.use({launchOptions:{executablePath:'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'}});

test('known saxophone appears as playable shared layer and replaces the searched background',async({page})=>{
 test.skip(!process.env.JAMJAR_KNOWN_FIXTURE,'Requires the isolated CC0 acceptance catalog.');
 test.setTimeout(85000);
 await page.route('**/api/generate',route=>route.abort());
 await page.route('**/api/add-instrument',route=>route.request().method()==='POST'?route.abort():route.continue());
 await page.goto('/');
 await page.locator('nav').getByRole('button',{name:'Sound Discovery'}).click();
 await page.getByLabel('Generation batches').selectOption('library');
 const card=page.locator('article').filter({has:page.getByRole('heading',{name:'Controlled saxophone, flute and guitar'})});
 await card.getByLabel('What do you like about this?').fill('Keep the warm tenor saxophone.');
 await card.getByRole('button',{name:'Save to Moodboard'}).click();
 await page.locator('nav').getByRole('button',{name:'Moodboard'}).click();
 await card.getByRole('button',{name:'Open Music Layers'}).click();
 await expect(page.getByRole('button',{name:'Solo Saxophone',exact:true})).toBeVisible({timeout:60000});
 await page.getByText('Search details and audio',{exact:true}).click();
 await expect(page.getByText('saxophone · Background / Other',{exact:true})).toBeVisible();
 const target=page.getByText('Estimated target',{exact:true}).locator('audio');
 await target.evaluate(async (audio:HTMLAudioElement)=>{await audio.play()});
 await expect.poll(()=>target.evaluate((audio:HTMLAudioElement)=>audio.currentTime)).toBeGreaterThan(0);
 await target.evaluate((audio:HTMLAudioElement)=>audio.pause());
 const catalog=await page.request.get('/api/references/controlled_cc0/layers').then(r=>r.json());
 const extracted=catalog.layers.find((layer:any)=>layer.name==='Saxophone'&&layer.usable);
 const background=catalog.layers.find((layer:any)=>layer.residual&&layer.usable);
 expect(extracted.audio_url).toMatch(/\/target.wav$/);
 expect(background.audio_url).toBe(extracted.audio_url.replace('target.wav','residual.wav'));
 for (const layer of [extracted,background]){
  const response=await page.request.get(layer.audio_url);
  expect(response.ok()).toBe(true);
  expect((await response.body()).subarray(8,12).toString()).toBe('WAVE');
 }
 const combine=await page.request.post('/api/combinations/prepare/controlled_cc0?include_estimates=false',
  {data:{annotation:'Keep the warm tenor saxophone.'}}).then(r=>r.json());
 expect(combine.revision).toBe(catalog.revision);
 expect(combine.layers.find((layer:any)=>layer.id===extracted.id)).toMatchObject({usable:true,suggested:true,audio_url:extracted.audio_url});
});

test('archived jazz rejection stays playable while new searches only use Demucs Other',async({page})=>{
 test.skip(!process.env.JAMJAR_KNOWN_FIXTURE,'Requires the isolated catalog with the archived jazz attempt.');
 await page.addInitScript(()=>localStorage.setItem('jamjar.moodboard.v1',JSON.stringify({
  savedIds:['jazz'],annotations:{jazz:'Keep the tenor saxophone'},selectedIds:[],prompt:'',count:2,
 })));
 await page.goto('/?demo=1');
 await page.locator('nav').getByRole('button',{name:'Moodboard'}).click();
 await page.getByRole('button',{name:'Open Music Layers'}).click();
 await page.getByText('Search details and audio',{exact:true}).click();
 const search=page.locator('.attempt-review').filter({has:page.getByText('saxophone · Background / Other',{exact:true})});
 await expect(search.getByText('No meaningful remainder',{exact:false})).toBeVisible();
 const media=await search.locator('audio').evaluateAll(players=>players.map(player=>(player as HTMLAudioElement).getAttribute('src')!));
 expect(media).toHaveLength(3);
 for (const url of media) expect((await page.request.get(url)).ok()).toBe(true);
 await expect(page.getByText('SAM searches the saved Demucs Background / Other stem.')).toBeVisible();
 await expect(search.getByRole('button',{name:'Search original for saxophone'})).toHaveCount(0);
 expect((await page.request.post('/api/references/jazz/extract',{data:{prompt:'saxophone',input_source:'original'}})).status()).toBe(422);
});
