import test from 'node:test';
import assert from 'node:assert/strict';
import {resolveClientWorkspace} from '../lib/clientWorkspaceRouting.mjs';

test('practice-created pending clients open Client 360',()=>assert.equal(resolveClientWorkspace({origin:'PRACTICE_CLIENT',relationshipStatus:'ASSIGNED_CONNECTION_PENDING'}),'CLIENT_360'));
test('pending Fiteatsy assignments remain restricted until consent',()=>assert.equal(resolveClientWorkspace({origin:'FITEATSY_ASSIGNED',relationshipStatus:'ASSIGNED_CONNECTION_PENDING'}),'ASSIGNED_RESTRICTED'));
test('consent-authorised clients remain in Client 360',()=>assert.equal(resolveClientWorkspace({origin:'FITEATSY_ASSIGNED',relationshipStatus:'CONNECTED_CONSENT_ACTIVE'}),'CLIENT_360'));
