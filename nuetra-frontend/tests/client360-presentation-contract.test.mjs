import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import test from 'node:test';
import {groupClient360Priorities} from '../lib/client360OverviewModel.mjs';

const source = readFileSync(new URL('../components/external/ExternalClient360.jsx', import.meta.url), 'utf8');

test('Client 360 keeps the compact presentation landmarks at the rendering boundary', () => {
  assert.match(source, /data-testid="client360-workspace"/);
  assert.match(source, /data-testid="client360-navigation"/);
  assert.match(source, /data-testid="client360-overview"/);
  assert.match(source, /ClientCommandCentre/);
});

test('Client 360 retains all primary sections and governed module renderers', () => {
  for (const section of ['Overview', 'Health Profile', 'Biomarkers', 'Measurements', 'Health Records', 'Reports', 'Nutrition', 'Diet Plan']) {
    assert.match(source, new RegExp(`['\\"]${section}['\\"]`));
  }
  for (const renderer of ['ExternalHealthRecords', 'ExternalBiomarkerHistory', 'ExternalMultiDietPlan', 'ExternalNutritionAssessment']) {
    assert.match(source, new RegExp(renderer));
  }
});

test('overview priority grouping preserves actionable records and avoids empty placeholders', () => {
  const grouped = groupClient360Priorities({
    overview: {missingRequiredFields: ['weight']},
    client: {intakeState: 'IN_PROGRESS', intakeCompletionPercent: 42},
    biomarkers: {pendingReviewCount: 2},
  });
  assert.deepEqual(Object.keys(grouped), ['Profile', 'Clinical', 'Onboarding']);
  assert.equal(grouped.Profile[0].action, 'Health Profile');
  assert.equal(grouped.Clinical[0].action, 'Biomarkers');
  assert.equal(grouped.Onboarding[0].label, 'Onboarding 42% complete');
  assert.deepEqual(groupClient360Priorities({overview: {}, client: {intakeState: 'COMPLETED'}, biomarkers: {pendingReviewCount: 0}}), {});
});
