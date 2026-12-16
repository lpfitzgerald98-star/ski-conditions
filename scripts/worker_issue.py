"""Keep one GitHub issue in step with whether the live push Worker is up to date.

push_alerts.py --worker-status writes "current", "outdated" or "unreachable".
Outdated: open the issue (once), explaining how to redeploy. While the Worker is
out of date, alerts still go out, but every phone gets "best snow anywhere" and
its followed mountains, regions and alert types are ignored. Current: close the
issue with a comment. Unreachable: leave everything as it is (a blip, not news).

Run:  python scripts/worker_issue.py STATUS_FILE
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from station_issues import Gh, find_open, run_gh  # noqa: E402

TITLE = "Snow alerts: the push Worker needs redeploying"
BODY = """\
The live push Worker (`gladegrade-push` on Cloudflare) is older than the code in
`push-worker/`. Alerts still go out, but every phone gets the best snow anywhere:
**followed mountains, regions and alert types are ignored** until it's redeployed.

Any one of these fixes it:

- **Actions -> "Deploy push Worker" -> Run workflow** (needs the
  `CLOUDFLARE_API_TOKEN` repo secret; see push-worker/README.md).
- From a computer: `cd push-worker && npx wrangler login && npx wrangler deploy`.
- In the Cloudflare dashboard: Workers & Pages -> gladegrade-push -> Edit code,
  paste in `push-worker/src/index.js`, Deploy.

This issue closes itself after the next build that finds the Worker up to date.
"""


def sync(status: str, gh: Gh = run_gh) -> str:
    """What it did: opened, closed, or nothing."""
    issue = find_open(gh, TITLE)
    if status == "outdated" and issue is None:
        gh(["issue", "create", "--title", TITLE, "--body", BODY])
        return "opened"
    if status == "current" and issue is not None:
        gh(["issue", "close", str(issue["number"]), "--comment",
            "The push Worker is up to date: phones' alert settings are in use."])
        return "closed"
    return "nothing"


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    path = Path(argv[0])
    if not path.exists():
        print("no Worker status to act on")
        return 0
    status = path.read_text().strip()
    print(f"push Worker issue: {sync(status)} ({status})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
