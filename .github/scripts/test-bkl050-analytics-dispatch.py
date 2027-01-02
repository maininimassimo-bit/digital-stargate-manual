"""Regression contract for Analytics Center publication and Pages ownership."""
from pathlib import Path
import yaml

WORKFLOWS = Path(__file__).resolve().parents[1] / "workflows"


def load(name):
    return yaml.load((WORKFLOWS / name).read_text(encoding="utf8"), Loader=yaml.BaseLoader)


def check():
    sync = load("analytics-center-sync.yml")
    steps = sync["jobs"]["sync"]["steps"]
    publish, deploy = steps[-2:]
    assert deploy.get("if") == "github.event_name == 'workflow_dispatch' || steps.publish.outputs.pushed == 'true'", (
        "Do not replace an in-progress main deployment when Analytics Center has no changes"
    )
    assert publish["id"] == "publish"
    lines = [line.strip() for line in publish["run"].splitlines() if line.strip()]
    assert lines[0] == "set -euo pipefail"
    assert lines.count('echo "pushed=true" >> "$GITHUB_OUTPUT"') == 1
    assert lines[-2:] == ["git push origin HEAD:main", 'echo "pushed=true" >> "$GITHUB_OUTPUT"']
    start = lines.index("if git diff --cached --quiet; then")
    assert lines[start + 2:start + 4] == ["exit 0", "fi"]
    assert deploy["run"] == 'gh workflow run deploy-pages.yml --repo "$GITHUB_REPOSITORY" --ref main'
    pages = load("deploy-pages.yml")
    assert pages["on"]["push"] == {"branches": ["main"]}
    assert "workflow_dispatch" in pages["on"]
    compare = load("bkl050-published-consistency.yml")["on"]["workflow_run"]
    assert pages["name"] in compare["workflows"]
    assert "main" in compare["branches"] and "completed" in compare["types"]
    workflow = load("bkl050-published-consistency.yml")
    assert workflow["permissions"] == {"contents": "read"}
    steps = workflow["jobs"]["compare"]["steps"]
    rebuild, html, install, render, planner = steps[-5:]
    assert planner == {"name": "Verify published Planner forecast state",
                       "run": "node .github/scripts/audit-bkl050-planner.cjs"}
    assert rebuild["id"] == "rebuild" and "refresh_latest_observation.py" in rebuild["run"]
    assert html["name"] == "Check six published HTML page identities"
    assert html["if"] == "${{ !cancelled() }}" and "audit-bkl050-availability.py --strict" in html["run"]
    assert install["id"] == "browser" and install["name"] == "Install browser"
    assert install["if"] == "${{ !cancelled() && steps.rebuild.outcome == 'success' }}"
    assert render["name"] == "Compare published files and rendered measurements"
    assert render["if"] == "${{ !cancelled() && steps.browser.outcome == 'success' }}"
    assert render["env"]["DSG_VERIFY_DEPLOYED"] == "1"
    assert all("continue-on-error" not in step for step in steps)
    print("PASS Analytics Center conditional dispatch and Pages trigger contract")


if __name__ == "__main__":
    check()
