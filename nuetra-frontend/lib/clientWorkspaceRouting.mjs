export function resolveClientWorkspace(client = {}) {
  if (client.origin === 'PRACTICE_CLIENT') return 'CLIENT_360';
  if (client.relationshipStatus === 'ASSIGNED_CONNECTION_PENDING') return 'ASSIGNED_RESTRICTED';
  return 'CLIENT_360';
}
