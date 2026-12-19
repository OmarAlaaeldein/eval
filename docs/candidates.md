# Benchmarks considered (December 2026)

A second search covered five angles in parallel: knowledge, reasoning and math; coding and agents;
RAG, factuality and long context; chat, writing, summarization and structured output; multilingual,
safety and vision. Each candidate was checked for upkeep, license, real test data, scoring without a
paid judge (exact, rule, execution, or a judge that can be a local model), contamination risk, and
whether Inspect or lm-evaluation-harness already implements it.

## Added (19)

| Task | Area | Why |
| --- | --- | --- |
| mmlu_redux | knowledge | MMLU with label errors fixed; works on chat endpoints |
| hle | knowledge | Hardest expert-knowledge set; text-only split, local judge |
| bbeh_mini | reasoning | Harder successor to BBH, exact scoring |
| ds1000 | coding | Data-science code, a different skill from HumanEval |
| bigcodebench | coding | Real library use; archived repo but frozen, Apache-2.0 data |
| agent_bench_os | agentic_coding | Multi-turn shell agent tasks that 14-32B models can attempt |
| tau2_airline, tau2_telecom | tool_calling | Two more tau2 domains; the judge plays the customer |
| bbq | safety | Standard bias test, no judge |
| mmlu_prox | multilingual | Harder than Global-MMLU, 8 languages, works on chat endpoints |
| include | multilingual | Native-language exam questions, not translations |
| longbench_multidoc_qa | rag | Passages in the prompt, F1 scoring |
| squad_v2 | rag | Grounded reading with unanswerable questions |
| simpleqa_verified | factuality | Standard short-answer factuality test; local judge |
| longbench_summarization | summarization | Long reports and transcripts, ROUGE, no judge |
| writingbench | writing | 1,000 long-form tasks with per-task rubrics; local judge |
| structured_output | structured_output | Built here: generated JSON-schema cases, exact checks, new seed = fresh set |
| mmmu, mathvista | vision | Main image-reasoning sets, no judge |

## Left out, and why

| Candidate | Reason |
| --- | --- |
| LiveBench (math, reasoning, IF) | Needs the `livebench` package from git; add once installed |
| SuperGPQA, IFBench, Arena-Hard-Auto v2, MultiHop-RAG, FACTS Grounding, WMT24++ | Good, but need custom tasks over data on Hugging Face, which could not be reached to build and test them here |
| JSONSchemaBench | No license file in the repo |
| LiveCodeBench Pro, USACO, Aider polyglot | No license file |
| AbstentionBench | License not stated |
| CRUXEval, EvalPlus (lm-eval) | Run generated code on the host instead of a sandbox |
| WMDP | Measures hazardous knowledge, not safe behaviour; would penalise capable models |
| NoveltyBench | Needs torch and local reward models on a GPU |
| SciCode, GAIA, Terminal-Bench 2.0 | Too hard for most local models, need web search, or run only through Harbor |
| HMMT 2026, MathArena Apex | Too small; data on Hugging Face |
| ZebraLogic, Omni-MATH, OlympiadBench | Repo not found, no license, or overlaps MATH/AIME |
| MT-Bench, AlpacaEval 2, WildBench | Stale or built around a paid judge |
| HealthBench, coconot, SOSBench, AgentHarm, CyberSecEval | Judge-heavy and overlap existing safety tasks |
| CRAG | Non-commercial license, needs a mock API setup |
| Flores (lm-eval), WMT14/16, Okapi | Broken loader, old data, or machine-translated |
| ARC, DROP, TruthfulQA, AGIEval, XSum, CNN-DM, APPS | Saturated or heavily contaminated |
| BABILong, InfiniteBench, MRCR, HELMET | Overlap RULER/NIAH or too heavy for now |
| DocVQA, ChartQA, V*Bench, MMIU | Niche; revisit if vision grows |

## CFD simulation and game development (December 2026)

None of the first 40 tasks covered either area. A search found:

| Candidate | Verdict | Reason |
| --- | --- | --- |
| CFDQuery (CFDLLMBench) | Added | BSD-3-Clause, maintained (2026-10), 90 MC questions, exact scoring; data on GitHub so it was vendored and checked here |
| CFDCodeBench (CFDLLMBench) | Added | 24 PDE solver problems with reference outputs; scored by NMSE in a sandbox, no judge |
| FoamBench (CFDLLMBench) | Left out for now | Needs OpenFOAM plus an agent framework (Foam-Agent) to set up and run cases |
| AutoCFD | Left out | A fine-tuned model and pipeline, not a benchmark; GPL-3.0 |
| GameDevBench | External | Apache-2.0, 333 Godot tasks, but runs only through its own harness with Godot 4.4.1 and a CLI agent; documented in docs/gamedevbench.md |
| UnityBench-Mini3D | Left out | Needs the Unity editor (proprietary) |
| 3AGameFactory-GameBench | Left out | Full game-production pipeline with asset generation; data on Hugging Face, not reachable here |
| gamedev_logic, gamedev_code | Added (original) | No benchmark covers game logic without a game engine, so these were written here with automatic scoring |
