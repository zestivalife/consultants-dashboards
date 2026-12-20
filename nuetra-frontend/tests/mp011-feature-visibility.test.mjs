import test from 'node:test';
import assert from 'node:assert/strict';
import {CONSULTANT_FEATURE_VISIBILITY,EXTERNAL_CONSULTANT_HIDDEN_VIEWS,filterConsultantNavigation,filterExternalConsultantNavigation,isConsultantViewVisible,resolveConsultantFeatureVisibility} from '../lib/consultantFeatureVisibility.mjs';

const navigation=[['clients','Clients'],['reports','Reports'],['automations','Automations'],['settings','Settings']];

test('MP-011 hides configured consultant surfaces without deleting definitions',()=>{
  assert.deepEqual(filterConsultantNavigation(navigation).map(([id])=>id),['clients']);
  assert.equal(isConsultantViewVisible('reports'),false);
  assert.equal(CONSULTANT_FEATURE_VISIBILITY.neckMeasurement,false);
});

test('external consultant sidebar hides only the approved presentation entries',()=>{
  const navigation=[
    ['dashboard','Dashboard'],['clients','Clients'],['leads','Leads'],['plans','Diet Plans'],['reports','Reports'],
    ['communication','Communication'],['packages','Packages'],['billing','Billing'],['payments','Payments'],['ai-copilot','AI Copilot'],
    ['marketplace','Public Profile'],['audit-centre','Audit Centre'],['resources','Resources'],['automations','Automations'],
    ['referrals','Referrals'],['progress-reports','Progress Reports'],['forms','Forms'],['consents','Consents'],['documents','Documents'],
    ['locations','Locations'],['support','Support'],['notification-centre','Notifications'],['global-search','Search & Recent'],['team','Team'],
  ];
  assert.equal(EXTERNAL_CONSULTANT_HIDDEN_VIEWS.size,18);
  assert.deepEqual(filterExternalConsultantNavigation(navigation).map(([id])=>id),['dashboard','clients','leads','plans']);
});

test('MP-011 features are restored through configuration only',()=>{
  const enabled=resolveConsultantFeatureVisibility({standaloneReports:true,automations:true,practiceSettings:true,neckMeasurement:true,governedPermissionCounts:true,personalHealthProfileFields:true});
  assert.deepEqual(filterConsultantNavigation(navigation,enabled).map(([id])=>id),['clients','reports','automations','settings']);
  assert.equal(enabled.neckMeasurement,true);
});

test('MP-011 isolated runtime flag restores hidden features without changing stored data',async()=>{
  const previous=process.env.NEXT_PUBLIC_EXTERNAL_ROUND2_FEATURES;
  process.env.NEXT_PUBLIC_EXTERNAL_ROUND2_FEATURES='true';
  try {
    const enabledModule=await import(`../lib/consultantFeatureVisibility.mjs?enabled=${Date.now()}`);
    assert.deepEqual(enabledModule.filterConsultantNavigation(navigation).map(([id])=>id),['clients','reports','automations','settings']);
    assert.equal(enabledModule.CONSULTANT_FEATURE_VISIBILITY.neckMeasurement,true);
    assert.equal(enabledModule.CONSULTANT_FEATURE_VISIBILITY.personalHealthProfileFields,true);
  } finally {
    if(previous===undefined)delete process.env.NEXT_PUBLIC_EXTERNAL_ROUND2_FEATURES;
    else process.env.NEXT_PUBLIC_EXTERNAL_ROUND2_FEATURES=previous;
  }
});

test('external consultant sidebar hides only the approved presentation entries',()=>{
  const navigation=[
    ['dashboard','Dashboard'],['clients','Clients'],['leads','Leads'],['plans','Diet Plans'],['reports','Reports'],
    ['communication','Communication'],['packages','Packages'],['billing','Billing'],['payments','Payments'],['ai-copilot','AI Copilot'],
    ['marketplace','Public Profile'],['audit-centre','Audit Centre'],['resources','Resources'],['automations','Automations'],
    ['referrals','Referrals'],['progress-reports','Progress Reports'],['forms','Forms'],['consents','Consents'],['documents','Documents'],
    ['locations','Locations'],['support','Support'],['notification-centre','Notifications'],['global-search','Search & Recent'],['team','Team'],
  ];
  assert.equal(EXTERNAL_CONSULTANT_HIDDEN_VIEWS.size,18);
  assert.deepEqual(filterExternalConsultantNavigation(navigation).map(([id])=>id),['dashboard','clients','leads','plans']);
});
