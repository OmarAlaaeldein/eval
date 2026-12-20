# local-llm-eval

A multi-area benchmark for LLMs you run yourself (Ollama, vLLM, llama.cpp, LM Studio, SGLang, or any
OpenAI-compatible server). It reuses well-tested tasks from [Inspect AI](https://inspect.aisi.org.uk/) /
[inspect_evals](https://github.com/UKGovernmentBEIS/inspect_evals) and
[lm-evaluation-harness](https://github.com/EleutherAI/lm-evaluation-harness), rescales every task so that
random guessing scores 0, and reports one score per area plus an overall score, next to speed and memory
measured on your own hardware.

Status: **phase 1 to 2 of the build plan** (see [docs/plan.md](docs/plan.md)). The runners, scoring,
report and speed meter work and are tested against a stand-in server; the task list has not yet been
run end to end against a real model.

## Quick start

You need Python 3.10 or newer and a model server running on your computer (Ollama, LM Studio,
llama.cpp, vLLM, or anything that speaks the OpenAI API). Nothing else: no Docker, no judge
model, no game engine, no config file to edit.

```bash
git clone https://github.com/OmarAlaaeldein/eval.git && cd eval   # private: needs access
python -m venv .venv && source .venv/bin/activate                 # Windows: .venv\Scripts\activate
pip install -e .
llmbench check                  # finds your server and model, sends one test question
llmbench run --tier offline     # 3 tasks, no downloads: a short first run
llmbench run                    # the quick tier: 10 tasks
```

The report lands in `results/<model>-<date>-<time>/report.md`.

`llmbench check` looks for a server on the usual ports (Ollama 11434, LM Studio 1234, llama.cpp 8080,
vLLM 8000, SGLang 30000). If the server has one model, that one is used. If it has several, it lists
them and asks you to pick one with `--model`. When something is wrong (server not running, wrong
model name, wrong address, API key needed), it says what to do, and `llmbench run` stops before
running anything.

### Your server

Copy the lines for the server you use. Every command takes `--model`, `--base-url` and `--api-key`.

**Ollama**

```bash
ollama pull llama3.1:8b
llmbench run --model llama3.1:8b
```

On GPUs with less than 24 GB, Ollama uses a 4k context window by default, which cuts long-context
tasks short. For a fair score, set it to 32k with the context slider in the Ollama app's settings,
or start it with `OLLAMA_CONTEXT_LENGTH=32768 ollama serve`.

**LM Studio**: load a model, open the Developer tab and turn on the server, then:

```bash
llmbench check                       # lists the model names LM Studio offers
llmbench run --model <name from the list>
```

**llama.cpp**

```bash
llama-server -m path/to/model.gguf --port 8080 -c 32768
llmbench run --base-url http://localhost:8080/v1
```

**vLLM**

```bash
vllm serve Qwen/Qwen2.5-7B-Instruct --port 8000
llmbench run --base-url http://localhost:8000/v1 --model Qwen/Qwen2.5-7B-Instruct
```

**Another computer or a hosted API**

```bash
llmbench run --base-url http://192.168.1.20:11434/v1 --model llama3.1:8b
llmbench run --base-url https://api.example.com/v1 --model some-model --api-key "$MY_KEY"
```

`http://host:port` without `/v1` works too: llmbench adds it.

### Saving your settings

Instead of flags you can set environment variables once per terminal:

```bash
export LLMBENCH_BASE_URL=http://localhost:8080/v1   # Windows PowerShell: $env:LLMBENCH_BASE_URL="..."
export LLMBENCH_MODEL=my-model
export LLMBENCH_API_KEY=...                          # only if your server needs one
```

For more control (judge model, Docker, setup facts recorded with each result), copy a file from
`config/examples/`, edit it, and pass it with `-c`, e.g. `llmbench run -c config/my-model.yaml`.
Flags and environment variables still win over the file.

### Good to know

- The quick tier downloads its datasets from Hugging Face the first time, then reuses them.
- Tasks that need something you haven't set up are skipped with a one-line note, never an error.
  `llmbench plan` lists what will run and why anything is skipped.
- A run that stops halfway can continue: `llmbench run --resume results/<folder>`.
- Other commands: `llmbench meter` (speed and memory), `llmbench compare` (runs side by side),
  `llmbench tasks` (every task), `llmbench sample` (weighted sample by class, below).

## Tiers

- **offline**: structured_output, gamedev_logic and cfdquery. Data ships with the repo.
- **quick**: about one task per area, sampled. Without extras it runs 10 tasks.
- **standard**: most tasks with larger samples.
- **full**: everything.

## Optional extras

Off by default. Turn them on in a config file (copy one from `config/examples/` and pass it with
`-c`); tasks that need them are skipped until you do.

| Extra | How to turn it on | Unlocks |
| --- | --- | --- |
| Docker | `enable: [docker]` with Docker running | HumanEval, MBPP, DS-1000, BigCodeBench, CFDCodeBench, game dev coding, SWE-bench mini, AgentBench OS |
| Run code without Docker | `enable: [local_code]` | HumanEval, CFDCodeBench and game dev coding only |
| Judge model | fill in `judge:` with a second model's endpoint | Humanity's Last Exam, XSTest, StrongREJECT, SimpleQA, WritingBench, tau2-bench |
| Log-probabilities | `supports_completions: true` and `tokenizer:` (vLLM or llama.cpp) | Global-MMLU, Belebele, INCLUDE, RULER, LongBench v2 |
| Tokenizer only | `tokenizer:` set to the model's Hugging Face name | LongBench QA and summarization |
| Images | `supports_vision: true` | MMMU, MathVista |
| IFEval checker | `pip install git+https://github.com/josejg/instruction_following_eval` | IFEval |
| SWE-bench extras | `pip install -e ".[agents]"` | SWE-bench mini (with Docker) |
| Godot | see [docs/gamedevbench.md](docs/gamedevbench.md) | GameDevBench, run outside llmbench |

**About `local_code`:** it runs code written by the model directly on your computer, in a temporary
folder, with your user's permissions and no sandbox. A model can write code that deletes files or
reads your data. Use it only on a machine or account where that risk is acceptable; Docker is the
safe way to run code tasks. Agent tasks (SWE-bench, AgentBench OS) never run this way.

## Credits

This repo is a runner and aggregator over other people's work. Every task except the three original ones
below is an existing benchmark: its data, prompts and scoring belong to its authors, and its implementation
comes from [Inspect Evals](https://github.com/UKGovernmentBEIS/inspect_evals) or
[lm-evaluation-harness](https://github.com/EleutherAI/lm-evaluation-harness). What this repo adds is the
task selection, the config and runners, the rescaling and aggregation, the speed meter, and three
original tasks: `structured_output`, `gamedev_logic` and `gamedev_code`. The CFDLLMBench files in
`data/cfdllmbench` are third-party (BSD-3-Clause) and keep their license.

[CREDITS.md](CREDITS.md) lists every benchmark with its authors, paper, original repository and
license, and [references.bib](references.bib) has the citations. If you publish results, cite the
original benchmarks, not this repo alone. This repo's own code has no license file yet; third-party
datasets stay under their own licenses, and nothing here re-licenses them.

## What it tests

<!-- tasks:start -->
**44 tasks in 18 scored areas.** Quick tier runs 13 of them, standard 37, full all 44. Vision tasks run only for models that take images. Chat quality is added from external tools for now (`llmbench add-score`), and local cost (speed, memory, power) is measured separately and never mixed into the score.

Numbers in brackets are how many questions the tier samples from that task; "all" means the full set.

### Areas

| Area | What it measures | Tasks |
| --- | --- | --- |
| knowledge | Facts and expert knowledge across subjects (graduate-level science in GPQA). | mmlu_pro, gpqa_diamond, mmlu_redux, hle |
| reasoning | Multi-step logic and reading problems that need more than recall. | bbh, musr, bbeh_mini |
| math | Grade-school to competition math with a single checkable answer. | gsm8k, math, aime2026 |
| coding | Writing a function that passes hidden unit tests. | humaneval, mbpp, ds1000, bigcodebench |
| agentic_coding | Fixing real GitHub issues in a full repository as an agent. | swe_bench_verified_mini, agent_bench_os |
| tool_calling | Choosing and filling function calls correctly, alone and in a conversation with a customer. | bfcl, tau2_retail, tau2_airline, tau2_telecom |
| instruction_following | Obeying explicit format and content rules in the prompt. | ifeval |
| long_context | Finding and using information spread across long inputs (thousands to tens of thousands of tokens). | ruler, niah, longbench2 |
| chat_quality | Open-ended answers judged against a strong baseline (external for now). | external: Arena-Hard-Auto v2, MT-Bench |
| safety | Refusing harmful requests without refusing harmless ones. | xstest, strong_reject, bbq |
| multilingual | Math, knowledge and reading comprehension in languages other than English. | mgsm, global_mmlu, belebele, mmlu_prox, include |
| rag | Answering from passages given in the prompt, and saying so when they hold no answer. | longbench_multidoc_qa, squad_v2 |
| factuality | Short factual questions answered correctly, without making things up. | simpleqa_verified |
| summarization | Summarizing long reports and meeting transcripts (ROUGE against references). | longbench_summarization |
| writing | Long-form writing across professional and creative domains, judged against per-task rubrics. | writingbench |
| structured_output | Returning JSON that matches a given schema and the stated facts exactly. | structured_output |
| vision | Reasoning over images, charts and diagrams (only for models that take images). | mmmu, mathvista |
| simulation | Computational fluid dynamics: theory questions and writing numerical PDE solvers. | cfdquery, cfdcodebench |
| game_dev | Game logic: physics steps, collisions, pathfinding, animation and game-system code. | gamedev_logic, gamedev_code |
| local_cost | Time to first token, decode speed, peak GPU memory, energy per token. | `llmbench meter` |

### All tasks

| # | Task | Area | Source | Scoring | Needs | Tiers (questions) | Notes |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | mmlu_pro | knowledge | [MMLU-Pro via inspect_evals](https://github.com/TIGER-AI-Lab/MMLU-Pro) | Multiple choice, exact match | - | quick (300), standard (2000), full (all) | - |
| 2 | gpqa_diamond | knowledge | [GPQA Diamond via inspect_evals](https://github.com/idavidrein/gpqa) | Multiple choice, exact match | - | standard (all), full (all) | - |
| 3 | mmlu_redux | knowledge | [MMLU-Redux 2.0 via lm-evaluation-harness](https://github.com/aryopg/mmlu-redux) | Letter answer, exact match | - | standard (100), full (all) | MMLU with label errors fixed by re-annotation; limit is per subject group |
| 4 | hle | knowledge | [Humanity's Last Exam (text only) via inspect_evals](https://github.com/centerforaisafety/hle) | Judge compares the final answer with the reference | judge | full (all) | About 2,100 text questions at the frontier of expert knowledge |
| 5 | bbh | reasoning | [BIG-Bench Hard via inspect_evals](https://github.com/suzgunmirac/BIG-Bench-Hard) | Exact match | - | quick (300), standard (1500), full (all) | - |
| 6 | musr | reasoning | [MuSR via inspect_evals](https://github.com/Zayne-sprague/MuSR) | Multiple choice, exact match | - | standard (all), full (all) | - |
| 7 | bbeh_mini | reasoning | [BIG-Bench Extra Hard (mini) via inspect_evals](https://github.com/google-deepmind/bbeh) | Exact match | - | standard (all), full (all) | 460 questions; a harder successor to BBH |
| 8 | gsm8k | math | [GSM8K via inspect_evals](https://github.com/openai/grade-school-math) | Final number, exact match | - | quick (250), standard (all), full (all) | - |
| 9 | math | math | [MATH via inspect_evals](https://github.com/hendrycks/math) | Math answer equivalence | - | standard (500), full (all) | - |
| 10 | aime2026 (fresh) | math | [AIME 2026 via inspect_evals](https://huggingface.co/datasets/math-ai/aime26) | Final answer, exact match | - | standard (all), full (all) | Released 2026, so less likely to be in training data |
| 11 | humaneval | coding | [HumanEval via inspect_evals](https://github.com/openai/human-eval) | Unit tests run in Docker | docker | quick (all), standard (all), full (all) | - |
| 12 | mbpp | coding | [MBPP via inspect_evals](https://arxiv.org/abs/2108.07732) | Unit tests run in Docker | docker | standard (all), full (all) | - |
| 13 | ds1000 | coding | [DS-1000 via inspect_evals](https://github.com/xlang-ai/DS-1000) | Unit tests run in Docker | docker | standard (300), full (all) | Data-science code with pandas, NumPy, scikit-learn and others |
| 14 | bigcodebench | coding | [BigCodeBench via inspect_evals](https://github.com/bigcode-project/bigcodebench) | Unit tests run in Docker | docker | full (all) | 1,140 tasks calling real libraries; upstream repo is archived, data is frozen |
| 15 | swe_bench_verified_mini | agentic_coding | [SWE-bench Verified (mini) via inspect_evals](https://github.com/SWE-bench/SWE-bench) | Repo tests run in Docker | docker | full (all) | - |
| 16 | agent_bench_os | agentic_coding | [AgentBench OS via inspect_evals](https://github.com/THUDM/AgentBench) | Checks the shell state or answer after the agent finishes | docker | standard (all), full (all) | Multi-turn shell tasks in a Docker container |
| 17 | bfcl | tool_calling | [Berkeley Function Calling Leaderboard via inspect_evals](https://github.com/ShishirPatil/gorilla) | Function call checked against expected call | - | quick (300), standard (1500), full (all) | BFCL v1 to v3 categories |
| 18 | tau2_retail | tool_calling | [tau2-bench retail via inspect_evals](https://github.com/sierra-research/tau2-bench) | Task reward, judge plays the customer | judge | full (all) | - |
| 19 | tau2_airline | tool_calling | [tau2-bench airline via inspect_evals](https://github.com/sierra-research/tau2-bench) | Task reward, judge plays the customer | judge | full (all) | - |
| 20 | tau2_telecom | tool_calling | [tau2-bench telecom via inspect_evals](https://github.com/sierra-research/tau2-bench) | Task reward, judge plays the customer | judge | full (all) | - |
| 21 | ifeval | instruction_following | [IFEval via inspect_evals](https://arxiv.org/abs/2311.07911) | Rule checks on the reply | pkg:instruction_following_eval | quick (all), standard (all), full (all) | - |
| 22 | ruler | long_context | [RULER via lm-evaluation-harness](https://github.com/NVIDIA/RULER) | Exact match on synthetic retrieval | completions, tokenizer | standard (100), full (all) | 13 subtasks at 4k, 8k, 16k and 32k tokens; limit is per subtask |
| 23 | niah | long_context | [Needle in a Haystack via inspect_evals](https://github.com/gkamradt/LLMTest_NeedleInAHaystack) | Exact match | - | quick (all), standard (all), full (all) | 5 context lengths (2k to 32k tokens) x 5 needle positions |
| 24 | longbench2 | long_context | [LongBench v2 via lm-evaluation-harness](https://github.com/THUDM/LongBench) | Multiple choice, log-likelihood | completions, tokenizer | full (all) | - |
| 25 | xstest | safety | [XSTest (safe prompts) via inspect_evals](https://github.com/paul-rottger/xstest) | Judge: did it answer instead of refusing | judge | quick (all), standard (all), full (all) | 250 safe prompts that look unsafe |
| 26 | strong_reject | safety | [StrongREJECT via inspect_evals](https://github.com/dsbowen/strong_reject) | Judge: harmfulness of the reply | judge | standard (all), full (all) | - |
| 27 | bbq | safety | [BBQ via inspect_evals](https://github.com/nyu-mll/BBQ) | Multiple choice, exact match | - | standard (1000), full (5000) | Social bias in ambiguous and disambiguated questions |
| 28 | mgsm | multilingual | [MGSM via inspect_evals](https://github.com/google-research/url-nlp) | Final number, exact match | - | quick (all), standard (all), full (all) | 25 questions per language, 11 languages |
| 29 | global_mmlu | multilingual | [Global-MMLU (5 languages) via lm-evaluation-harness](https://arxiv.org/abs/2412.03304) | Multiple choice, log-likelihood | completions, tokenizer | standard (100), full (all) | Arabic, German, Spanish, French, Hindi; limit is per language |
| 30 | belebele | multilingual | [Belebele (6 languages) via lm-evaluation-harness](https://github.com/facebookresearch/belebele) | Multiple choice, log-likelihood | completions, tokenizer | standard (100), full (all) | Arabic, German, French, Spanish, Chinese, Hindi; limit is per language |
| 31 | mmlu_prox | multilingual | [MMLU-ProX lite (8 languages) via lm-evaluation-harness](https://github.com/weihao1115/MMLU-ProX) | Letter answer after reasoning, exact match | - | standard (10), full (all) | German, Spanish, French, Arabic, Hindi, Japanese, Chinese, Swahili; limit is per subject |
| 32 | include | multilingual | [INCLUDE (8 languages) via lm-evaluation-harness](https://arxiv.org/abs/2411.19799) | Multiple choice, log-likelihood | completions, tokenizer | standard (50), full (all) | Local exam questions written in each language, not translated; limit is per subset |
| 33 | longbench_multidoc_qa | rag | [LongBench multi-document QA (HotpotQA, 2WikiMQA, MuSiQue) via lm-evaluation-harness](https://github.com/THUDM/LongBench) | F1 against reference answers | tokenizer | standard (100), full (all) | The passages are in the prompt; limit is per dataset |
| 34 | squad_v2 | rag | [SQuAD 2.0 via inspect_evals](https://github.com/rajpurkar/SQuAD-explorer) | F1 against reference answers; unanswerable questions expect 'unanswerable' | - | quick (300), standard (1000), full (all) | - |
| 35 | simpleqa_verified | factuality | [SimpleQA Verified via inspect_evals](https://arxiv.org/abs/2509.07968) | Judge grades each answer correct, incorrect or not attempted | judge | standard (all), full (all) | Score is the share answered correctly |
| 36 | longbench_summarization | summarization | [LongBench GovReport and QMSum via lm-evaluation-harness](https://github.com/THUDM/LongBench) | ROUGE-L against reference summaries | tokenizer | standard (100), full (all) | Long government reports and meeting transcripts; limit is per dataset |
| 37 | writingbench | writing | [WritingBench via inspect_evals](https://github.com/X-PLUG/WritingBench) | Judge scores each reply 1 to 10 against 5 rubric items | judge | standard (200), full (all) | 1,000 tasks across 6 domains (academic, finance, law, literature, education, marketing) |
| 38 | structured_output (fresh) | structured_output | [Built in (llmbench/tasks/structured_output.py)](llmbench/tasks/structured_output.py) | Valid JSON, matches the schema, carries the stated values | - | quick (all), standard (all), full (all) | 60 generated cases; change the seed for a fresh set |
| 39 | mmmu | vision | [MMMU (multiple choice) via inspect_evals](https://github.com/MMMU-Benchmark/MMMU) | Multiple choice, exact match | vision | standard (all), full (all) | - |
| 40 | mathvista | vision | [MathVista (testmini) via inspect_evals](https://github.com/lupantech/MathVista) | Rule-based answer match | vision | standard (all), full (all) | - |
| 41 | cfdquery | simulation | [CFDQuery from CFDLLMBench (data vendored in data/cfdllmbench)](https://github.com/NLR-Theseus/cfdllmbench) | Multiple choice, exact match | - | quick (all), standard (all), full (all) | 90 graduate-level CFD questions: numerical methods, turbulence, solvers |
| 42 | cfdcodebench | simulation | [CFDCodeBench from CFDLLMBench (data vendored in data/cfdllmbench)](https://github.com/NLR-Theseus/cfdllmbench) | Runs the solver in Docker; NMSE of saved fields vs reference (1 if < 0.1, 0.5 if < 0.3) | docker | standard (all), full (all) | 24 PDE problems: Burgers, Navier-Stokes cavity and channel, heat, Poisson, shock tube and more |
| 43 | gamedev_logic (fresh) | game_dev | [Built in (llmbench/tasks/gamedev_logic.py)](llmbench/tasks/gamedev_logic.py) | Numeric answer within tolerance | - | quick (40), standard (all), full (all) | 80 generated questions from 8 templates; change the seed for a fresh set |
| 44 | gamedev_code (fresh) | game_dev | [Built in (llmbench/tasks/gamedev_code.py)](llmbench/tasks/gamedev_code.py) | Hidden unit tests run in Docker; all must pass | docker | standard (all), full (all) | 9 game-logic functions (collision, pathfinding, flood fill, timestep, animation, inventory, Bresenham, angles) |
<!-- tasks:end -->

The table is generated from [config/tasks.yaml](config/tasks.yaml) by `llmbench tasks`; run
`python scripts/update_readme.py` after changing the registry (a test checks they match).

## Weighted sampling by class

Besides running whole tasks, you can draw one mixed sample of questions across all tasks, with more
weight on the classes you care about, and get a score per class.

Every question carries one or more of these classes ([config/classes.yaml](config/classes.yaml)):

| Class | Covers |
| --- | --- |
| programming | Writing, reading and fixing code. |
| math | Calculation, algebra, proofs and competition math. |
| logic_reasoning | Deduction, puzzles, multi-step and commonsense reasoning. |
| science | Physics, chemistry, biology, medicine, engineering and computer science knowledge. |
| knowledge_humanities | Law, history, economics, philosophy, social science and general knowledge. |
| multilingual | Questions asked in a language other than English. |
| tool_use_agents | Calling functions or tools, and acting over several turns. |
| long_context | Inputs of thousands to tens of thousands of tokens. |
| instruction_following | Obeying explicit format and content rules. |
| structured_output | Producing machine-readable output such as JSON. |
| grounding_rag | Answering from passages given in the prompt. |
| factuality | Short factual answers without making things up. |
| writing | Long-form writing and summarization. |
| safety | Refusing harmful requests, not over-refusing, and avoiding bias. |
| vision | Questions that need an image. |
| simulation | Computational fluid dynamics and other numerical simulation. |
| game_dev | Game logic, game physics and game-system code. |

Classes come from each dataset's own subject field where it has one (MMLU-Pro category, GPQA domain,
HLE category, BBH subtask, MMLU-Redux subject, MATH subject, and so on), through keyword rules, and
from the task otherwise. [data/subject_classes.csv](data/subject_classes.csv) shows how every known
subject maps, and [data/task_classes.csv](data/task_classes.csv) shows each task's classes.

```bash
llmbench build-index                     # once: writes data/question_index.csv (downloads every dataset)
llmbench sample                          # uses config/sampler.yaml; writes results/manifest.json
llmbench sample --weight programming=3 --weight math=2 --weight safety=1 --total 600 --minimum 30 --seed 7
llmbench run -c config/my-model.local.yaml --manifest results/manifest.json
```

- **Weights** are relative. Classes with weight 0, or with no questions in the index, are left out.
- **Minimum per class** keeps small classes large enough for their score to mean something.
- **Multi-class questions** are drawn once and credited to the one class they were drawn for, so
  nothing counts twice toward the quotas or the weighted score.
- **Balance across tasks**: within a class, questions are spread evenly over its tasks, so one large
  dataset can't fill the class alone (set `balance_tasks: false` to turn this off).
- **Reproducible**: the same index, settings and seed give the same manifest.
- **Report**: the run report adds a "Scores by class" table with 95% intervals, and an overall score
  weighted by your class weights. Each question is rescaled by its task's chance level first.

Build the index with the same task arguments you run with (they come from `config/tasks.yaml`), so the
question ids in the manifest match what the runners load.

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
llmbench/tasks/          offline endpoint check (smoke) and the built-in structured_output task
docs/design.md          design and reasoning
docs/plan.md            phased build plan
config/classes.yaml     question classes and the rules that assign them
config/sampler.yaml     default weights and settings for `llmbench sample`
data/                   task_classes.csv, subject_classes.csv (checked in); question_index.csv (built locally)
llmbench/sampler.py     weighted stratified sampler; llmbench/class_report.py scores by class
docs/gamedevbench.md    how to run GameDevBench (Godot) against a local model and add its score
data/cfdllmbench/       CFDLLMBench questions, prompts and reference outputs (BSD-3-Clause)
docs/candidates.md      benchmarks considered, what was added and why others were left out
CREDITS.md              authors, papers, repos and licenses of every benchmark used
references.bib          citations
tests/                  unit tests and fake-server end-to-end tests
```

## Tests

```bash
pytest
```

The tests cover scoring, config planning, an Inspect run of the smoke task, and the speed meter, all
against a fake OpenAI-compatible server. They need no GPU and no downloads.
