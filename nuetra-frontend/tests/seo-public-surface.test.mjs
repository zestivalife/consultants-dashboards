import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';

const read = file => fs.readFileSync(new URL(`../${file}`, import.meta.url), 'utf8');

test('public SEO pages have unique canonical paths and factual product language', () => {
  const page = read('components/public-consultant/PublicSeoPage.jsx');
  for (const path of ['/features', '/dietitian-practice-management', '/nutritionist-practice-management', '/diet-plan-management', '/client-health-management']) assert.match(page, new RegExp(path.replaceAll('/', '\\/')));
  assert.match(page, /does not diagnose or replace clinical judgement/);
  assert.match(page, /application\/ld\+json/);
});

test('robots and sitemap keep private workspaces out of crawl discovery', () => {
  const robots = read('pages/robots.txt.js');
  const sitemap = read('pages/sitemap.xml.js');
  for (const path of ['/api/', '/dashboard/', '/workspace/', '/client-portal/', '/internal-admin/']) assert.match(robots, new RegExp(path.replaceAll('/', '\\/')));
  assert.doesNotMatch(sitemap, /workspace|dashboard|client-portal|client-information/);
  assert.match(sitemap, /features|dietitian-practice-management|faq/);
});

test('public FAQ uses visible answers for its FAQ schema', () => {
  const faq = read('pages/faq.js');
  assert.match(faq, /FAQPage/);
  assert.match(faq, /What is Zestiva 360\?/);
  assert.match(faq, /does not diagnose, triage or replace clinical judgement/);
});
