// Integration test for web_check.mjs against a local fixture server.
// Needs Playwright with Chromium: $DZ_COOK_PLAYWRIGHT, or ~/.cache/dz-cook. Skips otherwise.
// Run: node --test tests/cook/
import { test } from 'node:test';
import assert from 'node:assert/strict';
import http from 'node:http';
import { spawnSync } from 'node:child_process';
import { mkdtempSync, writeFileSync, readFileSync, existsSync } from 'node:fs';
import { tmpdir, homedir } from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const here = path.dirname(fileURLToPath(import.meta.url));
const script = path.resolve(here, '../../skills/dz-cook/scripts/web_check.mjs');
const pwDir = process.env.DZ_COOK_PLAYWRIGHT || path.join(homedir(), '.cache', 'dz-cook');
const havePw = existsSync(path.join(pwDir, 'node_modules', 'playwright', 'package.json'));

const page = (body, head = '') => `<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width">${head}<style>body{margin:0;font:16px sans-serif;background:#fff;color:#111}</style></head><body>${body}</body></html>`;
const PAGES = {
  '/good': page('<h1>Hola</h1><p>Texto legible</p><a href="/form">form</a>'),
  '/low': page('<p style="color:#bbb">gris claro sobre blanco</p><p style="color:oklch(0.85 0 0)">oklch claro</p>'),
  '/wide': page('<div style="width:900px">ancho</div>'),
  '/err': page('<p>ok</p><script>console.error("boom")</script><img src="/missing.png" alt="">'),
  '/broken': page('<a href="/nope">roto</a>'),
  '/overimg': page('<div style="background-image:linear-gradient(#000,#333);color:#fff"><p>sobre gradiente</p></div>'),
  '/form': page('<form action="/thanks" method="get"><input id="email" name="email"><button type="submit">Enviar</button></form>'),
  '/thanks': page('<p>Gracias</p>'),
};

function serve() {
  return new Promise(resolve => {
    const srv = http.createServer((req, res) => {
      const p = new URL(req.url, 'http://x').pathname;
      if (PAGES[p]) { res.writeHead(200, { 'content-type': 'text/html; charset=utf-8' }); res.end(PAGES[p]); }
      else { res.writeHead(404); res.end('not found'); }
    });
    srv.listen(0, '127.0.0.1', () => resolve(srv));
  });
}

function run(shots, extra = []) {
  const dir = mkdtempSync(path.join(tmpdir(), 'dzcook-wc-'));
  const file = path.join(dir, 'SHOTS.json');
  writeFileSync(file, JSON.stringify(shots));
  const out = path.join(dir, 'out');
  return new Promise(resolve => {
    // spawnSync would block the fixture server in this same process; run async.
    import('node:child_process').then(({ spawn }) => {
      const p = spawn(process.execPath, [script, '--shots', file, '--out', out, '--playwright', pwDir, ...extra]);
      let stdout = '', stderr = '';
      p.stdout.on('data', d => { stdout += d; });
      p.stderr.on('data', d => { stderr += d; });
      p.on('close', code => {
        const rp = path.join(out, 'report.json');
        resolve({ code, stdout, stderr, out, report: existsSync(rp) ? JSON.parse(readFileSync(rp, 'utf8')) : null });
      });
    });
  });
}

const vp = [800, 600];

test('usage errors exit 2 without a browser', () => {
  const r = spawnSync(process.execPath, [script, '--shots', 'x.json'], { encoding: 'utf8' });
  assert.equal(r.status, 2);
  assert.match(r.stderr, /required/);
});

test('refuses a non-local base URL', () => {
  const dir = mkdtempSync(path.join(tmpdir(), 'dzcook-wc-'));
  const f = path.join(dir, 's.json');
  writeFileSync(f, JSON.stringify({ shots: [{ id: 'S01', route: '/', viewport: vp }] }));
  const r = spawnSync(process.execPath, [script, '--shots', f, '--base', 'https://example.com', '--out', dir], { encoding: 'utf8' });
  assert.equal(r.status, 2);
  assert.match(r.stderr, /non-local/);
});

test('rejects invalid SHOTS.json entries', () => {
  const dir = mkdtempSync(path.join(tmpdir(), 'dzcook-wc-'));
  const f = path.join(dir, 's.json');
  writeFileSync(f, JSON.stringify({ shots: [{ id: 'S01', route: 'nope', viewport: [10, 10], steps: [{ hover: 'a' }] }] }));
  const r = spawnSync(process.execPath, [script, '--shots', f, '--base', 'http://127.0.0.1:1', '--out', dir], { encoding: 'utf8' });
  assert.equal(r.status, 2);
  assert.match(r.stderr, /route must start/);
  assert.match(r.stderr, /viewport/);
  assert.match(r.stderr, /step 1/);
});

test('gates against the fixture site', { skip: !havePw && 'Playwright not installed' }, async () => {
  const srv = await serve();
  const base = `http://127.0.0.1:${srv.address().port}`;
  try {
    const good = await run({ shots: [{ id: 'G', route: '/good', viewport: vp }] }, ['--base', base, '--links']);
    assert.equal(good.code, 0, good.stdout + good.stderr);
    assert.equal(good.report.passed, true);
    assert.ok(existsSync(path.join(good.out, 'G.png')));
    assert.equal(good.report.links.checked, 1);

    const bad = await run({
      shots: [
        { id: 'LOW', route: '/low', viewport: vp },
        { id: 'WIDE', route: '/wide', viewport: [390, 844] },
        { id: 'ERR', route: '/err', viewport: vp },
        { id: 'BRK', route: '/broken', viewport: vp },
        { id: 'IMG', route: '/overimg', viewport: vp },
        { id: 'GONE', route: '/gone', viewport: vp },
      ],
      flows: [
        { id: 'F_OK', route: '/form', viewport: vp, steps: [{ fill: ['#email', 'a@b.c'] }, { click: 'button' }, { expectText: 'Gracias' }, { expectUrl: '/thanks' }] },
        { id: 'F_BAD', route: '/form', viewport: vp, steps: [{ click: 'button' }, { expectText: 'Nunca aparece' }] },
      ],
    }, ['--base', base, '--links', '--timeout', '3000']);
    assert.equal(bad.code, 1, bad.stdout + bad.stderr);
    const g = bad.report.gates;
    assert.deepEqual(g.contrast, ['LOW']);
    const low = bad.report.results.find(r => r.id === 'LOW');
    assert.equal(low.contrast.failCount, 2, 'hex and oklch text both measured');
    assert.deepEqual(g.overflow, ['WIDE']);
    assert.deepEqual(g.console.sort(), ['ERR', 'GONE'].sort());
    assert.ok(g.requests.includes('ERR'));
    assert.deepEqual(g.load, ['GONE']);
    assert.deepEqual(g.steps, ['F_BAD']);
    assert.ok(g.links.some(u => u.endsWith('/nope')));
    const img = bad.report.results.find(r => r.id === 'IMG');
    assert.equal(img.contrast.failCount, 0);
    assert.ok(img.contrast.unmeasured >= 1, 'text over gradients is reported, not judged');
  } finally {
    srv.close();
  }
});
