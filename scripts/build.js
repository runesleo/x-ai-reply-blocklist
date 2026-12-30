const { readFileSync, writeFileSync } = require('node:fs');
const { resolve } = require('node:path');
const assert = require('node:assert/strict');
const { accounts, totals } = require('../data/blocklist.json');
const manifest = require('../extension/manifest.json');

const path = name => resolve(__dirname, '..', name);
const read = name => readFileSync(path(name), 'utf8');
const pairs = accounts.map(({username, user_id}) => {
  assert.match(username, /^[a-z0-9_]{1,15}$/i);
  assert.match(user_id, /^[1-9]\d*$/);
  return [username, user_id];
});
assert.equal(pairs.length, totals.accounts);
assert.equal(new Set(pairs.map(([name]) => name.toLowerCase())).size, pairs.length);
assert.equal(new Set(pairs.map(([, id]) => id)).size, pairs.length);

const list = '// Generated from data/blocklist.json by scripts/build.js\n' +
  'const replyBlocklist = [\n' + pairs.map(pair => '  ' + JSON.stringify(pair)).join(',\n') + '\n];\n';
const header = `// ==UserScript==
// @name ${manifest.name}
// @namespace https://github.com/runesleo/x-ai-reply-blocklist
// @version ${manifest.version}
// @description ${manifest.description}
// @match https://x.com/*
// @run-at document-idle
// @noframes
// @grant none
// @license MIT
// ==/UserScript==
`;
const body = manifest.content_scripts[0].js.map(file =>
  file === 'accounts.js' ? list : read('extension/' + file)).join('\n');
const userscript = header + "\n(() => {\n'use strict';\n" + body + '})();\n';

for (const [name, code] of [
  ['extension/accounts.js', list],
  ['userscript/x-ai-reply-blocker.user.js', userscript]
]) {
  if (process.argv.includes('--check')) {
    if (read(name) !== code) throw new Error(name + ' is stale. Run node scripts/build.js');
  } else {
    writeFileSync(path(name), code);
  }
}
console.log(`${pairs.length} accounts · v${manifest.version} · ${process.argv.includes('--check') ? 'checked' : 'built'}`);
