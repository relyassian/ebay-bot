// Price collector: run on Rafael's Mac (his IP/Chrome). Usage: node collector.mjs
// First time: npm i playwright && npx playwright install chromium
// Writes market_prices.csv (store,category,title,retail,price,discount_pct,url,seen_at) next to this file.
import { chromium } from 'playwright';
import fs from 'fs';
const OUT = new URL('./market_prices.csv', import.meta.url).pathname;
const seen = new Date().toISOString();
const rows = [];
const esc = s => '"' + String(s).replace(/"/g, "'") + '"';
const add = (store, cat, title, retail, price, url) => {
  if (!(price > 0)) return;
  const d = retail > 0 ? Math.round((1 - price / retail) * 100) : '';
  rows.push([store, cat, esc(title), retail || '', price, d, url, seen].join(','));
};

// 1) Shopify boutiques: open JSON feeds, no browser needed
const shopify = [
  ['nugnes1920', 'https://www.nugnes1920.com/en-us', ['shoes-man', 'clothing-man', 'bags-man', 'shoes-woman', 'clothing-woman', 'bags-woman']],
  ['antonioli', 'https://www.antonioli.eu/en-us', ['man-shoes-sneakers', 'man-shoes', 'woman-shoes', 'man-clothing', 'woman-clothing']],
];
for (const [store, base, cols] of shopify) for (const c of cols) {
  for (let p = 1; p < 40; p++) {
    let j; try { j = await (await fetch(`${base}/collections/${c}/products.json?limit=250&page=${p}`)).json(); } catch { break; }
    if (!j.products?.length) break;
    for (const x of j.products) {
      const v = x.variants?.[0] || {};
      if (!x.variants.some(y => y.available)) continue;
      add(store, c, `${x.vendor} ${x.title}`, +v.compare_at_price || 0, +v.price, `${base}/products/${x.handle}`);
    }
  }
}

// 2) JavaScript stores: real Chromium, scroll each category (tiles show retail + price)
const browser = await chromium.launch({ headless: false });
const page = await browser.newPage();
const cettire = ['men/shoes', 'men/clothing', 'men/bags', 'men/accessories', 'women/shoes', 'women/clothing', 'women/bags', 'women/accessories', 'kids', 'homeware', 'sale'];
for (const c of cettire) {
  await page.goto(`https://www.cettire.com/collections/${c}`, { waitUntil: 'domcontentloaded' });
  await page.waitForTimeout(4000);
  let last = 0, stall = 0;
  for (let i = 0; i < 200 && stall < 6; i++) {
    await page.mouse.wheel(0, 2500); await page.waitForTimeout(700);
    const n = await page.locator('a[href*="/products/"]').count();
    if (n === last) stall++; else { stall = 0; last = n; }
  }
  const tiles = await page.$$eval('a[href*="/products/"]', as => as.map(a => [a.innerText.replace(/\s+/g, ' ').replace(/^New Season /, ''), a.href]));
  for (const [t, href] of tiles) {
    const m = t.match(/\$([\d,.]+)\$([\d,.]+)/); if (!m) continue;
    add('cettire', c, t.slice(0, t.indexOf('$')).trim(), +m[1].replace(/,/g, ''), +m[2].replace(/,/g, ''), href.split('?')[0]);
  }
  console.log(c, tiles.length);
}
await browser.close();
fs.writeFileSync(OUT, 'store,category,title,retail,price,discount_pct,url,seen_at\n' + [...new Set(rows)].join('\n'));
console.log('wrote', rows.length, 'rows to', OUT);
