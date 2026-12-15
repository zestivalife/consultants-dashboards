import test from 'node:test';
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';

const workspace = await readFile(new URL('../components/external/ExternalSaaSWorkspace.jsx', import.meta.url), 'utf8');
const connections = await readFile(new URL('../components/external/ExternalFiteatsyConnections.jsx', import.meta.url), 'utf8');

test('Clients page exposes the governed three-tab structure', () => {
  assert.match(workspace, /title="Clients"/);
  assert.match(workspace, /Manage your clients, connections and onboarding\./);
  assert.match(workspace, />All Clients</);
  assert.match(workspace, />Connections</);
  assert.match(workspace, />Pending Requests</);
  assert.match(workspace, /pageSize,setPageSize/);
  assert.match(workspace, /setPage\(1\)/);
  assert.match(workspace, /slice\(\(page-1\)\*pageSize,page\*pageSize\)/);
});

test('connection management keeps the existing actions and uses persisted expiry', () => {
  assert.match(connections, /Generate Connection PIN/);
  assert.match(connections, /revokeFiteatsyConnectionInvitation/);
  assert.match(connections, /expires \{new Date\(item\.expires_at\)\.toLocaleString\(\)\}/);
  assert.match(connections, /showConnections/);
  assert.match(connections, /showPending/);
});
