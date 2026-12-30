'use strict';
// Run with playwright-core, Chrome and Python 3. Uses disposable loopback-only data.
const assert = require('node:assert/strict');
const {spawn} = require('node:child_process');
const {once} = require('node:events');
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const {chromium} = require('playwright-core');
const out = process.env.THINKWIDER_SHOTS;
const root = path.resolve(process.env.THINKWIDER_ROOT || path.join(__dirname,'..'));
const errors = [];
let browser;
async function tour(width, height, perfect) {
  const tmp = fs.mkdtempSync(path.join(os.tmpdir(),'tw-qa-'));
  const site = spawn(process.env.PYTHON || 'python3', ['-B','server.py','--host','127.0.0.1','--port','0',
    '--data',tmp,'--prefix','/preview','--preview'],{cwd:root,env:{PATH:process.env.PATH},stdio:['ignore','pipe','inherit']});
  let ctx;
  try {
    const line = await Promise.race([once(site.stdout,'data'),once(site,'exit')]);
    const addr = 'http://127.0.0.1:' + String(line[0]).trim().split(' ').at(-1);
    const url = addr + '/preview/';
    ctx = await browser.newContext({viewport:{width,height},isMobile:width < 500,hasTouch:width < 500,locale:'en-US'});
    const pg = await ctx.newPage();
    const at = s=>pg.locator(s);
    let requests = 0;
    pg.setDefaultTimeout(4200);
    pg.on('pageerror',e=>{errors.push(e.message); console.error(e.message)});
    pg.on('request',r=>{
      if (r.url().endsWith('api/explain')) requests++;
      if (!r.url().startsWith(url)) errors.push('Unexpected network request');
    });
    const idle = async () => {await at('main[aria-busy=false] article').first().waitFor(); await pg.evaluate(()=>document.fonts.ready)};
    const click = async selector => {await at(selector).first().click(); await idle()};
    const act = (cmd, value, scope = '') => click(scope + '[data-command="' + cmd + '"]' +
      (value == null ? '' : '[data-value="' + value + '"]'));
    const close = async () => {await pg.keyboard.press('Escape');await at('dialog').waitFor({state:'hidden'})};
    const shot = async name => {
      await idle();
      const layout = await pg.evaluate(() => {
        const nodes = [document.documentElement,...document.querySelectorAll('dialog[open], .topics, .tile, .case, .task, .switcher, .choices, .takeaway, .review-body')];
        return nodes.filter(n=>n.clientWidth && n.scrollWidth > n.clientWidth+1).map(n=>[n.className || n.tagName,n.clientWidth,n.scrollWidth]);
      });
      if (layout.length) errors.push([width,name,layout]);
      if (out) await pg.screenshot({path:path.join(out,width+'-'+name+'.png'), fullPage:true});
    };
    async function answer(i,confidence) {
      await at('.option').nth(i).click();
      if (confidence) await act('confidence',confidence);
      await act('check');
      await at('.feedback').waitFor();
    }
    await pg.goto(url); await idle();
    await shot('begin');
    assert.match(await at('.utility-note').innerText(),/Anyone with access/);
    await act('check'); await at('#pick-error').waitFor();
    if (perfect) {
      await pg.keyboard.press('c'); await pg.keyboard.press('Enter'); await at('.feedback').waitFor();
      await act('base',40); assert.match(await at('.comparison').innerText(),/3.3%/);
      await shot('change');
    } else {
      await act('scene','ads'); await shot('ads');
      await act('scene','video');
      await answer(0,'sure');
      await at('[data-command=setup]').waitFor();
      assert.equal(await at('[data-command=explain]').count(),0);
      await shot('coach');
      await act('setup'); await close();
      await act('alternate'); await at('#alternate').waitFor();
      assert.equal(requests,0);
    }
    await act('next');
    if (!perfect) {
      await ctx.setOffline(true);
      await at('.option').nth(1).click();
      await act('check'); await at('#notice').waitFor(); await shot('offline');
      await ctx.setOffline(false);
      await at('#message').getByText(/Connection restored/).waitFor();
      await click('#refresh');
      await act('hint');
    }
    await answer(1); await act('next');
    await answer(perfect?0:1);
    await shot('closing');
    const score = await at('.round').innerText();
    assert.match(score, perfect ? /3 of 3 correct/ : /2 of 3 correct/);
    await act('copy'); await at('.copy-warning:not(:empty)').waitFor();
    await act('review'); await at('.review-item[open]').waitFor(); await shot('round'); await close();
    await act('retry'); await act('hint'); await act('results'); await act('retry');
    await at('#hint').waitFor(); await act('results');
    assert.equal(await at('.round').innerText(), score);
    await act('finish'); await shot('today');
    await click('[data-days="1"]'); await shot('day2');
    if (!perfect) {
      await act('begin-review'); await act('hint'); await act('leave');
      await act('begin-review'); await at('#hint').waitFor(); await answer(0); await act('finish');
    }
    await act('start'); await shot('wheel');
    await answer(0); await act('sample',1); await act('sample',2);
    assert.match(await at('.comparison p').innerText(), /backward/); await shot('demo');
    await act('next'); await answer(2); await act('next'); await answer(2); await shot('sampling');
    await act('finish');
    if (perfect) {
      await click('[data-days="2"]');
      await act('begin-review'); await answer(2); await act('finish');
    } else {
      await click('[data-days="3"]'); await act('later');
    }
    for (let remaining = perfect ? 4 : 3; remaining > 0; remaining--) await click('[data-days="1"]');
    await at('#demo').getByText(/Day 8$/).waitFor();
    await act('begin-review'); await shot('day8');
    assert.match(await at('#case-title').innerText(),/faulty parts/);
    if (width === 320) {
      await act('hint');
      await answer(1); assert.match(await at('.insight').innerText(), /with a hint/);
      await act('reinforce'); await shot('weekly-extra');
      assert.match(await at('#case-title').innerText(), /damaged parcels/);
      await act('hint'); await act('results'); await act('reinforce');
      await at('#hint').waitFor();
      await answer(0); assert.match(await at('.insight').innerText(), /unchanged/);
    } else {
      await answer(1); assert.match(await at('.insight').innerText(),/without a hint/);
    }
    await act('finish');
    await click('#history'); await at('#date-filter').waitFor();
    await act('filter','rates'); await shot('history');
    await at('.timeline button').last().click();
    assert.match(await at('.review-item[open]').innerText(),/faulty parts/);
    await shot('transfer');
    await at('#date-filter').selectOption({index:1});
    await close();
    await act('restart-menu'); await act('restart','ads','dialog '); await answer(0,'sure');
    await act('base',800); assert.match(await at('.comparison').innerText(),/5%/);
    await shot('ad-switch');
    await pg.reload(); await idle(); await click('#history');
    await at('#date-filter').waitFor(); assert.equal(await at('.past').count(),3); await close();
    if (width === 1280) {
      const secondTab = await ctx.newPage();
      await secondTab.goto(url);
      await secondTab.locator('main[aria-busy=false] article').waitFor();
      await act('next');
      await secondTab.locator('[data-command=next]').click();
      await secondTab.getByText(/Progress changed/).waitFor();
      assert.equal(await secondTab.locator('h1').innerText(), await at('h1').innerText());
      await secondTab.close();
    }
    await click('#help'); await shot('help'); await act('clear'); await act('erase');
    await at('.utility-note').waitFor();
    assert.equal(requests,0);
    console.log(width,perfect ? 'independent' : 'confident miss','passed');
  } finally {
    if (ctx) await ctx.close();
    if (site.exitCode === null) {const end=once(site,'exit');site.kill('SIGINT');await end}
    fs.rmSync(tmp,{recursive:true,force:true});
  }
}
(async function run() {
  browser = await chromium.launch({channel:'chrome'});
  console.log('Chrome',browser.version());
  try {
    for (const [w,h,p] of [[1280,800,false],[390,844,true],[320,640,false],[768,900,true]]) await tour(w,h,p);
    assert.deepEqual(errors,[],JSON.stringify(errors));
  } finally {await browser.close()}
})().catch(e=>{console.error(e,errors);process.exitCode=1});
