# Zestiva 360 publication-readiness assessment

Status: **RELEASE CANDIDATE — MANAGEMENT FACTS REMAIN**
Assessment commit: `PENDING — updated with the authorised publication copy`
Branch: `codex/p1-zestiva360-legal-pages`

This is a technical evidence register, not legal advice. Repository inspection was read-only. No production records, configuration, deployments, or application behavior were changed.

## Evidence boundary

The execution environment could not resolve `consultant.nuetra.in` or `api.vercel.com`; therefore live HTTP, Vercel, Railway, database-console, billing-console, and vendor-console checks were not available. No provider region, backup lifecycle, encryption-at-rest setting, processor contract, or live subscription behavior is inferred from a technology name or a local development default.

## Infrastructure and processors

| Requirement | Production evidence | Status | Publication risk | Required action |
|---|---|---|---|---|
| Frontend hosting | Repository history and deployment records identify Vercel as the established frontend provider; live project/region was not reachable in this run. | PARTIALLY VERIFIED | Region and current deployment configuration cannot be stated in the notice. | Owner-console export of project, environment, region and current deployment. |
| Backend hosting | `docs/RAILWAY_SERVICE_MATRIX.md` documents Railway service deployment and service roots; live Railway project/region was not reachable. | PARTIALLY VERIFIED | Hosting/transfer wording could be inaccurate. | Railway owner-console evidence for each production service and region. |
| PostgreSQL | `docker-compose.yml` and service configuration prove PostgreSQL is the declared application database dependency; production provider, region and backup policy are not proven. | PARTIALLY VERIFIED | Retention, backup and transfer disclosures remain unresolved. | Production database-provider and backup-policy evidence. |
| Redis | Gateway configuration and `docker-compose.yml` prove Redis is used for OTP/rate-limit/cache coordination; production provider, region and retention are not proven. | PARTIALLY VERIFIED | Processor and data-location schedule is incomplete. | Production Redis-provider/region evidence and data-handling confirmation. |
| File/document storage | Repository documentation states local storage is a development fallback and recommends durable object storage; the active production storage provider is not established. | UNKNOWN | Documents and health files cannot be described accurately. | Confirm active provider, region, encryption, lifecycle and subprocessors. |
| Razorpay | `PaymentSummary.jsx` loads Razorpay Checkout and server-side order/verification methods; this does not prove account configuration, data fields, region or contract terms. | PARTIALLY VERIFIED | Payment disclosure needs processor and refund configuration confirmation. | Confirm live Razorpay account, data fields, webhook handling, refund policy and processor terms. |
| Email | Repository documents SendGrid/SMTP as supported notification mechanisms, but the active production provider is not established. | UNKNOWN | Privacy processor list may be incomplete. | Confirm active provider, region, retention and contractual safeguards. |
| SMS / WhatsApp | WhatsApp deep-link preparation exists; no evidence here proves an SMS/WhatsApp delivery provider or that clinical payloads are transmitted. | PARTIALLY VERIFIED | Channel disclosure and PHI/health-data boundary need confirmation. | Confirm active providers and payload policy; keep health data out of message/analytics payloads. |
| AI / LLM | No production AI provider or clinical-data transfer was verified in this audit. AI-related tables/routes exist in the repository, but provider configuration is not evidence of production use. | UNKNOWN | Do not publish a categorical “no AI processing” claim without runtime/config evidence. | Confirm whether any provider is enabled and what fields, if any, are sent. |
| GTM / analytics | Public source references GTM container `GTM-W4C6NB3C`; consent configuration and deployed tag behavior were not live-tested. | PARTIALLY VERIFIED | Protected health data must not reach advertising analytics. | Export tag/container configuration and verify consent mode and payload allowlist. |
| Meta Pixel / GA / monitoring | No active production deployment evidence was available for these providers. | UNKNOWN | Processor list may omit an active vendor. | Confirm deployed scripts and monitoring vendors from owner consoles. |

## Security controls

| Control | Evidence | Status |
|---|---|---|
| HTTPS in transit | Production domain is documented as HTTPS, but the endpoint could not be reached from this environment. | PARTIALLY VERIFIED |
| Encryption at rest | No provider-console or database configuration evidence was available. | UNKNOWN |
| Authentication and RBAC | Source includes authenticated workspace gates, role-route policies, tenant authority checks and protected client-portal/health flows. | PARTIALLY VERIFIED; production runtime not exercised |
| Tenant isolation | Source/tests include canonical tenant resolution and tenant-scoped service routes. | PARTIALLY VERIFIED; production verification unavailable |
| Consent enforcement | Source exposes consent status/scopes and restricts health-context access; no production mutation was attempted. | PARTIALLY VERIFIED |
| PIN/connection controls | Existing connection/PIN routes and threat-model documentation are present. | PARTIALLY VERIFIED |
| Administrative/support access | Role/permission declarations and audit tables are present; operational access policy was not available. | PARTIALLY VERIFIED |
| Security logging and incident response | Audit-event tables and incident-oriented documentation exist. A live log-retention/incident-response runbook was not verified. | PARTIALLY VERIFIED |

## Retention and deletion

The repository contains soft-delete/status lifecycles, audit tables, export requests and cancellation/expiry fields, but it does not establish one approved, universal retention period or production backup lifecycle. No records were deleted or modified.

| Data category | Observed behavior | Status | Required management decision |
|---|---|---|---|
| Client health/nutrition records | Stored in service-owned records; access is role/tenant/consent governed. No approved purge schedule found. | UNKNOWN | Retention period, deletion exceptions and controller/processor responsibility. |
| Consultant accounts | Active/inactive/deleted lifecycle fields and account workflows exist. Fixed deletion SLA not proven. | PARTIALLY VERIFIED | Account deletion and legal-hold policy. |
| Consent history | Consent and audit records are persisted; withdrawal can restrict access. | PARTIALLY VERIFIED | Retention period for evidence and withdrawal history. |
| Audit/security logs | Audit-event tables are present across services. Log platform and retention are not proven. | PARTIALLY VERIFIED | CERT-In/security-log retention and access policy. |
| Billing/financial records | Invoice/payment/order tables and Razorpay integration exist. | PARTIALLY VERIFIED | Finance/tax retention and refund record policy. |
| Uploaded documents | Metadata/storage references exist; active production object store and lifecycle are unknown. | UNKNOWN | Storage provider, lifecycle, deletion and backup policy. |
| Deleted/archived records | Soft-delete/status patterns exist; no universal purge job was found. | PARTIALLY VERIFIED | Archive, purge, restore and legal-hold rules. |
| Backups | No production backup schedule or restore-retention evidence was available. | UNKNOWN | Backup provider, region, retention and restore access. |
| Expired trials/cancelled subscriptions | Subscription state fields (`TRIAL`, `ACTIVE`, `CANCELLED`, `EXPIRED`, etc.) exist; exact read-only grace and purge behavior are not proven. | PARTIALLY VERIFIED | Confirm lifecycle behavior before publishing. |

## Subscription commitments

The current draft states a one-month no-card trial, selected feedback extensions, ₹999/month exclusive GST, twelve-month price guarantee, no auto-renewal, end-of-paid-period cancellation, seven-day first-payment refund, and duplicate/incorrect-payment refunds. These are operator-supplied commercial terms, not independently verified production behavior. The repository proves Razorpay UI/order-verification code and subscription state tables, but not that every stated commercial rule is enabled and enforced in production.

The following remain **MANAGEMENT APPROVAL REQUIRED**: trial eligibility, feedback extension authority, price guarantee scope, GST calculation, auto-renewal setting, cancellation timing, refund workflow, post-expiry read-only access, export availability, reactivation without loss, and the billing entity/address used on invoices.

## Minor-client safeguards

The repository contains client date-of-birth/identity fields in workflows, but this audit did not establish an end-to-end under-18 detector, verifiable guardian authorization, pre-authorization processing block, or age-18 transition workflow. The legal draft correctly avoids claiming automatic guardian verification. Do not publish a statement that minors can be processed unless Legal and Practice approve the actual safeguards.

## Legal wording mismatches and blockers

The release candidate removes review-draft banners and bracketed placeholders. It uses qualified wording where production evidence is incomplete (provider paths, retention, transfers, guardian verification and export guarantees). A fixed calendar effective date was not supplied in the authorisation; the pages therefore state that Version 1.0 is effective on the date published. The operator should replace that phrase with the approved date if a fixed date is required.

## Publication decision

**RELEASE CANDIDATE — PUBLICATION CHECK REQUIRED**

Smallest corrective actions before publication:

1. Obtain owner-console evidence for Vercel/Railway/database/Redis/storage regions, backups, encryption-at-rest and active processors.
2. Confirm the live billing contract and implementable subscription/refund/cancellation behavior against the draft.
3. Approve retention/deletion, minor/guardian, international-transfer and incident-response language.
4. Approve final effective date, jurisdiction/dispute mechanism, named grievance contact and complete registered address/PIN.
5. Confirm whether “effective on the date published” is the intended approved effective-date treatment; otherwise provide the fixed calendar date.
6. Re-run rendered public-page checks from a networked authorised environment after deployment.

## Engineering governance

No production configuration, database, service, account, permission, consent record, client record, deployment or Git history was changed by this assessment. The only intended change is this documentation register.

## Live verification addendum (2027-01-01)

The earlier DNS failure was an execution-sandbox restriction, not a production outage. From the authorised host-network execution path, HTTPS succeeded for Vercel, Railway and `consultant.nuetra.in`. Inside the restricted sandbox, `nslookup` failed with `Operation not permitted` while binding its DNS socket; the Vercel and Railway CLIs consequently reported hostname-resolution errors. No application failure should be inferred from those sandbox errors.

### Vercel

Read-only Vercel access succeeded for team `lalitppaunikar26-5626` and project `consultants-dashboards` (`prj_jAgRanwLFQEoKOYpLOTYR8UuHryk`). The project is Next.js, root directory `nuetra-frontend`, production branch `main`, Node.js `24.x`, and the inspected production deployment is READY in region `iad1`. The production alias is `consultant.nuetra.in`.

The live `/api/version` response identifies deployment `dpl_GKPh9h86RDv8VADvix7cAjYGwQau` and commit `e8d82ec2b94816d4bbb5f28fe23dd4806e057057`. The legal branch preview was not promoted: authenticated Vercel CLI inspection found preview deployments serving `f11804d...` and the documentation follow-up `d38691a...`. Therefore the legal draft is **not live production content**.

### Railway

Read-only Railway access succeeded for project `joyful-flow`, production environment `3bfaf991-ee99-49b9-8b0e-aa8c8608c1fa`. The project exposes PostgreSQL, Redis and Fiteatsy-mobile services. Railway deployment metadata reports the PostgreSQL and Redis volumes and the application services in `us-west2`; the PostgreSQL deployment uses the Railway PostgreSQL image and a persistent `/var/lib/postgresql/data` volume, while Redis uses a persistent `/data` volume. These are provider/runtime facts, not a complete backup or encryption-at-rest attestation.

The Fiteatsy-mobile service is Git-backed (`zestivalife/Fiteatsy-mobile`) and its current service metadata exposes a production source commit variable, document-intelligence provider configuration, an OpenAI integration variable, Pingmate communication variables, and external Fiteatsy assertion settings. Variable names were inspected without using them as legal proof; secret values are intentionally omitted here. The presence of a configured provider does not prove what fields are transmitted, retention, region, or contractual safeguards.

### Live legal-route finding

`/privacy-policy` and `/terms-of-service` return HTTP 200, but the current production HTML renders the secure-update gate (“A newer version of the application is available. Updating securely…”) instead of the legal document. This is a concrete publication blocker: the legal branch has not been deployed, and the current production build gate prevents public legal content from being visible in raw HTML. The smallest safe action is to approve and deploy the legal branch through the existing release process, then re-run unauthenticated rendered HTML checks; no bypass or source change was made in this audit.

### Updated decision

**NOT READY — SPECIFIC BLOCKERS** remains the correct status. Technical hosting identities and regions are now partially verified, but live legal publication is blocked until the legal branch is explicitly approved/deployed and the unresolved processor, retention, minor-safeguard, billing, transfer and legal-contact decisions are recorded.

## Release-candidate verification

The build-gate boundary was corrected in the legal branch so `/privacy-policy` and `/terms-of-service` are handled by the existing public-route path, while `/dashboard` remains inside `FrontendBuildGate`. Against the local production build, rendered HTML verification showed:

- `/privacy-policy`: legal title/content rendered; no secure-update gate.
- `/terms-of-service`: legal title/content rendered; no secure-update gate.
- `/dashboard`: secure-update gate remains present.

This is a release-candidate result only. Production remains on SHA `e8d82ec2b94816d4bbb5f28fe23dd4806e057057` until explicit deployment approval.
