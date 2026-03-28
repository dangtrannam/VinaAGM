import importlib.util
from pathlib import Path

def _load(filename):
    path = Path(__file__).parent / filename
    spec = importlib.util.spec_from_file_location(filename.stem, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod

_plan = _load(Path("plan-node.py"))
_fetch = _load(Path("fetch-node.py"))
plan_node = _plan.plan_node
fetch_node = _fetch.fetch_node