// Render report/report.html and poster/poster.html to PDF with headless Chromium.
// Usage: node scripts/build_pdfs.js   (needs: npm i playwright, or a preinstalled Playwright)
const { chromium } = require('playwright');
const path = require('path');
(async () => {
  const root = path.resolve(__dirname, '..');
  const browser = await chromium.launch();
  const page = await browser.newPage();
  for (const [src, out, opts] of [
    ['report/report.html', 'report/group_topic_2page_report.pdf', { format: 'Letter', preferCSSPageSize: true }],
    ['poster/poster.html', 'poster/poster.pdf', { width: '36in', height: '24in', preferCSSPageSize: true }],
  ]) {
    await page.goto('file://' + path.join(root, src), { waitUntil: 'networkidle' });
    await page.pdf({ path: path.join(root, out), printBackground: true, ...opts });
    console.log('wrote', out);
  }
  await browser.close();
})();
