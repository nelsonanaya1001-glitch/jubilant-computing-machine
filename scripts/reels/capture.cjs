/* Full-length phone captures for the scrolling reels.
   Scrolls each page top to bottom first: lazy images only load, and
   reveal-on-scroll sections only become visible, once they've been in view.
   Without this the full-page shot is mostly blank boxes. */
const { chromium } = require('playwright');

const SITES = [
  ['launchboarding',  'https://launchboarding.com'],
  ['socco',           'https://soccogroupinc.com'],
  ['investinghouse',  'https://investinghouse.net'],
  ['elbarullo',       'https://elbarullo.com'],
  ['founders',        'https://foundersdistribution.com'],
  ['elevat8',         'https://elevat8sourcing.com'],
  ['voltiva',         'https://voltivawholesale.com'],
  ['tovexa',          'https://tovexaone.com'],
];
const out = process.argv[2];
const only = process.argv[3];

(async () => {
  const browser = await chromium.launch();
  for (const [slug, url] of SITES) {
    if (only && slug !== only) continue;
    const ctx = await browser.newContext({
      viewport: { width: 430, height: 932 }, deviceScaleFactor: 2, isMobile: true, hasTouch: true,
    });
    const page = await ctx.newPage();
    try {
      await page.goto(url, { waitUntil: 'networkidle', timeout: 45000 });
      await page.waitForTimeout(1500);
      // Walk down the page in viewport-sized steps so everything renders.
      const total = await page.evaluate(() => document.documentElement.scrollHeight);
      for (let y = 0; y < total; y += 600) {
        await page.evaluate((v) => window.scrollTo(0, v), y);
        await page.waitForTimeout(220);
      }
      await page.evaluate(() => window.scrollTo(0, 0));
      await page.waitForTimeout(1200);
      // Popups and cookie banners would sit over the whole scroll.
      await page.evaluate(() => {
        for (const el of document.querySelectorAll('[class*="cookie" i],[id*="cookie" i],[class*="consent" i]')) {
          if (getComputedStyle(el).position === 'fixed') el.remove();
        }
      });
      await page.screenshot({ path: `${out}/${slug}.png`, fullPage: true });
      const h = await page.evaluate(() => document.documentElement.scrollHeight);
      console.log('ok  ', slug.padEnd(15), `${h}px tall`);
    } catch (e) {
      console.log('FAIL', slug.padEnd(15), e.message.split('\n')[0].slice(0, 90));
    }
    await ctx.close();
  }
  await browser.close();
})();
