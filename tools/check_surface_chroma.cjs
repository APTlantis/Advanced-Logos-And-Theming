// Offline browser checks of the explicitly selected experimental collection.
const fs = require('node:fs'), path = require('node:path'), assert = require('node:assert/strict');
const {pathToFileURL} = require('node:url');
const runtime = 'C:/Users/Administrator/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules';
const {chromium} = require(runtime + '/playwright');
const [source, evidence] = process.argv.slice(2);
const root = path.resolve(source), output = path.resolve(evidence);
const report = JSON.parse(fs.readFileSync(path.join(root, 'comparison.json'), 'utf8'));
const rgb = hex => `rgb(${[1,3,5].map(i => parseInt(hex.slice(i,i+2),16)).join(', ')})`;
(async () => {
  fs.mkdirSync(output, {recursive:true});
  const browser = await chromium.launch({headless:true,
    executablePath:'C:/Users/Administrator/AppData/Local/ms-playwright/chromium-1248/chrome-win64/chrome.exe'});
  const record = {browser:browser.version(), specimens:[], errors:[], external_requests:[],
    native_application_acceptance:'pending', scope:'Authored offline browser specimens only'};
  try {
    const page = await browser.newPage({viewport:{width:1440,height:1000}});
    page.on('pageerror', error => record.errors.push(String(error)));
    await page.route('**/*', route => {
      const url = route.request().url();
      if (url.startsWith('file:') || url.startsWith('data:')) return route.continue();
      record.external_requests.push(url); return route.abort();
    });
    for (const theme of report.themes) {
      let original = null;
      for (const variant of theme.variants) {
        await page.goto(pathToFileURL(path.join(root, variant.path, variant.preview)).href);
        const published = theme.kind === 'published control';
        const actual = await page.evaluate(published => {
          const style = selector => getComputedStyle(document.querySelector(selector));
          return {canvas:style(published ? '.protyle' : '.protyle-wysiwyg').backgroundColor,
            sidebar:style('.layout__dockl').backgroundColor,
            overlay:style('.b3-dialog__container').backgroundColor,
            text:style('.protyle-wysiwyg p').color,
            syntax:style('.hljs-keyword').color,
            code_background:style('.hljs').backgroundColor,
            selected:style('.b3-list-item--focus').backgroundColor,
            scroll_width:document.documentElement.scrollWidth, width:innerWidth};
        }, published);
        const surfaces = Object.fromEntries(variant.report.surfaces.map(s => [s.token, s.output_hex]));
        assert.equal(actual.canvas, rgb(surfaces[published ? 'editor' : 'background']));
        assert.equal(actual.sidebar, rgb(surfaces.panel));
        assert.equal(actual.overlay, rgb(surfaces[published ? 'popover' : 'elevated']));
        await page.locator('#toolbar-hover').hover();
        actual.hover_background = await page.locator('#toolbar-hover').evaluate(e => getComputedStyle(e).backgroundColor);
        if (original) {
          for (const key of ['text','syntax','code_background','selected','hover_background'])
            assert.equal(actual[key], original[key], `${theme.theme} ${variant.variant} preserves ${key}`);
        } else original = actual;
        assert(actual.scroll_width <= actual.width, 'desktop specimen avoids horizontal page overflow');
        record.specimens.push({theme:theme.theme, variant:variant.variant, ...actual});
      }
    }
    await page.setViewportSize({width:2400,height:1100});
    await page.goto(pathToFileURL(path.join(root,'index.html')).href);
    assert.equal(await page.locator('iframe').count(), report.themes.reduce((n,t) => n+t.variants.length,0));
    for (let i=0;i<report.themes.length;i++) {
      const row = page.locator('.variants').nth(i);
      await row.scrollIntoViewIfNeeded();
      await row.screenshot({path:path.join(output, `comparison-${i+1}.png`)});
    }
    await page.setViewportSize({width:390,height:900});
    await page.goto(pathToFileURL(path.join(root,'index.html')).href);
    assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
    record.mobile_index_no_overflow = true;
    assert.deepEqual(record.external_requests, []);
    assert.deepEqual(record.errors, []);
    record.status = 'passed';
  } finally {
    await browser.close();
    fs.writeFileSync(path.join(output,'browser.json'), JSON.stringify(record,null,2)+'\n');
  }
  console.log(JSON.stringify({status:record.status, specimens:record.specimens.length, screenshots:report.themes.length}));
})().catch(error => {console.error(error);process.exitCode=1;});
