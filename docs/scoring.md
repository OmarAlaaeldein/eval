# Scoring

1. Each task gives a raw percentage. Per-sample values are kept for intervals.
2. Task score = 100 x (raw - chance) / (100 - chance), floored at 0.
3. Area score = mean of its task scores. Overall = mean of area scores, equal weight.
4. Each task gets a 95% bootstrap interval (or a normal interval from the harness standard error).
5. Local cost is reported beside the quality score, never mixed into it.
6. Tasks marked `fresh` (released after most models' training) are averaged separately, so a large gap
   against static tasks points to contamination.

Every run saves `run.json` with the endpoint, setup fields (engine, quantization, context length, thinking,
chat template, tool parser, hardware) and package versions, because those change scores.
