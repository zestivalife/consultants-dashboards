# Frozen and Sealed Feature Registry

| Feature | Accepted behaviour | Owner | Required regression | Status |
|---|---|---|---|---|
| Authentication/RBAC | Authenticated role and tenant checks remain enforced | Auth/Gateway/Practice Operations | Auth and RBAC suites | Sealed |
| Tenant isolation | Cross-tenant records are not visible or mutable | Practice Operations | PostgreSQL isolation contracts | Sealed |
| Client 360 | Existing tabs and consent gates remain functional | Consultant frontend/Fiteatsy | Client 360 regressions | Frozen |
| Consultant assignment | Authorised assignments persist with identity mapping | Practice Operations/Fiteatsy | Assignment database contracts | Frozen |
| Diet Plans | Seven governed meals and lifecycle approval/publishing remain intact | Practice Operations | Diet lifecycle integration | Frozen |
| PIN/consent/health data | PIN and consent gates precede protected data access | Practice Operations/Fiteatsy | Connection and consent tests | Sealed |
| Care Messaging/WhatsApp | Existing messaging contracts remain available | Practice Operations | Care messaging regression | Frozen |
| Legal pages | Public legal routes remain accessible and protected routes remain gated | Consultant frontend | Public route/security checks | Frozen |
| Mobile releases | Released mobile clients remain compatible | Fiteatsy mobile | Mobile regression suite | Sealed |

Changes touching a protected feature require a reproducible defect, focused regression coverage, impact analysis and explicit approval.
