# Tasks and areas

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
| 38 | structured_output (fresh) | structured_output | [Built in (llmbench/tasks/structured_output.py)](../llmbench/tasks/structured_output.py) | Valid JSON, matches the schema, carries the stated values | - | quick (all), standard (all), full (all) | 60 generated cases; change the seed for a fresh set |
| 39 | mmmu | vision | [MMMU (multiple choice) via inspect_evals](https://github.com/MMMU-Benchmark/MMMU) | Multiple choice, exact match | vision | standard (all), full (all) | - |
| 40 | mathvista | vision | [MathVista (testmini) via inspect_evals](https://github.com/lupantech/MathVista) | Rule-based answer match | vision | standard (all), full (all) | - |
| 41 | cfdquery | simulation | [CFDQuery from CFDLLMBench (data vendored in data/cfdllmbench)](https://github.com/NLR-Theseus/cfdllmbench) | Multiple choice, exact match | - | quick (all), standard (all), full (all) | 90 graduate-level CFD questions: numerical methods, turbulence, solvers |
| 42 | cfdcodebench | simulation | [CFDCodeBench from CFDLLMBench (data vendored in data/cfdllmbench)](https://github.com/NLR-Theseus/cfdllmbench) | Runs the solver in Docker; NMSE of saved fields vs reference (1 if < 0.1, 0.5 if < 0.3) | docker | standard (all), full (all) | 24 PDE problems: Burgers, Navier-Stokes cavity and channel, heat, Poisson, shock tube and more |
| 43 | gamedev_logic (fresh) | game_dev | [Built in (llmbench/tasks/gamedev_logic.py)](../llmbench/tasks/gamedev_logic.py) | Numeric answer within tolerance | - | quick (40), standard (all), full (all) | 80 generated questions from 8 templates; change the seed for a fresh set |
| 44 | gamedev_code (fresh) | game_dev | [Built in (llmbench/tasks/gamedev_code.py)](../llmbench/tasks/gamedev_code.py) | Hidden unit tests run in Docker; all must pass | docker | standard (all), full (all) | 9 game-logic functions (collision, pathfinding, flood fill, timestep, animation, inventory, Bresenham, angles) |
<!-- tasks:end -->

This page is generated from [config/tasks.yaml](../config/tasks.yaml). After changing the registry, run
`python scripts/update_readme.py` (a test checks that they match). Credits for every task are in
[CREDITS.md](../CREDITS.md).
