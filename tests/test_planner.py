import json
from skydive_linux.orchestration.planner import parse_plan
def test_planner_accepts_read_only_filesystem_tools():
    plan=parse_plan(json.dumps({"summary":"Read the README","steps":[{"tool":"fs.read","arguments":{"path":"/tmp/project","relative_path":"README.md"}}]}))
    assert plan.steps[0].tool=="fs.read"
