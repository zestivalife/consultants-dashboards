# Blocker Escalation and Recovery Contract

When DNS, authentication or API connectivity fails, record the exact command, endpoint, timestamp and error. Classify the failure as local-environment or external using an already authorised alternative connection. Do not repeatedly retry an inaccessible endpoint, rotate credentials, alter DNS or change production configuration.

The operator action must identify the required access or alternate environment. A release remains blocked until source identity, deployment status, health/readiness and runtime SHA can be independently verified.
