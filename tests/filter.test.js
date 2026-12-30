const { test } = require('node:test');
const assert = require('node:assert/strict');
const vm = require('node:vm');
const { readFileSync } = require('node:fs');
const { accounts, totals } = require('../data/blocklist.json');

const root = '2138124927873994866';
const reply = '2138124927873994867';
const author = accounts[0].username;
const profile = '/' + author;
const link = profile + '/status/' + reply;

function filter() {
  const code = readFileSync('extension/filter.js', 'utf8');
  const list = accounts.map(({username, user_id}) => [username, user_id]);
  return vm.runInNewContext(code + '\ncreateReplyFilter(list)', { list, URL });
}

test('the source list has unique handles and lossless decimal IDs', () => {
  assert.equal(accounts.length, totals.accounts);
  assert.equal(new Set(accounts.map(a => a.username.toLowerCase())).size, accounts.length);
  assert.equal(new Set(accounts.map(a => a.user_id)).size, accounts.length);
  for (const { username, user_id } of accounts) {
    assert.match(username, /^[a-z0-9_]{1,15}$/i);
    assert.match(user_id, /^[1-9]\d*$/);
  }
});

test('only post detail routes are eligible', () => {
  const { threadId } = filter();
  for (const path of ['/user/status/', '/i/web/status/', '/i/status/']) {
    assert.equal(threadId(path + root + '/'), root);
  }
  for (const path of ['/home', '/search', profile, '/user/status/1/photo/1',
    '/user/status/1/quotes', '/user/status/abc', '/foo/bar/status/1']) {
    assert.equal(threadId(path), null);
  }
});

test('all entries match via author links, including mixed case and both batches', () => {
  const { match } = filter();
  for (const { username } of accounts) {
    const id = match(root, 'https://x.com/' + username.toUpperCase() + '/?x=1',
      '/' + username + '/status/' + reply + '?s=20');
    assert.equal(id, reply);
  }
});

test('ignore focal post, ancestors, unrelated routes and ambiguous or external links', () => {
  const { match } = filter();
  for (const [name, status] of [
    [profile, profile + '/status/' + root], [profile, profile + '/status/2138124927873994865'],
    [profile + 'x', profile + 'x/status/' + reply], [profile, '/other/status/' + reply],
    ['/other', link], [profile, null], [null, link], [profile, link + '/photo/1'],
    ['https://example.org' + profile, link], [profile, '//example.org' + link],
    ['/search?q=' + author, link], [profile, '/i/web/status/' + reply],
  ]) assert.equal(match(root, name, status), null, String(status));
  assert.equal(match(null, profile, link), null);
});

test('when the author ID is available it protects against handle reuse and renames', () => {
  const { match } = filter();
  assert.equal(match(root, profile, link, '999'), null);
  assert.equal(match(root, '/renamed', '/renamed/status/' + reply, accounts[1].user_id), reply);
});
