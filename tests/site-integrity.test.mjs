// Run offline with node --test tests/site-integrity.test.mjs
import assert from 'node:assert/strict';
import { readFileSync, readdirSync } from 'node:fs';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';
import test from 'node:test';

const root = fileURLToPath(new URL('../', import.meta.url));
const base = new URL('https://williamjiamin.github.io/retro-computer-site/');
const external = new Set(['rippaxlabs.com', 'indiedevwilliam.com', 'apps.apple.com']);
const retired = /\b(?:pay\.rippaxlabs\.com|freequicknews\.com|learn-language-free\.com)\b/i;

function list(dir = '') {
  return readdirSync(join(root, dir), { withFileTypes: true }).flatMap(entry => {
    if (entry.name.startsWith('.') || ['node_modules', 'tests'].includes(entry.name)) return [];
    const path = dir + entry.name;
    return entry.isDirectory() ? list(path + '/') : entry.isFile() ? [path] : [];
  });
}

// GitHub Pages is case sensitive, even when the local checkout is on Windows.
const files = new Set(list());
const read = path => readFileSync(join(root, path), 'utf8');
const pages = [...files].filter(path => path.endsWith('.html'));
function elements(path) {
  const source = read(path).replace(/<!--[\\s\\S]*?-->/g, '');
  return source.match(/<[a-z](?:[^>"']|"[^"]*"|'[^']*')*>/gi) ?? [];
}

function attributes(tag) {
  const attrs = {};
  for (const [, name, double, single, bare] of tag.matchAll(/\s([\w:-]+)\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s>]+))/g)) {
    attrs[name.toLowerCase()] = double ?? single ?? bare;
  }
  return attrs;
}

function resolve(from, raw) {
  const message = from + ' → ' + raw;
  assert.ok(raw.trim() && raw.trim() !== '#', message);
  assert.doesNotMatch(raw.trim(), /^[\\/]|\\|%2f|%5c/i, message);
  const url = new URL(raw, new URL(from, base));
  if (['mailto:', 'tel:'].includes(url.protocol)) return null;
  assert.equal(url.protocol, 'https:', message);
  assert.doesNotMatch(url.hostname, retired, message);
  if (url.origin !== base.origin) {
    assert.ok(external.has(url.host), message);
    return null;
  }
  const path = decodeURIComponent(url.pathname);
  assert.ok(path.startsWith(base.pathname), message);
  const local = path.slice(base.pathname.length) + (path.endsWith('/') ? 'index.html' : '');
  assert.ok(files.has(local), message);
  if (url.hash) {
    const id = decodeURIComponent(url.hash.slice(1));
    assert.ok(elements(local).some(tag => attributes(tag).id === id), message);
  }
  return local;
}

function links(page) {
  return elements(page).filter(tag => /^<a\b/i.test(tag)).map(tag => attributes(tag).href);
}

test('every local URL and fragment resolves inside ' + base.pathname, () => {
  assert.ok(pages.includes('index.html'));
  for (const page of pages) {
    for (const [, url] of read(page).matchAll(/url\(\s*['"]?([^'")\s]+)['"]?\s*\)/gi)) resolve(page, url);
    for (const tag of elements(page)) {
      const attrs = attributes(tag);
      assert.doesNotMatch(tag, /^<base\b/i, page);
      for (const name of ['href', 'src', 'poster']) {
        if (name in attrs) resolve(page, attrs[name]);
      }
      if (attrs.property === 'og:image') resolve(page, attrs.content);
      if (attrs.srcset) {
        for (const item of attrs.srcset.split(',')) resolve(page, item.trim().split(/\s+/)[0]);
      }
      if (/^<img\b/i.test(tag)) {
        assert.ok(attrs.src && attrs.alt?.trim(), page + ' → ' + tag);
      }
    }
  }
});


test('visitors can reach the studio, privacy and support documents', () => {
  const hrefs = links('index.html');
  assert.ok(hrefs.includes('https://rippaxlabs.com/products/'));
  const targets = hrefs.map(href => resolve('index.html', href));
  for (const doc of ['PRIVACY.md', 'SUPPORT.md', 'privacy-policy.html']) {
    assert.ok(targets.includes(doc) && read(doc).trim(), doc);
  }
  for (const path of [...pages, 'PRIVACY.md', 'SUPPORT.md']) {
    assert.doesNotMatch(read(path), retired, path);
  }
});

test('each device has all eight original PNGs, described and linked at full size', () => {
  const press = [...files].filter(path => /^press\/.*\.png$/i.test(path));
  const images = elements('index.html').filter(tag => /^<img\b/i.test(tag)).map(attributes);
  const hrefs = links('index.html');
  const views = ['museum', 'dive', 'desktop', 'games', 'console', 'chat', 'terminal', 'studio'];
  const descriptions = new Set();
  for (const device of ['mac', 'ipad', 'iphone']) {
    for (const [i, view] of views.entries()) {
      const path = 'press/' + device + '-0' + (i + 1) + '-' + view + '.png';
      assert.ok(press.includes(path), path);
    }
  }
  for (const path of press) {
    const image = images.find(img => resolve('index.html', img.src) === path);
    assert.ok(image && hrefs.includes(image.src), path);
    assert.ok(image.alt.trim().length >= 18 && !descriptions.has(image.alt), path);
    descriptions.add(image.alt);
    const png = readFileSync(join(root, path));
    assert.equal(png.subarray(0, 8).toString('hex'), '89504e470d0a1a0a', path);
    assert.equal(png.readUInt32BE(16), Number(image.width), path);
    assert.equal(png.readUInt32BE(20), Number(image.height), path);
    assert.equal(png.subarray(-8, -4).toString(), 'IEND', path);
  }
});
