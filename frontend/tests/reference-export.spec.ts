import {test,expect} from '@playwright/test';

test.use({launchOptions:{executablePath:'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'}});

test('download original WAV and export selected references with available Music Layers',async({page})=>{
 test.skip(!process.env.JAMJAR_REVIEW_FIXTURES,'Requires the isolated catalog and cached layers.');
 const ids=['generated_1fc44ac2bf82','generated_3c72db6a5e55'];
 await page.addInitScript(ids=>localStorage.setItem('jamjar.moodboard.v1',JSON.stringify({savedIds:ids,selectedIds:ids,count:2})),ids);
 await page.goto('/');
 await page.locator('nav').getByRole('button',{name:'Moodboard'}).click();
 const original=page.getByRole('link',{name:'Download original WAV'}).first();
 const wav=await page.request.get((await original.getAttribute('href'))!);
 expect(wav.ok()).toBe(true);
 expect((await wav.body()).subarray(0,4).toString()).toBe('RIFF');
 await page.setViewportSize({width:390,height:850});
 await page.getByRole('button',{name:'Open Music Layers'}).first().click();
 await expect(page.getByRole('button',{name:'Play layers',exact:true})).toBeVisible();
 expect(await page.evaluate(()=>document.documentElement.scrollWidth)).toBeLessThanOrEqual(390);
 await page.locator('nav').getByRole('button',{name:'Export'}).click();
 await page.getByRole('checkbox',{name:'Include available Music Layers'}).check();
 const link=page.getByRole('link',{name:'Download Moodboard ZIP'});
 const href=(await link.getAttribute('href'))!;
 const params=new URL(href,'http://localhost').searchParams;
 expect(params.getAll('ids')).toEqual(ids);
 expect(params.get('include_layers')).toBe('true');
 const zip=await page.request.get(href);
 expect(zip.headers()['content-type']).toBe('application/zip');
 expect((await zip.body()).subarray(0,2).toString()).toBe('PK');
 expect(await page.evaluate(()=>document.documentElement.scrollWidth)).toBeLessThanOrEqual(390);
});

test('negligible SAM target is rejected and the added remainder is labelled mixed audio',async({page})=>{
 test.skip(!process.env.JAMJAR_SAM_FAILURE_FIXTURE,'Requires the reported cached 20-second saxophone failure.');
 const id='generated_05d9ac8c7dd9';
 await page.addInitScript(id=>localStorage.setItem('jamjar.moodboard.v1',JSON.stringify({savedIds:[id],count:2})),id);
 await page.goto('/');
 await page.locator('nav').getByRole('button',{name:'Moodboard'}).click();
 await page.getByRole('button',{name:'Open Music Layers'}).click();
 await expect(page.getByText('SAM did not extract the requested instrument; it remains in the background',{exact:true})).toBeVisible();
 await page.getByText('Search details and audio',{exact:true}).click();
 const attempt=page.locator('.attempt-review').filter({hasText:'Negligible target energy'});
 await expect(attempt.getByRole('button',{name:'Target too quiet to add'})).toBeDisabled();
 const target=attempt.locator('.search-audio-row').filter({hasText:'Estimated target'});
 const audio=await target.locator('audio').getAttribute('src');
 expect((await page.request.get(audio!)).ok()).toBe(true);
 expect((await page.request.post(audio!)).status()).toBe(422);
 const residual=attempt.locator('.search-audio-row').filter({hasText:'Remaining audio'});
 await expect(residual.getByText('Mixed background audio',{exact:false})).toBeVisible();
 await expect(residual.getByRole('button',{name:'Added to Music Layers'})).toBeDisabled();
 await expect(page.locator('.layer-row').filter({hasText:'Saxophone search · remaining audio'}).getByText('Mixed background audio',{exact:true})).toBeVisible();
});
