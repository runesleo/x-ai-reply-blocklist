const { test } = require('node:test');
const assert = require('node:assert/strict');
const { readFileSync } = require('node:fs');
const { execFileSync } = require('node:child_process');
const vm = require('node:vm');
const read = path => readFileSync(path, 'utf8');
const manifest = () => JSON.parse(read('extension/manifest.json'));
const script = 'userscript/x-ai-reply-blocker.user.js';

test('MV3 runs local JS in order, only on x.com, without extra permissions', () => {
  const m = manifest();
  assert.deepEqual(Object.keys(m).sort(), ['content_scripts', 'description', 'manifest_version', 'name', 'version']);
  assert.equal(m.manifest_version, 3);
  assert.ok(m.name.trim() && m.name.length <= 75 && m.description.trim() && m.description.length <= 132);
  assert.match(m.version, /^\d+(\.\d+){0,3}$/);
  assert.ok(m.version.split('.').every(n => Number(n) <= 65535 && String(Number(n)) === n));
  assert.ok(m.version.split('.').some(Number));
  assert.deepEqual(m.content_scripts, [{
    matches: ['https://x.com/*'], js: ['accounts.js', 'filter.js', 'content.js'], run_at: 'document_idle'
  }]);
  for (const file of m.content_scripts[0].js) new vm.Script(read('extension/' + file));
});

test('userscript is standalone with the same scope and version', () => {
  const code = read(script);
  new vm.Script(code);
  assert.ok(code.startsWith('// ==UserScript==\n'));
  const header = code.split('// ==/UserScript==\n')[0];
  assert.deepEqual(header.match(/@(?:match|include|grant|connect|require|resource)\s+.+/g),
    ['@match https://x.com/*', '@grant none']);
  assert.ok(header.includes('@version ' + manifest().version + '\n'));
  assert.match(header, /@run-at document-idle/);
});

test('packaged account pairs exactly match JSON in order', () => {
  const list = vm.runInNewContext(read('extension/accounts.js') + '\nreplyBlocklist');
  const { accounts } = JSON.parse(read('data/blocklist.json'));
  assert.deepEqual(JSON.parse(JSON.stringify(list)), accounts.map(a => [a.username, a.user_id]));
});

test('both checked-in artifacts are reproducible without writes', () => {
  execFileSync(process.execPath, ['scripts/build.js', '--check'], {stdio: 'inherit'});
});
