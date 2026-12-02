"""Run: python -m unittest discover -s tests -v"""
import unittest
from patchguard.core import inspect, parse_patch, analyze_submission_zip, summarize

SMALL = '''diff --git a/pkg/main.py b/pkg/main.py
--- a/pkg/main.py
+++ b/pkg/main.py
@@ -1 +1,2 @@
 def f():
+    return 1
'''


def deletion_diff(path='pkg/main.py', n=150):
    return (f'diff --git a/{path} b/{path}\n'
            f'--- a/{path}\n+++ b/{path}\n@@ -1,{n} +1 @@\n'
            + ''.join(f'-line_{i}\n' for i in range(n)) + '+one_line\n')


class PatchGuardTests(unittest.TestCase):
    def test_no_patch(self):
        self.assertEqual(inspect('empty', '').decision, 'NO_PATCH')

    def test_small_change_passes_to_tests_not_correctness(self):
        r = inspect('small', SMALL)
        self.assertEqual(r.decision, 'PROCEED_TO_TESTS')
        self.assertEqual((r.lines_added, r.lines_removed), (1, 0))

    def test_destructive_rewrite_blocked(self):
        r = inspect('rewrite', deletion_diff())
        self.assertEqual(r.decision, 'BLOCK_FOR_REVIEW')
        self.assertIn('DESTRUCTIVE_DELETION', [f.code for f in r.findings])

    def test_tests_only_caution(self):
        r = inspect('tests', SMALL.replace('pkg/main.py', 'tests/test_main.py'))
        self.assertEqual(r.decision, 'REVIEW')

    def test_log_failures(self):
        log = '✗ Edit a.py failed\n✗ Edit a.py failed\n✗ Edit a.py failed\n'
        r = inspect('loop', SMALL, log)
        self.assertEqual(r.failed_edit_calls, 3)
        self.assertEqual(r.decision, 'REVIEW')

    def test_large_rewrite_tests_only(self):
        r = inspect('test_rewrite', deletion_diff('tests/test_all.py', 4613))
        self.assertEqual(r.decision, 'BLOCK_FOR_REVIEW')
        self.assertEqual(r.lines_removed, 4613)

    def test_replay_is_ten_cases(self):
        reports = analyze_submission_zip('data/saved_runs.zip')
        summary = summarize(reports)
        self.assertEqual(summary['instances'], 10)
        self.assertEqual(summary['patches_produced'], 4)
        self.assertEqual(summary['blocked_for_review'], 2)
        self.assertEqual(summary['official_swebench_resolutions'], 'NOT EVALUATED')


class SyntheticLimitationTests(unittest.TestCase):
    """These tests demonstrate that small patches CAN pass all static preflight
    rules while being semantically incorrect.  Passing PatchGuard is NOT the
    same as passing a test suite.  Real behavioral tests are required.
    """

    def test_off_by_one_passes_preflight_but_is_wrong(self):
        """An off-by-one error is just a one-character change; PatchGuard cannot
        detect it.  The correct fix for a range-end exclusive bug is
        `range(n)` → `range(n + 1)`.  A patch writing `range(n - 1)` is
        equally small but semantically opposite.  Only running the test suite
        reveals the difference."""
        wrong_patch = (
            'diff --git a/pkg/counter.py b/pkg/counter.py\n'
            '--- a/pkg/counter.py\n'
            '+++ b/pkg/counter.py\n'
            '@@ -3 +3 @@\n'
            '-    return list(range(n))\n'
            '+    return list(range(n - 1))\n'
        )
        r = inspect('off_by_one', wrong_patch)
        # Static rules see only: 1 line changed, no deletion, no test-only file.
        self.assertEqual(r.decision, 'PROCEED_TO_TESTS')
        self.assertEqual(r.lines_added, 1)
        self.assertEqual(r.lines_removed, 1)
        # Reminder: this patch is WRONG despite the passing decision.

    def test_swapped_boolean_passes_preflight_but_is_wrong(self):
        """Swapping True → False (or vice-versa) is a minimal edit that inverts
        logic.  PatchGuard cannot distinguish a correct inversion from a
        broken one.  The fix must be validated against a test oracle."""
        inverted_patch = (
            'diff --git a/pkg/config.py b/pkg/config.py\n'
            '--- a/pkg/config.py\n'
            '+++ b/pkg/config.py\n'
            '@@ -7 +7 @@\n'
            '-DEBUG = True\n'
            '+DEBUG = False\n'
        )
        r = inspect('swapped_bool', inverted_patch)
        self.assertEqual(r.decision, 'PROCEED_TO_TESTS')
        # A production accident would look identical to the correct fix.

    def test_wrong_variable_name_passes_preflight_but_is_wrong(self):
        """Renaming one variable to another (e.g. using `input_data` instead of
        `output_data`) is a plausible-looking edit that is structurally fine
        but semantically broken.  Static patch analysis has no way to know
        which name is correct without running the program or checking types."""
        rename_patch = (
            'diff --git a/pkg/processor.py b/pkg/processor.py\n'
            '--- a/pkg/processor.py\n'
            '+++ b/pkg/processor.py\n'
            '@@ -12 +12 @@\n'
            '-    return output_data\n'
            '+    return input_data\n'
        )
        r = inspect('wrong_var', rename_patch)
        self.assertEqual(r.decision, 'PROCEED_TO_TESTS')
        # PatchGuard allows it; only a test like `assert process(x) != x` catches it.

    def test_broad_scope_flagged(self):
        """A patch touching more than 10 files is flagged as BROAD_SCOPE."""
        lines = 'diff --git a/pkg/f{i}.py b/pkg/f{i}.py\n--- a/pkg/f{i}.py\n+++ b/pkg/f{i}.py\n@@ -1 +1 @@\n-x\n+y\n'
        big_patch = ''.join(
            f'diff --git a/pkg/f{i}.py b/pkg/f{i}.py\n'
            f'--- a/pkg/f{i}.py\n+++ b/pkg/f{i}.py\n'
            f'@@ -1 +1 @@\n-x\n+y\n'
            for i in range(12)
        )
        r = inspect('broad', big_patch)
        self.assertIn('BROAD_SCOPE', [f.code for f in r.findings])
        self.assertEqual(r.decision, 'REVIEW')

    def test_unknown_diff_format_flagged(self):
        """Non-empty content without a recognised `diff --git` header raises
        UNKNOWN_DIFF_FORMAT rather than silently treating the patch as clean."""
        r = inspect('bad_format', 'This is not a diff at all.')
        self.assertIn('UNKNOWN_DIFF_FORMAT', [f.code for f in r.findings])


if __name__ == '__main__':
    unittest.main()
