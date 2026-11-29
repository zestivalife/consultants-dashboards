# Diet Chart Validated Freeze — 2026-11-29

## Freeze identity

- Freeze ID: `diet-chart-validated-freeze-2026-11-29`
- Created at: `2026-11-29T07:29:22Z`
- Deployment status: **NOT DEPLOYED**
- Product acceptance record: the Product Owner reports successful validation of Consultant draft, target selection, governed generation, seven-meal option selection, save/version, approval, publication, Fiteatsy mobile display, and the existing export capability.
- Next permitted development scope: Generated Diet Plan Document Export only.

## Repository baselines

| Repository | Remote | Freeze tag | Peeled commit |
|---|---|---|---|
| Consultant Platform | `https://github.com/zestivalife/consultants-dashboards.git` | `diet-chart-validated-freeze-2026-11-29` | `9ebf6f16c83d770e699d47969e37ece18a71b3a3` |
| Fiteatsy Mobile / Backend | `https://github.com/zestivalife/Fiteatsy-mobile.git` | `diet-chart-validated-freeze-2026-11-29` | `09174ca2b96f7664c33cd9ae252622ff5d4b2dea` |

The repositories have independent histories. The same tag name identifies the compatible commit in each repository and must never be assumed to identify the same Git object.

## Verification evidence

### Consultant Platform

- Exact-SHA GitHub Actions run: `44740853225` — **SUCCESS**.
- Run URL: `https://github.com/zestivalife/consultants-dashboards/actions/runs/44740853225`.
- Exact tested SHA: `9ebf6f16c83d770e699d47969e37ece18a71b3a3`.
- Local frontend regression: 649 passed, 0 failed, 0 skipped.
- Local production frontend build: passed with `NEXT_PUBLIC_BUILD_COMMIT_SHA=9ebf6f16c83d770e699d47969e37ece18a71b3a3`.
- CI Practice Operations regression: 406 passed, 5 skipped.
- CI PostgreSQL-backed Practice Operations contracts: 2 passed.
- CI Auth regression: 158 passed, plus focused persisted-authority coverage.
- CI Gateway regression: 58 passed.
- CI Senior Review focused regression: 8 passed.

### Fiteatsy Mobile / Backend

- Existing accepted baseline: `accepted-baseline-2026-11-14-fiteatsy-backend`, peeled commit `09174ca2b96f7664c33cd9ae252622ff5d4b2dea`.
- A new exact-SHA GitHub Actions run was not available for this historical commit. The existing workflow dispatch accepts a mutable branch ref rather than a full immutable SHA; no result from an ancestor was substituted.
- Exact detached mobile TypeScript check: passed.
- Exact detached mobile Jest regression: 63 suites, 376 passed, 0 failed, 0 skipped.
- Exact detached governed nutrition and publication contracts: 49 passed, 0 failed, 0 skipped.
- Exact detached migration/startup governance: 15 passed, 0 failed, 0 skipped.
- Exact detached backend production build: passed and copied 120 governed migration files.

## Migration and database contracts

### Practice Operations

- Reconciled Alembic release head: `0064_external_practice_clients`.
- Merge revision `0062_merge_release_heads` preserves both `0061_fiteatsy_directory` and `0060_diet_rejection` lineages.
- Diet-plan creation idempotency revision: `0063_diet_plan_idempotency`.
- No migration was created, changed, applied, stamped, downgraded, or deployed during this freeze.

### Fiteatsy

- Governed SQL migration inventory: 120 files.
- Immutable ledger: `backend/src/db/migrations/applied-migrations.sha256.json`.
- Migration-governance tests verified the historical production ledger, permitted legacy duplicate prefixes, fail-closed checksum handling, and migration-free production startup.
- No migration or database mutation was executed during this freeze.

## Interface contracts

- Consultant browser-facing APIs remain under the existing `/api/v1` Gateway and Practice Operations contracts.
- Fiteatsy delegated integration remains under the existing `/v1` contracts.
- Practice Operations remains authoritative for External Consultant diet plan drafts, immutable versions, approval, and publication.
- Fiteatsy remains authoritative for governed food/serving resolution and the published mobile Nutrition projection.
- Tenant, assignment, connection, and consent checks remain independent and fail closed.
- Missing calorie and macro targets remain nullable; no 2,000 kcal default is introduced.
- Daily exact totals require one selected option for every canonical meal head; all 35 alternatives are never summed as one intake.

## Protected capabilities

- Authentication, IAM, tenant boundaries, assignment, connection, and consent.
- Client 360 and client-management workflows.
- Internal, Senior, and External Consultant authority models.
- Governed Diet Chart generation, seven canonical meal heads, five alternatives per meal, serving and nutrition calculations.
- Nullable consultant targets and governed energy-target generation.
- Immutable draft/version history, exact-version approval, and publication controls.
- Fiteatsy signup, login, OTP, session recovery, onboarding, health profile, Tracker, reports, navigation, and mobile Nutrition rendering.
- Indian Common Food governance and authoritative calculation methodology.
- Existing iOS and Android behaviour included in the selected source baseline.

## Preserved existing seals

All pre-existing tags remain unchanged. In particular, later Fiteatsy mobile lineages are preserved by their own immutable references and were not merged into this diet integration freeze:

- `accepted-baseline-2026-11-19-fiteatsy-mobile-final` → `5cbfa5771f539adc3adf20cfebb7072a0ffd0b0f`
- `accepted-baseline-2026-11-19-fiteatsy-android-final` → `93d97d9dd4dcbcc390cd72d207e5e9579fd46874`
- `fiteatsy-mobile-frozen-2026-11-24` → `c5436095e606c35091f9d6cbeb098a007bbb14f5`
- `fiteatsy-mind-composite-v1-frozen-2026-11-24` → `7ebb4b745116210bc041775a66c3373eac7f3422`

These lineages are not ancestors of the selected backend diet baseline in every direction. They were deliberately excluded rather than combined without compatibility evidence.

## Known limitations and excluded work

- Generated Diet Plan Document Export is not implemented by this freeze.
- Existing export acceptance does not establish completion of the new document-export phase.
- The dirty primary Fiteatsy worktree changes to Android configuration, Tracker, nested Consultant repository state, SQLite content, and uploaded mosaic assets are excluded.
- The protected Consultant modification `services/practice-operations-service/app/fiteatsy_connections.py` is excluded.
- Prunable historical temporary worktrees and all untested branch heads are excluded.
- No dependency upgrade, broad refactor, production deployment, infrastructure change, or database write is included.
- Fiteatsy exact-SHA Actions evidence remains unavailable; exact detached local verification and the prior accepted-baseline tag are the recorded evidence.

## Recovery procedure

1. Fetch tags from the appropriate remote.
2. Verify the annotated tag and peeled SHA before use:
   - Consultant: `git rev-parse diet-chart-validated-freeze-2026-11-29^{}` must equal `9ebf6f16c83d770e699d47969e37ece18a71b3a3`.
   - Fiteatsy: `git rev-parse diet-chart-validated-freeze-2026-11-29^{}` must equal `09174ca2b96f7664c33cd9ae252622ff5d4b2dea`.
3. Create a new branch from the tag; never move or overwrite the tag.
4. Restore databases only through separately approved, schema-compatible procedures. A Git tag does not restore production data.
5. Re-run repository-specific regression, build, migration, and cross-system contract gates before any release.

## Next phase boundary

The branch `codex/p1-diet-plan-document-export` begins from the Consultant freeze commit. The next phase may consume only authorised, persisted, versioned Diet Chart data. It must not reconstruct uncontrolled nutrition totals or alter diet generation, selection, draft state, immutable versions, approval, publication, mobile rendering, or authorisation boundaries.
