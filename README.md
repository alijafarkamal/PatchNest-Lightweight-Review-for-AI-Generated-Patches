# PatchGuard

**Lightweight review for AI-generated repository patches.**

An independent project by [Ali Jafar](https://github.com/alijafarkamal), built around ten saved SWE-bench Verified attempts with OpenCode and Qwen2.5-7B-Instruct-AWQ.

A coding agent can produce a non-empty patch while deleting most of a file. I built PatchGuard to make those failures easier to inspect: it reads saved diffs and agent logs, applies transparent rules, and explains which patches need review before testing.

The project includes a Python analysis library, a command-line tool, a Streamlit dashboard, JSON reports, and twelve unit tests. The analysis runs locally without a model, GPU, or API key.

> PatchGuard performs static preflight checks. It does not apply patches, execute repository tests, or establish that an issue is fixed. The supplied runs have **no official SWE-bench correctness evaluation**.

## Quick start

Requires Python 3.10 or later. Run these commands from the repository root.

```bash
git clone https://github.com/alijafarkamal/SWE-bench.git
cd SWE-bench

# Replay the ten saved attempts; no dependencies required.
python3 main.py

# Export the summary and per-patch findings.
python3 main.py --json results.json

# Run the existing tests.
python3 -m unittest discover -s tests -v
```

Inspect another Git diff, optionally with an OpenCode log:

```bash
python3 main.py --patch path/to/change.patch
python3 main.py --patch path/to/change.patch --log path/to/opencode.log
python3 main.py --zip path/to/compatible_runs.zip
```

## Dashboard

```bash
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -r requirements.txt
python3 -m streamlit run app.py
```

The dashboard shows summary counts, three highlighted cases, a table of all attempts, raw patch previews, and explanations for each finding. You can paste a new diff and optional log, upload a compatible run archive, or download the findings as JSON. Analysis stays local; the stylesheet optionally requests fonts from Google Fonts and falls back to system fonts offline.

## What I implemented

- **Saved-run analysis:** load each attempt's patch, log, and elapsed time from a ZIP archive without rerunning the agent.
- **Diff parsing:** identify changed paths and count additions and deletions in conventional unified Git diffs.
- **Failure detection:** strip ANSI escape sequences and count explicit failed edit, write, search, and read operations in OpenCode logs.
- **Explainable decisions:** return named findings, severity, and supporting evidence rather than a confidence score.
- **CLI and JSON export:** replay the experiment or inspect an individual patch through the same analysis core.
- **Interactive review:** compare the original patch with the findings in a Streamlit dashboard.
- **Tests and limitations:** cover destructive rewrites, empty patches, test-only changes, log failures, broad changes, and examples of semantically wrong patches that still pass preflight.

The original experiment used OpenCode to attempt issues with Qwen2.5-7B-Instruct-AWQ and saved the resulting artifacts. PatchGuard is the retrospective analysis layer. This repository contains the analyzer and saved evidence; it does not include a runnable model-serving setup or the original agent orchestration script.

## How decisions work

`patchguard/core.py` is the shared implementation used by both interfaces:

```text
Saved ZIP or standalone diff + optional log
                    |
             Parse patch and log
                    |
         Apply deterministic heuristics
                    |
     Report: statistics + findings + decision
                    |
         CLI / JSON / Streamlit dashboard
```

The implemented rules are:

- `NO_PATCH`: the patch is empty or whitespace only.
- `UNKNOWN_DIFF_FORMAT`: non-empty content has no recognizable `diff --git` paths.
- `DESTRUCTIVE_DELETION`: at least 100 lines removed, with removals greater than `max(4 × additions, 20)`.
- `VERY_LARGE_CHANGE`: at least 1,000 added and removed lines combined.
- `TESTS_ONLY`: all recognized changed paths look like test files.
- `BROAD_SCOPE`: more than ten distinct paths changed.
- `REPEATED_EDIT_FAILURES`: at least three matching failed edit/write calls.
- `REPEATED_SEARCH_FAILURES`: at least three matching failed search/read calls.

Empty patches receive `NO_PATCH`. Otherwise, a blocking finding produces `BLOCK_FOR_REVIEW`; warnings produce `REVIEW`; a patch without either receives `PROCEED_TO_TESTS`. These are report labels: PatchGuard does not enforce a gate or launch tests.

See [the implementation notes](docs/implementation.md) for the module breakdown, archive format, and design choices.

## Results on the supplied runs

Replaying the bundled archive produces:

```text
Attempts                         10
Non-empty patches                 4
No patch                          6
Block for review                  2
Review requested                  1
Proceed to tests                  1
Official SWE-bench resolutions     NOT EVALUATED
```

Three examples explain why those labels matter:

- **SymPy `15809`:** four lines added and 4,613 removed from a test file. Flagged for destructive deletion, a very large change, and test-only edits.
- **Django `14765`:** three lines added and 823 removed from `django/db/migrations/state.py`, with four failed edit calls. Flagged for destructive deletion and repeated edit failures.
- **Flask `5014`:** four lines added with no deletions or matching tool failures. Passes static preflight, but its behavior remains unverified.

The other non-empty patch, SymPy `13372`, receives `REVIEW` because of repeated edit failures. These counts describe this small saved sample. They do not measure general accuracy, prevented failures, or a benchmark solve rate.

## Repository layout

```text
.
├── main.py                   # CLI and JSON export
├── app.py                    # Streamlit dashboard
├── patchguard/
│   ├── __init__.py
│   └── core.py               # Parser, findings, decisions, ZIP replay
├── tests/test_core.py        # 12 unit tests
├── data/
│   ├── README.md             # Artifact provenance and normalization
│   └── saved_runs.zip        # Ten saved attempts and their logs
├── docs/
│   ├── implementation.md
│   └── demo.md
├── sample_results.json       # Findings for the supplied archive
└── requirements.txt          # Optional dashboard dependency
```

## Limitations and next steps

The parser counts conventional Git diff lines; it does not validate that a patch applies, reconstruct files, understand program behavior, or fully support quoted paths and binary diffs. Log counts depend on the saved OpenCode output format. Large legitimate changes can trigger warnings, and small incorrect changes can pass every rule.

Three synthetic tests demonstrate the latter with an off-by-one edit, an inverted Boolean, and a wrong return variable. The other tests check rule behavior and the supplied replay. Passing this test suite validates the analyzer's expected behavior, not the correctness of the generated benchmark patches.

A next step would be to integrate the checks into an agent workflow and compare it with a baseline on fresh issues, using the same model and compute budget. That experiment would need repository tests, official benchmark evaluation, and measurements of false positives and review cost. None of that evaluation is implemented here.

## Data and attribution

I developed this as an independent project. SWE-bench supplies the benchmark context; OpenCode and Qwen are the external agent and model used in the saved experiment. The patches were generated by that agent workflow, rather than manually repaired reference fixes. Upstream issue text and code fragments retain their original provenance and applicable terms.

The public archive normalizes an old experiment-directory label in paths. Patch contents, issue IDs, timings, and tool-failure events are preserved. Details are in [data/README.md](data/README.md).

Benchmark context: [SWE-bench Verified](https://www.swebench.com/verified.html).
