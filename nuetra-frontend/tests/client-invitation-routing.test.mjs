import test from 'node:test';
import assert from 'node:assert/strict';
import {usesProfessionIntakeInvitation} from '../lib/clientInvitationRouting.mjs';

test('dietitian and nutritionist professions use the original health-profile invitation flow',()=>{
  for(const profession of ['DIETITIAN','NUTRITIONIST','DIETITIAN_NUTRITIONIST']) {
    assert.equal(usesProfessionIntakeInvitation(profession), false, profession);
  }
});

test('supported profession-intake professions retain their existing invitation flow',()=>{
  assert.equal(usesProfessionIntakeInvitation('DIABETES_EDUCATOR'), true);
  assert.equal(usesProfessionIntakeInvitation('HEALTH_COACH'), true);
  assert.equal(usesProfessionIntakeInvitation('OTHER'), false);
});
