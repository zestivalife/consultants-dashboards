import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';

const client360 = readFileSync(new URL('../components/external/ExternalClient360.jsx', import.meta.url), 'utf8');
const dietPlan = readFileSync(new URL('../components/external/ExternalMultiDietPlan.jsx', import.meta.url), 'utf8');
const commonFoodEditor = readFileSync(new URL('../components/platform/CommonFoodPlanEditor.jsx', import.meta.url), 'utf8');

test('Client 360 presentation optimisation stays at the rendering boundary', () => {
  assert.doesNotMatch(client360, /client360-compact|<style>/);
  assert.match(client360, /rounded-\[28px\].*p-2\.5/);
  assert.match(client360, /data-testid="client360-navigation"/);
  assert.match(client360, /ExternalMultiDietPlan/);
  assert.match(client360, /ExternalHealthRecords/);
  assert.match(client360, /ExternalProgressReports/);
  assert.match(client360, /ExternalNutritionAssessment/);
  assert.match(client360, /ExternalBiomarkerHistory/);
  assert.match(client360, /onSaveDates/);
  assert.match(dietPlan, /diet-editor-shell/);
  assert.doesNotMatch(dietPlan, /class\*=/);
  assert.match(commonFoodEditor, /xl:grid-cols-\[220px_minmax\(0,1fr\)\]/);
  assert.match(commonFoodEditor, /layoutDensity = 'default'/);
  assert.match(dietPlan, /layoutDensity="compact"/);
  assert.match(dietPlan, /Save version/);
  assert.match(dietPlan, /Approve exact version/);
  assert.match(dietPlan, /Publish to Client App/);
});
