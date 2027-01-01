# Service Deployment Operating Contract

1. Verify repository, branch, candidate SHA and production baseline.
2. Run exact-SHA CI and record requested, checked-out and tested SHAs.
3. Run the environment preflight before deployment.
4. Deploy only the named service using its existing project configuration.
5. Monitor until SUCCESS or a terminal failure; do not infer success from an upload.
6. Verify health, readiness, runtime SHA and relevant logs.
7. Perform authorised smoke tests and record evidence.

Never deploy a stale snapshot, unverified branch, or unrelated service.
