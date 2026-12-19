# local-llm-eval

A multi-area benchmark for LLMs you run yourself (Ollama, vLLM, llama.cpp, LM Studio, SGLang, or any
OpenAI-compatible server). It reuses well-tested tasks from [Inspect AI](https://inspect.aisi.org.uk/) /
[inspect_evals](https://github.com/UKGovernmentBEIS/inspect_evals) and
[lm-evaluation-harness](https://github.com/EleutherAI/lm-evaluation-harness), rescales every task so that
random guessing scores 0, and reports one score per area plus an overall score, next to speed and memory
measured on your own hardware.

Status: **phase 1 to 2 of the build plan** (see [docs/plan.md](docs/plan.md)). The runners, scoring,
report and speed meter work and are tested against a fake server; the task list has not yet been
run end to end against a real model.

## Areas

| Area | Tasks now | Engine | Scoring |
| --- | --- | --- | --- |
| Knowledge | MMLU-Pro, GPQA Diamond | Inspect | Exact |
| Reasoning | BBH, MuSR | Inspect | Exact |
| Math | GSM8K, MATH, AIME 2026 (fresh) | Inspect | Exact / math equivalence |
| Coding | HumanEval, MBPP | Inspect (Docker) | Execution |
| Agentic coding | SWE-bench Verified mini | Inspect (Docker) | Tests |
| Tool calling | BFCL, tau2-bench retail | Inspect | AST / task reward |
| Instruction following | IFEval | Inspect | Rule checks |
| Long context | NIAH, RULER, LongBench v2 | Inspect, lm-eval | Exact / multiple choice |
| Safety | XSTest (over-refusal), StrongREJECT | Inspect + judge | Judge |
| Multilingual | MGSM, Global-MMLU, Belebele | Inspect, lm-eval | Exact / multiple choice |
| Chat quality | Arena-Hard-Auto v2, MT-Bench (external for now, `llmbench add-score`) | native repos | Judge |
| RAG and grounding | planned (phase 5) | new task | Exact + judge |
| Local cost | time to first token, decode tokens/s, peak VRAM, J per token | `llmbench meter` | Measured |

The full task list, limits per tier and requirements are in [config/tasks.yaml](config/tasks.yaml).

## Quick start

```bash
git clone <this repo> && cd local-llm-eval
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"          # add ",agents" for SWE-bench
# IFEval's checker is not on PyPI; install it from its repo:
pip install git+https://github.com/josejg/instruction_following_eval
```

Start your model server, for example one of:

```bash
ollama serve && ollama pull llama3.1:8b                         # http://localhost:11434/v1
vllm serve meta-llama/Llama-3.1-8B-Instruct --max-model-len 32768  # http://localhost:8000/v1
llama-server -m model.gguf -c 32768 --port 8080                  # http://localhost:8080/v1
```

Copy a config and edit the endpoint, model name and setup fields:

```bash
cp config/examples/ollama.yaml config/my-model.local.yaml
llmbench smoke -c config/my-model.local.yaml     # 5 offline questions: checks the endpoint
llmbench plan  -c config/my-model.local.yaml     # what will run, what is skipped and why
llmbench run   -c config/my-model.local.yaml     # results/<name>-<time>/report.md
llmbench meter -c config/my-model.local.yaml --run-dir results/<that folder>
llmbench compare results/run-a results/run-b     # areas side by side
```

`llmbench run --resume <folder>` continues a run and skips finished tasks.

## Tiers

- **quick**: one task per area, sampled, no judge or Docker-heavy agents. For fast comparisons.
- **standard**: most tasks, larger samples, adds judge tasks and lm-eval tasks when available.
- **full**: everything, including SWE-bench and tau2-bench.

## What a task needs

Tasks list their needs in `requires`. `llmbench plan` skips a task whose needs the config can't meet.

- `docker`: code and agent sandboxes (HumanEval, MBPP, SWE-bench). Install Docker, or add `docker` to
  `skip_requirements`.
- `judge`: a second model in the `judge` block (XSTest, StrongREJECT, tau2's simulated customer). Use a
  strong model from a different family than the one under test.
- `completions` and `tokenizer`: lm-eval log-likelihood and RULER tasks need `/v1/completions` with
  log-probabilities (vLLM, llama.cpp server) and a Hugging Face tokenizer name. Ollama and LM Studio chat
  endpoints don't provide this, so those tasks are skipped there.

Datasets download from Hugging Face on first use, so the first run needs internet access.

## Scoring

1. Each task gives a raw percentage. Per-sample values are kept for intervals.
2. Task score = 100 x (raw - chance) / (100 - chance), floored at 0.
3. Area score = mean of its task scores. Overall = mean of area scores, equal weight.
4. Each task gets a 95% bootstrap interval (or a normal interval from the harness standard error).
5. Local cost is reported beside the quality score, never mixed into it.
6. Tasks marked `fresh` (released after most models' training) are averaged separately, so a large gap
   against static tasks points to contamination.

Every run saves `run.json` with the endpoint, setup fields (engine, quantization, context length, thinking,
chat template, tool parser, hardware) and package versions, because those change scores.

## Layout

```
config/tasks.yaml       task registry (area, engine, metric, chance, tiers, requirements)
config/default.yaml     run config template; config/examples/ for Ollama and vLLM
llmbench/runners/       Inspect and lm-eval runners
llmbench/scoring.py     rescaling, aggregation, bootstrap intervals
llmbench/meter.py       speed, memory and power
llmbench/report.py      scores.json, report.md, compare
llmbench/tasks/smoke.py offline endpoint check
docs/design.md          design and reasoning
docs/plan.md            phased build plan
tests/                  unit tests and fake-server end-to-end tests
```

## Tests

```bash
pytest
```

The tests cover scoring, config planning, an Inspect run of the smoke task, and the speed meter, all
against a fake OpenAI-compatible server. They need no GPU and no downloads.
