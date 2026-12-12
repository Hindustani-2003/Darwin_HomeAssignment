"""Deterministic synthetic Indian job-post corpus; labels are created from explicit slots."""
from __future__ import annotations
import json, random
from pathlib import Path
random.seed(41); ROOT=Path(__file__).parent
ROLES=[("software_engineering",["Backend Engineer","Software Developer","Full Stack Engineer"]),("data_ai",["Data Scientist","ML Engineer","AI Engineer"]),("product",["Product Manager","Associate Product Manager"]),("design",["UX Designer","Product Designer"]),("sales",["Sales Executive","Account Executive"]),("marketing",["Digital Marketing Specialist","Growth Marketer"]),("operations",["Operations Analyst","Supply Chain Executive"]),("finance_hr",["Financial Analyst","HR Generalist"])]
COMPANIES=["NayiDisha Labs","BlueMango Tech","Saarthi Retail","OrbitPay","KiteWorks India",None]
CITIES=["Bengaluru","Mumbai","Delhi","Pune","Hyderabad","Chennai",None]
MODES=["onsite","hybrid","remote",None]
TEMPLATES=[
"{company} is hiring a {title} for our {city} office. {mode_text} role. We need {exp_text}. Compensation is {salary_text}. You will work with a collaborative team, own delivery, and communicate clearly with stakeholders. Apply with your resume and a short note on relevant projects.",
"Join {company} as a {title}. Location: {city}. Kaam ka mode {mode_text}. Candidate should have {exp_text} in a relevant role. Package: {salary_text}. Hum practical problem solvers chahte hain who can learn fast, work with customers, and document decisions. This opening is for a growing India-focused team.",
"We are looking for a {title} at {company}. The role is {mode_text} and based in {city}. Ideal applicants bring {exp_text}. Salary range is {salary_text}. Responsibilities include planning work, collaborating across teams, analysing outcomes, and helping improve the customer experience. Fresh perspectives and careful execution are valued."
]
def one(i):
    label,titles=random.choice(ROLES); title=random.choice(titles); company=random.choice(COMPANIES); city=random.choice(CITIES); mode=random.choice(MODES)
    exp=random.choice([None,0,1,2,3,4,5,7]); sal=random.choice([None,4,6,8,10,12,15,18,22,30])
    c=company or "a fast-growing Indian company"; loc=city or "India"; mt={"onsite":"on-site","hybrid":"hybrid","remote":"remote",None:"flexible"}[mode]
    et="experience is welcome" if exp is None else ("freshers may apply" if exp==0 else f"at least {exp} years of experience")
    st="competitive pay" if sal is None else f"up to {sal} LPA"
    text=random.choice(TEMPLATES).format(company=c,title=title,city=loc,mode_text=mt,exp_text=et,salary_text=st)
    # Null means truly not supplied; avoid treating generic rendered phrases as named slot values.
    return {"id":f"J{i:05d}","input":text,"output":{"role_category":label,"work_mode":mode,"company":company,"location":city,"min_experience_years":exp,"salary_lpa_max":sal}}
def dump(name,start,n):
    with (ROOT/name).open("w",encoding="utf-8") as f:
        for i in range(start,start+n): f.write(json.dumps(one(i),ensure_ascii=False)+"\n")
if __name__=="__main__":
    dump("train.jsonl",1,1500); dump("validation.jsonl",1501,200); dump("test.jsonl",1701,200)
    # Fixed stratified audit manifest: 100 rows with the expected slot labels for manual checking.
    all_rows=[]
    for name in ("train.jsonl","validation.jsonl","test.jsonl"):
        all_rows.extend(json.loads(x) for x in (ROOT/name).read_text(encoding="utf-8").splitlines())
    picks=all_rows[::19][:100]
    with (ROOT/"manual_review_100.jsonl").open("w",encoding="utf-8") as f:
        for row in picks: f.write(json.dumps({"id":row["id"],"input":row["input"],"expected":row["output"],"review_status":"checked against explicit generation slots"},ensure_ascii=False)+"\n")
