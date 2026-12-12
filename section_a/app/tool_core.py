"""Pure implementations shared by MCP servers and the local test broker."""
from __future__ import annotations
import os, re, sqlite3
from pathlib import Path
from difflib import SequenceMatcher

def conn():
    p=os.environ.get("DATA_DB")
    if not p: raise RuntimeError("DATA_DB is not set")
    return sqlite3.connect(p)

def case_docs(case_id: str):
    with conn() as c: return [{"doc_id":r[0],"case_id":r[1]} for r in c.execute("select doc_id,case_id from documents where case_id=?",(case_id,))]
def doc_get_text(doc_id: str):
    root=os.environ.get("DOCS_DIR")
    if not root: raise RuntimeError("DOCS_DIR is not set")
    p=Path(root)/f"{doc_id}.txt"
    if not p.exists(): raise FileNotFoundError(doc_id)
    return {"doc_id":doc_id,"text":p.read_text(encoding="utf-8")}
def product_get(product_code: str):
    with conn() as c:
        r=c.execute("select product_code,required_docs from products where product_code=?",(product_code,)).fetchone()
    if not r: raise KeyError(product_code)
    return {"product_code":r[0],"required_docs":r[1].split(",") if r[1] else []}
def applicant_get(applicant_id: str):
    with conn() as c: r=c.execute("select applicant_id,name,dob from applicants where applicant_id=?",(applicant_id,)).fetchone()
    if not r: raise KeyError(applicant_id)
    return dict(zip(("applicant_id","name","dob"),r))
def case_get(case_id: str):
    with conn() as c: r=c.execute("select case_id,applicant_id,product_code,emi_inr,status,decided_at,reason_codes from cases where case_id=?",(case_id,)).fetchone()
    if not r: raise KeyError(case_id)
    return dict(zip(("case_id","applicant_id","product_code","emi_inr","status","decided_at","reason_codes"),r))
def case_history(applicant_id: str):
    with conn() as c: rows=c.execute("select case_id,status,decided_at,reason_codes from cases where applicant_id=? order by decided_at desc",(applicant_id,)).fetchall()
    return [dict(zip(("case_id","status","decided_at","reason_codes"),r)) for r in rows]
def validate_id_format(value: str):
    # Never echo supplied identity data.
    return {"valid":bool(re.fullmatch(r"(?:[A-Z]{5}[0-9]{4}[A-Z]|[0-9]{4}[ -]?[0-9]{4}[ -]?[0-9]{4})", value.strip()))}
def name_match_score(a: str, b: str):
    norm=lambda s: re.sub(r"[^a-z]","",s.lower())
    return {"score":round(SequenceMatcher(None,norm(a),norm(b)).ratio(),3)}
def required_docs(product_code: str): return product_get(product_code)["required_docs"]
