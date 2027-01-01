# Service Deployment Operating Contract

1. Verify repository, branch, candidate SHA and production baseline.
2. Run exact-SHA CI and record requested, checked-out and tested SHAs.
3. Run `scripts/engineering-preflight.sh backend-deployment` (or the service-specific mode) and require PASS.
4. Verify the service, source packaging and build context before deployment.
5. Deploy only the named service using its existing project configuration.
6. Monitor until SUCCESS or a terminal failure; do not infer success from an upload.
7. Verify health, readiness, runtime SHA and relevant logs.
8. Perform authorised smoke tests and record evidence.

Never deploy a stale snapshot, unverified branch, or unrelated service.
