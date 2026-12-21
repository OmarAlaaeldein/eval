# Weighted sampling by class

Besides running whole tasks, you can draw one mixed sample of questions across all tasks, with more
weight on the classes you care about, and get a score per class.

Every question carries one or more of these classes ([config/classes.yaml](../config/classes.yaml)):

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
from the task otherwise. [data/subject_classes.csv](../data/subject_classes.csv) shows how every known
subject maps, and [data/task_classes.csv](../data/task_classes.csv) shows each task's classes.

```bash
llmbench build-index                     # once: writes data/question_index.csv (downloads every dataset)
llmbench sample                          # uses config/sampler.yaml; writes results/manifest.json
llmbench sample --weight programming=3 --weight math=2 --weight safety=1 --total 600 --minimum 30 --seed 7
llmbench run --manifest results/manifest.json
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
