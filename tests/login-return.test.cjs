'use strict';
// The sign-in page of the published site returns a person to the address they opened, a 4HB composition link included.
const assert = require('node:assert/strict');
const { readFileSync } = require('node:fs');
const { resolve } = require('node:path');
const test = require('node:test');

const source = readFileSync(resolve(__dirname, '../functions/_middleware.js'), 'utf8');
const middleware = import('data:text/javascript;base64,' + Buffer.from(source).toString('base64'));
const ORIGIN = 'https://pha.test';
const password = source.match(/const PASSWORD = '([^']+)'/)[1];

const signIn = async returnTo => {
  const body = new URLSearchParams({ password, returnTo });
  const { onRequest } = await middleware;
  return onRequest({ request: new Request(ORIGIN + '/__auth', { method: 'POST', body }), next: () => assert.fail('not signed in yet') });
};

test('The sign-in form keeps the whole address, query included', async () => {
  const { onRequest } = await middleware;
  const page = await onRequest({ request: new Request(ORIGIN + '/?composition=eyJ4IjoxfQ&lang=en', { headers: { accept: 'text/html' } }) });
  const field = (await page.text()).match(/name="returnTo" value="([^"]*)"/)[1];
  assert.equal(field, '/?composition=eyJ4IjoxfQ&amp;lang=en');
});

test('Signing in returns to that address', async () => {
  const response = await signIn('/?composition=eyJ4IjoxfQ');
  assert.equal(response.status, 302);
  assert.equal(response.headers.get('location'), ORIGIN + '/?composition=eyJ4IjoxfQ');
});

test('Signing in never leaves this site', async () => {
  for (const elsewhere of ['https://other.test/', '//other.test/', '/\\\\other.test/', '/\t/other.test', 'javascript:alert(1)']) {
    assert.equal((await signIn(elsewhere)).headers.get('location'), '/', elsewhere);
  }
  assert.equal(new URL((await signIn('/.//other.test/')).headers.get('location')).origin, ORIGIN);
});
