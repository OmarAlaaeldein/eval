# Development

## Layout

```
config/default.yaml     settings used when no -c is given; config/examples/ for Ollama and vLLM
config/tasks.yaml       task registry (area, engine, metric, chance, tiers, requirements)
config/classes.yaml     question classes and the rules that assign them
config/sampler.yaml     default weights and settings for `llmbench sample`
data/                   task_classes.csv, subject_classes.csv (checked in); question_index.csv (built locally)
data/cfdllmbench/       CFDLLMBench questions, prompts and reference outputs (BSD-3-Clause)
docs/                   tasks, extras, sampling, scoring, design, plan, candidates, GameDevBench guide
llmbench/cli.py         the llmbench command
llmbench/endpoint.py    finds the model server and checks it before a run
llmbench/runners/       Inspect and lm-eval runners
llmbench/tasks/         smoke check and the built-in tasks (structured_output, gamedev, CFD)
llmbench/scoring.py     rescaling, aggregation, bootstrap intervals
llmbench/report.py      scores.json, report.md, compare
llmbench/sampler.py     weighted stratified sampler; class_report.py scores by class
llmbench/meter.py       speed, memory and power
scripts/update_readme.py  regenerates docs/tasks.md and the counts in README.md
tests/                  unit tests and stand-in server end-to-end tests
CREDITS.md              authors, papers, repos and licenses of every benchmark used
references.bib          citations
```

## Tests

```bash
pytest
```

The tests cover scoring, config planning, an Inspect run of the smoke task, and the speed meter, all
against a stand-in OpenAI-compatible server. They need no GPU and no downloads.

After changing `config/tasks.yaml`, regenerate [docs/tasks.md](tasks.md) with
`python scripts/update_readme.py`.
