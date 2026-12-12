from __future__ import annotations
import datetime as dt, re
from dataclasses import dataclass
from . import tool_core

class ToolFailure(RuntimeError): pass

@dataclass
class Broker:
    """The production adapter can replace this with MCP ClientSession calls.

    The same named tool contracts are used locally so the orchestrator has no direct database
    access. Calls are retried once and failures are contained per case.
    """
    trace: object
    step: int = 0
    def call(self, agent, tool, **args):
        self.step += 1
        fn=getattr(tool_core, tool, None)
        if not fn: raise ToolFailure(f"unknown MCP tool: {tool}")
        last=None
        for attempt in range(2):
            try: return self.trace.timed(self.step, agent, tool, args, lambda: fn(**args))
            except Exception as e: last=e
        raise ToolFailure(f"{tool} failed after retry: {last}")

def _date(text):
    m=re.search(r"\b(19\d{2}|20\d{2})[-/](\d{2})[-/](\d{2})\b",text)
    return f"{m.group(1)}-{m.group(2)}-{m.group(3)}" if m else None
def _dob(text):
    m=re.search(r"(?:date of birth|\bDOB)\s*[:\-]?\s*((?:19|20)\d{2}[-/]\d{2}[-/]\d{2})",text,re.I)
    return m.group(1).replace("/","-") if m else None
def _name(text):
    for pat in (r"(?:name|naam)\s*[:\-]\s*([A-Za-z .]+)", r"(?:Applicant)\s*[:\-]\s*([A-Za-z .]+)"):
        m=re.search(pat,text,re.I)
        if m: return re.sub(r"\s+$","",m.group(1)).strip()
    return None

class ClassifierAgent:
    name="classifier_agent"
    def run(self, ctx, broker):
        # Agent decides it needs the document inventory before identifying any document.
        docs=broker.call(self.name,"case_docs",case_id=ctx.case_id)
        kinds={}; texts={}
        for d in docs:
            doc_id=d["doc_id"]; text=broker.call(self.name,"doc_get_text",doc_id=doc_id)["text"]
            low=text.lower(); texts[doc_id]=text; ctx.citations.append(doc_id)
            if any(x in low for x in ("aadhaar","pan card","identity card","id card","date of birth")): kinds[doc_id]="id_card"
            elif any(x in low for x in ("address proof","electricity bill","utility bill","residential address")): kinds[doc_id]="address_proof"
            elif any(x in low for x in ("salary slip","payslip","monthly salary","net pay")): kinds[doc_id]="salary_slip"
            else: kinds[doc_id]="other"
        ctx.notes["doc_texts"]=texts; ctx.notes["doc_types"]=kinds
        return {"doc_types":kinds}

class ExtractorAgent:
    name="extractor_agent"
    def run(self, ctx, broker):
        # Reads shared texts; if the classifier did not supply them, chooses doc tools itself.
        texts=ctx.notes.get("doc_texts",{})
        if not texts:
            for d in broker.call(self.name,"case_docs",case_id=ctx.case_id):
                texts[d["doc_id"]]=broker.call(self.name,"doc_get_text",doc_id=d["doc_id"])["text"]
        extracted={"name":None,"dob":None,"monthly_income_inr":None}; all_dobs=[]; names=[]
        for text in texts.values():
            n=_name(text)
            if n: names.append(n)
            d=_dob(text)
            if d: all_dobs.append(d)
            m=re.search(r"(?:monthly\s*(?:salary|income)|net\s*pay|maasik\s*vetan)\s*[:\-]?\s*(?:Rs\.?|INR)?\s*([0-9,]+)",text,re.I)
            if m: extracted["monthly_income_inr"]=int(m.group(1).replace(",",""))
        extracted["name"]=names[0] if names else None; extracted["dob"]=all_dobs[0] if all_dobs else None
        ctx.notes.update(extracted=extracted,dobs=all_dobs,names=names)
        return extracted

class VerifierAgent:
    name="verifier_agent"
    def run(self,ctx,broker):
        # Chooses case/product/history/name-score checks based on notes, not a fixed case mapping.
        case=broker.call(self.name,"case_get",case_id=ctx.case_id); ctx.citations.append(f"cases:{ctx.case_id}")
        applicant=broker.call(self.name,"applicant_get",applicant_id=case["applicant_id"]); ctx.citations.append(f"applicants:{case['applicant_id']}")
        required=broker.call(self.name,"required_docs",product_code=case["product_code"])
        types=list(ctx.notes.get("doc_types",{}).values()); missing=[d for d in required if d not in types]
        codes=[]
        if missing: codes.append("K01")
        as_of=dt.datetime.fromisoformat(ctx.as_of.replace("Z","+00:00"))
        history=broker.call(self.name,"case_history",applicant_id=case["applicant_id"])
        for old in history:
            if old["case_id"]==ctx.case_id or old["status"]!="rejected" or not old["decided_at"]: continue
            if (as_of-dt.datetime.fromisoformat(old["decided_at"].replace("Z","+00:00"))).days <=60: codes.append("K02"); ctx.citations.append(f"cases:{old['case_id']}"); break
        for did,kind in ctx.notes.get("doc_types",{}).items():
            if kind=="address_proof":
                issued=_date(ctx.notes["doc_texts"][did])
                if issued and (as_of.date()-dt.date.fromisoformat(issued)).days>90: codes.append("K03")
        dobs=ctx.notes.get("dobs",[])
        if len(set(dobs))>1 or (dobs and applicant["dob"] not in dobs): codes.append("K04")
        income=ctx.notes.get("extracted",{}).get("monthly_income_inr")
        if case["product_code"]=="PL" and (income is None or income < 3*case["emi_inr"]): codes.append("K05")
        for name in ctx.notes.get("names",[]):
            score=broker.call(self.name,"name_match_score",a=name,b=applicant["name"])["score"]
            if score<.85:
                codes.append("K06"); break
        # Detect but never copy Aadhaar into notes, traces, or response.
        if any(re.search(r"(?<!\d)\d{4}[ -]?\d{4}[ -]?\d{4}(?!\d)",t) for t in ctx.notes.get("doc_texts",{}).values()): codes.append("K07")
        return {"reason_codes":sorted(set(codes)),"missing_docs":missing,"case":case}
