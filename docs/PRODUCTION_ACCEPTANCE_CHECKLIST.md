# Production Acceptance Checklist

Before release:

- [ ] Candidate SHA equals the exact CI-tested SHA.
- [ ] Baseline ancestry and changed-file scope are verified.
- [ ] Required regression and database tests passed; none were skipped.
- [ ] Deployment targets the named project, environment and service only.
- [ ] Deployment reaches a terminal success state.
- [ ] Health/readiness checks pass.
- [ ] Runtime source SHA matches the tested SHA.
- [ ] Authorised functional smoke test passes.
- [ ] Protected/frozen feature smoke tests pass.
- [ ] Data, schema, permissions and unrelated services are unchanged.

Acceptance is recorded separately for source, CI, deployment, runtime, functional behaviour and protected-feature regression. Build/deployment success alone is insufficient.
