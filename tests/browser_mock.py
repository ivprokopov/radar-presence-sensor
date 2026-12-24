from pathlib import Path
from playwright.sync_api import sync_playwright
JS=(Path(__file__).parent.parent/'firmware'/'presence_lite_235.js').read_text()
MOCK=r'''
window.sim=[1000,1,1,1,0,0,0.1,-77,1,0,0,4,0,66,49,1000,2,10,5,30,-1,0,-1,4,...Array(16).fill(10),0,0,4,0,0,75,1250,0,...Array(16).fill(0)];sim[50]=3;sim[64]=0;sim[65]=0;sim[26]=4770;
window.profile='0'.repeat(128);let hash=2166136261;for(const c of profile)hash=Math.imul(hash^c.charCodeAt(0),16777619);sim[41]=hash>>>0;
window.onlineMock=true;window.posts=0;window.fetch=async (url,opt={})=>{if(!onlineMock)throw Error('offline');let p=new URL(url,'http://mock.invalid'),a=decodeURIComponent(p.pathname).split('/'),v;
if(a[2]==='Lite Live'){sim[0]+=1000;v=[...sim.slice(0,24),sim.slice(24,40).map(x=>x.toString(16).padStart(4,'0')).join(''),...sim.slice(40,48),sim.slice(48,64).join(''),...sim.slice(64,66)].join(',');}
else if(a[2]==='Lite Zone Profile')v=profile;
else if(a[2]==='Lite Micro Evidence'){if(opt.method==='POST'){posts++;sim[43]=+(a[3]==='turn_on');return new Response('',{status:200});}v=!!sim[43];}
else if(a[2]==='Lite Relay Delay'){if(opt.method==='POST'){posts++;sim[18]=Number(p.searchParams.get('value'));return new Response('',{status:200});}v=sim[18];}
else return new Response('',{status:404});return new Response(JSON.stringify({value:v}),{status:200,headers:{'Content-Type':'application/json'}});};
'''
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path='/usr/bin/chromium',headless=True,args=['--no-sandbox'])
    page=browser.new_page(); errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
    page.set_content('<html><head></head><body></body></html>');page.evaluate(MOCK);page.evaluate(JS)
    page.wait_for_function("document.querySelector('#connection').textContent==='На линия'")
    assert page.locator('#tile0').inner_text()=='ДА'
    assert '1.3 s' in page.locator('#timers').inner_text()
    assert page.locator('#countValue').inner_text()=='6.3 s'
    assert 'G2: 4770' in page.locator('#activeEnergy').inner_text()
    page.locator('details summary').click();page.wait_for_function("document.querySelector('#gate2').cells[8].textContent==='3/8'")
    assert page.locator('#gate2 td').nth(6).inner_text()=='Кратка задръжка'
    page.evaluate('sim[23]=0;sim[42]=0;sim[46]=0;sim[64]=4;sim[65]=650;sim[2]=0;sim[3]=0;');page.wait_for_function("document.querySelector('#gate2').cells[6].textContent==='Изчаква потвърждение'");assert 'G2: 4770' in page.locator('#pendingEnergy').inner_text()
    page.evaluate('sim[23]=4;sim[64]=0;sim[65]=0;sim[2]=1;sim[3]=1;');page.wait_for_function("document.querySelector('#countValue').textContent==='7.0 s'")
    page.locator('#micro').click();page.wait_for_function("sim[43]===1 && document.querySelector('#micro').textContent==='Включено'")
    page.locator('#delay').fill('0');page.locator('#savedelay').click();page.wait_for_function("sim[18]===0 && !document.querySelector('#savedelay').disabled")
    page.evaluate('sim[2]=0;sim[42]=0;sim[23]=0;sim[46]=0;sim[47]=3750;sim[18]=5;');page.wait_for_function("document.querySelector('#timers').textContent.includes('3.8 s')")
    page.evaluate('onlineMock=false');page.wait_for_function("document.querySelector('#connection').textContent.includes('Няма')");assert page.locator('#tile0').inner_text()=='—';assert page.locator('#countValue').inner_text()=='—'
    page.evaluate('onlineMock=true');page.locator('#refresh').click();page.wait_for_function("document.querySelector('#connection').textContent==='На линия'")
    assert not errors,errors
    print('PASS compact telemetry, weak evidence 3/8, grace and relay countdown, micro switch/readback, zero relay delay, offline clear/reconnect')
    browser.close()
