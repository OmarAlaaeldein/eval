# Design

## Goal

One benchmark that grades a locally served model across the areas that matter for real use, with
scores you can compare between models, quantizations and serving engines on the same hardware.

## Why build on Inspect AI and lm-evaluation-harness

A survey of about 45 eval repos (December 2026) found no single harness that covers every area for
local models:

- **Inspect AI + inspect_evals** has about 200 ready evals across coding, agents, math, knowledge,
  safety and multimodal, model providers for vLLM, SGLang, Ollama, llama-cpp-python, Hugging Face and
  any OpenAI-compatible server, Docker sandboxes, model-graded scoring, and model roles for judges and
  simulated users. BFCL, tau2-bench, SWE-bench, IFEval and NIAH are all available there.
- **lm-evaluation-harness** is the standard for log-likelihood and multiple-choice scoring and has the
  widest multilingual set (Belebele, Global-MMLU, MGSM) plus RULER and LongBench v2.
- Single benchmarks with good local support fill specific gaps: BFCL (native vLLM/SGLang),
  Arena-Hard-Auto v2 (OpenAI-compatible), Terminal-Bench via Harbor, garak for red teaming.

So Inspect is the main engine, lm-eval the second, and anything else enters through `add-score`
until it is ported.

## Areas and task choice

See the table in the README and `config/tasks.yaml`. Principles:

- At least one exact-scored task per area, so the area works without a judge.
- At least one fresh or regenerable source per area where possible (current-year AIME, procedural
  long-context tasks with new seeds), to limit contamination.
- Quick tier fits one sitting on a single consumer GPU; standard and full add breadth and agents.

## Scoring

```
normalized = 100 * (raw - chance) / (100 - chance)     floored at 0
area       = mean(normalized of its tasks)
overall    = mean(area scores)                          equal weight per area
```

95% bootstrap intervals per task. Temperature 0 for exact tasks. Local cost is a separate axis.

## Judges

- Pin one strong open-weight judge, served locally, from a different family than the model under test.
- Calibrate it against an API judge on a small fixed set and publish the agreement rate; repeat when
  either judge changes. (Calibration tooling is phase 4.)
- The same judge plays tau2-bench's simulated customer, through Inspect's `user` model role.

## Contamination

- Fresh tasks are tagged `fresh: true` and reported separately from static ones.
- Planned: a private held-out split that is never published, canary strings in anything published,
  and date filtering for LiveCodeBench-style sets.

## Known gaps this design does not yet close

- RAG and grounded answering: no fixed benchmark exists for grading a model; phase 5 adds one.
- Multilingual generation beyond multiple choice and math is thin.
- Chat-quality judging still relies on external repos.
- Setup variance (chat template, tool parser, quantization) is recorded but not controlled.
