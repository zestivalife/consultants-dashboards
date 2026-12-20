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

test('professional Care messages can initiate evidence-linked communication without consuming the client quota', () => {
  const component = read('components/external/FiteatsyCareMessages.jsx');
  assert.match(component, /Array\.from\(value\)\.length/);
  assert.match(component, /charCount\(body\)\s*>\s*4000/);
  assert.match(component, /maxLength=\{4000\}/);
  assert.match(component, /getFiteatsyCareMessageTemplates/);
  assert.match(component, /getFiteatsyCareEvidence/);
  assert.match(component, /evidence_references/);
  assert.match(component, /reference\.kind\.replaceAll/);
  assert.match(component, /Load earlier messages/);
  assert.match(component, /messageDay/);
  assert.match(component, /template\.category/);
  assert.doesNotMatch(component, /healthScore|calculate|diagnos/i);
});

test('practice API functions use the existing authenticated practice gateway endpoints', () => {
  const api = read('lib/practiceOperationsApi.js');
  assert.match(api, /getFiteatsyCareMessages\(id,\{limit,before\}=\{\}\).*URLSearchParams/);
  assert.match(api, /sendFiteatsyCareMessage\(id,payload\).*method:'POST'/);
  assert.match(api, /markFiteatsyCareMessagesRead\(id\).*method:'POST'/);
  assert.match(api, /getFiteatsyCareMessageTemplates\(id\).*care-message-templates/);
  assert.match(api, /getFiteatsyCareEvidence\(id\).*care-evidence/);
});
