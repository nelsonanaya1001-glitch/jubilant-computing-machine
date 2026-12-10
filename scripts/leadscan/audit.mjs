/**
 * Lead scanner.
 *
 * Takes a list of businesses and visits each one's website the way a customer
 * would — on a phone — then reports which of the three Launchboarding services
 * that business actually needs, based on what the page does or doesn't do.
 *
 * Nothing here is guessed. Every signal is something measured on the live page,
 * and a business with a good site simply comes back with nothing to sell.
 *
 *   node scripts/leadscan/audit.mjs leads.csv out/
 *
 * Input CSV columns: name,website,city,industry  (website may be blank)
 */
import { readFileSync, writeFileSync, mkdirSync } from "node:fs";
import { join } from "node:path";
import { createRequire } from "node:module";

// Playwright may be installed globally rather than in this project, and a bare
// ESM import only looks in node_modules. require() follows the global paths, so
// this resolves either way without adding a dependency to package.json.
const require_ = createRequire(import.meta.url);
let chromium;
try {
  ({ chromium } = require_("playwright"));
} catch {
  console.error(
    "playwright not found. Install it with:  npm i -D playwright && npx playwright install chromium"
  );
  process.exit(1);
}

const NAV_TIMEOUT = 30000;
const PHONE = { width: 390, height: 844 };

/* ---------------------------------------------------------------- parsing */

function parseCsv(text) {
  const rows = [];
  let row = [], cell = "", quoted = false;
  for (let i = 0; i < text.length; i++) {
    const c = text[i];
    if (quoted) {
      if (c === '"' && text[i + 1] === '"') { cell += '"'; i++; }
      else if (c === '"') quoted = false;
      else cell += c;
    } else if (c === '"') quoted = true;
    else if (c === ",") { row.push(cell); cell = ""; }
    else if (c === "\n") { row.push(cell); rows.push(row); row = []; cell = ""; }
    else if (c !== "\r") cell += c;
  }
  if (cell || row.length) { row.push(cell); rows.push(row); }
  const header = rows.shift().map((h) => h.trim().toLowerCase());
  return rows
    .filter((r) => r.some((v) => v.trim()))
    .map((r) => Object.fromEntries(header.map((h, i) => [h, (r[i] ?? "").trim()])));
}

const normUrl = (u) => {
  if (!u) return null;
  const t = u.trim().replace(/\s+/g, "");
  if (!t) return null;
  return /^https?:\/\//i.test(t) ? t : `https://${t}`;
};

/**
 * Pull a usable @handle out of the hrefs a site links to. Skips Instagram's
 * own pages (explore, reels, p/<post>) so a shared post never looks like an
 * account, and skips handles that are too short to be real.
 */
const IG_SKIP = new Set([
  "explore", "reels", "reel", "p", "tv", "stories", "accounts", "direct",
  "about", "legal", "developer", "instagram",
]);
export function instagramHandle(hrefs) {
  for (const href of hrefs) {
    const m = /instagram\.com\/+([A-Za-z0-9_.]+)/i.exec(href);
    if (!m) continue;
    const handle = m[1].replace(/\.+$/, "").toLowerCase();
    if (handle.length < 3 || IG_SKIP.has(handle)) continue;
    return handle;
  }
  return null;
}

/* ---------------------------------------------------------------- probing */

/** Everything we can learn from one page load. */
async function probe(browser, url) {
  const ctx = await browser.newContext({
    viewport: PHONE, deviceScaleFactor: 2, isMobile: true, hasTouch: true,
  });
  const page = await ctx.newPage();
  const requests = [];
  page.on("request", (r) => requests.push(r.url()));

  const t0 = Date.now();
  try {
    const resp = await page.goto(url, { waitUntil: "domcontentloaded", timeout: NAV_TIMEOUT });
    await page.waitForTimeout(2500);
    const loadMs = Date.now() - t0;

    const facts = await page.evaluate(() => {
      const meta = (sel, attr = "content") => document.querySelector(sel)?.getAttribute(attr) || null;
      return {
        title: document.title || "",
        viewport: meta('meta[name="viewport"]'),
        description: meta('meta[name="description"]'),
        ogImage: meta('meta[property="og:image"]'),
        favicon: !!document.querySelector('link[rel~="icon"],link[rel="shortcut icon"]'),
        // A page wider than the phone means horizontal scrolling on mobile.
        scrollW: document.documentElement.scrollWidth,
        innerW: window.innerWidth,
        textLen: (document.body?.innerText || "").replace(/\s+/g, " ").trim().length,
        forms: document.querySelectorAll("form").length,
        images: document.querySelectorAll("img").length,
        // Year in the footer, as a staleness hint.
        years: (document.body?.innerText || "").match(/\b(19|20)\d{2}\b/g)?.slice(-6) || [],
        generator: meta('meta[name="generator"]'),
        // Social links the business published itself. Taking the handle from
        // their own footer is the only way to be sure the account is theirs —
        // searching for a name turns up fan pages and lookalikes.
        socialHrefs: Array.from(document.querySelectorAll("a[href]"))
          .map((a) => a.getAttribute("href") || "")
          .filter((h) => /instagram\.com|facebook\.com|tiktok\.com|linkedin\.com/i.test(h))
          .slice(0, 40),
        // A tel: or mailto: link is the fastest signal that they take enquiries.
        tel: document.querySelector('a[href^="tel:"]')?.getAttribute("href")?.slice(4) || null,
        email: document.querySelector('a[href^="mailto:"]')?.getAttribute("href")?.slice(7) || null,
      };
    });

    facts.instagram = instagramHandle(facts.socialHrefs);
    delete facts.socialHrefs;

    const all = requests.join(" ");
    const tech = {
      metaPixel: /connect\.facebook\.net|facebook\.com\/tr/.test(all),
      googleTag: /googletagmanager\.com|google-analytics\.com|gtag\/js/.test(all),
      tiktokPixel: /analytics\.tiktok\.com/.test(all),
    };

    await ctx.close();
    return {
      ok: true,
      status: resp?.status() ?? 0,
      finalUrl: page.url?.() ?? url,
      https: (resp?.url() ?? url).startsWith("https://"),
      loadMs, ...facts, ...tech,
    };
  } catch (err) {
    await ctx.close();
    return { ok: false, error: String(err.message || err).split("\n")[0].slice(0, 160) };
  }
}

/* --------------------------------------------------------------- scoring  */

/**
 * Turn measurements into needs. Each finding is a plain sentence we can put in
 * front of the business owner, because a specific observation is what makes an
 * outreach message land.
 */
function assess(lead, p) {
  const needs = { website: [], branding: [], ads: [] };

  if (!lead.website) {
    needs.website.push("no website at all that we could find");
    needs.branding.push("no website means no logo or brand presence online");
    needs.ads.push("nowhere to send ad traffic");
    return { needs, score: 100, reachable: false };
  }
  if (!p.ok) {
    needs.website.push(`their site didn't load (${p.error})`);
    return { needs, score: 95, reachable: false };
  }
  if (p.status >= 400) needs.website.push(`their site returns an error (HTTP ${p.status})`);
  if (!p.https) needs.website.push("no HTTPS — browsers show visitors a 'Not secure' warning");
  if (!p.viewport) needs.website.push("no mobile viewport set, so the site doesn't adapt to phones");
  else if (p.scrollW > p.innerW + 24) needs.website.push("the page scrolls sideways on a phone");
  if (p.loadMs > 6000) needs.website.push(`slow to load (${(p.loadMs / 1000).toFixed(1)}s on mobile)`);
  if (p.textLen < 600) needs.website.push("almost no content — close to a placeholder page");
  if (p.forms === 0) needs.website.push("no contact or enquiry form anywhere on the page");
  if (!p.description) needs.website.push("no meta description, so Google shows a random snippet");

  const years = p.years.map(Number).filter((y) => y >= 2000 && y <= 2100);
  const newest = years.length ? Math.max(...years) : null;
  const thisYear = new Date().getFullYear();
  if (newest && thisYear - newest >= 2) {
    needs.website.push(`footer still says ${newest} — the site looks abandoned`);
  }

  if (!p.favicon) needs.branding.push("no favicon — the browser tab shows a blank page icon");
  if (!p.ogImage) needs.branding.push("no share image, so links to them post as a grey box");
  if (p.images < 3) needs.branding.push("barely any imagery — nothing visually identifying the brand");
  if (!p.title || p.title.length < 12) needs.branding.push("the page title is empty or generic");

  if (!p.metaPixel) needs.ads.push("no Meta Pixel — they can't retarget anyone who visits");
  if (!p.googleTag) needs.ads.push("no analytics, so they can't see where traffic comes from");
  if (p.metaPixel && p.forms === 0) needs.ads.push("running a pixel but nowhere to capture the lead");

  // Weight the score towards problems that cost the business money today.
  const score = Math.min(100,
    needs.website.length * 18 + needs.branding.length * 9 + needs.ads.length * 7);
  return { needs, score, reachable: true };
}

/** The single service to lead the pitch with. */
function primary(needs) {
  if (needs.website.length >= 2) return "website";
  if (needs.website.length === 1) return "website";
  if (needs.branding.length >= 2) return "branding";
  if (needs.ads.length >= 1) return "ads";
  if (needs.branding.length >= 1) return "branding";
  return null;
}

/* --------------------------------------------------------------- scripts  */

const PROOF = {
  logistics: "elbarullo.com and soccogroupinc.com",
  wholesale: "voltivawholesale.com and soccogroupinc.com",
  distribution: "foundersdistribution.com and tovexaone.com",
  sourcing: "elevat8sourcing.com and investinghouse.net",
  default: "soccogroupinc.com and voltivawholesale.com",
};

const proofFor = (industry = "") => {
  const k = Object.keys(PROOF).find((key) => industry.toLowerCase().includes(key));
  return PROOF[k || "default"];
};

function script(lead, verdict) {
  const lead_in = primary(verdict.needs);
  if (!lead_in) return null;
  const proof = proofFor(lead.industry);
  const who = lead.name;
  const top = verdict.needs[lead_in][0];

  const openers = {
    website: `Hey — came across ${who}. Noticed ${top}. I build sites for ${lead.industry || "companies"} around ${lead.city || "Miami"} (${proof} are mine). Want me to send a quick mockup of what yours could look like? Free, no pressure.`,
    branding: `Hey — looked at ${who}'s site. The business looks solid but ${top}, which makes it look smaller than it is. I do branding and sites for ${lead.industry || "companies"} in ${lead.city || "Miami"} — ${proof}. Want me to put together a quick logo and colour direction so you can see the difference?`,
    ads: `Hey — ${who}'s site looks good, so this isn't a pitch about rebuilding it. I noticed ${top}. That means every person who visits and leaves is gone for good. I run Meta ads for ${lead.industry || "companies"} around ${lead.city || "Miami"}. Want me to show you what a retargeting setup would look like for you?`,
  };

  const follow = `Following up on this — still happy to put the mockup together for ${who} if you want to see it. Takes me a day, costs you nothing.`;

  return { lead: lead_in, opener: openers[lead_in], follow };
}

/* ------------------------------------------------------------------- main */

const [, , inputPath, outDir = "scripts/leadscan/out"] = process.argv;
if (!inputPath) {
  console.error("usage: node scripts/leadscan/audit.mjs <leads.csv> [outDir]");
  process.exit(1);
}

mkdirSync(outDir, { recursive: true });
const leads = parseCsv(readFileSync(inputPath, "utf8"));
console.log(`scanning ${leads.length} businesses…\n`);

const browser = await chromium.launch();
const results = [];

for (const lead of leads) {
  const url = normUrl(lead.website);
  const p = url ? await probe(browser, url) : { ok: false, error: "no website listed" };
  const verdict = assess({ ...lead, website: url }, p);
  const s = script(lead, verdict);
  results.push({ ...lead, website: url, ...verdict, script: s, probe: p });

  const flag = s ? s.lead.toUpperCase().padEnd(8) : "—       ";
  console.log(
    `${String(verdict.score).padStart(3)}  ${flag} ${lead.name}` +
    (s ? `\n       ${verdict.needs[s.lead][0]}` : "  (site looks fine — nothing to pitch)")
  );
}
await browser.close();

results.sort((a, b) => b.score - a.score);
writeFileSync(join(outDir, "results.json"), JSON.stringify(results, null, 2));

// A markdown sheet to work from, one block per prospect, best first.
const md = [
  "# Lead scan", "",
  `Scanned ${results.length} businesses on ${new Date().toISOString().slice(0, 10)}.`,
  "Sorted by opportunity. Every finding below was measured on their live site.", "",
];
for (const r of results) {
  if (!r.script) continue;
  md.push(`## ${r.name}  —  score ${r.score}/100`);
  md.push(`**Lead with:** ${r.script.lead}${r.website ? `  ·  ${r.website}` : ""}`);
  md.push("");
  for (const kind of ["website", "branding", "ads"]) {
    if (r.needs[kind].length) {
      md.push(`**${kind}:**`);
      r.needs[kind].forEach((n) => md.push(`- ${n}`));
    }
  }
  md.push("", "**First message**", "", "> " + r.script.opener, "",
          "**If no reply after 3 days**", "", "> " + r.script.follow, "", "---", "");
}
writeFileSync(join(outDir, "outreach.md"), md.join("\n"));

const pitchable = results.filter((r) => r.script).length;
console.log(`\n${pitchable}/${results.length} worth contacting.`);
console.log(`→ ${join(outDir, "outreach.md")}`);
