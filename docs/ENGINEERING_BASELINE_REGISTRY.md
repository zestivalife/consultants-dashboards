# Engineering Baseline Registry

| Service | Environment | Accepted SHA | Deployment | Verification |
|---|---|---|---|---|
| Practice Operations | Railway production | `3d9f1c60e4d4af4a3ac68c69c4fb936ccce66bd0` | Previous runtime pending replacement | Exact-SHA CI #459 passed; production runtime not yet verified |
| Consultant frontend | Vercel production | Record current `/api/version` before release | Existing project only | Must verify alias and runtime SHA |

Any candidate that is not a direct, verified descendant of the recorded baseline is rejected for release.
