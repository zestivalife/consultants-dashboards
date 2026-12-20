import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import test from 'node:test';

const root = path.resolve(import.meta.dirname, '..');
const read = (file) => fs.readFileSync(path.join(root, file), 'utf8');

test('Client 360 exposes governed Fiteatsy Care messaging only for an authorised health connection', () => {
  const client360 = read('components/external/ExternalClient360.jsx');
  assert.match(client360, /hasAuthorizedHealthConnection\(client\).*FiteatsyCareMessages/s);
  assert.match(client360, /onOpenHealthContext=\{\(\)=>setActive\('Health Profile'\)\}/);
});

test('professional Care replies retain the Unicode-aware short-text boundary and do not synthesize health content', () => {
  const component = read('components/external/FiteatsyCareMessages.jsx');
  assert.match(component, /Array\.from\(value\)\.length/);
  assert.match(component, /charCount\(body\)\s*>\s*160/);
  assert.match(component, /maxLength=\{320\}/);
  assert.match(component, /reference\.kind\.replaceAll/);
  assert.doesNotMatch(component, /healthScore|calculate|diagnos/i);
});

test('practice API functions use the existing authenticated practice gateway endpoints', () => {
  const api = read('lib/practiceOperationsApi.js');
  assert.match(api, /getFiteatsyCareMessages\(id\).*request\(`\/fiteatsy-connections/);
  assert.match(api, /sendFiteatsyCareMessage\(id,payload\).*method:'POST'/);
  assert.match(api, /markFiteatsyCareMessagesRead\(id\).*method:'POST'/);
});
