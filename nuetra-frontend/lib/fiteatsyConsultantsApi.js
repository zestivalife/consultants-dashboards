import { apiRequest, getToken, refreshAccessToken } from './api';
import { collectAllClientAllocationPages } from './clientAllocationPagination.mjs';
import { normalizeBiomarkerForPresentation } from './biomarkerPresentation.mjs';

const DEFAULT_FITEATSY_API_URL = 'https://fiteatsy-mobile-production.up.railway.app';

function isLocalhostRuntime() {
  return typeof window !== 'undefined' && window.location.hostname === 'localhost';
}

export function getFiteatsyApiBaseUrl() {
  if (isLocalhostRuntime()) {
    const configured = process.env.NEXT_PUBLIC_FITEATSY_API_URL || DEFAULT_FITEATSY_API_URL;
    return configured.replace(/\/+$/, '');
  }

  if (typeof window !== 'undefined') {
    return `${window.location.origin}/api/fiteatsy`;
  }

  const configured = process.env.NEXT_PUBLIC_FITEATSY_API_URL || DEFAULT_FITEATSY_API_URL;
  return configured.replace(/\/+$/, '');
}

function mapHealthMetric(metric) {
  if (!metric || typeof metric !== 'object') return null;
  return {
    status: metric.status || 'NOT_AVAILABLE',
    value: metric.value ?? null,
    unit: metric.unit ?? null,
    category: metric.category ?? null,
    reason: metric.reason ?? null,
    formulaVersion: metric.formulaVersion ?? null,
    calculatedAt: metric.calculatedAt ?? null,
    values: metric.values && typeof metric.values === 'object' ? metric.values : {},
  };
}

function mapBiomarker(record) {
  return normalizeBiomarkerForPresentation(record);
}

function mapClient(record) {
  const onboarding = record.onboarding && typeof record.onboarding === 'object' ? record.onboarding : {};
  const healthProfile = record.healthProfile && typeof record.healthProfile === 'object' ? record.healthProfile : {};
  return {
    id: record.clientId,
    clientId: record.clientId,
    name: record.name || 'Unnamed client',
    email: record.email ?? null,
    mobile: record.mobile ?? null,
    countryIso2: record.countryIso2 ?? record.country_iso2 ?? record.country?.iso2 ?? null,
    mobileNumberMasked: record.mobileNumberMasked ?? null,
    status: record.status ?? null,
    relationshipStatus: record.relationshipStatus ?? record.status ?? null,
    assignmentStatus: record.assignmentStatus ?? null,
    connectionState: record.connectionState ?? null,
    healthDataAuthorized: record.healthDataAuthorized === true,
    accountStatus: record.accountStatus ?? null,
    height: record.height ?? onboarding.height ?? null,
    weight: record.weight ?? onboarding.weight ?? null,
    goal: record.goal ?? onboarding.goal ?? null,
    activityLevel: record.activityLevel ?? onboarding.activityLevel ?? null,
    dietPreference: record.dietPreference ?? onboarding.dietPreference ?? null,
    medicalConditions: Array.isArray(record.medicalConditions)
      ? record.medicalConditions
      : Array.isArray(onboarding.medicalConditions)
        ? onboarding.medicalConditions
        : null,
    biomarkerStatus: record.biomarkerStatus ?? healthProfile.biomarkerStatus ?? null,
    reportsCount: typeof record.reportsCount === 'number' ? record.reportsCount : Number(healthProfile.reportsCount ?? 0),
    lastHealthUpdate: record.lastHealthUpdate ?? healthProfile.lastHealthUpdate ?? null,
    age: record.age ?? onboarding.age ?? null,
    gender: record.gender ?? onboarding.gender ?? null,
    profileCompleted: Boolean(record.profileCompleted ?? healthProfile.profileCompleted),
    registeredAt: record.registeredAt || null,
    lastActiveAt: record.lastActiveAt || null,
  };
}

async function readJsonResponse(response) {
  const text = await response.text();
  if (!text) return null;
  try {
    return JSON.parse(text);
  } catch {
    return { raw: text };
  }
}

async function requestFiteatsyJson(path) {
  return requestFiteatsy(path, { method: 'GET' });
}

async function requestFiteatsy(path, options = {}) {
  const token = getToken();
  const url = `${getFiteatsyApiBaseUrl()}${path}`;
  const response = await fetch(url, {
    method: options.method || 'GET',
    headers: {
      Accept: 'application/json',
      ...(options.body ? { 'Content-Type': 'application/json' } : {}),
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
      ...(options.headers || {}),
    },
    ...(options.body ? { body: JSON.stringify(options.body) } : {}),
    ...(options.signal ? { signal: options.signal } : {}),
  });
  let body = await readJsonResponse(response);

  if (response.status === 401) {
    const refreshedToken = await refreshAccessToken().catch(() => null);
    if (refreshedToken) {
      const retryResponse = await fetch(url, {
        method: options.method || 'GET',
        headers: {
          Accept: 'application/json',
          ...(options.body ? { 'Content-Type': 'application/json' } : {}),
          Authorization: `Bearer ${refreshedToken}`,
          ...(options.headers || {}),
        },
        ...(options.body ? { body: JSON.stringify(options.body) } : {}),
        ...(options.signal ? { signal: options.signal } : {}),
      });
      body = await readJsonResponse(retryResponse);
      if (retryResponse.ok) return body;

      const retryError = new Error(
        body?.message || body?.error || `Fiteatsy request failed (${retryResponse.status})`
      );
      retryError.status = retryResponse.status;
      retryError.data = body;
      throw retryError;
    }
  }

  if (!response.ok) {
    const error = new Error(body?.message || body?.error || `Fiteatsy request failed (${response.status})`);
    error.status = response.status;
    error.data = body;
    throw error;
  }

  return body;
}

export function listExternalClients(filters = {}) {
  const params = new URLSearchParams();
  Object.entries(filters).forEach(([key, value]) => {
    if (value !== undefined && value !== null && value !== '') params.set(key, String(value));
  });
  return apiRequest(`/practice-operations/clients?${params}`, { method: 'GET' });
}

export function createExternalClient(payload) {
  return requestFiteatsy('/v1/external/clients', { method: 'POST', body: payload });
}

export function getExternalClient(clientId) {
  return requestFiteatsy(`/v1/external/clients/${encodeURIComponent(clientId)}`, { method: 'GET' });
}

export function updateExternalClient(clientId, payload) {
  return requestFiteatsy(`/v1/external/clients/${encodeURIComponent(clientId)}`, { method: 'PATCH', body: payload });
}

export async function downloadExternalDietPlan(clientId) {
  const token = getToken();
  const url = `${getFiteatsyApiBaseUrl()}/v1/external/clients/${encodeURIComponent(clientId)}/diet-plan/download`;
  const response = await fetch(url, {
    method: 'GET',
    headers: {
      Accept: 'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
    },
  });

  if (!response.ok) {
    const body = await readJsonResponse(response);
    const error = new Error(body?.message || body?.error || `Fiteatsy request failed (${response.status})`);
    error.status = response.status;
    error.data = body;
    throw error;
  }

  const blob = await response.blob();
  const disposition = response.headers.get('content-disposition') || '';
  const match = disposition.match(/filename=\"?([^\";]+)\"?/i);
  return { blob, filename: match?.[1] || 'external-consultant-diet-plan.docx' };
}

export function updateExternalClient360(clientId, section, values) {
  return requestFiteatsy(`/v1/external/clients/${encodeURIComponent(clientId)}/profile`, { method: 'PATCH', body: { section, values } });
}
export function updateExternalDietEligibility(clientId, values) {
  return requestFiteatsy(`/v1/external/clients/${encodeURIComponent(clientId)}/diet-eligibility`, { method: 'PATCH', body: { values } });
}

export function getExternalClientTimeline(clientId) {
  return requestFiteatsy(`/v1/external/clients/${encodeURIComponent(clientId)}/timeline`, { method: 'GET' });
}

export function getExternalClientDocuments(clientId) {
  return requestFiteatsy(`/v1/external/clients/${encodeURIComponent(clientId)}/documents`, { method: 'GET' });
}

export async function uploadExternalClientDocument(clientId, payload) {
  const data = new FormData();
  data.append('document', payload.file);
  data.append('category', payload.category);
  if (payload.displayName) data.append('displayName', payload.displayName);
  if (payload.documentDate) data.append('documentDate', payload.documentDate);
  if (payload.providerName) data.append('providerName', payload.providerName);
  if (payload.notes) data.append('notes', payload.notes);
  const response = await fetch(`${getFiteatsyApiBaseUrl()}/v1/external/clients/${encodeURIComponent(clientId)}/documents`, { method: 'POST', body: data, headers: { Authorization: `Bearer ${getToken()}` } });
  const body = await readJsonResponse(response);
  if (!response.ok) {
    const error = new Error(body?.safe_message || (response.status < 500 ? body?.message : null) || 'The report could not be uploaded. Please try again.');
    error.status = response.status;
    error.data = body;
    throw error;
  }
  return body;
}

export function updateExternalClientDocument(clientId, documentId, payload) {
  return requestFiteatsy(`/v1/external/clients/${encodeURIComponent(clientId)}/documents/${encodeURIComponent(documentId)}`, { method: 'PATCH', body: payload });
}

export function archiveExternalClientDocument(clientId, documentId) {
  return requestFiteatsy(`/v1/external/clients/${encodeURIComponent(clientId)}/documents/${encodeURIComponent(documentId)}`, { method: 'DELETE' });
}

export function processExternalClientReport(clientId, documentId) {
  return requestFiteatsy(`/v1/external/clients/${encodeURIComponent(clientId)}/documents/${encodeURIComponent(documentId)}/process`, { method: 'POST' });
}

export function getExternalReportExtraction(clientId, documentId) {
  return requestFiteatsy(`/v1/external/clients/${encodeURIComponent(clientId)}/documents/${encodeURIComponent(documentId)}/extraction`, { method: 'GET' });
}

export function getExternalClientBiomarkers(clientId) {
  return requestFiteatsy(`/v1/external/clients/${encodeURIComponent(clientId)}/biomarkers`, { method: 'GET' });
}

export function getExternalDietPlan(clientId) { return requestFiteatsy(`/v1/external/clients/${encodeURIComponent(clientId)}/diet-plan`, { method: 'GET' }); }
export function listExternalDietPlans(clientId) { return requestFiteatsy(`/v1/external/clients/${encodeURIComponent(clientId)}/diet-plans`, { method: 'GET' }); }
export function getExternalDietPlanById(clientId, planId) { return requestFiteatsy(`/v1/external/clients/${encodeURIComponent(clientId)}/diet-plans/${encodeURIComponent(planId)}`, { method: 'GET' }); }
export function createExternalDietPlan(clientId, targets) { return requestFiteatsy(`/v1/external/clients/${encodeURIComponent(clientId)}/diet-plans`, { method: 'POST', body: targets }); }
export function saveExternalDietPlanById(clientId, planId, options) { return requestFiteatsy(`/v1/external/clients/${encodeURIComponent(clientId)}/diet-plans/${encodeURIComponent(planId)}/draft`, { method: 'PUT', body: { options } }); }
export function publishExternalDietPlanById(clientId, planId) { return requestFiteatsy(`/v1/external/clients/${encodeURIComponent(clientId)}/diet-plans/${encodeURIComponent(planId)}/publish`, { method: 'POST', body: {} }); }
export function getExternalDietPlanHistoryById(clientId, planId) { return requestFiteatsy(`/v1/external/clients/${encodeURIComponent(clientId)}/diet-plans/${encodeURIComponent(planId)}/history`, { method: 'GET' }); }
export function generateExternalDietPlan(clientId, targets) { return requestFiteatsy(`/v1/external/clients/${encodeURIComponent(clientId)}/diet-plan/generate`, { method: 'POST', body: targets }); }
export function saveExternalDietPlan(clientId, options) { return requestFiteatsy(`/v1/external/clients/${encodeURIComponent(clientId)}/diet-plan/draft`, { method: 'PUT', body: { options } }); }
export function publishExternalDietPlan(clientId) { return requestFiteatsy(`/v1/external/clients/${encodeURIComponent(clientId)}/diet-plan/publish`, { method: 'POST', body: {} }); }
export function getExternalDietPlanHistory(clientId) { return requestFiteatsy(`/v1/external/clients/${encodeURIComponent(clientId)}/diet-plan/history`, { method: 'GET' }); }
export function getExternalDietPlanVersion(clientId, versionId) { return requestFiteatsy(`/v1/external/clients/${encodeURIComponent(clientId)}/diet-plan/versions/${encodeURIComponent(versionId)}`, { method: 'GET' }); }
export function compareExternalDietPlanVersions(clientId, fromVersionId, toVersionId) { const params=new URLSearchParams({fromVersionId,toVersionId}); return requestFiteatsy(`/v1/external/clients/${encodeURIComponent(clientId)}/diet-plan/compare?${params}`, { method: 'GET' }); }
export function duplicateExternalDietPlanVersion(clientId, versionId) { return requestFiteatsy(`/v1/external/clients/${encodeURIComponent(clientId)}/diet-plan/versions/${encodeURIComponent(versionId)}/duplicate`, { method: 'POST', body: {} }); }
export async function downloadExternalDietPlanVersion(clientId, versionId) {
  const token=getToken();
  const response=await fetch(`${getFiteatsyApiBaseUrl()}/v1/external/clients/${encodeURIComponent(clientId)}/diet-plan/versions/${encodeURIComponent(versionId)}/download`,{headers:{Accept:'application/vnd.openxmlformats-officedocument.wordprocessingml.document',...(token?{Authorization:`Bearer ${token}`}:{})}});
  if(!response.ok){const body=await readJsonResponse(response);throw Object.assign(new Error(body?.message||body?.error||`Fiteatsy request failed (${response.status})`),{status:response.status,data:body});}
  const disposition=response.headers.get('content-disposition')||'';const match=disposition.match(/filename="?([^";]+)"?/i);
  return{blob:await response.blob(),filename:match?.[1]||'external-consultant-diet-plan-history.docx'};
}
const externalCommonFoodPath = (clientId, planId, suffix = '') => `/v1/external/clients/${encodeURIComponent(clientId)}/diet-plans/${encodeURIComponent(planId)}/common-food${suffix}`;
export function searchExternalCommonFoods(clientId, filters = {}, signal) { const params=new URLSearchParams();Object.entries(filters).forEach(([key,value])=>{if(value!==undefined&&value!==null&&value!=='')params.set(key,String(value));});return requestFiteatsy(`/v1/consultants/clients/${encodeURIComponent(clientId)}/common-foods?${params}`,{method:'GET',signal}); }
export async function generateExternalCommonFoodCandidates(clientId, planId) { const response=await requestFiteatsy(externalCommonFoodPath(clientId,planId,'/options'));const grouped=new Map();for(const option of response.options||[]){const rows=grouped.get(option.mealHead)||[];rows.push(option);grouped.set(option.mealHead,rows);}return{planVersionId:response.planVersionId,meals:[...grouped].map(([mealHead,options])=>({mealHead,options}))}; }
export async function readExternalCommonFoodOptions(clientId, planId) { const response=await requestFiteatsy(externalCommonFoodPath(clientId,planId,'/options'));const counts=new Map();const options=(response.options||[]).filter(option=>{const count=counts.get(option.mealHead)||0;counts.set(option.mealHead,count+1);return count<5;});return{...response,options}; }
export function createExternalCommonFoodOption(clientId, planId, payload) { return requestFiteatsy(externalCommonFoodPath(clientId,planId,'/options'),{method:'POST',body:payload}); }
export function replaceExternalCommonFoodSelection(clientId, planId, payload) { return requestFiteatsy(externalCommonFoodPath(clientId,planId,'/options'),{method:'PUT',body:payload}); }
export function replaceExternalCommonFoodComponent(clientId, planId, optionId, componentId, payload) { return requestFiteatsy(externalCommonFoodPath(clientId,planId,`/options/${encodeURIComponent(optionId)}/components/${encodeURIComponent(componentId)}`),{method:'PATCH',body:payload}); }
export function addExternalCommonFoodComponent(clientId, planId, optionId, payload) { return requestFiteatsy(externalCommonFoodPath(clientId,planId,`/options/${encodeURIComponent(optionId)}/components`),{method:'POST',body:payload}); }
export function removeExternalCommonFoodComponent(clientId, planId, optionId, componentId, expectedPlanVersionId) { return requestFiteatsy(externalCommonFoodPath(clientId,planId,`/options/${encodeURIComponent(optionId)}/components/${encodeURIComponent(componentId)}`),{method:'DELETE',body:{expectedPlanVersionId}}); }
export function updateExternalCommonFoodServing(clientId, planId, optionId, componentId, payload) { return requestFiteatsy(externalCommonFoodPath(clientId,planId,`/options/${encodeURIComponent(optionId)}/components/${encodeURIComponent(componentId)}/serving`),{method:'PATCH',body:payload}); }

export function getExternalBiomarkerHistory(clientId, biomarkerId) {
  return requestFiteatsy(`/v1/external/clients/${encodeURIComponent(clientId)}/biomarkers/${encodeURIComponent(biomarkerId)}/history`, { method: 'GET' });
}

export function confirmExternalBiomarker(clientId, observationId) {
  return requestFiteatsy(`/v1/external/clients/${encodeURIComponent(clientId)}/biomarker-observations/${encodeURIComponent(observationId)}/confirm`, { method: 'POST' });
}

export function correctExternalBiomarker(clientId, observationId, correction) {
  return requestFiteatsy(`/v1/external/clients/${encodeURIComponent(clientId)}/biomarker-observations/${encodeURIComponent(observationId)}`, { method: 'PATCH', body: correction });
}

export function rejectExternalBiomarker(clientId, observationId) {
  return requestFiteatsy(`/v1/external/clients/${encodeURIComponent(clientId)}/biomarker-observations/${encodeURIComponent(observationId)}/reject`, { method: 'POST' });
}

export async function downloadExternalClientDocument(clientId, documentId, fileName) {
  const url = `${getFiteatsyApiBaseUrl()}/v1/external/clients/${encodeURIComponent(clientId)}/documents/${encodeURIComponent(documentId)}/download`;
  const response = await fetch(url, { headers: { Authorization: `Bearer ${getToken()}` } });
  if (!response.ok) throw new Error(`Document download failed (${response.status})`);
  const anchor = document.createElement('a');
  anchor.href = URL.createObjectURL(await response.blob());
  anchor.download = fileName;
  anchor.click();
  URL.revokeObjectURL(anchor.href);
}

export function getPracticeClientIdentity(sourceClientId) {
  return requestFiteatsy(`/v1/external/clients/practice-clients/${encodeURIComponent(sourceClientId)}/identity`, { method: 'GET' });
}

export function registerPracticeClientIdentity(sourceClientId) {
  return requestFiteatsy(`/v1/external/clients/practice-clients/${encodeURIComponent(sourceClientId)}/identity`, { method: 'POST' });
}

export function createExternalClientInvitation(clientId) {
  return requestFiteatsy(`/v1/external/clients/${encodeURIComponent(clientId)}/invitations`, { method: 'POST' });
}

export function getCurrentExternalClientInvitation(clientId) {
  return requestFiteatsy(`/v1/external/clients/${encodeURIComponent(clientId)}/invitations/current`, { method: 'GET' });
}

export function revokeExternalClientInvitation(clientId) {
  return requestFiteatsy(`/v1/external/clients/${encodeURIComponent(clientId)}/invitations/revoke`, { method: 'POST' });
}

export function regenerateExternalClientInvitation(clientId) {
  return requestFiteatsy(`/v1/external/clients/${encodeURIComponent(clientId)}/invitations/regenerate`, { method: 'POST' });
}

export function openExternalClientIntake(token) {
  return requestFiteatsy(`/v1/external/intake/${encodeURIComponent(token)}`, { method: 'GET' });
}

export function getExternalClientIntakeProfile(token) {
  return requestFiteatsy(`/v1/external/intake/${encodeURIComponent(token)}/profile`, { method: 'GET' });
}

export function saveExternalClientIntakeSection(token, section, data, currentSection) {
  return requestFiteatsy(`/v1/external/intake/${encodeURIComponent(token)}/section/${encodeURIComponent(section)}`, { method: 'PATCH', body: { data, currentSection } });
}

export function getExternalClientIntakeReview(token) {
  return requestFiteatsy(`/v1/external/intake/${encodeURIComponent(token)}/review`, { method: 'GET' });
}

export function submitExternalClientIntake(token) {
  return requestFiteatsy(`/v1/external/intake/${encodeURIComponent(token)}/submit`, { method: 'POST', body: { consentAccepted: true, consentVersion: 'external-health-intake-v1' } });
}

export async function uploadExternalClientIntakeDocument(token, category, file, idempotencyKey = crypto.randomUUID()) {
  const data = new FormData();
  data.append('category', category);
  data.append('document', file);
  const response = await fetch(`${getFiteatsyApiBaseUrl()}/v1/external/intake/${encodeURIComponent(token)}/documents`, { method: 'POST', body: data, headers: { Accept: 'application/json', 'Idempotency-Key': idempotencyKey } });
  const body = await readJsonResponse(response);
  if (!response.ok) { const error = new Error(body?.safe_message || (response.status < 500 ? body?.message : null) || 'The blood report could not be uploaded.'); error.status = response.status; error.data = body; throw error; }
  return normalizeExternalIntakeDocumentUpload(body);
}

export function normalizeExternalIntakeDocumentUpload(body) {
  const payload = body?.data ?? body;
  const document = payload?.document ?? payload?.data?.document ?? (payload?.id ? payload : null);
  if (!document?.id) throw new Error('The report was uploaded, but its document reference was missing. Please retry.');
  return { ...payload, document };
}

export function getFiteatsyConsultantOnboarding() {
  return requestFiteatsy('/v1/consultants/onboarding', { method: 'GET' });
}

export function getFiteatsyTenantContext(signal) {
  return requestFiteatsy('/v1/auth/me', { method: 'GET', signal });
}

export function updateFiteatsyConsultantOnboarding(payload) {
  return requestFiteatsy('/v1/consultants/onboarding', { method: 'PATCH', body: payload });
}

export function completeFiteatsyConsultantOnboarding(version) {
  return requestFiteatsy('/v1/consultants/onboarding/complete', {
    method: 'POST',
    body: { version },
  });
}

export async function listFoodAuthorisation(filters = {}, signal) {
  const params = new URLSearchParams();
  Object.entries(filters).forEach(([key, value]) => {
    if (value !== undefined && value !== null && value !== '') params.set(key, String(value));
  });
  return apiRequest(`/platform/fiteatsy/food-authorisation?${params}`, { method: 'GET', signal });
}

export async function bulkSetFoodAuthorisation(foodIds, status) {
  return apiRequest('/platform/fiteatsy/food-authorisation/bulk', {
    method: 'POST',
    body: { foodIds, status, reason: 'Super Admin food authorisation' },
    headers: { 'Idempotency-Key': crypto.randomUUID() },
  });
}

export async function listAdminGrievances(filters = {}) {
  const params = new URLSearchParams();
  Object.entries(filters).forEach(([key, value]) => {
    if (value !== undefined && value !== null && value !== '') params.set(key, String(value));
  });
  return requestFiteatsy(`/v1/admin/grievances?${params}`, { method: 'GET' });
}

export async function getAdminGrievance(grievanceId) {
  return requestFiteatsy(`/v1/admin/grievances/${encodeURIComponent(grievanceId)}`, { method: 'GET' });
}

export async function listAdminGrievanceAssignees() {
  return requestFiteatsy('/v1/admin/grievances/assignees', { method: 'GET' });
}

export async function updateAdminGrievance(grievanceId, patch) {
  return requestFiteatsy(`/v1/admin/grievances/${encodeURIComponent(grievanceId)}`, { method: 'PATCH', body: patch });
}

const commonFoodPath = (clientId, suffix = '') =>
  `/v1/consultants/clients/${encodeURIComponent(clientId)}${suffix}`;

/** Server-authoritative Common Food catalogue search. */
export async function searchFiteatsyCommonFoods(clientId, filters = {}, signal) {
  const params = new URLSearchParams();
  Object.entries(filters).forEach(([key, value]) => {
    if (value !== undefined && value !== null && value !== '') params.set(key, String(value));
  });
  return requestFiteatsy(`${commonFoodPath(clientId, '/common-foods')}?${params}`, { method: 'GET', signal });
}

export async function findSimilarFiteatsyFoods(name, signal) {
  return requestFiteatsy(`/v1/consultants/food-proposals/similar?name=${encodeURIComponent(name)}`, { method: 'GET', signal });
}

export async function createFiteatsyFoodProposal(payload) {
  return requestFiteatsy('/v1/consultants/food-proposals', { method: 'POST', body: payload });
}

export async function updateFiteatsyFoodProposal(proposalId, payload) {
  return requestFiteatsy(`/v1/consultants/food-proposals/${encodeURIComponent(proposalId)}`, { method: 'PATCH', body: payload });
}

export async function submitFiteatsyFoodProposal(proposalId, expectedRevision) {
  return requestFiteatsy(`/v1/consultants/food-proposals/${encodeURIComponent(proposalId)}/submit`, { method: 'POST', body: { expectedRevision } });
}

export async function listMyFiteatsyFoodProposals() {
  return requestFiteatsy('/v1/consultants/food-proposals/mine');
}

export async function listFiteatsyFoodProposalReviews() {
  return requestFiteatsy('/v1/consultants/food-proposals/review');
}

export async function getFiteatsyFoodProposal(proposalId) {
  return requestFiteatsy(`/v1/consultants/food-proposals/${encodeURIComponent(proposalId)}`);
}

export async function reviewFiteatsyFoodProposal(proposalId, payload) {
  return requestFiteatsy(`/v1/consultants/food-proposals/${encodeURIComponent(proposalId)}/review`, { method: 'POST', body: payload });
}

export async function listFiteatsyMealTemplates(filters = {}, signal) {
  const params = new URLSearchParams();
  Object.entries(filters).forEach(([key, value]) => { if (value !== undefined && value !== null && value !== '') params.set(key, String(value)); });
  return requestFiteatsy(`/v1/consultants/meal-templates?${params}`, { method: 'GET', signal });
}

export async function createFiteatsyMealTemplate(payload) {
  return requestFiteatsy('/v1/consultants/meal-templates', { method: 'POST', body: payload });
}

export async function activateFiteatsyMealTemplate(templateId) {
  return requestFiteatsy(`/v1/consultants/meal-templates/${encodeURIComponent(templateId)}/activate`, { method: 'POST', body: {} });
}

export async function archiveFiteatsyMealTemplate(templateId) {
  return requestFiteatsy(`/v1/consultants/meal-templates/${encodeURIComponent(templateId)}`, { method: 'DELETE' });
}

export async function cloneFiteatsyMealTemplate(templateId, name) {
  return requestFiteatsy(`/v1/consultants/meal-templates/${encodeURIComponent(templateId)}/clone`, { method: 'POST', body: name ? { name } : {} });
}

export async function applyFiteatsyMealTemplate(clientId, dietPlanId, templateId, revisionId) {
  return requestFiteatsy(commonFoodPath(clientId, `/diet-plans/${encodeURIComponent(dietPlanId)}/meal-templates/${encodeURIComponent(templateId)}/apply`), { method: 'POST', body: revisionId ? { revisionId } : {} });
}

export async function generateFiteatsyCommonFoodPlan(clientId, dietPlanId, mealHeads) {
  return requestFiteatsy(commonFoodPath(clientId, `/diet-plans/${encodeURIComponent(dietPlanId)}/common-food/generate`), {
    method: 'POST', body: { mealHeads },
  });
}

export async function readFiteatsyCommonFoodOptions(clientId, dietPlanId) {
  return requestFiteatsy(commonFoodPath(clientId, `/diet-plans/${encodeURIComponent(dietPlanId)}/common-food/options`));
}

export async function saveFiteatsyCommonFoodOption(clientId, dietPlanId, payload) {
  return requestFiteatsy(commonFoodPath(clientId, `/diet-plans/${encodeURIComponent(dietPlanId)}/common-food/options`), {
    method: 'POST', body: payload,
  });
}

export async function replaceFiteatsyCommonFoodSelection(clientId, dietPlanId, payload) {
  return requestFiteatsy(commonFoodPath(clientId, `/diet-plans/${encodeURIComponent(dietPlanId)}/common-food/options`), {
    method: 'PUT', body: payload,
  });
}

export async function replaceFiteatsyCommonFoodComponent(clientId, dietPlanId, optionId, componentId, payload) {
  return requestFiteatsy(commonFoodPath(clientId, `/diet-plans/${encodeURIComponent(dietPlanId)}/common-food/options/${encodeURIComponent(optionId)}/components/${encodeURIComponent(componentId)}`), {
    method: 'PATCH', body: payload,
  });
}

export async function addFiteatsyCommonFoodComponent(clientId, dietPlanId, optionId, payload) {
  return requestFiteatsy(commonFoodPath(clientId, `/diet-plans/${encodeURIComponent(dietPlanId)}/common-food/options/${encodeURIComponent(optionId)}/components`), {
    method: 'POST', body: payload,
  });
}

export async function removeFiteatsyCommonFoodComponent(clientId, dietPlanId, optionId, componentId, expectedPlanVersionId) {
  return requestFiteatsy(commonFoodPath(clientId, `/diet-plans/${encodeURIComponent(dietPlanId)}/common-food/options/${encodeURIComponent(optionId)}/components/${encodeURIComponent(componentId)}`), {
    method: 'DELETE', body: { expectedPlanVersionId },
  });
}

export async function updateFiteatsyCommonFoodServing(clientId, dietPlanId, optionId, componentId, payload) {
  return requestFiteatsy(commonFoodPath(clientId, `/diet-plans/${encodeURIComponent(dietPlanId)}/common-food/options/${encodeURIComponent(optionId)}/components/${encodeURIComponent(componentId)}/serving`), {
    method: 'PATCH', body: payload,
  });
}

export async function autoBalanceFiteatsyCommonFoodOption(clientId, dietPlanId, optionId, payload) {
  return requestFiteatsy(commonFoodPath(clientId, `/diet-plans/${encodeURIComponent(dietPlanId)}/common-food/options/${encodeURIComponent(optionId)}/auto-balance`), {
    method: 'POST', body: payload,
  });
}

export async function listFiteatsyConsultantClients({ query = '', status = 'all', sort = 'registeredAt', order = 'desc', page = 1, pageSize = 100 } = {}) {
  const params = new URLSearchParams({
    q: query,
    status,
    sort,
    order,
    page: String(page),
    pageSize: String(pageSize),
  });
  const body = await requestFiteatsyJson(`/v1/consultants/clients?${params.toString()}`);

  return {
    clients: Array.isArray(body?.clients) ? body.clients.map(mapClient) : [],
    pagination: body?.pagination || { total: 0, page, pageSize },
  };
}

export async function searchFiteatsyAssignmentClients(query = '', offset = 0) {
  const body = await apiRequest(`/platform/fiteatsy/professional-assignments/clients/pool?q=${encodeURIComponent(query)}&assignment=all&limit=25&offset=${offset}`, { method: 'GET' });
  return Array.isArray(body?.clients) ? body.clients : [];
}

export async function listFiteatsyIntakeLeads() {
  const body = await apiRequest('/platform/fiteatsy/leads', { method: 'GET' });
  return Array.isArray(body?.leads) ? body.leads : [];
}

export async function issueFiteatsyTemporaryLoginPin(userId, reason) {
  return apiRequest(`/platform/fiteatsy/users/${encodeURIComponent(userId)}/temporary-login-pin`, {
    method: 'POST',
    headers: { 'Idempotency-Key': globalThis.crypto.randomUUID() },
    body: { reason },
  });
}

export async function listFiteatsyClientAllocationPool({ query = '', assignment = 'all', limit = 50, offset = 0 } = {}) {
  const body = await apiRequest(`/platform/fiteatsy/professional-assignments/clients/pool?q=${encodeURIComponent(query)}&assignment=${encodeURIComponent(assignment)}&limit=${limit}&offset=${offset}`, { method: 'GET' });
  return Array.isArray(body?.clients) ? body.clients : [];
}

export async function listAllFiteatsyClientAllocationPool({ query = '', assignment = 'all' } = {}) {
  return collectAllClientAllocationPages(
    ({ limit, offset }) => listFiteatsyClientAllocationPool({ query, assignment, limit, offset }),
  );
}

export async function listFiteatsyAssignmentProfessionals(type) {
  const suffix = type ? `?type=${encodeURIComponent(type)}` : '';
  const body = await apiRequest(`/platform/fiteatsy/professional-assignments/professionals${suffix}`, { method: 'GET' });
  return Array.isArray(body?.professionals) ? body.professionals : [];
}

export async function listFiteatsyExternalPracticeProfessionals() {
  const body = await apiRequest('/platform/fiteatsy/external-practice-referrals/professionals', { method: 'GET' });
  return Array.isArray(body?.professionals) ? body.professionals : [];
}

export async function listFiteatsyPlatformConsultants() {
  const body = await apiRequest('/platform/fiteatsy/platform-consultants', { method: 'GET' });
  return Array.isArray(body?.professionals) ? body.professionals : [];
}

export async function listFiteatsySeniorClientAllocationPool({ query = '', assignment = 'all', limit = 50, offset = 0 } = {}) {
  const body = await requestFiteatsyJson(`/v1/professional-assignments/clients/pool?q=${encodeURIComponent(query)}&assignment=${encodeURIComponent(assignment)}&limit=${limit}&offset=${offset}`);
  return Array.isArray(body?.clients) ? body.clients : [];
}

export async function listAllFiteatsySeniorClientAllocationPool({ query = '', assignment = 'all' } = {}) {
  return collectAllClientAllocationPages(
    ({ limit, offset }) => listFiteatsySeniorClientAllocationPool({ query, assignment, limit, offset }),
  );
}

export async function listFiteatsySeniorAssignmentProfessionals(type) {
  const suffix = type ? `?type=${encodeURIComponent(type)}` : '';
  const body = await requestFiteatsyJson(`/v1/professional-assignments/professionals${suffix}`);
  return Array.isArray(body?.professionals) ? body.professionals : [];
}

export async function listFiteatsyProfessionalAssignments() {
  const body = await apiRequest('/platform/fiteatsy/professional-assignments', { method: 'GET' });
  return Array.isArray(body?.assignments) ? body.assignments : [];
}

export async function createFiteatsyProfessionalAssignment(payload) {
  return apiRequest('/platform/fiteatsy/professional-assignments', {
    method: 'POST',
    headers: { 'Idempotency-Key': globalThis.crypto.randomUUID() },
    body: payload,
  });
}

export async function createFiteatsyExternalPracticeReferral(payload) {
  return apiRequest('/platform/fiteatsy/external-practice-referrals', {
    method: 'POST',
    headers: { 'Idempotency-Key': globalThis.crypto.randomUUID() },
    body: payload,
  });
}

export async function createFiteatsyPlatformConsultantReferral(payload) {
  return apiRequest('/platform/fiteatsy/platform-consultant-referrals', {
    method: 'POST',
    headers: { 'Idempotency-Key': globalThis.crypto.randomUUID() },
    body: payload,
  });
}

export async function createFiteatsySeniorProfessionalAssignment(payload) {
  return requestFiteatsy('/v1/professional-assignments', {
    method: 'POST',
    headers: { 'Idempotency-Key': globalThis.crypto.randomUUID() },
    body: payload,
  });
}

export async function createFiteatsyProfessionalAssignmentsBatch(payload) {
  return apiRequest('/platform/fiteatsy/professional-assignments/batch', {
    method: 'POST',
    headers: { 'Idempotency-Key': globalThis.crypto.randomUUID() },
    body: payload,
  });
}

export async function revokeFiteatsyProfessionalAssignment(assignmentId, reason) {
  return apiRequest(`/platform/fiteatsy/professional-assignments/${encodeURIComponent(assignmentId)}`, {
    method: 'DELETE',
    headers: { 'Idempotency-Key': globalThis.crypto.randomUUID() },
    body: { reason },
  });
}

export async function revokeFiteatsySeniorProfessionalAssignment(assignmentId, reason) {
  return requestFiteatsy(`/v1/professional-assignments/${encodeURIComponent(assignmentId)}`, {
    method: 'DELETE',
    headers: { 'Idempotency-Key': globalThis.crypto.randomUUID() },
    body: { reason },
  });
}

export async function getFiteatsyConsultantClientProfile(clientId) {
  const encodedClientId = encodeURIComponent(clientId);
  const body = await requestFiteatsyJson(`/v1/consultants/clients/${encodedClientId}/workspace`);

  return {
    contract: body?.contract || null,
    access: body?.access || null,
    client: body?.client || null,
    profile: body?.profile || null,
    onboarding: body?.onboarding || null,
    healthProfile: body?.healthProfile || null,
    bodyMetrics: body?.bodyMetrics || null,
    nutritionProtocol: body?.nutritionProtocol || null,
    nutritionSnapshot: body?.nutritionSnapshot || null,
    nutritionIntelligence: body?.nutritionIntelligence || null,
    nutritionMonitoring: body?.nutritionMonitoring || null,
    dietPlan: body?.dietPlan || null,
    planWorkflow: body?.planWorkflow || null,
    wearableSummary: body?.wearableSummary || null,
    reports: Array.isArray(body?.reports) ? body.reports : [],
    recommendations: Array.isArray(body?.recommendations) ? body.recommendations : [],
    timeline: Array.isArray(body?.timeline) ? body.timeline : [],
    completeness: body?.completeness || null,
    syncMetadata: body?.syncMetadata || null,
    provenance: body?.provenance || null,
    sourceMetadata: body?.sourceMetadata || null,
    healthMetrics: body?.healthMetrics
      ? {
          bmi: mapHealthMetric(body.healthMetrics.bmi),
          bmr: mapHealthMetric(body.healthMetrics.bmr),
          tdee: mapHealthMetric(body.healthMetrics.tdee),
          targetHeartRate: mapHealthMetric(body.healthMetrics.targetHeartRate),
          bodyFat: mapHealthMetric(body.healthMetrics.bodyFat),
          oneRepMax: mapHealthMetric(body.healthMetrics.oneRepMax),
        }
      : null,
    biomarkers: Array.isArray(body?.biomarkers) ? body.biomarkers.map(mapBiomarker) : [],
  };
}

export async function getFiteatsyConsultantNutritionIntelligence(clientId) {
  return requestFiteatsyJson(`/v1/consultants/clients/${encodeURIComponent(clientId)}/nutrition-intelligence`);
}

export async function getFiteatsyConsultantLatestDietPlan(clientId) {
  return requestFiteatsyJson(`/v1/consultants/clients/${encodeURIComponent(clientId)}/diet-plans/latest`);
}

export async function generateFiteatsyConsultantDietPlanDraft(clientId, payload = {}) {
  return requestFiteatsy(`/v1/consultants/clients/${encodeURIComponent(clientId)}/diet-plans/draft`, {
    method: 'POST',
    body: payload,
  });
}

export async function updateFiteatsyConsultantDietPlanDraft(clientId, dietPlanId, payload) {
  return requestFiteatsy(`/v1/consultants/clients/${encodeURIComponent(clientId)}/diet-plans/${encodeURIComponent(dietPlanId)}`, {
    method: 'PATCH',
    body: payload,
  });
}

export async function generateFiteatsyConsultantOptionalGuidance(clientId, dietPlanId) {
  return requestFiteatsy(`/v1/consultants/clients/${encodeURIComponent(clientId)}/diet-plans/${encodeURIComponent(dietPlanId)}/optional-guidance/generate`, {
    method: 'POST',
  });
}

export async function searchFiteatsyConsultantOptionalGuidance(clientId, dietPlanId, { query = '', category, context = '' }) {
  const params = new URLSearchParams({ category, ...(query ? { query } : {}), ...(context ? { context } : {}) });
  return requestFiteatsyJson(`/v1/consultants/clients/${encodeURIComponent(clientId)}/diet-plans/${encodeURIComponent(dietPlanId)}/optional-guidance/candidates?${params}`);
}

export async function approveFiteatsyConsultantDietPlan(clientId, dietPlanId) {
  return requestFiteatsy(`/v1/consultants/clients/${encodeURIComponent(clientId)}/diet-plans/${encodeURIComponent(dietPlanId)}/approve`, {
    method: 'POST',
  });
}

export async function submitFiteatsyConsultantDietPlanForReview(clientId, dietPlanId) {
  return requestFiteatsy(`/v1/consultants/clients/${encodeURIComponent(clientId)}/diet-plans/${encodeURIComponent(dietPlanId)}/submit-review`, {
    method: 'POST',
  });
}

export async function requestFiteatsyConsultantDietPlanChanges(clientId, dietPlanId, comment) {
  return requestFiteatsy(`/v1/consultants/clients/${encodeURIComponent(clientId)}/diet-plans/${encodeURIComponent(dietPlanId)}/request-changes`, {
    method: 'POST',
    body: { comment },
  });
}

export async function listFiteatsyDietPlanReviews() {
  const body = await requestFiteatsyJson('/v1/consultants/diet-plan-reviews');
  return Array.isArray(body?.reviews) ? body.reviews : [];
}

export async function approveFiteatsySeniorDietPlanReview(dietPlanId, versionId) {
  return requestFiteatsy(`/v1/consultants/diet-plan-reviews/${encodeURIComponent(dietPlanId)}/approve`, {
    method: 'POST',
    body: { versionId },
  });
}

export async function requestFiteatsySeniorDietPlanReviewChanges(dietPlanId, versionId, comment) {
  return requestFiteatsy(`/v1/consultants/diet-plan-reviews/${encodeURIComponent(dietPlanId)}/request-changes`, {
    method: 'POST',
    body: { versionId, comment },
  });
}

export async function publishFiteatsyConsultantDietPlan(clientId, dietPlanId, approvedVersionId) {
  return requestFiteatsy(`/v1/consultants/clients/${encodeURIComponent(clientId)}/diet-plans/${encodeURIComponent(dietPlanId)}/publish`, {
    method: 'POST',
    body: { approvedVersionId },
  });
}

export async function downloadFiteatsyConsultantDietPlan(clientId, dietPlanId) {
  const token = getToken();
  const url = `${getFiteatsyApiBaseUrl()}/v1/consultants/clients/${encodeURIComponent(clientId)}/diet-plans/${encodeURIComponent(dietPlanId)}/download`;
  const response = await fetch(url, {
    method: 'GET',
    headers: {
      Accept: 'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
    },
  });

  if (!response.ok) {
    const body = await readJsonResponse(response);
    const error = new Error(body?.message || body?.error || `Fiteatsy request failed (${response.status})`);
    error.status = response.status;
    error.data = body;
    throw error;
  }

  const blob = await response.blob();
  const disposition = response.headers.get('content-disposition') || '';
  const match = disposition.match(/filename=\"?([^\";]+)\"?/i);
  return {
    blob,
    filename: match?.[1] || 'fiteatsy-diet-plan.docx',
  };
}

export async function listFiteatsyClientOperations(clientId, type) {
  const params = type ? `?type=${encodeURIComponent(type)}` : '';
  const body = await requestFiteatsyJson(`/v1/consultants/clients/${encodeURIComponent(clientId)}/operations${params}`);
  return Array.isArray(body?.operations) ? body.operations : [];
}

export async function listFiteatsyConsultantOperations(type) {
  const params = type ? `?type=${encodeURIComponent(type)}` : '';
  const body = await requestFiteatsyJson(`/v1/consultants/operations${params}`);
  return Array.isArray(body?.operations) ? body.operations : [];
}

export async function createFiteatsyClientOperation(clientId, payload, idempotencyKey) {
  return requestFiteatsy(`/v1/consultants/clients/${encodeURIComponent(clientId)}/operations`, {
    method: 'POST',
    body: payload,
    headers: { 'Idempotency-Key': idempotencyKey },
  });
}

export async function updateFiteatsyClientOperation(clientId, operationId, payload) {
  return requestFiteatsy(`/v1/consultants/clients/${encodeURIComponent(clientId)}/operations/${encodeURIComponent(operationId)}`, {
    method: 'PATCH',
    body: payload,
  });
}

export async function listFiteatsyClientOperationAudit(clientId) {
  const body = await requestFiteatsyJson(`/v1/consultants/clients/${encodeURIComponent(clientId)}/operations-audit`);
  return Array.isArray(body?.events) ? body.events : [];
}

export async function getFiteatsyConsultantAvailability() {
  const body = await requestFiteatsyJson('/v1/consultants/availability');
  return body?.availability ?? null;
}

export async function updateFiteatsyConsultantAvailability(payload) {
  return requestFiteatsy('/v1/consultants/availability', { method: 'PUT', body: payload });
}
