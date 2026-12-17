// Screenshot HTML cards to transparent PNGs. Used by autopilot/overlays.py.
// Usage: node render_cards.js JOBS.json
//   still card:    {"html": "/abs/card.html", "out": "/abs/card.png"}
//   animated card: {"html": "/abs/card.html", "frames": "/abs/dir", "fps": 30, "duration": 3.2}
//                  -> dir/0000.png ... one frame per 1/fps, from the page's window.seek(t)
// Prints [{"out", "width", "height"}] as JSON ("out" is the frames dir for an animated card).
const { chromium } = require('playwright');
const fs = require('fs');
const path = require('path');

(async () => {
  const jobs = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1080, height: 1920 } });
  const out = [];
  for (const job of jobs) {
    await page.goto('file://' + job.html);
    await page.evaluate(() => document.fonts.ready);
    await page.waitForFunction(() => [...document.images].every((i) => i.complete));
    const card = await page.$('#card');
    if (!job.frames) {
      await card.screenshot({ path: job.out, omitBackground: true });
      const box = await card.boundingBox();
      out.push({ out: job.out, width: Math.round(box.width), height: Math.round(box.height) });
      continue;
    }
    // The layout box of #card never changes (only transforms and opacity move), so one clip fits every frame.
    const clip = await page.evaluate(() => {
      const c = document.getElementById('card');
      return { x: c.offsetLeft, y: c.offsetTop, width: c.offsetWidth, height: c.offsetHeight };
    });
    fs.rmSync(job.frames, { recursive: true, force: true });
    fs.mkdirSync(job.frames, { recursive: true });
    const n = Math.max(1, Math.round(job.duration * job.fps));
    for (let i = 0; i < n; i++) {
      await page.evaluate((t) => window.seek(t), i / job.fps);
      await page.screenshot({ path: path.join(job.frames, String(i).padStart(4, '0') + '.png'), clip, omitBackground: true });
    }
    out.push({ out: job.frames, width: clip.width, height: clip.height });
  }
  await browser.close();
  console.log(JSON.stringify(out));
})().catch((e) => { console.error(e); process.exit(1); });
