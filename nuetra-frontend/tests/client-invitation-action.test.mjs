import test from 'node:test';
import assert from 'node:assert/strict';
import {clientInvitationActionLabel,resolveClientInvitationAction} from '../lib/clientInvitationAction.mjs';

test('invitation CTA generates when no invitation exists',()=>{
  assert.equal(resolveClientInvitationAction(), 'GENERATE');
  assert.equal(clientInvitationActionLabel('GENERATE'), 'Generate Invitation Link');
});

test('invitation CTA copies a recoverable link',()=>{
  assert.equal(resolveClientInvitationAction({shareUrl:'https://example.invalid/intake/token'}), 'COPY');
  assert.equal(resolveClientInvitationAction({invitation:{status:'PENDING',shareUrl:'https://example.invalid/intake/token'}}), 'COPY');
});

test('invitation CTA regenerates when state exists but token is not recoverable',()=>{
  for (const status of ['PENDING','OPENED','COMPLETED','EXPIRED','REVOKED']) {
    assert.equal(resolveClientInvitationAction({invitation:{status}}), 'REGENERATE');
  }
  assert.equal(clientInvitationActionLabel('REGENERATE'), 'Regenerate Link');
});
