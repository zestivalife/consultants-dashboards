export function resolveClientInvitationAction({ invitation = null, shareUrl = '' } = {}) {
  if (shareUrl || invitation?.shareUrl) return 'COPY';
  if (!invitation) return 'GENERATE';
  return 'REGENERATE';
}

export function clientInvitationActionLabel(action) {
  return {
    COPY: 'Copy Onboarding Link',
    GENERATE: 'Generate Invitation Link',
    REGENERATE: 'Regenerate Link',
  }[action] || 'Generate Invitation Link';
}
