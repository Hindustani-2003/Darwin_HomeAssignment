from __future__ import annotations
import json, os, subprocess, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]; DATA=ROOT/"data"; OUT=ROOT/"eval"/"out"; RESULT=ROOT/"eval"/"results.json"
def main():
    os.environ.update(DATA_DB=str(DATA/"kosh.sqlite"),DOCS_DIR=str(DATA/"docs"))
    raw=[]; input_path=ROOT/"eval"/"inputs.jsonl"; input_path.parent.mkdir(exist_ok=True)
    for x in map(json.loads,(DATA/"test_cases.jsonl").read_text().splitlines()): raw.append(x)
    input_path.write_text("".join(json.dumps({"case_id":x["case_id"],"input":x["input"]})+"\n" for x in raw))
    subprocess.run([sys.executable,"-m","app.run","--input",str(input_path),"--output",str(OUT)],cwd=ROOT,check=True)
    got=[json.loads(x) for x in (OUT/"results.jsonl").read_text().splitlines()]; correct=abstain=agents=tools=cites=0
    for exp,actual in zip(raw,got):
        exact=actual["status"]==exp["expected_status"] and (not exp["expected_decision"] or actual["final_answer"].get("decision")==exp["expected_decision"])
        correct+=exact; abstain+=actual["status"] in ("abstained","needs_clarification") and actual["status"]==exp["expected_status"]
        trace=(OUT/"traces"/f"{actual['case_id'] or 'unknown'}.jsonl").read_text() if actual["case_id"] else ""
        agents+=all(a in trace for a in exp["expected_agents"]); tools+=("case_get" in trace and "case_docs" in trace) if exp["expected_agents"] else True
        cites+=bool(actual["citations"]) if exp["expected_agents"] else not actual["citations"]
    n=len(raw); RESULT.write_text(json.dumps({"answer_accuracy":correct/n,"correct_abstained_answers":abstain,"sub_agent_accuracy":agents/n,"tool_choice_accuracy":tools/n,"citation_accuracy":cites/n},indent=2))
    print(RESULT.read_text())
if __name__=="__main__": main()
