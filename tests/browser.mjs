// Run both distributed artifacts in fresh Chromium profiles. No live X requests.
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { chromium } from 'playwright-core';

const { accounts } = JSON.parse(readFileSync('data/blocklist.json'));
const first = accounts[0].username;
const last = accounts.at(-1).username;
const extension = resolve('extension');
const userscript = readFileSync('userscript/x-ai-reply-blocker.user.js', 'utf8');

function post(name, id, body = 'Reply', focal = false) {
  const time = `<a role="link" href="/${name}/status/${id}"><time>12:00</time></a>`;
  return `<div data-testid="cellInnerDiv"><article data-testid="tweet" id="p${id}">
    <div data-testid="User-Name"><a href="/${name}">@${name}</a>${focal ? '' : time}</div>
    <div data-testid="tweetText">${body}</div>${focal ? time : ''}
  </article></div>`;
}

for (const mv3 of [true, false]) {
  const context = await chromium.launchPersistentContext('', {
    channel: 'chromium',
    args: mv3 ? [`--disable-extensions-except=${extension}`, `--load-extension=${extension}`] : []
  });
  try {
    const page = context.pages()[0];
    page.setDefaultTimeout(5000);
    const errors = [];
    page.on('pageerror', e => errors.push(e.message));
    const quote = `<div role="link"><div data-testid="User-Name"><a href="/${first}">@${first}</a>
      <a href="/${first}/status/555"><time>now</time></a></div></div>`;
    const html = `<!doctype html><meta charset="utf-8"><main data-testid="primaryColumn">
      ${post(first, 99)}${post(first, 100, quote, true)}
      ${post('someone', 101, '<a href="/' + first + '">mention</a>' + quote)}
      ${post(last, 102)}<div id="more"></div>
      <div data-testid="cellInnerDiv"><h2>Discover more</h2></div>
      ${post(first, 110)}</main><aside>${post(last, 103)}</aside>`;
    await context.route('**/*', route => route.request().isNavigationRequest()
      ? route.fulfill({ contentType: 'text/html', body: html }) : route.abort());
    await page.goto('https://x.com/' + first + '/status/100');
    if (!mv3) await page.addScriptTag({content: userscript});
    const buttons = page.locator('button');
    await buttons.first().waitFor();
    assert.equal(await buttons.count(), 1);
    const row = page.locator('#p102');
    assert.equal(await row.isVisible(), false);
    for (const id of [99, 100, 101, 103, 110]) assert.ok(await page.locator('#p' + id).isVisible());

    await buttons.first().click();
    assert.ok(await row.isVisible());
    await page.locator('#p101').evaluate(el => el.append(' updated'));
    await page.evaluate(() => new Promise(done => requestAnimationFrame(() => requestAnimationFrame(done))));
    assert.ok(await row.isVisible());
    await buttons.first().click();
    assert.equal(await row.isVisible(), false);
    await row.locator('a').first().evaluate(a => a.href = '/someone');
    await row.waitFor({state:'visible'});
    assert.equal(await buttons.count(), 0);

    await page.locator('#p100').evaluate(el => el.remove());
    await page.locator('#more').evaluate((el, value) => el.innerHTML = value, post(first, 104));
    await buttons.first().waitFor();
    await page.locator('#p104').evaluate(el => el.dataset.userId = '999');
    await buttons.first().waitFor({state:'detached'});
    await page.locator('#p104').evaluate(el => delete el.dataset.userId);
    await buttons.first().waitFor();
    await page.setViewportSize({width:360, height:640});
    assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
    await page.evaluate(() => history.pushState({}, '', '/home'));
    await buttons.first().waitFor({state:'detached'});
    assert.ok(await page.locator('#p104').isVisible());
    await page.evaluate(() => history.pushState({}, '', '/user/status/100'));
    await page.locator('main').evaluate((el, value) => el.insertAdjacentHTML('afterbegin', value),
      post('user', 100, 'New root', true));
    await buttons.first().waitFor();
    assert.equal(await buttons.count(), 1);
    assert.deepEqual(errors, []);
    console.log(mv3 ? 'Unpacked MV3 passed' : 'Standalone userscript passed');
  } finally {
    await context.close();
  }
}
