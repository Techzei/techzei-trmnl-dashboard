const assert = require('node:assert/strict');
const fs = require('node:fs/promises');
const path = require('node:path');
const {Liquid} = require('liquidjs');
const QRCode = require('qrcode');

const root = path.resolve(__dirname, '..');
const escape = value => String(value).replaceAll('&', '&amp;').replaceAll('"', '&quot;').replaceAll('<', '&lt;').replaceAll('>', '&gt;');

async function renderLayouts(payloadPath, suffix = '') {
  const engine = new Liquid({strictFilters: true, strictVariables: true});
  // Hosted rendering still uses TRMNL's qr_code filter. This local equivalent
  // checks the exact URL while exercising the rest of the Liquid markup.
  engine.registerFilter('qr_code', async value => `<span data-qr-url="${escape(value)}">${await QRCode.toString(value, {type: 'svg', margin: 4})}</span>`);
  const data = payloadPath
    ? JSON.parse(await fs.readFile(payloadPath, 'utf8'))
    : {items: Array.from({length: 5}, (_, i) => ({
        title: `Phone & laptop <test> ${i + 1}`,
        link: `https://techzei.com/article-${i + 1}/?a=1&b=2`,
        pubDate: 'Wed, 30 Dec 2026 07:41:00 +0000',
        ...(i === 0 ? {paragraphs: ['First & readable <paragraph>.', 'Second paragraph from the article.']} : {})
      }))};
  const output = path.join(root, 'test-output');
  await fs.mkdir(output, {recursive: true});
  for (const [layout, width, height, count] of [
    ['full', 800, 480, 5], ['half_horizontal', 800, 240, 3],
    ['half_vertical', 400, 480, 3], ['quadrant', 400, 240, 1]
  ]) {
    const template = await fs.readFile(path.join(root, 'plugin', `${layout}.liquid`), 'utf8');
    const html = await engine.parseAndRender(template, data);
    for (const article of data.items.slice(0, count)) assert.ok(html.includes(escape(article.title)), `${layout} includes the title`);
    assert.ok(!html.includes('[object Object]') && !html.includes('{{'), `${layout} resolves variables`);
    if (layout === 'full') {
      for (const paragraph of data.items[0].paragraphs) assert.ok(html.includes(escape(paragraph)), 'lead text is preserved');
      assert.ok(html.includes(`data-qr-url="${escape(data.items[0].link)}"`), 'QR receives exact article URL');
      assert.ok(html.includes('30 Dec 2026'), 'publication date renders');
    }
    const page = `<!doctype html><html><head><meta charset="utf-8"><title>Techzei ${layout} local verification</title>
      <link rel="stylesheet" href="https://trmnl.com/css/latest/plugins.css">
      <style>html,body{margin:0;background:white}.screen{width:${width}px!important;height:${height}px!important}</style>
      </head><body class="environment trmnl"><div class="screen"><div class="view view--${layout}">${html}</div></div></body></html>`;
    await fs.writeFile(path.join(output, `${layout}${suffix}.html`), page);
    console.log(`PASS ${layout}${suffix}: ${count} titles${layout === 'full' ? ', article text, date and QR URL' : ''}`);
  }
}
async function main() {
  await renderLayouts(process.env.TECHZEI_TEST_PAYLOAD);
  await renderLayouts(path.join(__dirname, 'fixtures', 'long-headlines.json'), '-long-headlines');
}
main().catch(error => {console.error(error); process.exitCode = 1;});
