from pathlib import Path


ROOT = Path(__file__).parents[3]


def test_governance_contracts_exist_and_protect_exact_sha_release():
    required = [
        "docs/ENGINEERING_BASELINE_REGISTRY.md",
        "docs/FROZEN_FEATURE_REGISTRY.md",
        "docs/PRODUCTION_ACCEPTANCE_CHECKLIST.md",
        "docs/BLOCKER_ESCALATION_CONTRACT.md",
        "docs/SERVICE_DEPLOYMENT_OPERATING_CONTRACT.md",
        "scripts/engineering-preflight.sh",
    ]
    for relative in required:
        assert (ROOT / relative).is_file(), relative
    baseline = (ROOT / "docs/ENGINEERING_BASELINE_REGISTRY.md").read_text()
    assert "3d9f1c60e4d4af4a3ac68c69c4fb936ccce66bd0" in baseline


def test_preflight_fails_closed_on_unavailable_release_endpoints():
    script = (ROOT / "scripts/engineering-preflight.sh").read_text()
    assert "PREFLIGHT_RESULT=BLOCKED" in script
    assert "do not retry" in script.lower()


def test_preflight_supports_all_declared_modes_and_fail_closed_controls():
    script = (ROOT / "scripts/engineering-preflight.sh").read_text()
    for mode in ("development", "ci", "backend-deployment", "frontend-deployment", "mobile-release"):
        assert mode in script
    assert "EXPECTED_SHA" in script
    assert "DIRTY_WORKTREE" in script
    assert "UNSUPPORTED_PYTHON" in script


def test_baseline_registry_does_not_label_candidate_as_production():
    registry = (ROOT / "docs/ENGINEERING_BASELINE_REGISTRY.md").read_text()
    assert "NOT VERIFIED" in registry
    assert "CI accepted; production pending" in registry
