# Engineering Baseline Registry

| Service | Environment | Verified production SHA | CI candidate | Deployment ID | Runtime SHA | Branch | Migration set | Acceptance | Freeze |
|---|---|---|---|---|---|---|---|---|---|
| Practice Operations | Railway production | **NOT VERIFIED** | `3d9f1c60e4d4af4a3ac68c69c4fb936ccce66bd0` | `de40158b-7b4d-4ba9-9e8f-10dc2cd11b08` | **NOT VERIFIED** | `codex/p0-add-client-postgres-fix` | `0064_external_practice_clients`, `0062_fiteatsy_care_templates` | CI accepted; production pending | Protected |
| Consultant frontend | Vercel production | **REQUIRES LIVE CHECK** | **NOT RECORDED** | **NOT RECORDED** | **NOT RECORDED** | **NOT RECORDED** | N/A | **NOT VERIFIED** | Protected |

Any candidate that is not a direct, verified descendant of the recorded baseline is rejected for release.
