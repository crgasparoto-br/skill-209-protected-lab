"""Read-only probe around the original publisher; never publishes a child."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(".trusted-skill/entregar-issue/scripts").resolve()))
from publish_actions_handoff import (
    api_get, authenticated_runner_publication_context, target_from_event,
    verify_published_runner_index,
)

PRODUCER = ".github/workflows/handoff-evidence.yml"
event = json.loads(Path(os.environ["GITHUB_EVENT_PATH"]).read_text())
repo, pr, head, base = target_from_event(event, "develop", PRODUCER)
assert repo == "crgasparoto-br/skill-209-protected-lab"
run = event["workflow_run"]["id"]
name = f"handoff-evidence-{pr}-{head}"
artifacts = api_get(repo, f"actions/runs/{run}/artifacts?per_page=100")["artifacts"]
matching = [a for a in artifacts if a.get("name") == name and not a.get("expired")]
assert len(matching) == 1
with tempfile.TemporaryDirectory() as work:
    root = Path(work)
    source, bundle = root / "source", root / "bundle"
    subprocess.run(["git", "fetch", "--no-tags", "origin", head, base], check=True)
    subprocess.run(["git", "worktree", "add", "--detach", source, head], check=True)
    try:
        subprocess.run(["gh", "run", "download", str(run), "--repo", repo,
                        "--name", name, "--dir", bundle], check=True)
        context = authenticated_runner_publication_context(
            source, bundle, repository=repo, number=pr, head=head, base=base,
            event=event, artifact=matching[0], producer_path=PRODUCER)
        assert context and set(context["shards"]) == {"node", "vitest"}
        verify_published_runner_index(source, bundle, head, context)
        index = json.loads((bundle / "test-candidate-index.json").read_text())
        assert index["schema_version"] == 2
        assert index["counts"] == {"passed": 3, "failure": 0, "error": 0, "skipped": 0}
        print(json.dumps({"status": "LAB_PUBLISHER_READ_ONLY_VERIFIED",
                          "pr": pr, "run": run, "head": head, "base": base,
                          "artifact": matching[0]["id"], "counts": index["counts"]}, sort_keys=True))
    finally:
        subprocess.run(["git", "worktree", "remove", source], check=True)
