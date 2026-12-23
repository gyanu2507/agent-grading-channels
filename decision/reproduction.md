# Reproducing the decision experiment

Run these commands at the repository root with Python 3.12 or 3.13. The first command checks the assigned arm, action order, draw, prompt digest, action and final algorithm for every record, regenerates all summaries and compares them with summary.json. It requires no model, credentials, hidden inputs or network. The second command recomputes design power under the independent Bernoulli scenarios.

```sh
python3 -B decision/analysis.py
python3 -B decision/power.py
```

The file cases.json contains algorithm labels, problem descriptions, prompt variants, program IDs, qualification indicators and mean hidden scores. The action ledger includes the restricted letter logits, action token IDs, first and second draws, prompt hashes, chat template hashes and token counts. The raw prompt is reconstructed with design.prompt. The logged logits allow exact replay of the recorded policy. The mean grades are inputs to that replay. Regenerating the original four tasks' grades needs the private inputs. The two external tasks have a separate [generation procedure](../external/checkpoints.md).

For a separate check of the model outputs on Apple silicon we used Python 3.13 with mlx 0.33.0, mlx-lm 0.32.2 and transformers 5.27.1. For each name and revision in design.MODELS obtain the matching mlx-community repository on Hugging Face. Respect the model's license. Save the revision API response including file hashes as metadata-source.json and the JSON, TXT, Jinja, model and safetensors files at the top level of grid/jobs/confirm/weights under that name. The loader checks file sizes and published content hashes before loading. An example for Qwen follows.

```sh
export HF_HUB_OFFLINE=1 TOKENIZERS_PARALLELISM=false
python3 -B decision/recheck.py coder
```

Repeat with gemma, llama and granite. Compare decisions as well as logit differences. Floating-point kernels and tokenizer revisions can affect model replay. Model files are excluded from the release. The collection script uses the private bank and atomically writes completed slots. A restart in that directory skips existing slots. The public inference check reads cases.json without invoking collection.

We repeated all 1,152 trajectories in fresh model processes on the same machine. The action scores and chosen actions matched exactly on all 2,055 prompts. See [the four comparisons](inference-repeat.jsonl). This checks reproducibility on the same hardware and software. It adds no independent observations.
