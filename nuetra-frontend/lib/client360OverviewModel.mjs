export function groupClient360Priorities({overview = {}, client = {}, biomarkers = {}} = {}) {
  const priorities = [
    ...(overview.missingRequiredFields?.length ? [{label: `${overview.missingRequiredFields.length} required profile field${overview.missingRequiredFields.length === 1 ? '' : 's'} missing`, action: 'Health Profile', group: 'Profile'}] : []),
    ...(biomarkers.pendingReviewCount ? [{label: `${biomarkers.pendingReviewCount} biomarker result${biomarkers.pendingReviewCount === 1 ? '' : 's'} need review`, action: 'Biomarkers', group: 'Clinical'}] : []),
    ...(client.intakeState && client.intakeState !== 'COMPLETED' ? [{label: `Onboarding ${client.intakeCompletionPercent ?? 0}% complete`, action: 'Overview', group: 'Onboarding'}] : []),
  ];
  return priorities.reduce((result, item) => {
    (result[item.group] ??= []).push(item);
    return result;
  }, {});
}
