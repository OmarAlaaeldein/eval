# Build plan

Each phase ends with a check that must pass before the next starts.

## Phase 1: Plumbing (done, except the check)

- [x] Run config and task registry
- [x] Inspect runner against any OpenAI-compatible endpoint, with judge and user roles
- [x] lm-eval runner (chat and completions endpoints)
- [x] Results schema, setup recording, rescaling, bootstrap intervals, report, compare
- [x] Speed, memory and power meter
- [x] Tests against a fake server
- [ ] **Check:** one well-known open model reproduces its published MMLU-Pro and GSM8K scores within
      about 2 points

## Phase 2: Exact-scored core (configured, not yet run on a real model)

- [x] Knowledge, reasoning, math, IFEval, HumanEval and MBPP, MGSM, NIAH in the registry
- [ ] Set `chance` per BBH and MuSR subset instead of one value per task
- [ ] **Check:** two runs of the same model agree within their intervals; quick tier finishes in one sitting

## Phase 3: Tools and long context

- [x] BFCL, RULER, LongBench v2 in the registry
- [ ] tau2-bench with a local simulated customer, validated
- [ ] **Check:** tool-call scores hold when only the tool parser or chat template changes, or the
      difference is documented

## Phase 4: Agents and judged tasks

- [x] SWE-bench Verified mini, XSTest, StrongREJECT in the registry
- [ ] Terminal-Bench through Harbor
- [ ] Port Arena-Hard-Auto v2 and MT-Bench as Inspect tasks (external via `add-score` until then)
- [ ] Judge calibration set and agreement report
- [ ] **Check:** local judge agreement with an API judge is published and acceptable

## Weighted sampling (December 2026)

- [x] Question classes, subject mapping, index builder, weighted sampler, per-class report
- [ ] Build the full question index on a machine with internet access and check class counts

## Phase 5: Freshness and new areas

- [x] Second wave of tasks (December 2026): RAG, factuality, summarization, writing, structured output,
      vision, plus harder sets in existing areas. See docs/candidates.md
- [ ] Private held-out split and canary strings
- [ ] Date-filtered coding set (LiveCodeBench Pro once its license is clear)
- [ ] RAG task with citation scoring over a fixed corpus (MultiHop-RAG or FACTS Grounding, custom task)
- [ ] Translation task (WMT24++, custom task scored with chrF)
- [ ] IFBench and Arena-Hard-Auto v2 as thin wrappers over their own scorers
- [ ] Small dashboard over results/
- [ ] **Check:** fresh and static scores reported side by side
