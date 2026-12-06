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
 await page.goto('/?demo=1');
 await expect(page.getByRole('heading',{name:"What's your sound?"})).toBeVisible();
 const input=page.getByLabel('Your creative brief');
 await input.focus();
 const paints=await page.evaluate(()=>(window as any).briefPaints as string[][]);
 expect(paints.length).toBeGreaterThan(0);
 expect(paints[0][0]).toContain('rgb(51, 33, 52)');
 expect(paints[0][1]).toBe('rgb(35, 21, 33)');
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

test('first paint reads the persisted draft and keeps prompt labels and disabled controls readable',async({page},info)=>{
 await page.emulateMedia({colorScheme:'dark'});
 await page.setViewportSize({width:390,height:844});
 await page.route('**/src/theme.css',async route=>{
  await new Promise(resolve=>setTimeout(resolve,220));await route.continue();
 });
 await page.addInitScript(()=>{
  localStorage.setItem('jamjar.moodboard.v1',JSON.stringify({count:10,prompt:''}));
  const records:{count:string;ratios:number[]}[]=[];
  (window as any).briefReadability=records;
  const luminance=(rgb:string)=>{
   const sizes=rgb.match(/[0-9]+(?:\.[0-9]+)?/g)!.slice(0,3).map(Number);
   return sizes.reduce((sum,value,index)=>{
    const n=value/255;
    return sum+[.2126,.7152,.0722][index]*(n<=.04045?n/12.92:((n+.055)/1.055)**2.4);
   },0);
  };
  new MutationObserver(()=>{
   const form=document.querySelector('.vibe-form');
   if(!form||form.hasAttribute('data-tested'))return;
   form.setAttribute('data-tested','');
   const sample=()=>{
    const rules=[
     ['.creative-hero .intro','--jj-bg'],['.journey','--jj-bg'],['.vibe-form>label span','--jj-aubergine'],
     ['.mood-picker>span','--jj-aubergine'],['.vibe-form legend','--jj-aubergine'],
     ['.explore-row p','--jj-aubergine'],['.explore-button','--jj-disabled-bg'],
    ];
    return {count:form.querySelector('.chosen')!.textContent!.trim(),ratios:rules.map(([selector,token])=>{
     const element=document.querySelector(selector)!;
     const css=getComputedStyle(element),probe=document.createElement('span');
     probe.style.color='var('+token+')';element.append(probe);
     const a=luminance(css.color), b=luminance(getComputedStyle(probe).color);
     probe.remove();
     return (Math.max(a,b)+.05)/(Math.min(a,b)+.05)*Number(css.opacity);
    })};
   };
   records.push(sample());requestAnimationFrame(()=>records.push(sample()));
  }).observe(document,{childList:true,subtree:true});
 });
 await page.goto('/?demo=1');
 await page.screenshot({path:info.outputPath('first-paint.png')});
 const check=async()=>{
  const records=await page.evaluate(()=>(window as any).briefReadability as {count:string;ratios:number[]}[]);
  expect(records.length).toBeGreaterThanOrEqual(2);
  for(const record of records){
   expect(record.count).toBe('10 ideas');
   expect(Math.min(...record.ratios)).toBeGreaterThanOrEqual(4.5);
  }
 };
 await check();
 await page.getByLabel('Your creative brief').focus();
 await page.locator('nav').getByRole('button',{name:'Sound Discovery'}).click();
 await page.locator('nav').getByRole('button',{name:'Creative Brief'}).click();
 await check();
 await page.reload();
 await expect(page.getByRole('radio',{name:'10 ideas'})).toBeChecked();
 await check();
 await page.screenshot({path:info.outputPath('reload-settled.png')});
});
