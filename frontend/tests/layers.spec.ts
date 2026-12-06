import {test,expect} from '@playwright/test';
test.use({launchOptions:{executablePath:'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'}});
test('composable inspiration and cached Music Layers journey',async({page})=>{
 await page.addInitScript(()=>{
  (window as any).starts=[];
  const start=AudioBufferSourceNode.prototype.start;
  AudioBufferSourceNode.prototype.start=function(when=0,offset=0,duration?:number){(window as any).starts.push([when,offset]); if(duration===undefined)start.call(this,when,offset);else start.call(this,when,offset,duration)};
 });
 await page.goto('/?demo=1');
 await page.getByLabel('Your creative brief').fill('Indie track');
 await page.getByRole('button',{name:'Dreamy',exact:true}).click();
 await page.getByRole('button',{name:'Warm acoustic',exact:true}).click();
 await page.getByRole('button',{name:'Dreamy',exact:true}).click();
 await expect(page.getByLabel('Your creative brief')).toHaveValue('Indie track, dreamy, warm acoustic');
 // Existing generated WAV; never call a generation or model endpoint in this test.
 await page.route('**/api/generate',r=>r.abort());
 await page.evaluate(()=>localStorage.setItem('jamjar.moodboard.v1',JSON.stringify({savedIds:['generated_f26ab518ef63'],annotations:{generated_f26ab518ef63:'Keep guitar'},selectedIds:[],generatedIds:[],prompt:'Indie track',count:2})));
 await page.reload();
 await page.locator('nav').getByRole('button',{name:/Moodboard/}).click();
 await page.getByRole('button',{name:'Open Music Layers',exact:true}).click();
 await expect(page.getByRole('button',{name:'Play layers',exact:true})).toBeVisible();
 await expect(page.getByRole('button',{name:'Mute vocals',exact:true})).toHaveCount(0);
 await page.getByRole('checkbox',{name:/Show all layers/}).check();
 await page.getByRole('button',{name:'Play layers',exact:true}).click();
 const starts=await page.evaluate(()=>(window as any).starts as number[][]);
 expect(starts.length).toBeGreaterThanOrEqual(6);
 expect(new Set(starts.map(s=>s.join(','))).size).toBe(1);
 await expect.poll(()=>page.getByRole('slider',{name:'Layer playback position'}).inputValue()).not.toBe('0');
 await page.getByRole('button',{name:'Mute drums',exact:true}).click();
 await expect(page.getByRole('button',{name:'Mute drums',exact:true})).toHaveAttribute('aria-pressed','true');
 await page.getByRole('button',{name:'Solo guitar',exact:true}).click();
 expect(await page.evaluate(()=>(window as any).starts.length)).toBe(starts.length);
 await expect(page.getByRole('button',{name:'Solo guitar',exact:true})).toHaveAttribute('aria-pressed','true');
 await page.getByRole('slider',{name:'guitar volume',exact:true}).fill('0.4');
 await page.getByRole('button',{name:'Remove guitar',exact:true}).click();
 await page.getByRole('button',{name:'Restore guitar',exact:true}).click();
 await page.getByRole('button',{name:'Reset mix'}).click();
 await expect(page.getByRole('button',{name:'Mute drums',exact:true})).toHaveAttribute('aria-pressed','false');
 await page.getByRole('button',{name:'Pause layers',exact:true}).click();
 // Reopen the previously recorded audition. A new search would use the new model cache version.
 await expect(page.getByLabel('Search in',{exact:true}).locator('option[value="original"]')).toHaveText('Original mix (audition)');
 await expect(page.getByRole('button',{name:'Solo Custom layer · acoustic guitar',exact:true})).toHaveCount(0);
 const catalog=await page.request.get('/api/references/generated_f26ab518ef63/layers?show_all=true').then(result=>result.json());
 const archived=catalog.layers.find((layer:any)=>layer.name==='Custom layer · acoustic guitar'&&layer.audition&&layer.audio_url);
 expect(archived).toBeTruthy();
 const audio=await page.request.get(archived.audio_url);
 expect(audio.ok()).toBe(true);
 expect((await audio.body()).subarray(8,12).toString()).toBe('WAVE');
});
