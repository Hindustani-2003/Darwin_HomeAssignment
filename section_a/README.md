# Kosh Finance multi agent loan assessment

This is a Python 3.11, stdio-MCP implementation. The orchestrator delegates JSON envelopes to a classifier, extractor, and verifier. They share only case notes; database and document access happens through named MCP-tool contracts. The local broker invokes the same pure contracts used by the three FastMCP stdio servers, which keeps offline evaluation deterministic. In a deployment, replace `Broker.call` with `mcp.ClientSession.call_tool` without changing agent logic.

## Install

```bash
python3.11 -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt
make data
export DATA_DB="$PWD/data/kosh.sqlite"
export DOCS_DIR="$PWD/data/docs"
```

`LLM_BASE_URL`, `LLM_API_KEY`, and `LLM_MODEL` are accepted environment variables for a model-backed planning adapter; deterministic policy planning is deliberately used when they are absent, so a missing model never causes a loan decision to be guessed. No more than four model calls are budgeted by that adapter per case.

## Run

```bash
python -m app.run --input data/test_cases.jsonl --output out
```

The runner writes `out/results.jsonl` and one audit JSONL trace per case in `out/traces/`. It never copies a detected Aadhaar number into outputs or trace arguments. Ambiguous requests return `needs_clarification`; an exhausted tool retry returns `abstained` without a decision.

## MCP servers

Run from this directory with `DATA_DB` and `DOCS_DIR` set:

```bash
python -m servers.doc_store
python -m servers.case_db
python -m servers.kyc_rules
```

All use stdio and `mcp>=2,<3`. Available tools are exactly `case_docs`, `doc_get_text`, `product_get`; `applicant_get`, `case_get`, `case_history`; and `validate_id_format`, `name_match_score`, `required_docs`.

## Verify

```bash
make eval
make test
```

`make eval` regenerates the synthetic fixture and saves the required metrics in `eval/results.json`. The database has 500 applicants plus more than 500 cases and documents, and the fixture includes 30+ text documents, including Hindi-English wording. The supplied 20 cases cover every K-code, approvals, unavailable data, and unclear requests.
