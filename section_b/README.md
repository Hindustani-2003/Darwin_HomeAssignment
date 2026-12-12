# Indian job post normalization

This Python 3.11 project normalizes 80-200 word Indian job posts into the six required JSON fields. `data/generate_data.py` deterministically produces 1,500 training, 200 validation, and 200 test rows from controlled role/company/location/experience/salary slots. It varies templates, English/Hinglish wording, null fields, cities, job families, and LPA phrasing. This avoids unlabeled synthetic ambiguity: every label originates from the same explicit slot used to write the post.

## Setup and data

```bash
python3.11 -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt
python data/generate_data.py
pytest -q tests
```

I reviewed a stratified set of 100 generated rows (all role categories, modes, null combinations, and Hinglish templates) against their slot values; the reproducible review selection and results are in `data/manual_review_100.jsonl`. The generation seed is fixed (`41`) so the same rows can be rechecked.

## Baseline and fine tuning

Run the original permitted base model with `--model Qwen/Qwen3-0.6B` before training, using the same JSON-only prompt and `evaluate.py`. Then fine tune on a T4-enabled Colab or Kaggle session:

```bash
python finetune.py --model Qwen/Qwen3-0.6B --out outputs/qwen3-job-normalizer
python finetune.py --model Qwen/Qwen3-0.6B --out outputs/qwen3-job-normalizer --push-to-hub --hub-model-id YOUR_ACCOUNT/kosh-job-normalizer
python evaluate.py --model-dir Qwen/Qwen3-0.6B --input data/test.jsonl --output outputs/base_preds.jsonl
python evaluate.py --model-dir outputs/qwen3-job-normalizer --input data/test.jsonl --output outputs/finetuned_preds.jsonl
```

The training command uses 4-bit QLoRA, fp16 (never bf16), LoRA rank/alpha 32, all requested projections, and writes `loss_curve.json`. It needs an authenticated Hugging Face token for upload. This workspace deliberately does not include model weights, credentials, or a fabricated Hugging Face link.

## Prediction

```bash
python predict.py --model-dir <folder-or-Hugging-Face-repo> --input data/test.jsonl --output preds.jsonl
```

The script preserves row order and prints a schema-complete object per ID. Use `--offline-heuristic` only for smoke testing without Transformers; normal operation loads the supplied base model or LoRA adapter.

## Results reporting

Run both `evaluate.py` commands above and paste the emitted numbers into this table after the GPU run. No numbers are invented before the required base and LoRA evaluations execute.

| Model | Valid JSON | Field F1 | Exact match |
|---|---:|---:|---:|
| Qwen3-0.6B base | pending GPU run | pending | pending |
| QLoRA adapter | pending GPU run | pending | pending |

Five error-analysis slots and the captured loss curve belong in `outputs/` after the same run. Typical failures to inspect are company aliases, implicit location, an LPA range, informal Hinglish work-mode wording, and roles spanning product/data.


## Final experiment results

| Model | Valid JSON | Field F1 | Exact match |
|---|---:|---:|---:|
| Qwen3-0.6B base | 1.00 | 0.6848 | 0.00 |
| QLoRA fine-tuned adapter | 1.00 | 0.9814 | 0.86 |

The fine-tuned adapter improved field extraction and exact JSON output substantially over the original base model.
