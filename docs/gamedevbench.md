# Running GameDevBench against a local model (external)

[GameDevBench](https://github.com/waynchi/gamedevbench) (Chi et al., ICML 2026; Apache-2.0) has 333
game-development tasks in the Godot engine. It runs through its own harness with a coding-agent CLI,
so llmbench does not run it directly. Run it with OpenCode pointed at your local model, then add the
score to a run with `llmbench add-score`. These steps follow the two projects' READMEs and were not
tested from this repo.

1. Install **Godot 4.4.1 exactly**, available as `godot` (GameDevBench validates with that version).
2. Clone GameDevBench, run `bash unzip_tasks.sh`, then `uv run python validate_tasks.py` to check that
   every reference solution passes on your machine.
3. Install OpenCode and point it at your server. Ollama (`127.0.0.1:11434`) and LM Studio
   (`127.0.0.1:1234/v1`) are discovered automatically; for vLLM or llama.cpp add a custom
   OpenAI-compatible provider in `opencode.json` (`providers.<id>.package` =
   `@opencode/ai/providers/openai-compatible`, `settings.baseURL` = your `/v1` URL, and list the model
   under `models`). The model is then referred to as `<provider id>/<model id>`.
4. Run, for example:
   ```bash
   uv run python gamedevbench/src/benchmark_runner.py --agent opencode --model local/qwen3-coder run --task-list tasks.yaml
   ```
5. Add the pass rate (percent of tasks passed) to an llmbench run:
   ```bash
   llmbench add-score results/<run> --id gamedevbench --area game_dev --raw 23.4 --source "GameDevBench, OpenCode"
   ```

Notes: tasks are multimodal (many need the agent to look at the game's screen), so text-only local
models will score low; the leaderboard numbers on the project page come from frontier models.
