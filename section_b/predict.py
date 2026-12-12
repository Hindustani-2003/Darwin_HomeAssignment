"""Predict structured job normalization labels from a local folder or Hugging Face repo."""
from __future__ import annotations
import argparse,json,re
FIELDS=["role_category","work_mode","company","location","min_experience_years","salary_lpa_max"]
ROLE_WORDS={"software_engineering":["backend","software","full stack"],"data_ai":["data scientist","ml engineer","ai engineer"],"product":["product manager"],"design":["designer"],"sales":["sales","account executive"],"marketing":["marketing","growth marketer"],"operations":["operations","supply chain"],"finance_hr":["financial analyst","hr generalist"]}
def heuristic(text):
    low=text.lower(); role=next((k for k,v in ROLE_WORDS.items() if any(w in low for w in v)),None)
    mode=next((x for x in ("onsite","hybrid","remote") if x in low or (x=="onsite" and "on-site" in low)),None)
    company=re.search(r"(?:at|join)\s+([A-Z][\w]+(?:[A-Z][\w]+|\s+[A-Z][\w]+){0,2})",text)
    city=re.search(r"(?:office|Location:|in)\s+([A-Z][a-z]+)",text)
    years=re.search(r"(?:at least )?(\d+) years? of experience",low); salary=re.search(r"(?:up to |range is )?(\d+(?:\.\d+)?)\s*lpa",low)
    return {"role_category":role,"work_mode":mode,"company":company.group(1) if company else None,"location":city.group(1) if city else None,"min_experience_years":int(years.group(1)) if years else (0 if "freshers may apply" in low else None),"salary_lpa_max":float(salary.group(1)) if salary else None}
def normalise(obj):
    return {f:obj.get(f) if isinstance(obj,dict) else None for f in FIELDS}
def model_predict(model_dir,text):
    from transformers import AutoModelForCausalLM,AutoTokenizer
    import torch
    prompt=("Return only JSON with keys role_category, work_mode, company, location, "
            "min_experience_years, salary_lpa_max; use null when absent.\nJob post:\n"+text+"\nJSON:\n")
    tok=AutoTokenizer.from_pretrained(model_dir); model=AutoModelForCausalLM.from_pretrained(model_dir,device_map="auto",torch_dtype="auto")
    inputs=tok(prompt,return_tensors="pt").to(model.device)
    generated=model.generate(**inputs,max_new_tokens=180,do_sample=False,pad_token_id=tok.eos_token_id)
    answer=tok.decode(generated[0][inputs["input_ids"].shape[1]:],skip_special_tokens=True)
    start=answer.find("{")
    if start<0: raise ValueError("model did not return JSON")
    decoder=json.JSONDecoder(); obj,_=decoder.raw_decode(answer[start:])
    return normalise(obj)
def main():
    p=argparse.ArgumentParser(); p.add_argument("--model-dir",required=True); p.add_argument("--input",required=True); p.add_argument("--output",required=True); p.add_argument("--offline-heuristic",action="store_true"); a=p.parse_args()
    with open(a.input,encoding="utf-8") as r,open(a.output,"w",encoding="utf-8") as w:
        for line in r:
            row=json.loads(line)
            output=heuristic(row["input"]) if a.offline_heuristic else model_predict(a.model_dir,row["input"])
            w.write(json.dumps({"id":row["id"],"output":output},ensure_ascii=False)+"\n")
if __name__=="__main__": main()
