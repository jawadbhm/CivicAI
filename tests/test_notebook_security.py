import base64
import hashlib
import json
import re
import zlib
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
SECURITY_NOTEBOOKS=(ROOT/"CivicAI_CPU_Evaluation.ipynb",)
BENCHMARK_NOTEBOOKS=(ROOT/"CivicAI_CPU_Evaluation.ipynb",ROOT/"CivicAI_CPU_Evaluation_Executed_Final.ipynb")
EXPECTED="b708bf50f9b2e820d388c359429bdd4391974a3cdd591aa983b522f7263e45df"

def cells(path):
    return json.loads(path.read_text(encoding="utf-8"))["cells"]

def test_notebooks_allowlist_subprocess_environment():
    for path in SECURITY_NOTEBOOKS:
        code="\n".join("".join(c.get("source",[])) for c in cells(path) if c.get("cell_type")=="code")
        assert "os.environ.copy()" not in code
        assert "OLLAMA_API_KEY" not in code
        assert "OPENAI_API_KEY" not in code
        assert "OLLAMA_NO_CLOUD" in code

def test_notebooks_preserve_exact_frozen_benchmark():
    for path in BENCHMARK_NOTEBOOKS:
        code="\n".join("".join(c.get("source",[])) for c in cells(path) if c.get("cell_type")=="code")
        match=re.search(r"DATA\s*=\s*json.loads\(zlib.decompress\(base64.b64decode\('([^']+)'",code)
        assert match, path.name
        data=json.loads(zlib.decompress(base64.b64decode(match.group(1))))
        raw=base64.b64decode(data["benchmark_b64"],validate=True)
        assert hashlib.sha256(raw).hexdigest()==EXPECTED
        cases=json.loads(raw)
        assert len(cases)==72 and len({case["id"] for case in cases})==72
