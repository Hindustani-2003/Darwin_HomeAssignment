from __future__ import annotations
import argparse, json, os
from datetime import datetime, timezone
from pathlib import Path
from .agents import Broker, ClassifierAgent, ExtractorAgent, VerifierAgent, ToolFailure
from .models import CaseContext
from .trace import Trace

def solve(record, out_dir: Path):
    case_id=record.get("case_id"); inp=record.get("input",{}); request=inp.get("text","").strip()
    as_of=inp.get("as_of") or datetime.now(timezone.utc).isoformat()
    trace=Trace(out_dir/"traces"/f"{case_id or 'unknown'}.jsonl")
    if not case_id or not request or request.lower() in {"help","check"}:
        trace.add(1,"orchestrator","final",status="needs_clarification")
        return {"case_id":case_id,"status":"needs_clarification","final_answer":{"question":"Please provide a case_id and say whether you want a loan document assessment."},"citations":[]}
    ctx=CaseContext(case_id,request,as_of); broker=Broker(trace)
    # Read OpenAI-compatible settings; deterministic planning is the safe no-credential fallback.
    llm_ready=all(os.getenv(k) for k in ("LLM_BASE_URL","LLM_API_KEY","LLM_MODEL"))
    trace.add(1,"orchestrator","plan",args={"plan":"classify documents, extract fields, verify product and KYC rules","llm_configured":llm_ready,"llm_call_budget":10})
    try:
        results={}
        for n,agent in (("classifier",ClassifierAgent()),("extractor",ExtractorAgent()),("verifier",VerifierAgent())):
            trace.add(2+len(results),"orchestrator","delegate",args=ctx.message("orchestrator",agent.name,f"{n} case",{"case_id":case_id}))
            results[n]=agent.run(ctx,broker)
        codes=results["verifier"]["reason_codes"]
        decision="reject" if any(c in codes for c in ("K04","K05","K06","K07")) else "escalate" if codes else "approve"
        note=(f"{decision.title()} after document and cross-record checks. " + ("Codes: "+", ".join(codes)+"." if codes else "All available checks passed."))[:100]
        answer={"decision":decision,"reason_codes":codes,"doc_types":results["classifier"]["doc_types"],"extracted":results["extractor"],"missing_docs":results["verifier"]["missing_docs"],"officer_note":note}
        trace.add(99,"orchestrator","final",args={"decision":decision})
        return {"case_id":case_id,"status":"answered","final_answer":answer,"citations":list(dict.fromkeys(ctx.citations))}
    except (ToolFailure, KeyError) as e:
        trace.add(99,"orchestrator","final",status="abstained",args={"reason":str(e)})
        return {"case_id":case_id,"status":"abstained","final_answer":{"reason":"Required case data was unavailable; no decision was guessed."},"citations":[]}

def main():
    p=argparse.ArgumentParser(); p.add_argument("--input",required=True); p.add_argument("--output",required=True); a=p.parse_args()
    out=Path(a.output); out.mkdir(parents=True,exist_ok=True)
    with open(a.input,encoding="utf-8") as f, (out/"results.jsonl").open("w",encoding="utf-8") as w:
        for line in f:
            if line.strip(): w.write(json.dumps(solve(json.loads(line),out),ensure_ascii=False)+"\n")
if __name__=="__main__": main()
