"""T4-safe QLoRA fine-tuning entry point. Run in Colab/Kaggle with a GPU."""
from __future__ import annotations
import argparse, json
from pathlib import Path
from datasets import Dataset
from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig, Trainer, TrainingArguments, DataCollatorForLanguageModeling
from peft import LoraConfig, get_peft_model, prepare_model_for_kbit_training

SYSTEM="Return only a JSON object with role_category, work_mode, company, location, min_experience_years, salary_lpa_max. Use null when absent."
def load(path):
    return Dataset.from_list([json.loads(x) for x in Path(path).read_text(encoding="utf-8").splitlines()])
def main():
    p=argparse.ArgumentParser(); p.add_argument("--model",default="Qwen/Qwen3-0.6B"); p.add_argument("--train",default="data/train.jsonl"); p.add_argument("--valid",default="data/validation.jsonl"); p.add_argument("--out",default="outputs/qwen3-job-normalizer"); p.add_argument("--push-to-hub",action="store_true"); p.add_argument("--hub-model-id"); a=p.parse_args()
    tokenizer=AutoTokenizer.from_pretrained(a.model); tokenizer.pad_token=tokenizer.eos_token
    quant=BitsAndBytesConfig(load_in_4bit=True,bnb_4bit_quant_type="nf4",bnb_4bit_compute_dtype="float16")
    model=AutoModelForCausalLM.from_pretrained(a.model,quantization_config=quant,device_map="auto",torch_dtype="float16")
    model=prepare_model_for_kbit_training(model)
    model=get_peft_model(model,LoraConfig(r=32,lora_alpha=32,target_modules=["q_proj","k_proj","v_proj","o_proj","gate_proj","up_proj","down_proj"],lora_dropout=.05,bias="none",task_type="CAUSAL_LM"))
    def tokenise(row):
        text=f"{SYSTEM}\nJob post:\n{row['input']}\nJSON:\n{json.dumps(row['output'],separators=(',',':'))}"
        out=tokenizer(text,truncation=True,padding="max_length",max_length=512); out["labels"]=out["input_ids"].copy(); return out
    train=load(a.train).map(tokenise,remove_columns=["id","input","output"]); valid=load(a.valid).map(tokenise,remove_columns=["id","input","output"])
    args=TrainingArguments(output_dir=a.out,num_train_epochs=3,learning_rate=2e-4,per_device_train_batch_size=4,per_device_eval_batch_size=4,gradient_accumulation_steps=8,fp16=True,bf16=False,logging_steps=10,eval_strategy="steps",eval_steps=50,save_strategy="steps",save_steps=50,load_best_model_at_end=True,report_to="none")
    trainer=Trainer(model=model,args=args,train_dataset=train,eval_dataset=valid,data_collator=DataCollatorForLanguageModeling(tokenizer,mlm=False)); trainer.train()
    trainer.save_model(a.out); tokenizer.save_pretrained(a.out)
    Path(a.out,"loss_curve.json").write_text(json.dumps(trainer.state.log_history,indent=2))
    if a.push_to_hub:
        if not a.hub_model_id: p.error("--hub-model-id is required with --push-to-hub")
        model.push_to_hub(a.hub_model_id); tokenizer.push_to_hub(a.hub_model_id)
if __name__=="__main__": main()
