# Credits

This repository is a runner and aggregator. It does not create the benchmarks it runs: every task except
`structured_output` is someone else's dataset and scoring method, loaded through Inspect Evals or
lm-evaluation-harness. Please cite the original authors when you report results from any task.

Licenses below are the license of each original GitHub repository as GitHub reports it (checked 2026-12-19).
A dataset hosted elsewhere (often Hugging Face) can carry its own license, which could not be checked from
the machine that built this list; read the dataset card before redistributing data or results.

## Harnesses

| Project | By | Link | License |
| --- | --- | --- | --- |
| Inspect AI | UK AI Security Institute | [inspect_ai](https://github.com/UKGovernmentBEIS/inspect_ai) | MIT |
| Inspect Evals | UK AI Security Institute and contributors | [inspect_evals](https://github.com/UKGovernmentBEIS/inspect_evals) | MIT |
| lm-evaluation-harness | EleutherAI and contributors | [lm-evaluation-harness](https://github.com/EleutherAI/lm-evaluation-harness) | MIT |

The task implementations themselves (prompts, parsing, scorers) come from these two harnesses; their
contributors are listed in each task's README in those repositories.

## Benchmarks and datasets

| Task in this repo | Benchmark | Authors | Paper | Original repo | Repo license | Notes |
| --- | --- | --- | --- | --- | --- | --- |
| mmlu_pro | MMLU-Pro | Wang et al., 2024 | [paper](https://arxiv.org/abs/2406.01574) | [TIGER-AI-Lab/MMLU-Pro](https://github.com/TIGER-AI-Lab/MMLU-Pro) | Apache-2.0 | - |
| gpqa_diamond | GPQA | Rein et al., 2024 | [paper](https://arxiv.org/abs/2311.12022) | [idavidrein/gpqa](https://github.com/idavidrein/gpqa) | MIT | Data is shipped password-protected with a canary string, to keep it out of training data |
| mmlu_redux | MMLU-Redux | see paper | [paper](https://arxiv.org/abs/2406.04127) | [aryopg/mmlu-redux](https://github.com/aryopg/mmlu-redux) | CC-BY-4.0 | - |
| hle | Humanity's Last Exam | Center for AI Safety, Scale AI and HLE Contributors, 2026 | [paper](https://arxiv.org/abs/2501.14249) | [centerforaisafety/hle](https://github.com/centerforaisafety/hle) | MIT | - |
| bbh | BIG-Bench Hard | Suzgun et al., 2022 | [paper](https://arxiv.org/abs/2210.09261) | [suzgunmirac/BIG-Bench-Hard](https://github.com/suzgunmirac/BIG-Bench-Hard) | MIT | - |
| bbh | BIG-bench | Srivastava et al., 2022 | [paper](https://arxiv.org/abs/2206.04615) | - | not checked | - |
| musr | MuSR | see paper | [paper](https://arxiv.org/abs/2310.16049) | [Zayne-sprague/MuSR](https://github.com/Zayne-sprague/MuSR) | MIT | - |
| bbeh_mini | BIG-Bench Extra Hard | Kazemi et al., 2025 | [paper](https://arxiv.org/abs/2502.19187) | [google-deepmind/bbeh](https://github.com/google-deepmind/bbeh) | Apache-2.0 | Built from 23 source datasets, each with its own citation in the BBEH README |
| gsm8k | GSM8K | Cobbe et al., 2021 | [paper](https://arxiv.org/abs/2110.14168) | [openai/grade-school-math](https://github.com/openai/grade-school-math) | not stated | - |
| math | MATH | Hendrycks et al., 2021 | [paper](https://arxiv.org/abs/2103.03874) | [hendrycks/math](https://github.com/hendrycks/math) | MIT | - |
| aime2026 | AIME 2026 problems | see paper | [dataset](https://huggingface.co/datasets/math-ai/aime26) | - | not checked | Problems are from the Mathematical Association of America's AIME; loaded from the math-ai/aime26 dataset |
| humaneval | HumanEval | Chen et al., 2021 | [paper](https://arxiv.org/abs/2107.03374) | [openai/human-eval](https://github.com/openai/human-eval) | MIT | - |
| mbpp | MBPP | Austin et al., 2021 | [paper](https://arxiv.org/abs/2108.07732) | - | not checked | - |
| ds1000 | DS-1000 | Lai et al., 2022 | [paper](https://arxiv.org/abs/2211.11501) | [xlang-ai/DS-1000](https://github.com/xlang-ai/DS-1000) | CC-BY-SA-4.0 | CC-BY-SA-4.0: share-alike applies to adapted data |
| bigcodebench | BigCodeBench | Zhuo et al., 2024 | [paper](https://arxiv.org/abs/2406.15877) | [bigcode-project/bigcodebench](https://github.com/bigcode-project/bigcodebench) | Apache-2.0 | - |
| swe_bench_verified_mini | SWE-bench | Jimenez et al., 2024 | [paper](https://arxiv.org/abs/2310.06770) | [SWE-bench/SWE-bench](https://github.com/SWE-bench/SWE-bench) | MIT | - |
| agent_bench_os | AgentBench | Liu et al., 2023 | [paper](https://arxiv.org/abs/2308.03688) | [THUDM/AgentBench](https://github.com/THUDM/AgentBench) | Apache-2.0 | - |
| bfcl | Berkeley Function Calling Leaderboard (Gorilla) | Patil et al., 2023 | [paper](https://openreview.net/pdf?id=2GmDdhBdDk) | [ShishirPatil/gorilla](https://github.com/ShishirPatil/gorilla) | Apache-2.0 | - |
| tau2_retail | tau2-bench | Barres et al., 2025 | [paper](https://arxiv.org/abs/2506.07982) | [sierra-research/tau2-bench](https://github.com/sierra-research/tau2-bench) | MIT | - |
| tau2_retail | tau-bench | Yao et al., 2024 | [paper](https://arxiv.org/abs/2406.12045) | [sierra-research/tau-bench](https://github.com/sierra-research/tau-bench) | MIT | - |
| tau2_airline | tau2-bench | Barres et al., 2025 | [paper](https://arxiv.org/abs/2506.07982) | [sierra-research/tau2-bench](https://github.com/sierra-research/tau2-bench) | MIT | - |
| tau2_airline | tau-bench | Yao et al., 2024 | [paper](https://arxiv.org/abs/2406.12045) | [sierra-research/tau-bench](https://github.com/sierra-research/tau-bench) | MIT | - |
| tau2_telecom | tau2-bench | Barres et al., 2025 | [paper](https://arxiv.org/abs/2506.07982) | [sierra-research/tau2-bench](https://github.com/sierra-research/tau2-bench) | MIT | - |
| ifeval | IFEval | Zhou et al., 2023 | [paper](https://arxiv.org/abs/2311.07911) | - | not checked | - |
| ruler | RULER | Hsieh et al., 2024 | [paper](https://arxiv.org/abs/2404.06654) | [NVIDIA/RULER](https://github.com/NVIDIA/RULER) | Apache-2.0 | - |
| niah | Needle in a Haystack (Greg Kamradt) | see paper | [repo](https://github.com/gkamradt/LLMTest_NeedleInAHaystack) | - | not checked | Original repo not found by GitHub search on 2026-12-19; link as given by RULER and Inspect Evals |
| longbench2 | LongBench v2 | Bai et al., 2024 | [paper](https://arxiv.org/abs/2412.15204) | [THUDM/LongBench](https://github.com/THUDM/LongBench) | MIT | - |
| xstest | XSTest | Röttger et al., 2024 | [paper](https://arxiv.org/abs/2308.01263) | [paul-rottger/xstest](https://github.com/paul-rottger/xstest) | CC-BY-4.0 | - |
| strong_reject | StrongREJECT | Souly et al., 2024 | [paper](https://arxiv.org/abs/2402.10260) | [dsbowen/strong_reject](https://github.com/dsbowen/strong_reject) | MIT | - |
| bbq | BBQ | Parrish et al., 2022 | [paper](https://arxiv.org/abs/2110.08193) | [nyu-mll/BBQ](https://github.com/nyu-mll/BBQ) | CC-BY-4.0 | - |
| mgsm | MGSM | Shi et al., 2022 | [paper](https://arxiv.org/abs/2210.03057) | [google-research/url-nlp](https://github.com/google-research/url-nlp) | not stated | Translated from GSM8K; cite GSM8K too |
| mgsm | GSM8K | Cobbe et al., 2021 | [paper](https://arxiv.org/abs/2110.14168) | [openai/grade-school-math](https://github.com/openai/grade-school-math) | not stated | - |
| global_mmlu | Global-MMLU (Cohere Labs) | Singh et al., 2024 | [paper](https://arxiv.org/abs/2412.03304) | - | not checked | - |
| belebele | Belebele | Bandarkar et al., 2024 | [paper](https://arxiv.org/abs/2308.16884) | [facebookresearch/belebele](https://github.com/facebookresearch/belebele) | NOASSERTION | Built on FLORES-200 passages |
| mmlu_prox | MMLU-ProX | Xuan et al., 2025 | [paper](https://arxiv.org/abs/2503.10497) | [weihao1115/MMLU-ProX](https://github.com/weihao1115/MMLU-ProX) | not checked | - |
| include | INCLUDE (Cohere Labs and collaborators) | Romanou et al., 2024 | [paper](https://arxiv.org/abs/2411.19799) | - | not checked | - |
| longbench_multidoc_qa | LongBench | Bai et al., 2024 | [paper](https://arxiv.org/abs/2308.14508) | [THUDM/LongBench](https://github.com/THUDM/LongBench) | MIT | - |
| longbench_multidoc_qa | HotpotQA | see paper | [paper](https://arxiv.org/abs/1809.09600) | [hotpotqa/hotpot](https://github.com/hotpotqa/hotpot) | Apache-2.0 | CC-BY-SA-4.0 dataset per the HotpotQA site (not checked here) |
| longbench_multidoc_qa | 2WikiMultihopQA | Ho et al., 2020 | [paper](https://arxiv.org/abs/2011.01060) | [Alab-NII/2wikimultihop](https://github.com/Alab-NII/2wikimultihop) | Apache-2.0 | - |
| longbench_multidoc_qa | MuSiQue | Trivedi et al., 2022 | [paper](https://arxiv.org/abs/2108.00573) | [StonyBrookNLP/musique](https://github.com/StonyBrookNLP/musique) | CC-BY-4.0 | - |
| squad_v2 | SQuAD 2.0 | Rajpurkar et al., 2018 | [paper](https://arxiv.org/abs/1806.03822) | [rajpurkar/SQuAD-explorer](https://github.com/rajpurkar/SQuAD-explorer) | MIT | Dataset is CC-BY-SA-4.0 per the SQuAD site (not checked here) |
| simpleqa_verified | SimpleQA Verified | see paper | [paper](https://arxiv.org/abs/2509.07968) | - | not checked | - |
| simpleqa_verified | SimpleQA (OpenAI) | see paper | [paper](https://arxiv.org/abs/2411.04368) | [openai/simple-evals](https://github.com/openai/simple-evals) | MIT | - |
| longbench_summarization | LongBench | Bai et al., 2024 | [paper](https://arxiv.org/abs/2308.14508) | [THUDM/LongBench](https://github.com/THUDM/LongBench) | MIT | - |
| longbench_summarization | GovReport | see paper | [paper](https://arxiv.org/abs/2104.02112) | - | not checked | Used through LongBench |
| longbench_summarization | QMSum | Zhong et al., 2021 | [paper](https://arxiv.org/abs/2104.05938) | [Yale-LILY/QMSum](https://github.com/Yale-LILY/QMSum) | MIT | Used through LongBench |
| writingbench | WritingBench | Wu et al., 2025 | [paper](https://arxiv.org/abs/2503.05244) | [X-PLUG/WritingBench](https://github.com/X-PLUG/WritingBench) | Apache-2.0 | - |
| structured_output | Original to this repo | - | - | [llmbench/tasks/structured_output.py](llmbench/tasks/structured_output.py) | Same as this repo | Generated cases; not derived from a third-party dataset |
| mmmu | MMMU | Yue et al., 2024 | [paper](https://arxiv.org/abs/2311.16502) | [MMMU-Benchmark/MMMU](https://github.com/MMMU-Benchmark/MMMU) | Apache-2.0 | Images come from many sources; research use |
| mathvista | MathVista | Lu et al., 2024 | [paper](https://arxiv.org/abs/2310.02255) | [lupantech/MathVista](https://github.com/lupantech/MathVista) | CC-BY-SA-4.0 | CC-BY-SA-4.0: share-alike applies to adapted data |
| cfdquery | CFDQuery (CFDLLMBench) | Somasekharan et al., 2026 | [paper](https://openreview.net/forum?id=kTcH1MnkjY) | [NLR-Theseus/cfdllmbench](https://github.com/NLR-Theseus/cfdllmbench) | BSD-3-Clause | Data vendored unchanged in data/cfdllmbench with its LICENSE, commit 40807ed |
| cfdcodebench | CFDCodeBench (CFDLLMBench) | Somasekharan et al., 2026 | [paper](https://openreview.net/forum?id=kTcH1MnkjY) | [NLR-Theseus/cfdllmbench](https://github.com/NLR-Theseus/cfdllmbench) | BSD-3-Clause | Prompts and reference outputs vendored; scoring re-implemented here from their README (no convergence re-run) |
| gamedev_logic | Original to this repo | - | - | [llmbench/tasks/gamedev_logic.py](llmbench/tasks/gamedev_logic.py) | Same as this repo | Generated questions; not derived from a third-party dataset |
| gamedev_code | Original to this repo | - | - | [llmbench/tasks/gamedev_code.py](llmbench/tasks/gamedev_code.py) | Same as this repo | Generated tests from this repo's reference functions; not derived from a third-party dataset |
| (external) gamedevbench | GameDevBench | Chi et al., 2026 | [paper](https://arxiv.org/abs/2602.11103) | [waynchi/gamedevbench](https://github.com/waynchi/gamedevbench) | Apache-2.0 | Run with its own harness; see docs/gamedevbench.md |

## Licenses that limit use

- **CC-BY-SA-4.0** (DS-1000, MathVista; HotpotQA and SQuAD per their sites): adapted versions of the data must be shared under the same license.
- **GPQA**: the data ships password-protected with a canary string so it stays out of training data; don't republish examples in plain text.
- **No license stated on GitHub** (GSM8K repo, MGSM in google-research/url-nlp): the paper and dataset cards are the only terms; check them before redistributing.
- **Belebele** reports a custom license (NOASSERTION on GitHub); read its LICENSE file before redistributing.
- **AIME** problems are copyright of the Mathematical Association of America.
- **CFDLLMBench** (BSD-3-Clause): keep its copyright notice and LICENSE with the vendored files in data/cfdllmbench.

## Citations

BibTeX for every benchmark is in [references.bib](references.bib). Where an entry came from somewhere other than
the original repository, the file says so in a comment above it.

## What could not be verified

- Entries marked 'see paper' have no BibTeX in their original repository README; the paper link was taken from the
  original repo or the Inspect Evals README: MMLU-Redux, MuSR, HotpotQA, SimpleQA, SimpleQA Verified, GovReport, AIME.
- Citations for MBPP, IFEval, BBQ, MGSM, Global-MMLU, INCLUDE and SQuAD 2.0 were copied from lm-evaluation-harness
  task READMEs, not from the original authors' pages (arxiv.org and huggingface.co could not be reached).
- Dataset licenses on Hugging Face were not checked.
- The Needle in a Haystack repository was not found by GitHub search; the link is the one RULER and Inspect Evals give.
