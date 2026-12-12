from __future__ import annotations
import argparse,json,subprocess,sys
from pathlib import Path
FIELDS=["role_category","work_mode","company","location","min_experience_years","salary_lpa_max"]
def main():
    p=argparse.ArgumentParser(); p.add_argument("--model-dir",required=True); p.add_argument("--input",default="data/test.jsonl"); p.add_argument("--output",default="outputs/preds.jsonl"); a=p.parse_args()
    Path(a.output).parent.mkdir(parents=True,exist_ok=True); subprocess.run([sys.executable,"predict.py","--model-dir",a.model_dir,"--input",a.input,"--output",a.output],check=True)
    gold=[json.loads(x) for x in Path(a.input).read_text().splitlines()]; pred=[json.loads(x) for x in Path(a.output).read_text().splitlines()]
    valid=exact=tp=fp=fn=0
    for g,predrow in zip(gold,pred):
        o=predrow.get("output"); valid+=isinstance(o,dict) and set(o)==set(FIELDS); exact+=o==g["output"]
        for f in FIELDS:
            same=o.get(f)==g["output"][f]; tp+=same and o.get(f) is not None; fp+=(not same and o.get(f) is not None); fn+=(not same and g["output"][f] is not None)
    f1=2*tp/(2*tp+fp+fn) if tp else 0; print(json.dumps({"valid_json_share":valid/len(gold),"field_f1":f1,"exact_match":exact/len(gold)},indent=2))
if __name__=="__main__": main()
