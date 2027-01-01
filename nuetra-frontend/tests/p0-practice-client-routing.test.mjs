import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';

const directory = fs.readFileSync(new URL('../../services/practice-operations-service/app/client_directory.py', import.meta.url), 'utf8');
const sql = fs.readFileSync(new URL('../../services/practice-operations-service/app/main.py', import.meta.url), 'utf8');
const workspace = fs.readFileSync(new URL('../components/external/ExternalSaaSWorkspace.jsx', import.meta.url), 'utf8');

test('directory projects tenant-scoped practice identity and explicit origin', () => {
  assert.match(sql, /LEFT JOIN external_practice_clients pc ON pc\.tenant_id=:tenant AND pc\.client_id=v\.client_id AND pc\.status='ACTIVE'/);
  assert.match(sql, /CASE WHEN pc\.client_id IS NOT NULL THEN 'PRACTICE_CLIENT' ELSE 'FITEATSY_ASSIGNED' END client_origin/);
  assert.match(directory, /practice_first_name/);
  assert.match(directory, /row\.get\("practice_email"\)/);
  assert.match(directory, /"origin": row\.get\("client_origin"\)/);
});

test('practice clients remain in Client 360 while genuine pending Fiteatsy assignments stay restricted', () => {
  assert.match(workspace, /resolveClientWorkspace\(selected\)/);
  assert.match(workspace, /resolveClientWorkspace\(client\)==='CLIENT_360'/);
  assert.match(workspace, /resolveClientWorkspace\(selected\)==='ASSIGNED_RESTRICTED'/);
  assert.doesNotMatch(workspace, /PRACTICE_CLIENT_PENDING/);
  assert.match(workspace, /AssignedClientAccessView/);
});
