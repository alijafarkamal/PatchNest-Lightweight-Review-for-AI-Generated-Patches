"""Deterministic patch heuristics, purposely not a correctness oracle.

No model calls, repository execution, subprocesses, or benchmark scoring.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
import json
import re
from pathlib import Path
from typing import Any
from zipfile import ZipFile

ANSI = re.compile(r"\x1b\[[0-9;]*[a-zA-Z]")


@dataclass
class Finding:
    code: str
    severity: str
    evidence: str


@dataclass
class Report:
    instance_id: str
    patch_present: bool
    files: list[str]
    lines_added: int
    lines_removed: int
    elapsed_seconds: float | None
    failed_edit_calls: int
    failed_search_calls: int
    findings: list[Finding]
    decision: str
    # Decision is based on heuristics only. It is NOT a SWE-bench test outcome.

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _is_test_path(path: str) -> bool:
    segments = path.lower().replace('\\', '/').split('/')
    last = segments[-1]
    return ('tests' in segments or 'test' in segments or last.startswith('test_')
            or last.endswith('_test.py'))


def parse_patch(patch_text: str) -> tuple[list[str], int, int]:
    """Count changed lines and paths in a conventional unified Git diff.

    This parser intentionally does not apply the patch or reconstruct sources.
    """
    paths: list[str] = []
    added = removed = 0
    for line in patch_text.splitlines():
        if line.startswith('diff --git a/'):
            # For simple file names, use the b/ path. A line with spaces is
            # unconventional here; a full Git parser would be needed for it.
            match = re.match(r'diff --git a/(.*?) b/(.*)$', line)
            if match:
                paths.append(match.group(2))
        elif line.startswith('+') and not line.startswith('+++ '):
            added += 1
        elif line.startswith('-') and not line.startswith('--- '):
            removed += 1
    return sorted(set(paths)), added, removed


def log_failures(log_text: str) -> tuple[int, int]:
    """Count explicit failed tool operations in provided OpenCode logs."""
    plain = ANSI.sub('', log_text)
    edits = len(re.findall(r'^✗\s+(?:Edit|Write) .+? failed\s*$', plain, re.M))
    searches = len(re.findall(r'^✗\s+(?:Glob|Grep|Read) .+? failed\s*$', plain, re.M))
    return edits, searches


def inspect(instance_id: str, patch_text: str, log_text: str = '',
            elapsed_seconds: float | None = None) -> Report:
    paths, added, removed = parse_patch(patch_text)
    failed_edits, failed_searches = log_failures(log_text)
    findings: list[Finding] = []
    present = bool(patch_text.strip())

    if not present:
        findings.append(Finding('NO_PATCH', 'notice', 'No non-empty Git diff was produced.'))
    else:
        if not paths:
            findings.append(Finding('UNKNOWN_DIFF_FORMAT', 'warning',
                                    'Non-empty content without a recognizable Git diff header.'))
        if removed >= 100 and removed > max(4 * added, 20):
            findings.append(Finding('DESTRUCTIVE_DELETION', 'block',
                                    f'{removed} lines deleted versus {added} added.'))
        if added + removed >= 1000:
            findings.append(Finding('VERY_LARGE_CHANGE', 'warning',
                                    f'{added + removed} total lines changed.'))
        if paths and all(_is_test_path(path) for path in paths):
            findings.append(Finding('TESTS_ONLY', 'warning',
                                    'Only test files changed; may not address requested source fix.'))
        if len(paths) > 10:
            findings.append(Finding('BROAD_SCOPE', 'warning',
                                    f'{len(paths)} files changed.'))
    if failed_edits >= 3:
        findings.append(Finding('REPEATED_EDIT_FAILURES', 'warning',
                                f'{failed_edits} failed editing tool calls in the saved agent log.'))
    if failed_searches >= 3:
        findings.append(Finding('REPEATED_SEARCH_FAILURES', 'warning',
                                f'{failed_searches} failed search/read tool calls in the saved agent log.'))

    if not present:
        decision = 'NO_PATCH'
    elif any(x.severity == 'block' for x in findings):
        decision = 'BLOCK_FOR_REVIEW'
    elif any(x.severity == 'warning' for x in findings):
        decision = 'REVIEW'
    else:
        decision = 'PROCEED_TO_TESTS'
    return Report(instance_id, present, paths, added, removed,
                  elapsed_seconds, failed_edits, failed_searches, findings, decision)


def analyze_submission_zip(path_or_file: str | Path | Any) -> list[Report]:
    """Replay already-generated outcomes from the submitted ZIP.

    No agent reruns. No benchmark test execution.
    """
    with ZipFile(path_or_file) as z:
        metadata = json.loads(z.read('run_metadata.json'))
        reports = []
        for item in metadata:
            instance_id = item['instance_id']
            prefix = f'runs/{instance_id}/'
            patch = z.read(prefix + 'model.patch').decode('utf-8', errors='replace')
            log = z.read(prefix + 'opencode.log').decode('utf-8', errors='replace')
            reports.append(inspect(instance_id, patch, log, item.get('elapsed_seconds')))
    return reports


def summarize(reports: list[Report]) -> dict[str, Any]:
    return {
        'instances': len(reports),
        'patches_produced': sum(r.patch_present for r in reports),
        'blocked_for_review': sum(r.decision == 'BLOCK_FOR_REVIEW' for r in reports),
        'review_requested': sum(r.decision == 'REVIEW' for r in reports),
        'proceed_to_tests': sum(r.decision == 'PROCEED_TO_TESTS' for r in reports),
        'no_patch': sum(r.decision == 'NO_PATCH' for r in reports),
        'official_swebench_resolutions': 'NOT EVALUATED',
    }
