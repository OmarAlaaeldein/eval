# Optional extras

Everything here is off by default, and tasks that need it are skipped with a one-line note. To turn
something on, copy a file from `config/examples/`, edit it, and pass it with `-c`.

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
| Godot | see [docs/gamedevbench.md](gamedevbench.md) | GameDevBench, run outside llmbench |

**About `local_code`:** it runs code written by the model directly on your computer, in a temporary
folder, with your user's permissions and no sandbox. A model can write code that deletes files or
reads your data. Use it only on a machine or account where that risk is acceptable; Docker is the
safe way to run code tasks. Agent tasks (SWE-bench, AgentBench OS) never run this way.

The IFEval checker isn't on PyPI, so it is installed from its GitHub repository as shown above.
