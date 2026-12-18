# CS5063 Evaluation of AI Systems Group Assignment

## Measuring Claims of AI Token-Saving Skills

### 1. Project

The project tests claims made by the token-saving skills Caveman and Ponytail that they reduce token-usage and costs without affecting, or even improving code quality. The skills are evaluated against each other as well as a Baseline (do nothing) and simple prompt ("Be concise and write only the code the task needs.").

The task dataset used for this evaluation is derived from the SWE-bench-live dataset which compiles tasks from open-source projects into a dataset designed to test AI Agent performance. Each task contains a Docker environment, the repository before the fix, the issue text and a set of hidden tests for evaluating the AI's solution. This dataset was derived under the MIT licence of the SWE-bench-live repository, and all relevant licences can be found in the [Licences](Licences/) folder.

Additionally, all four conditions were compared with the Opus 5.5 and Sonnet 5.5 models for a total of 8 combinations of model-condition pair.

### 2. Goals

1. Do Ponytail and Caveman reduce the cost and token consumption of AI coding agents on real-world coding tasks, and how closely do the observed savings match their advertised claims?

2. Can AI coding agents maintain their task success rates while using token-saving skills?

3. Do token-saving skills provide greater benefits than a one-sentence instruction to be concise, and are these benefits consistent across both AI models?

### 3. Code

| Folder/file | Contents |
|---|---|
| [data.py](data.py) | Downloads SWE-bench-Live MultiLang from Hugging Face and keeps tasks created on or after 1 July 2026 |
| [Data/](Data/) | Filtered task lists per language, the Harbor task template and conversion scripts |
| [Harness/](Harness/) | Experiment runner, condition setup, results collection, fixed settings ([SETTINGS.md](Harness/SETTINGS.md)) and full method notes ([METHOD_NOTES.md](Harness/METHOD_NOTES.md)) |
| [results/](results/) | results.csv (one row per run: condition, model, task, pass/fail, cost, tokens by type, turns, duration) and flaky_excluded.json (tests removed from grading per task) |
| [analysis/](analysis/) | Statistical analysis notebooks, figures and a written summary |
| [Report/](Report/) | Report paper |
| [Licences/](Licences/) | Licences for SWE-bench-Live, Caveman and Ponytail |

### 4. Run Instructions

##### Requirements: 

- Linux or WSL (Ubuntu)
- Docker
- Python 3.10+
- [Harbor](https://github.com/harbor-framework/harbor)
- Claude subscription token

Full step-by-step setup, including the network-isolation check, is in [SETUP.md](SETUP.md).

##### 1. Clone and install

```bash
git clone https://github.com/Konrad-Rejman/Evaluation-of-token-saving-skills.git
cd Evaluation-of-token-saving-skills
curl -LsSf https://astral.sh/uv/install.sh | sh && uv tool install harbor
```

##### 2. Download and filter the dataset

```bash
pip install pandas huggingface_hub
python3 data.py
```

##### 3. Build the Harbor task folders

```bash
python3 Data/harbor_create_tasks.py --out tasks --template Data/task_template.toml
```

##### 4. Check one task works

```bash
harbor run -p tasks/c/xroche__httrack-482 -a oracle -n 1 # Should result in 1.0
harbor run -p tasks/c/xroche__httrack-482 -a nop -n 1 # Should result in 0.0
```

##### 5. Add your Claude token

```bash
claude setup-token
echo "CLAUDE_CODE_OAUTH_TOKEN=<your-token>" > .env
set -a; source .env; set +a
```

##### 6. Run the experiment 

- 2 means run 2 in parallel, do less or more depending on the strength of your computer
- WARNING: Task runs can take a long time (>15-30 minutes per task) depending on your computer

```bash
Harness/run_experiment.sh Harness/task_order_main.txt 2 1 # Opus 5.5
MODEL=sonnet Harness/run_experiment.sh Harness/task_order_main.txt 2 1 # Sonnet 5.5
```

##### 7. Collect results into results/results.csv

```bash
python3 Harness/collect_results.py
```