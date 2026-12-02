# Implementation notes

## Scope

PatchGuard is a retrospective analyzer of saved coding-agent outputs. It reads artifacts and returns findings. It does not run an agent, modify a checkout, apply a patch, or evaluate benchmark correctness.

## Core library

`patchguard/core.py` uses only the Python standard library.

- `Finding` holds a finding code, severity, and human-readable evidence.
- `Report` holds the instance ID, patch presence, changed paths, line counts, elapsed time, tool-failure counts, findings, and decision. `to_dict()` converts the dataclass to a JSON-compatible dictionary.
- `parse_patch()` recognizes conventional `diff --git a/... b/...` headers, collects distinct destination paths, and counts lines beginning with `+` or `-`, excluding file headers. It does not validate hunk counts or patch applicability.
- `log_failures()` removes ANSI control sequences and matches complete OpenCode lines such as `✗ Edit a.py failed`. Edit/Write failures and Glob/Grep/Read failures are counted separately.
- `inspect()` applies the documented thresholds and chooses a decision. Empty patch status takes priority, followed by blocking findings, then warnings.
- `analyze_submission_zip()` reads `run_metadata.json`, then the corresponding patch and log for each listed instance. Each record becomes a call to `inspect()`.
- `summarize()` aggregates decisions and explicitly labels official SWE-bench resolutions as `NOT EVALUATED`.

Test-path recognition checks for `test` or `tests` path segments, a filename beginning with `test_`, or a filename ending in `_test.py`. It is a naming heuristic, not repository-aware classification.

## Command-line interface

`main.py` uses `argparse` and has two input modes:

1. Replay a ZIP with `--zip`, defaulting to `data/saved_runs.zip`.
2. Inspect a standalone diff with `--patch` and an optional `--log`.

Both print per-instance decisions and an aggregate summary. `--json` writes an object containing `summary` and `reports`. Relative paths are resolved from the working directory, so the documented commands run from the repository root. A successful CLI exit means analysis completed; it does not mean every patch passed preflight.

## Dashboard

`app.py` calls the same core functions as the CLI. It renders summary cards, selected case studies, an all-run table, a per-run patch preview, an interactive diff inspector, and a JSON download. A sidebar uploader accepts a compatible ZIP. The default archive is bundled with the project.

The dashboard does not request model inference or send patches to an external analysis service. Its CSS includes optional Google Fonts; local fallback fonts keep the interface usable without that request succeeding.

## Run archive format

An archive has this structure at its root:

```text
run_metadata.json
selected_tasks.json
predictions.jsonl
runs/<instance_id>/model.patch
runs/<instance_id>/opencode.log
runs/<instance_id>/issue.txt
runs/<instance_id>/git_status.txt
```

`run_metadata.json` is a list. The analyzer needs each record's `instance_id` and optionally reads `elapsed_seconds`. It derives patch and log member names from the instance ID; the historical `log_path` and `patch_path` metadata fields are not used to open files.

`selected_tasks.json` preserves issue context and base commits. `predictions.jsonl` preserves the generated predictions, including the recorded model name. Issue text and Git status files provide additional evidence but are not inputs to the heuristics. Empty patch files are valid inputs and result in `NO_PATCH`.

The ZIP is read directly rather than extracted. Inputs still need the expected schema and available memory; the prototype has no archive-size limits or general schema validator.

## Why these choices

- **One analysis core:** CLI and dashboard produce the same findings from the same input.
- **Deterministic rules:** the result can be explained with a path, line count, threshold, or matching log event.
- **Standard-library analysis:** replay and unit tests need no model service or third-party packages.
- **Separate generation from review:** saved outputs can be examined without rerunning or repairing the original attempts.
- **Explicit evaluation status:** a preflight decision cannot be confused with evidence that repository tests passed.

## Verification already present

The twelve unit tests include seven core/replay checks and five additional tests. Three of the latter deliberately demonstrate that plausible but incorrect small patches pass the static rules; two check broad scope and unknown diff formatting. The replay test checks ten instances, four non-empty patches, two blocking decisions, and the absence of an official evaluation.

Run the suite with `python3 -m unittest discover -s tests -v`. Run `python3 main.py --json results.json` to reproduce the full saved-run report. `sample_results.json` records that report for convenient inspection.
