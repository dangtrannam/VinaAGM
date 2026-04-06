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
_ocr = _load(Path("ocr-node.py"))
_synthesize = _load(Path("synthesize-node.py"))
_structure = _load(Path("structure-node.py"))
_validate = _load(Path("validate-node.py"))
_validate_ocr = _load(Path("validate-ocr-node.py"))
plan_node = _plan.plan_node
fetch_node = _fetch.fetch_node
ocr_node = _ocr.ocr_node
synthesize_node = _synthesize.synthesize_node
structure_node = _structure.structure_node
validate_node = _validate.validate_node
validate_ocr_node = _validate_ocr.validate_ocr_node