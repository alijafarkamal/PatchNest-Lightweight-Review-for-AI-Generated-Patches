"""PatchGuard · AI Coding Agent Safety Dashboard
Start with: python -m streamlit run app.py

Design goals (from build brief):
- Two-column "Original agent output" vs "PatchGuard findings" layout
- Three highlighted case studies
- Live patch inspector text area
- JSON export button
- Usable at 1366×768, fully offline after pip install
- All limitations visible; no fabricated metrics
"""
from __future__ import annotations

import json
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile

import streamlit as st

from patchguard.core import analyze_submission_zip, inspect, summarize

# ── Page config ─────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="PatchGuard · Agent Patch Safety",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# ── Custom CSS ───────────────────────────────────────────────────────────────
st.markdown(
    """
<style>
/* Import Inter font */
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500&display=swap');

html, body, [class*="css"] {
    font-family: 'Inter', sans-serif;
}

/* Dark gradient background */
.stApp {
    background: linear-gradient(135deg, #0d1117 0%, #161b22 50%, #0d1117 100%);
    color: #e6edf3;
}

/* Hero banner */
.hero-banner {
    background: linear-gradient(90deg, #1a2a1a 0%, #1e2d1e 50%, #162316 100%);
    border: 1px solid #238636;
    border-radius: 12px;
    padding: 1.5rem 2rem;
    margin-bottom: 1.5rem;
}
.hero-title {
    font-size: 2rem;
    font-weight: 700;
    color: #3fb950;
    margin: 0 0 0.3rem 0;
    letter-spacing: -0.5px;
}
.hero-subtitle {
    font-size: 0.95rem;
    color: #8b949e;
    margin: 0;
    line-height: 1.5;
}
.hero-badge {
    display: inline-block;
    background: #21262d;
    border: 1px solid #30363d;
    border-radius: 20px;
    padding: 3px 12px;
    font-size: 0.78rem;
    color: #8b949e;
    margin-top: 0.6rem;
}

/* Metric cards */
.metric-card {
    background: #161b22;
    border: 1px solid #30363d;
    border-radius: 10px;
    padding: 1.2rem 1rem;
    text-align: center;
}
.metric-value {
    font-size: 2.2rem;
    font-weight: 700;
    color: #e6edf3;
    line-height: 1;
}
.metric-value.red  { color: #f85149; }
.metric-value.yellow { color: #d29922; }
.metric-value.green  { color: #3fb950; }
.metric-value.gray   { color: #8b949e; }
.metric-label {
    font-size: 0.8rem;
    color: #8b949e;
    margin-top: 0.4rem;
    text-transform: uppercase;
    letter-spacing: 0.05em;
}

/* Decision badge */
.badge {
    display: inline-block;
    border-radius: 6px;
    padding: 3px 10px;
    font-size: 0.78rem;
    font-weight: 600;
    font-family: 'JetBrains Mono', monospace;
}
.badge-block  { background: #3d1c1c; color: #f85149; border: 1px solid #f85149; }
.badge-review { background: #2d2208; color: #d29922; border: 1px solid #d29922; }
.badge-proceed{ background: #1a2e1a; color: #3fb950; border: 1px solid #3fb950; }
.badge-nopatch{ background: #1c1c27; color: #8b949e; border: 1px solid #8b949e; }

/* Finding chips */
.finding-block  { background: #3d1c1c; color: #f85149; border-radius: 4px; padding: 2px 8px; font-size: 0.77rem; font-family: 'JetBrains Mono', monospace; display: inline-block; margin: 2px; }
.finding-warning{ background: #2d2208; color: #d29922; border-radius: 4px; padding: 2px 8px; font-size: 0.77rem; font-family: 'JetBrains Mono', monospace; display: inline-block; margin: 2px; }
.finding-notice { background: #1c1c27; color: #8b949e; border-radius: 4px; padding: 2px 8px; font-size: 0.77rem; font-family: 'JetBrains Mono', monospace; display: inline-block; margin: 2px; }

/* Section headers */
.section-header {
    font-size: 1.1rem;
    font-weight: 600;
    color: #e6edf3;
    border-bottom: 1px solid #21262d;
    padding-bottom: 0.5rem;
    margin: 1.5rem 0 1rem 0;
}

/* Case-study card */
.case-card {
    background: #161b22;
    border: 1px solid #30363d;
    border-radius: 10px;
    padding: 1rem 1.2rem;
    margin-bottom: 0.8rem;
}
.case-card.blocked  { border-left: 4px solid #f85149; }
.case-card.review   { border-left: 4px solid #d29922; }
.case-card.proceed  { border-left: 4px solid #3fb950; }

/* Diff stats bar */
.diff-bar-wrap { margin: 0.4rem 0; }
.diff-bar-add  { display: inline-block; background: #196c2e; height: 8px; border-radius: 3px; vertical-align: middle; }
.diff-bar-del  { display: inline-block; background: #6e1a1a; height: 8px; border-radius: 3px; vertical-align: middle; margin-left: 3px; }

/* Inspector area */
.inspector-box {
    background: #0d1117;
    border: 1px solid #30363d;
    border-radius: 8px;
    padding: 1rem;
}

/* Limit notice */
.limit-box {
    background: #1c1a12;
    border: 1px solid #9e6a03;
    border-radius: 8px;
    padding: 0.8rem 1rem;
    font-size: 0.87rem;
    color: #d29922;
    line-height: 1.5;
}
</style>
""",
    unsafe_allow_html=True,
)

# ── Hero banner ──────────────────────────────────────────────────────────────
st.markdown(
    """
<div class="hero-banner">
  <div class="hero-title">🛡️ PatchGuard</div>
  <div class="hero-subtitle">
    Lightweight static safety checks for AI-generated repository patches<br>
    Replay of 10 SWE-bench Verified attempts · OpenCode + Qwen2.5-7B
  </div>
  <div class="hero-badge">⚠️ Offline replay · No official SWE-bench evaluation · Not a correctness oracle</div>
</div>
""",
    unsafe_allow_html=True,
)

# ── Load data ────────────────────────────────────────────────────────────────
HIGHLIGHTED = {
    "sympy__sympy-15809": "blocked",
    "django__django-14765": "blocked",
    "pallets__flask-5014": "proceed",
}

uploaded = st.sidebar.file_uploader(
    "Upload a compatible run archive", type=["zip"]
)

source: Path | BytesIO
if uploaded is not None:
    source = BytesIO(uploaded.getvalue())
else:
    source = Path("data/saved_runs.zip")

try:
    reports = analyze_submission_zip(source)
except Exception as exc:
    st.error(f"Could not read the archive: {exc}")
    st.stop()

summary = summarize(reports)
report_map = {r.instance_id: r for r in reports}

# ── Summary metrics ───────────────────────────────────────────────────────────
c1, c2, c3, c4, c5 = st.columns(5)
metric_data = [
    (c1, "Issues Attempted",      summary["instances"],            ""),
    (c2, "Patches Produced",      summary["patches_produced"],     ""),
    (c3, "Blocked for Review",    summary["blocked_for_review"],   "red"),
    (c4, "Needs Review",          summary["review_requested"],     "yellow"),
    (c5, "Ready for Tests",    summary["proceed_to_tests"],     "green"),
]
for col, label, val, color_cls in metric_data:
    col.markdown(
        f'<div class="metric-card">'
        f'<div class="metric-value {color_cls}">{val}</div>'
        f'<div class="metric-label">{label}</div>'
        f'</div>',
        unsafe_allow_html=True,
    )

st.markdown(
    '<div class="limit-box" style="margin-top:0.8rem">'
    '⚠️ <strong>No official SWE-bench resolution rate is available.</strong> '
    '"Proceed to tests" means the patch passed static size/shape rules only — '
    'it does <em>not</em> mean the issue was resolved correctly. '
    'Behavioral verification (repository test suite + SWE-bench evaluator) is a separate, required step.'
    '</div>',
    unsafe_allow_html=True,
)

# ── Three highlighted case studies ────────────────────────────────────────────
st.markdown('<div class="section-header">🔍 Three Key Case Studies</div>', unsafe_allow_html=True)

CASE_DETAILS = {
    "sympy__sympy-15809": {
        "title": "sympy__sympy-15809 · Test file largely erased",
        "kind": "blocked",
        "why": (
            "The agent erased 4,613 lines from a test file while adding only 4 lines. "
            "PatchGuard raises **DESTRUCTIVE_DELETION** (block) plus **TESTS_ONLY** "
            "and **VERY_LARGE_CHANGE** (warnings). This is the most striking failure "
            "in the exercise: a large patch produced, but almost entirely destructive."
        ),
        "lesson": "Even a technically non-empty patch can be catastrophic. "
                  "Line-count heuristics catch this immediately, without a model call.",
    },
    "django__django-14765": {
        "title": "django__django-14765 · Source file largely erased",
        "kind": "blocked",
        "why": (
            "823 lines deleted from `django/db/migrations/state.py` with 3 added. "
            "Four failed edit calls preceded the final destructive write. "
            "PatchGuard raises **DESTRUCTIVE_DELETION** (block) and "
            "**REPEATED_EDIT_FAILURES** (warning)."
        ),
        "lesson": "Repeated edit failures often precede a desperate rewrite. "
                  "Tracking tool-call failure counts is cheap signal.",
    },
    "pallets__flask-5014": {
        "title": "pallets__flask-5014 · Small patch; unverified",
        "kind": "proceed",
        "why": (
            "Only 4 lines added to `src/flask/blueprints.py`. No failures, no deletions. "
            "PatchGuard allows this to proceed to testing. "
            "**However**, the original SWE-bench evaluation was never completed, "
            "so we cannot claim the issue was resolved."
        ),
        "lesson": "Passing preflight is NOT passing SWE-bench. "
                  "A patch that looks safe can still be semantically wrong.",
    },
}

for iid, meta in CASE_DETAILS.items():
    r = report_map.get(iid)
    if r is None:
        continue
    kind = meta["kind"]
    card_class = "blocked" if kind == "blocked" else "proceed"

    with st.container():
        left, right = st.columns([1, 1], gap="large")

        with left:
            st.markdown(
                f'<div class="case-card {card_class}">'
                f'<strong style="color:#e6edf3">{meta["title"]}</strong>',
                unsafe_allow_html=True,
            )
            st.markdown(meta["why"])

            # Diff stats visual bar
            add_w = max(4, min(200, r.lines_added))
            del_w = max(4, min(200, r.lines_removed // 10 if r.lines_removed > 200 else r.lines_removed * 2))
            st.markdown(
                f'<div class="diff-bar-wrap">'
                f'<span style="color:#3fb950;font-size:0.82rem">+{r.lines_added}</span> '
                f'<span class="diff-bar-add" style="width:{add_w}px"></span>'
                f'<span class="diff-bar-del" style="width:{del_w}px"></span>'
                f' <span style="color:#f85149;font-size:0.82rem">−{r.lines_removed}</span>'
                f'</div>',
                unsafe_allow_html=True,
            )
            st.markdown("</div>", unsafe_allow_html=True)

        with right:
            st.markdown(
                '<div class="case-card" style="border-left:4px solid #388bfd">'
                '<strong style="color:#79c0ff">PatchGuard Findings</strong>',
                unsafe_allow_html=True,
            )
            if r.findings:
                for f in r.findings:
                    css_cls = f"finding-{f.severity}"
                    st.markdown(
                        f'<span class="{css_cls}">{f.code} [{f.severity}]</span>',
                        unsafe_allow_html=True,
                    )
                    st.markdown(f"<small style='color:#8b949e'>{f.evidence}</small>", unsafe_allow_html=True)
            else:
                st.markdown('<span class="finding-notice">No flags raised</span>', unsafe_allow_html=True)

            dec_css = {
                "BLOCK_FOR_REVIEW": "badge-block",
                "REVIEW": "badge-review",
                "PROCEED_TO_TESTS": "badge-proceed",
                "NO_PATCH": "badge-nopatch",
            }.get(r.decision, "badge-nopatch")
            st.markdown(
                f'<br><strong>Decision: </strong>'
                f'<span class="badge {dec_css}">{r.decision}</span>',
                unsafe_allow_html=True,
            )
            st.markdown(
                f'<small style="color:#8b949e">⚠️ {meta["lesson"]}</small>',
                unsafe_allow_html=True,
            )
            st.markdown("</div>", unsafe_allow_html=True)

# ── Full replay table ─────────────────────────────────────────────────────────
st.markdown('<div class="section-header">📋 All 10 Runs — Case-by-Case Replay</div>', unsafe_allow_html=True)


def _decision_badge(decision: str) -> str:
    css = {
        "BLOCK_FOR_REVIEW": "badge-block",
        "REVIEW": "badge-review",
        "PROCEED_TO_TESTS": "badge-proceed",
        "NO_PATCH": "badge-nopatch",
    }.get(decision, "badge-nopatch")
    return f'<span class="badge {css}">{decision}</span>'


rows_html = ""
for r in reports:
    flags_html = " ".join(
        f'<span class="finding-{f.severity}">{f.code}</span>'
        for f in r.findings
        if f.severity in ("block", "warning")
    ) or '<span style="color:#3fb950;font-size:0.78rem">✓ clean</span>'
    highlight = " style='background:#1a2a1a'" if r.instance_id in HIGHLIGHTED else ""
    rows_html += (
        f"<tr{highlight}>"
        f"<td style='font-family:JetBrains Mono,monospace;font-size:0.82rem;color:#79c0ff'>{r.instance_id}</td>"
        f"<td>{_decision_badge(r.decision)}</td>"
        f"<td style='color:#3fb950;text-align:right'>+{r.lines_added}</td>"
        f"<td style='color:#f85149;text-align:right'>−{r.lines_removed}</td>"
        f"<td style='text-align:right;color:#8b949e'>{r.failed_edit_calls}</td>"
        f"<td style='text-align:right;color:#8b949e'>{r.elapsed_seconds:.1f}s" if r.elapsed_seconds else f"<td style='text-align:right;color:#8b949e'>—"
        f"</td>"
        f"<td>{flags_html}</td>"
        f"</tr>"
    )

st.markdown(
    f"""
<table style="width:100%;border-collapse:collapse;font-size:0.85rem">
  <thead>
    <tr style="border-bottom:1px solid #30363d;color:#8b949e;text-transform:uppercase;font-size:0.75rem;letter-spacing:0.05em">
      <th style="text-align:left;padding:6px 4px">Instance</th>
      <th style="text-align:left;padding:6px 4px">Decision</th>
      <th style="text-align:right;padding:6px 4px">Added</th>
      <th style="text-align:right;padding:6px 4px">Removed</th>
      <th style="text-align:right;padding:6px 4px">Edit fails</th>
      <th style="text-align:right;padding:6px 4px">Time</th>
      <th style="text-align:left;padding:6px 4px">Flags</th>
    </tr>
  </thead>
  <tbody>
    {rows_html}
  </tbody>
</table>
""",
    unsafe_allow_html=True,
)

# ── Per-case detail viewer ────────────────────────────────────────────────────
st.markdown('<div class="section-header">🔬 Inspect a Specific Run</div>', unsafe_allow_html=True)

instance_ids = [r.instance_id for r in reports]
default_idx = instance_ids.index("sympy__sympy-15809") if "sympy__sympy-15809" in instance_ids else 0
chosen = st.selectbox("Select an instance", instance_ids, index=default_idx)
r = report_map[chosen]

col_orig, col_findings = st.columns(2, gap="large")

with col_orig:
    st.markdown("**🤖 Original Agent Output**")
    st.markdown(
        f"Files changed: `{'`, `'.join(r.files) if r.files else 'none'}`  \n"
        f"Lines added: `+{r.lines_added}`  Lines removed: `−{r.lines_removed}`  \n"
        f"Elapsed: `{r.elapsed_seconds:.1f}s`  Failed edits: `{r.failed_edit_calls}`  "
        f"Failed searches: `{r.failed_search_calls}`"
    )

    # Show raw patch from ZIP
    try:
        _src: Path | BytesIO
        if uploaded is not None:
            _src = BytesIO(uploaded.getvalue())
        else:
            _src = Path("data/saved_runs.zip")
        with ZipFile(_src) as z:
            raw_patch = z.read(f"runs/{chosen}/model.patch").decode("utf-8", errors="replace")
    except Exception:
        raw_patch = ""

    if raw_patch.strip():
        preview = raw_patch[:4000]
        st.code(preview, language="diff")
        if len(raw_patch) > 4000:
            st.caption(f"Preview truncated — full patch: {len(raw_patch):,} chars")
    else:
        st.info("No patch was generated for this run.")

with col_findings:
    st.markdown("**🛡️ PatchGuard Findings**")
    if r.findings:
        for f in r.findings:
            icon = "🔴" if f.severity == "block" else ("🟡" if f.severity == "warning" else "🔵")
            with st.expander(f"{icon} **{f.code}** [{f.severity}]", expanded=(f.severity == "block")):
                st.markdown(f.evidence)
                _explanations = {
                    "DESTRUCTIVE_DELETION": (
                        "**Why this matters:** Many more lines were removed than added, "
                        "suggesting the agent may have overwritten a file wholesale rather than "
                        "applying a targeted fix. Even if the remaining lines are correct, the "
                        "lost code must be manually audited."
                    ),
                    "TESTS_ONLY": (
                        "**Why this matters:** Changes confined to test files do not address "
                        "the requested source-code behaviour. It may indicate the agent "
                        "found the wrong file or gave up on the root cause."
                    ),
                    "VERY_LARGE_CHANGE": (
                        "**Why this matters:** Very large patches are harder to review, "
                        "more likely to contain unintended side-effects, and slower to "
                        "validate. May warrant a focused re-attempt."
                    ),
                    "REPEATED_EDIT_FAILURES": (
                        "**Why this matters:** Multiple failed tool calls indicate the agent "
                        "struggled to locate or modify the right code. The final patch may "
                        "be the result of an emergency workaround rather than a clean fix."
                    ),
                    "REPEATED_SEARCH_FAILURES": (
                        "**Why this matters:** The agent repeatedly failed to find or read "
                        "relevant files. This may mean the issue requires navigating project "
                        "structure the agent did not understand."
                    ),
                    "NO_PATCH": (
                        "**Why this matters:** No code change was produced. The issue remains "
                        "unaddressed. This could be due to context window exhaustion, wrong "
                        "file paths, or a problem the model did not understand."
                    ),
                    "UNKNOWN_DIFF_FORMAT": (
                        "**Why this matters:** The patch content could not be parsed as a "
                        "standard unified Git diff. It cannot be safely applied or reviewed."
                    ),
                    "BROAD_SCOPE": (
                        "**Why this matters:** Many files changed in one patch increases "
                        "review burden and regression risk. Focused patches are safer."
                    ),
                }
                if f.code in _explanations:
                    st.markdown(_explanations[f.code])
    else:
        st.success("No flags raised — patch passed static preflight checks.")

    dec_css = {
        "BLOCK_FOR_REVIEW": "badge-block",
        "REVIEW": "badge-review",
        "PROCEED_TO_TESTS": "badge-proceed",
        "NO_PATCH": "badge-nopatch",
    }.get(r.decision, "badge-nopatch")
    st.markdown(
        f'<br><strong>Final decision: </strong>'
        f'<span class="badge {dec_css}">{r.decision}</span>',
        unsafe_allow_html=True,
    )
    st.markdown(
        '<div class="limit-box" style="margin-top:0.8rem">'
        '⚠️ This decision is based on static patch-shape rules only. '
        'It says nothing about whether the issue was fixed correctly.'
        '</div>',
        unsafe_allow_html=True,
    )

# ── Live patch inspector ──────────────────────────────────────────────────────
st.markdown('<div class="section-header">🧪 Inspect Any Git Diff</div>', unsafe_allow_html=True)
st.markdown(
    "Paste a unified Git diff below to run PatchGuard checks on it instantly. "
    "No data is sent anywhere — all analysis is local."
)

live_diff = st.text_area(
    "Paste a unified Git diff here",
    height=220,
    placeholder="diff --git a/src/example.py b/src/example.py\n--- a/src/example.py\n+++ b/src/example.py\n@@ -10,5 +10,6 @@\n ...",
    key="live_diff_input",
)
live_log = st.text_area(
    "Optional: paste agent log (for edit-failure counts)",
    height=80,
    placeholder="✗ Edit src/example.py failed\n✗ Edit src/example.py failed\n...",
    key="live_log_input",
)

if st.button("🔍 Analyse patch", type="primary"):
    if live_diff.strip():
        live_report = inspect("custom_patch", live_diff, live_log)
        l1, l2 = st.columns(2, gap="large")
        with l1:
            st.markdown("**Patch statistics**")
            st.markdown(
                f"Files: `{'`, `'.join(live_report.files) or 'none'}`  \n"
                f"Lines added: `+{live_report.lines_added}`  "
                f"Lines removed: `−{live_report.lines_removed}`"
            )
        with l2:
            st.markdown("**Findings**")
            if live_report.findings:
                for f in live_report.findings:
                    icon = "🔴" if f.severity == "block" else ("🟡" if f.severity == "warning" else "🔵")
                    st.markdown(f"{icon} **{f.code}** [{f.severity}] — {f.evidence}")
            else:
                st.success("No flags — patch passed static preflight checks.")
            dec_css2 = {
                "BLOCK_FOR_REVIEW": "badge-block",
                "REVIEW": "badge-review",
                "PROCEED_TO_TESTS": "badge-proceed",
                "NO_PATCH": "badge-nopatch",
            }.get(live_report.decision, "badge-nopatch")
            st.markdown(
                f'Decision: <span class="badge {dec_css2}">{live_report.decision}</span>',
                unsafe_allow_html=True,
            )
    else:
        st.warning("Please paste a non-empty Git diff first.")

# ── Export JSON ───────────────────────────────────────────────────────────────
st.markdown('<div class="section-header">💾 Export Findings</div>', unsafe_allow_html=True)
export_data = json.dumps(
    {"summary": summary, "reports": [r.to_dict() for r in reports]},
    indent=2,
)
st.download_button(
    label="⬇️ Download JSON findings",
    data=export_data,
    file_name="patchguard_findings.json",
    mime="application/json",
)

# ── Interpretation & Limitations ─────────────────────────────────────────────
st.markdown('<div class="section-header">📚 Interpretation & Limitations</div>', unsafe_allow_html=True)
st.markdown(
    """
| Limitation | Detail |
|---|---|
| **Retrospective only** | Replay examines already-saved traces. The guard was not present during original execution and did not influence those runs. |
| **Not a correctness oracle** | Large edits can be valid; small edits can be semantically wrong. Heuristics trigger human review — they do not pronounce correctness. |
| **No SWE-bench score** | No official benchmark evaluation ran. The 10 runs are an informal exercise, not a measured pass-rate experiment. |
| **False positives exist** | A legitimate large refactor would also trip `DESTRUCTIVE_DELETION`. Rules must be tuned against real data. |
| **Log counts are pattern matches** | Failure counts use regex on log text, not semantic analysis of agent state. |
| **Next experiment needed** | A controlled study should run the same model on fresh held-out issues with and without a live guard, measure verified resolutions, intervention rate, and false-positive blocks. |
"""
)

st.markdown(
    """
<hr style="border-color:#21262d;margin:1.5rem 0">
<div style="color:#8b949e;font-size:0.8rem;text-align:center">
PatchGuard · An independent project by Ali Jafar · Static patch review prototype
</div>
""",
    unsafe_allow_html=True,
)
