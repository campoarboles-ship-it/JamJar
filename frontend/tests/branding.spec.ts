import {test,expect} from '@playwright/test';

test.use({launchOptions:{executablePath:'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'}});

test('transparent supplied logo renders at desktop and narrow widths', async ({page},info)=>{
 await page.addInitScript(()=>{
  const samples:string[][]=[];
  (window as any).briefPaints=samples;
  const observe=new MutationObserver(()=>{
   const panel=document.querySelector('.vibe-form'),input=panel?.querySelector('textarea');
   if(panel&&input)samples.push([getComputedStyle(panel).backgroundImage,getComputedStyle(input).backgroundColor]);
  });
  observe.observe(document,{childList:true,subtree:true});
 });
 await page.goto('http://127.0.0.1:5173/?demo=1');
 await expect(page.getByText(/Milestone 10/)).toBeVisible();
 const input=page.getByLabel('Your creative brief');
 await input.focus();
 const paints=await page.evaluate(()=>(window as any).briefPaints as string[][]);
 expect(paints.length).toBeGreaterThan(0);
 expect(paints[0][0]).toContain('rgb(43, 32, 43)');
 expect(paints[0][1]).toBe('rgb(24, 22, 27)');
 expect(paints.every(sample=>sample.join()===paints[0].join())).toBe(true);
 const logo=page.getByRole('img',{name:'JamJar — unseal your sound.'});
 await expect(logo).toBeVisible();
 const pixels=await logo.evaluate(async (img:HTMLImageElement)=>{
  await img.decode();
  const canvas=document.createElement('canvas');
  canvas.width=img.naturalWidth;canvas.height=img.naturalHeight;
  const context=canvas.getContext('2d')!;
  context.drawImage(img,0,0);
  const at=(x:number,y:number)=>[...context.getImageData(x,y,1,1).data];
  const edge=context.getImageData(200,200,360,170).data;
  const hasFringe=edge.some((value,index)=>index%4===3&&value>0&&value<255);
  return {width:canvas.width,height:canvas.height,background:[at(0,0)[3],at(50,740)[3]],mark:at(950,370),hasFringe};
 });
 expect(pixels).toEqual({width:2002,height:786,background:[0,0],mark:[103,8,69,255],hasFringe:true});
 await logo.screenshot({path:info.outputPath('logo-desktop.png')});
 await page.setViewportSize({width:375,height:812});
 await expect(logo).toBeVisible();
 const bounds=(await logo.boundingBox())!;
 expect(bounds.width).toBeLessThan(375);
 expect(bounds.width/bounds.height).toBeCloseTo(2002/786,2);
 await logo.evaluate(el=>{
  const darkPanel=document.querySelector('.vibe-form')!;
  const background=getComputedStyle(darkPanel).backgroundColor;
  el.style.background=background==='rgba(0, 0, 0, 0)'?'#2b202b':background;
 });
 await logo.screenshot({path:info.outputPath('logo-narrow-dark.png')});
});
