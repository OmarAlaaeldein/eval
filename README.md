# local-llm-eval

Benchmark a model you run yourself (Ollama, LM Studio, llama.cpp, vLLM or any OpenAI-compatible
server) on <!-- counts -->**44 tasks in 18 areas**<!-- /counts -->: knowledge, reasoning, math, coding,
tool calling, long context, safety, multilingual, writing, CFD simulation, game dev and more. You get
one score per area and an overall score, where random guessing scores 0, plus speed and memory on
your own hardware.

The tasks are existing benchmarks, run through [Inspect AI](https://inspect.aisi.org.uk/) and
[lm-evaluation-harness](https://github.com/EleutherAI/lm-evaluation-harness), plus three original
ones. Status: tested against a stand-in server, not yet run end to end on a real model.

## Quick start

You need Python 3.10+ and a running model server. No Docker, judge model or config file needed.

```bash
git clone https://github.com/OmarAlaaeldein/eval.git && cd eval   # private: needs access
python -m venv .venv && source .venv/bin/activate                 # Windows: .venv\Scripts\activate
pip install -e .
llmbench check                  # finds your server and model, sends one test question
llmbench run --tier offline     # 3 tasks, nothing to download
llmbench run                    # quick tier: 10 tasks
```

The report is saved in `results/<model>-<date>-<time>/report.md`.

## Your server

`llmbench check` looks on each server's default port, and uses the server's model if it has only
one. If something is wrong, it says what to fix, and `llmbench run` stops before starting.

| Server | Start it | Then |
| --- | --- | --- |
| Ollama | `ollama pull llama3.1:8b` | `llmbench run --model llama3.1:8b` |
| LM Studio | load a model, turn on the server in the Developer tab | `llmbench run --model <name>` |
| llama.cpp | `llama-server -m model.gguf -c 32768` | `llmbench run` |
| vLLM | `vllm serve Qwen/Qwen2.5-7B-Instruct` | `llmbench run` |
| Anywhere else | | `llmbench run --base-url http://host:port/v1 --model <name> --api-key <key>` |

If a server has several models, `llmbench check` lists their names. To skip the flags, set
`LLMBENCH_BASE_URL`, `LLMBENCH_MODEL` and `LLMBENCH_API_KEY` instead.

On GPUs under 24 GB, Ollama defaults to a 4k context, which cuts long tasks short. Raise it to 32k
with the slider in Ollama's settings, or start it with `OLLAMA_CONTEXT_LENGTH=32768 ollama serve`.

## Options

- **Tiers:** `--tier offline` (3 tasks, data in the repo), `quick` (default), `standard` or `full`.
  `llmbench plan` lists what a run will include.
- **Extras:** Docker, a judge model, images and a few other things unlock more tasks. Without
  them, those tasks are skipped with a one-line note. To turn them on, copy a file from
  `config/examples/`, edit it and pass it with `-c`. See [docs/extras.md](docs/extras.md).
- **More commands:** `llmbench meter` (speed and memory), `llmbench compare` (runs side by side),
  `llmbench run --resume <folder>` (continue a stopped run), `llmbench sample` (a weighted mix of
  questions by class, see [docs/sampling.md](docs/sampling.md)).

## More

- [docs/tasks.md](docs/tasks.md): every area and task, with sources and tiers
- [docs/scoring.md](docs/scoring.md): how scores are rescaled and combined
- [docs/development.md](docs/development.md): repo layout and tests
- [docs/design.md](docs/design.md) and [docs/plan.md](docs/plan.md): design and build plan

## Credits

Every task except `structured_output`, `gamedev_logic` and `gamedev_code` is someone else's
benchmark; its data, prompts and scoring belong to its authors. [CREDITS.md](CREDITS.md) lists each
one with its authors, paper, repository and license, and [references.bib](references.bib) has the
citations. If you publish results, cite the original benchmarks. This repo's own code has no license
file yet, and third-party data keeps its own license.
