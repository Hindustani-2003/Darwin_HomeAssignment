import json, os
from pathlib import Path
from app.run import solve
ROOT=Path(__file__).resolve().parents[1]
def setup_module():
    os.system(f"cd {ROOT} && python scripts/generate_data.py")
    os.environ["DATA_DB"]=str(ROOT/"data/kosh.sqlite"); os.environ["DOCS_DIR"]=str(ROOT/"data/docs")
def test_rejects_unmasked_aadhaar_without_leak(tmp_path):
    result=solve({"case_id":"C0007","input":{"text":"Assess","as_of":"2026-12-01T10:00:00+05:30"}},tmp_path)
    assert result["final_answer"]["decision"]=="reject" and "K07" in result["final_answer"]["reason_codes"]
    assert "1234" not in json.dumps(result)
def test_unclear_requests_question(tmp_path):
    result=solve({"case_id":"C0001","input":{"text":"check"}},tmp_path)
    assert result["status"]=="needs_clarification"
