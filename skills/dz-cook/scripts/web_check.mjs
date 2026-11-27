#!/usr/bin/env node
// dz-cook web check: captures every shot and flow from SHOTS.json on the live site and
// measures console errors, failed requests, horizontal overflow, text contrast, flow
// steps and (optionally) same-origin links.
//
// Usage: node web_check.mjs --shots SHOTS.json --base http://127.0.0.1:8000 --out DIR
//          [--links] [--only S01,F01] [--playwright DIR] [--allow-remote] [--timeout 20000]
// Exit codes: 0 all gates pass, 1 a gate failed, 2 setup or usage error.

import { createRequire } from 'node:module';
import { existsSync, mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { homedir } from 'node:os';
import path from 'node:path';

const USAGE = 'usage: node web_check.mjs --shots SHOTS.json --base http://127.0.0.1:8000 --out DIR [--links] [--only S01,F01] [--playwright DIR] [--allow-remote] [--timeout ms]';
const LOCAL_HOSTS = new Set(['localhost', '127.0.0.1', '[::1]', '::1']);
const STEP_KEYS = new Set(['click', 'fill', 'select', 'press', 'waitFor', 'expectText', 'expectUrl', 'scroll', 'wait']);

function fail(msg) {
  console.error(`web_check: ${msg}`);
  console.error(USAGE);
  process.exit(2);
}

function parseArgs(argv) {
  const o = { links: false, allowRemote: false, timeout: 20000, only: null };
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    const next = () => { if (i + 1 >= argv.length) fail(`${a} needs a value`); return argv[++i]; };
    if (a === '--shots') o.shots = next();
    else if (a === '--base') o.base = next();
    else if (a === '--out') o.out = next();
    else if (a === '--playwright') o.playwright = next();
    else if (a === '--only') o.only = new Set(next().split(',').map(s => s.trim()).filter(Boolean));
    else if (a === '--timeout') o.timeout = Number(next());
    else if (a === '--links') o.links = true;
    else if (a === '--allow-remote') o.allowRemote = true;
    else if (a === '-h' || a === '--help') { console.log(USAGE); process.exit(0); }
    else fail(`unknown argument: ${a}`);
  }
  if (!o.shots || !o.base || !o.out) fail('--shots, --base and --out are required');
  if (!Number.isFinite(o.timeout) || o.timeout < 1000) fail('--timeout must be at least 1000 ms');
  return o;
}

function loadPlaywright(explicit) {
  const dirs = [explicit, process.env.DZ_COOK_PLAYWRIGHT, process.cwd(), path.join(homedir(), '.cache', 'dz-cook')]
    .filter(Boolean);
  for (const dir of dirs) {
    try {
      const req = createRequire(path.join(path.resolve(dir), 'noop.js'));
      return { pw: req('playwright'), from: dir };
    } catch { /* try next */ }
  }
  fail('Playwright not found. Install once: npm i --prefix ~/.cache/dz-cook playwright@1.63.0');
}

function validate(spec) {
  const errors = [];
  const ids = new Set();
  const items = [];
  for (const [kind, list] of [['shot', spec.shots || []], ['flow', spec.flows || []]]) {
    if (!Array.isArray(list)) { errors.push(`${kind}s must be an array`); continue; }
    for (const it of list) {
      if (!it || typeof it.id !== 'string' || !it.id) { errors.push(`${kind} without id`); continue; }
      if (ids.has(it.id)) errors.push(`duplicate id ${it.id}`);
      ids.add(it.id);
      if (typeof it.route !== 'string' || !it.route.startsWith('/')) errors.push(`${it.id}: route must start with /`);
      const vp = it.viewport;
      if (!Array.isArray(vp) || vp.length !== 2 || !vp.every(n => Number.isInteger(n) && n >= 200 && n <= 4000)) {
        errors.push(`${it.id}: viewport must be [width, height] between 200 and 4000`);
      }
      for (const [n, step] of (it.steps || []).entries()) {
        const keys = Object.keys(step || {});
        if (keys.length !== 1 || !STEP_KEYS.has(keys[0])) errors.push(`${it.id} step ${n + 1}: one of ${[...STEP_KEYS].join(', ')}`);
      }
      items.push({ ...it, kind });
    }
  }
  if (!items.length) errors.push('SHOTS.json has no shots or flows');
  return { items, errors };
}

async function runStep(page, step, timeout) {
  const [key] = Object.keys(step);
  const v = step[key];
  switch (key) {
    case 'click': await page.locator(v).first().click({ timeout }); break;
    case 'fill': await page.locator(v[0]).first().fill(String(v[1]), { timeout }); break;
    case 'select': await page.locator(v[0]).first().selectOption(String(v[1]), { timeout }); break;
    case 'press': await page.locator(v[0]).first().press(String(v[1]), { timeout }); break;
    case 'waitFor': await page.locator(v).first().waitFor({ state: 'visible', timeout }); break;
    case 'expectText': await page.getByText(String(v)).first().waitFor({ state: 'visible', timeout }); break;
    case 'expectUrl': {
      const deadline = Date.now() + timeout;
      while (!page.url().includes(v)) {
        if (Date.now() > deadline) throw new Error(`url ${page.url()} does not contain ${v}`);
        await page.waitForTimeout(100);
      }
      break;
    }
    case 'scroll':
      await page.evaluate(y => window.scrollTo(0, y === 'bottom' ? document.documentElement.scrollHeight : Number(y)), v);
      await page.waitForTimeout(300);
      break;
    case 'wait': await page.waitForTimeout(Math.min(Number(v) || 0, 5000)); break;
  }
}

// Runs in the page. Approximates WCAG AA contrast for visible text over solid backgrounds.
function measureInPage() {
  // Resolve any CSS color (rgb, hex, oklch, color()) to sRGB through a 1px canvas.
  const cv = document.createElement('canvas');
  cv.width = cv.height = 1;
  const cx = cv.getContext('2d', { willReadFrequently: true });
  const cache = new Map();
  const parse = c => {
    if (!c) return null;
    if (cache.has(c)) return cache.get(c);
    let v;
    if (c === 'transparent') v = { r: 0, g: 0, b: 0, a: 0 };
    else {
      cx.clearRect(0, 0, 1, 1);
      cx.fillStyle = 'rgba(0,0,0,0)';
      cx.fillStyle = c;
      cx.fillRect(0, 0, 1, 1);
      const d = cx.getImageData(0, 0, 1, 1).data;
      v = { r: d[0], g: d[1], b: d[2], a: d[3] / 255 };
    }
    cache.set(c, v);
    return v;
  };
  const lum = ({ r, g, b }) => {
    const f = v => { v /= 255; return v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4; };
    return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b);
  };
  const over = (top, bottom) => ({
    r: top.r * top.a + bottom.r * (1 - top.a),
    g: top.g * top.a + bottom.g * (1 - top.a),
    b: top.b * top.a + bottom.b * (1 - top.a), a: 1,
  });
  const background = el => {
    const layers = [];
    for (let n = el; n; n = n.parentElement) {
      const cs = getComputedStyle(n);
      if (cs.backgroundImage && cs.backgroundImage !== 'none') return null;
      const c = parse(cs.backgroundColor);
      if (c && c.a > 0) { layers.push(c); if (c.a >= 1) break; }
    }
    let bg = { r: 255, g: 255, b: 255, a: 1 };
    for (let i = layers.length - 1; i >= 0; i--) bg = over(layers[i], bg);
    return bg;
  };
  const fails = [];
  let checked = 0, unmeasured = 0;
  const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  const seen = new Set();
  while (walker.nextNode()) {
    const t = walker.currentNode;
    const el = t.parentElement;
    if (!el || seen.has(el) || !t.textContent.trim()) continue;
    seen.add(el);
    const cs = getComputedStyle(el);
    const rect = el.getBoundingClientRect();
    if (cs.visibility === 'hidden' || cs.display === 'none' || Number(cs.opacity) === 0 || rect.width < 1 || rect.height < 1) continue;
    if (['SCRIPT', 'STYLE', 'NOSCRIPT'].includes(el.tagName)) continue;
    if (el.closest('[aria-hidden="true"]')) continue;
    const bg = background(el);
    const fg = parse(cs.color);
    if (!bg || !fg) { unmeasured++; continue; }
    const fgc = over(fg, bg);
    const L1 = lum(fgc), L2 = lum(bg);
    const ratio = (Math.max(L1, L2) + 0.05) / (Math.min(L1, L2) + 0.05);
    const size = parseFloat(cs.fontSize);
    const bold = Number(cs.fontWeight) >= 700;
    const need = size >= 24 || (bold && size >= 18.66) ? 3 : 4.5;
    checked++;
    if (ratio < need) {
      fails.push({ text: t.textContent.trim().slice(0, 60), tag: el.tagName.toLowerCase(),
        cls: (el.className && typeof el.className === 'string') ? el.className.slice(0, 60) : '',
        ratio: Math.round(ratio * 100) / 100, need });
    }
  }
  const doc = document.documentElement;
  return {
    contrast: { checked, unmeasured, fails: fails.slice(0, 25), failCount: fails.length },
    overflow: Math.max(0, doc.scrollWidth - doc.clientWidth),
    links: [...document.querySelectorAll('a[href]')].map(a => a.href),
  };
}

async function main() {
  const o = parseArgs(process.argv.slice(2));
  let base;
  try { base = new URL(o.base); } catch { fail(`invalid --base URL: ${o.base}`); }
  if (!LOCAL_HOSTS.has(base.hostname) && !o.allowRemote) {
    fail(`refusing non-local base ${base.origin}; pass --allow-remote only for a preview environment named in BRIEF`);
  }
  if (!existsSync(o.shots)) fail(`not a file: ${o.shots}`);
  let spec;
  try { spec = JSON.parse(readFileSync(o.shots, 'utf8')); } catch (e) { fail(`cannot parse ${o.shots}: ${e.message}`); }
  const { items, errors } = validate(spec);
  if (errors.length) fail(errors.join('; '));
  const selected = o.only ? items.filter(i => o.only.has(i.id)) : items;
  if (!selected.length) fail('--only matched nothing');

  const { pw, from } = loadPlaywright(o.playwright);
  mkdirSync(o.out, { recursive: true });
  let browser;
  try {
    browser = await pw.chromium.launch();
  } catch (e) {
    fail(`cannot launch Chromium (${e.message.split('\n')[0]}). Run: npx --prefix ~/.cache/dz-cook playwright install chromium`);
  }

  const results = [];
  const allLinks = new Set();
  for (const it of selected) {
    const ctx = await browser.newContext({ viewport: { width: it.viewport[0], height: it.viewport[1] }, deviceScaleFactor: 1 });
    const page = await ctx.newPage();
    const r = { id: it.id, kind: it.kind, route: it.route, viewport: it.viewport, console: [], requests: [], steps: [], error: null };
    page.on('console', m => { if (m.type() === 'error') r.console.push(m.text().slice(0, 300)); });
    page.on('pageerror', e => r.console.push(`pageerror: ${String(e.message).slice(0, 300)}`));
    page.on('requestfailed', q => r.requests.push({ url: q.url(), failure: q.failure()?.errorText || 'failed' }));
    page.on('response', res => {
      try { if (new URL(res.url()).origin === base.origin && res.status() >= 400) r.requests.push({ url: res.url(), status: res.status() }); } catch { /* ignore */ }
    });
    try {
      const resp = await page.goto(new URL(it.route, base).href, { waitUntil: 'load', timeout: o.timeout });
      r.status = resp ? resp.status() : null;
      await page.evaluate(async () => { await document.fonts.ready; });
      await page.waitForLoadState('networkidle', { timeout: 5000 }).catch(() => {});
      for (const [n, step] of (it.steps || []).entries()) {
        try { await runStep(page, step, o.timeout); r.steps.push({ step: n + 1, ok: true }); }
        catch (e) { r.steps.push({ step: n + 1, ok: false, error: e.message.split('\n')[0] }); break; }
      }
      const m = await page.evaluate(measureInPage);
      r.contrast = m.contrast;
      r.overflow = m.overflow;
      for (const href of m.links) {
        try { const u = new URL(href); if (u.origin === base.origin) { u.hash = ''; allLinks.add(u.href); } } catch { /* ignore */ }
      }
      const shotPath = path.join(o.out, `${it.id}.png`);
      await page.screenshot({ path: shotPath, fullPage: Boolean(it.fullPage) });
      r.screenshot = shotPath;
    } catch (e) {
      r.error = e.message.split('\n')[0];
    }
    await ctx.close();
    results.push(r);
  }

  let links = null;
  if (o.links) {
    const ctx = await browser.newContext();
    links = { checked: 0, broken: [] };
    for (const href of [...allLinks].sort()) {
      links.checked++;
      try {
        const res = await ctx.request.get(href, { timeout: o.timeout, maxRedirects: 5 });
        if (res.status() >= 400) links.broken.push({ url: href, status: res.status() });
      } catch (e) { links.broken.push({ url: href, error: e.message.split('\n')[0] }); }
    }
    await ctx.close();
  }
  await browser.close();

  const gates = {
    load: results.filter(r => r.error || (r.status && r.status >= 400)).map(r => r.id),
    console: results.filter(r => r.console.length).map(r => r.id),
    requests: results.filter(r => r.requests.length).map(r => r.id),
    overflow: results.filter(r => r.overflow > 0).map(r => r.id),
    contrast: results.filter(r => r.contrast && r.contrast.failCount > 0).map(r => r.id),
    steps: results.filter(r => r.steps.some(s => !s.ok)).map(r => r.id),
    links: links ? links.broken.map(b => b.url) : [],
  };
  const passed = Object.values(gates).every(v => v.length === 0);
  const report = { measured: 'web_check.mjs', base: base.origin, playwrightFrom: from, passed, gates,
    contrastUnmeasured: results.reduce((n, r) => n + (r.contrast ? r.contrast.unmeasured : 0), 0),
    links, results };
  writeFileSync(path.join(o.out, 'report.json'), JSON.stringify(report, null, 2) + '\n');

  console.log(`web_check: ${passed ? 'PASS' : 'FAIL'} (${results.length} checked, report ${path.join(o.out, 'report.json')})`);
  for (const [g, ids] of Object.entries(gates)) {
    if (ids.length) console.log(`  ${g}: ${ids.slice(0, 10).join(', ')}${ids.length > 10 ? ` (+${ids.length - 10})` : ''}`);
  }
  console.log(`  contrast not measured (text over images or gradients): ${report.contrastUnmeasured}`);
  process.exit(passed ? 0 : 1);
}

main().catch(e => { console.error(`web_check: ${e.stack || e}`); process.exit(2); });
