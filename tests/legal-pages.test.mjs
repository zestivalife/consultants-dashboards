import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';

const page = fs.readFileSync('nuetra-frontend/components/public-consultant/LegalPage.jsx', 'utf8');
const privacy = fs.readFileSync('nuetra-frontend/pages/privacy-policy.js', 'utf8');
const terms = fs.readFileSync('nuetra-frontend/pages/terms-of-service.js', 'utf8');
const app = fs.readFileSync('nuetra-frontend/pages/_app.js', 'utf8');

test('legal routes are public wrappers around the shared legal page', () => {
  assert.match(privacy, /LegalPage kind="privacy"/);
  assert.match(terms, /LegalPage kind="terms"/);
  assert.match(page, /Privacy Policy \| Zestiva 360/);
  assert.match(page, /Terms & Conditions \| Zestiva 360/);
  assert.match(page, /How Zestiva 360 Protects Client Health Information/);
  assert.match(app, /'\/privacy-policy', '\/terms-of-service'/);
});

test('published legal pages cover required Zestiva 360 sections', () => {
  for (const section of ['Client Data and privacy', 'Professional responsibility', 'Subscription, trial and early-adopter proposal', 'Confidentiality', 'Export, suspension and termination', 'Consent and authorised access', 'Cookies and analytics', 'Individual rights and grievances', 'Security incidents']) {
    assert.match(page, new RegExp(section.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')));
  }
});

test('published legal pages avoid unsupported claims and placeholders', () => {
  assert.doesNotMatch(page, /ISO\s*27001|SOC\s*2|government[- ]certified|100% secure|deleted or anonymized within 30 days/i);
  assert.match(page, /does not claim full regulatory compliance or certification/);
  assert.match(page, /does not automatically erase professional records/);
  assert.doesNotMatch(page, /\[VERIFY\]|\[APPROVAL REQUIRED\]|Review draft|subject to final approval/i);
  assert.match(page, /effective on the date .* published/i);
  assert.match(page, /India and the United States/);
  assert.match(page, /does not claim automatic guardian verification/i);
  assert.match(page, /no fixed deletion period or complete export guarantee/i);
});
