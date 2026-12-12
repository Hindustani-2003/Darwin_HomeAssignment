import argparse
import json
from pathlib import Path
import torch
from transformers import AutoModelForCausalLM, AutoTokenizer

FIELDS = [
    "role_category", "work_mode", "company",
    "location", "min_experience_years", "salary_lpa_max"
]

def load_model(model_dir):
    tokenizer = AutoTokenizer.from_pretrained(model_dir)
    tokenizer.pad_token = tokenizer.eos_token

    if Path(model_dir, "adapter_config.json").exists():
        from peft import AutoPeftModelForCausalLM
        model = AutoPeftModelForCausalLM.from_pretrained(
            model_dir, device_map="auto", torch_dtype=torch.float16
        )
    else:
        model = AutoModelForCausalLM.from_pretrained(
            model_dir, device_map="auto", torch_dtype=torch.float16
        )

    model.eval()
    return model, tokenizer

def get_output(model, tokenizer, text):
    prompt = (
        "Return only JSON with these keys: role_category, work_mode, "
        "company, location, min_experience_years, salary_lpa_max. "
        "Use null if absent.\n\nJob post:\n" + text + "\n\nJSON:\n"
    )

    inputs = tokenizer(prompt, return_tensors="pt").to(model.device)

    with torch.no_grad():
        generated = model.generate(
            **inputs,
            max_new_tokens=64,
            do_sample=False,
            pad_token_id=tokenizer.eos_token_id
        )

    answer = tokenizer.decode(
        generated[0][inputs["input_ids"].shape[1]:],
        skip_special_tokens=True
    )

    try:
        start = answer.index("{")
        obj = json.JSONDecoder().raw_decode(answer[start:])[0]
    except Exception:
        obj = {}

    return {field: obj.get(field) for field in FIELDS}

parser = argparse.ArgumentParser()
parser.add_argument("--model-dir", required=True)
parser.add_argument("--input", required=True)
parser.add_argument("--output", required=True)
args = parser.parse_args()

model, tokenizer = load_model(args.model_dir)

with open(args.input, encoding="utf-8") as inp, open(args.output, "w", encoding="utf-8") as out:
    for line in inp:
        row = json.loads(line)
        out.write(json.dumps({
            "id": row["id"],
            "output": get_output(model, tokenizer, row["input"])
        }) + "\n")
