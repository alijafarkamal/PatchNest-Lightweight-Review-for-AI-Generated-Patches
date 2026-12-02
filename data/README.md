# Saved experiment artifacts

`saved_runs.zip` contains ten saved SWE-bench Verified attempts made with OpenCode and the recorded model `Qwen2.5-7B-Instruct-AWQ+OpenCode`.

The archive includes run metadata, task selections, predictions, issue descriptions, Git status snapshots, model patches, and OpenCode logs. These are experiment artifacts, not verified reference fixes. The repository does not contain the original orchestration or model-serving scripts, and no official SWE-bench correctness results are available.

For public release, a historical experiment-directory label in metadata and log paths was normalized to `swebench_runs`. The archive is therefore a documented normalized copy, rather than a byte-for-byte copy of the private source archive. Patch bytes, issue IDs, base commits, timings, prediction contents, and tool-failure events were preserved. The original local files remain separate from the published copy.

The analyzer reads members inside the ZIP and does not follow the absolute paths recorded in metadata. See [the implementation notes](../docs/implementation.md) for the required archive structure.

Issue descriptions and generated diffs contain material from their respective upstream repositories and the SWE-bench dataset. Independent authorship of PatchGuard does not imply ownership of those upstream materials; their applicable terms remain relevant.
