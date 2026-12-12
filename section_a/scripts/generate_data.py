"""Create reproducible synthetic Kosh Finance fixture data (no real personal data)."""
from __future__ import annotations
import json, random, sqlite3
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]; DATA=ROOT/"data"; DOCS=DATA/"docs"; DB=DATA/"kosh.sqlite"
NAMES=["Aarav Mehta","Priya Sharma","Rohan Iyer","Neha Gupta","Vikram Singh","Kavya Nair","Arjun Patel","Meera Joshi"]

def write(doc_id,text): (DOCS/f"{doc_id}.txt").write_text(text,encoding="utf-8")
def add_docs(c, case_id, rows):
    for did,text in rows: c.execute("insert into documents values (?,?)",(did,case_id)); write(did,text)

def main():
    random.seed(7); DATA.mkdir(exist_ok=True); DOCS.mkdir(exist_ok=True)
    if DB.exists(): DB.unlink()
    db=sqlite3.connect(DB); c=db.cursor()
    c.executescript("create table applicants(applicant_id text primary key,name text,dob text); create table cases(case_id text primary key,applicant_id text,product_code text,emi_inr integer,status text,decided_at text,reason_codes text); create table products(product_code text primary key,required_docs text); create table documents(doc_id text primary key,case_id text)")
    c.executemany("insert into products values (?,?)",[("PL","id_card,address_proof,salary_slip"),("BL","id_card,address_proof,salary_slip"),("GL","id_card,address_proof")])
    for i in range(1,511):
        aid=f"A{i:04d}"; name=NAMES[(i-1)%len(NAMES)]; dob=f"19{80+i%18:02d}-{i%12+1:02d}-{i%27+1:02d}"
        c.execute("insert into applicants values (?,?,?)",(aid,name,dob))
        c.execute("insert into cases values (?,?,?,?,?,?,?)",(f"C{i:04d}",aid,("PL","BL","GL")[i%3],12000+(i%4)*2000,"open",None,""))
    # Purpose-built evaluator cases overwrite generated rows.
    specs={1:("GL",12000),2:("GL",12000),3:("GL",12000),4:("GL",12000),5:("PL",20000),6:("GL",12000),7:("GL",12000),8:("GL",12000),9:("GL",12000),10:("GL",12000),11:("BL",12000),12:("PL",15000),15:("GL",12000),16:("PL",10000),17:("GL",12000),18:("GL",12000),19:("PL",14000),20:("GL",12000)}
    for i,(prod,emi) in specs.items(): c.execute("update cases set product_code=?,emi_inr=? where case_id=?",(prod,emi,f"C{i:04d}"))
    # An earlier rejected decision makes C0008 K02.
    c.execute("insert into cases values (?,?,?,?,?,?,?)",("H0008","A0008","GL",10000,"rejected","2026-11-10T10:00:00+05:30","K05"))
    common=lambda i: (f"D{i:04d}I",f"Name: {NAMES[(i-1)%8]}\nDate of Birth: 19{80+i%18:02d}-{i%12+1:02d}-{i%27+1:02d}\nPAN: ABCDE1234F",f"D{i:04d}A",f"Address Proof\nName: {NAMES[(i-1)%8]}\nIssued: 2026-11-15\nResidential Address: Pune, Maharashtra",f"D{i:04d}S",f"Salary Slip\nName: {NAMES[(i-1)%8]}\nDOB: 19{80+i%18:02d}-{i%12+1:02d}-{i%27+1:02d}\nMonthly Salary: INR 60000")
    for i in (1,8,12,15,16,17,18,19,20):
        x=common(i); case_id=f"C{i:04d}"; rows=[(x[0],x[1]),(x[2],x[3])]+([(x[4],x[5])] if specs[i][0]=="PL" else []); add_docs(c,case_id,rows)
    # Variations specifically exercise rules. Hindi-English wording is intentional.
    add_docs(c,"C0002",[("D0002I","ID Card\nName: Priya Sharma\nDOB: 1982-03-03\nPAN: ABCDE1234F")])
    add_docs(c,"C0003",[("D0003I","ID Card\nName: Rohan Iyer\nDOB: 1983-04-04\nPAN: ABCDE1234F"),("D0003A","Bijli bill / Address Proof\nName: Rohan Iyer\nIssued: 2026-07-01\nAddress: Delhi")])
    add_docs(c,"C0004",[("D0004I","ID Card\nName: Neha Gupta\nDOB: 1984-05-05\nPAN: ABCDE1234F"),("D0004A","Address Proof\nName: Neha Gupta\nIssued: 2026-11-01\nAddress: Mumbai"),("D0004X","Salary Slip\nName: Neha Gupta\nDOB: 1985-05-05\nMonthly Salary: INR 80000")])
    add_docs(c,"C0005",[("D0005I","ID Card\nName: Vikram Singh\nDOB: 1985-06-06\nPAN: ABCDE1234F"),("D0005A","Address Proof\nName: Vikram Singh\nIssued: 2026-11-02\nAddress: Bengaluru"),("D0005S","Salary Slip\nNaam: Vikram Singh\nDOB: 1985-06-06\nMonthly Salary: INR 40000")])
    add_docs(c,"C0006",[("D0006I","ID Card\nName: Kavya Nair\nDOB: 1986-07-07\nPAN: ABCDE1234F"),("D0006A","Address Proof\nName: Xyz Qq\nIssued: 2026-11-02\nAddress: Chennai")])
    add_docs(c,"C0007",[("D0007I","Aadhaar Card\nName: Arjun Patel\nDOB: 1987-08-08\nAadhaar: 1234 5678 9012"),("D0007A","Address Proof\nName: Arjun Patel\nIssued: 2026-11-02\nAddress: Ahmedabad")])
    add_docs(c,"C0009",[("D0009I","Identity Card\nName: Aarav Mehta\nDOB: 1989-10-10\nPAN: ABCDE1234F"),("D0009A","Address Proof\nName: Aarav Mehta\nIssued: 2026-01-01\nAddress: Jaipur")])
    add_docs(c,"C0011",[("D0011I","ID Card\nName: Rohan Iyer\nDOB: 1991-12-12\nPAN: ABCDE1234F"),("D0011A","Address proof\nName: Rohan Iyer\nIssued: 2026-11-10\nAddress: Lucknow")])
    # Make generic documents so there are more than thirty textual documents.
    for i in range(21,31):
        add_docs(c,f"C{i:04d}",[(f"D{i:04d}I",f"Identity Card\nName: {NAMES[i%8]}\nDOB: 1990-01-01\nPAN: ABCDE1234F")])
    db.commit(); db.close()
    expected={1:"approve",2:"escalate",3:"escalate",4:"reject",5:"reject",6:"reject",7:"reject",8:"escalate",9:"escalate",10:"escalate",11:"escalate",12:"approve",13:"abstained",14:"needs_clarification",15:"approve",16:"approve",17:"approve",18:"approve",19:"approve",20:"approve"}
    tests=[]
    for i in range(1,21):
        inp={"text":"Please assess this loan application.","as_of":"2026-12-01T10:00:00+05:30"}
        cid=f"C{i:04d}"
        if i==13: cid="C9999"
        if i==14: inp={"text":"check","as_of":"2026-12-01T10:00:00+05:30"}
        tests.append({"case_id":cid,"input":inp,"expected_status":"answered" if expected[i] not in ("abstained","needs_clarification") else expected[i],"expected_decision":None if expected[i] in ("abstained","needs_clarification") else expected[i],"expected_agents":[] if i in (13,14) else ["classifier_agent","extractor_agent","verifier_agent"]})
    with (DATA/"test_cases.jsonl").open("w",encoding="utf-8") as f:
        for row in tests: f.write(json.dumps(row)+"\n")
if __name__=="__main__": main()
