# Project walkthrough

Start the dashboard from the repository root:

```bash
python3 -m streamlit run app.py
```

1. Show the ten saved attempts: four produced patches, six did not, and no official correctness evaluation is available.
2. Open `sympy__sympy-15809`. Compare four added lines with 4,613 removed lines. Explain the destructive-deletion, large-change, and test-only findings.
3. Open `django__django-14765`. Show the 823 removed lines and repeated failed edit calls.
4. Compare `pallets__flask-5014`. Its four added lines pass the static rules, but the proposed fix still needs behavioral tests.
5. Paste a conventional Git diff into the inspector, optionally add a log, and run analysis.
6. Download the JSON findings and compare them with `python3 main.py --json results.json`.

The main distinction to explain is between producing a patch, passing static preflight, and passing repository tests. This prototype implements the middle step over saved outputs.
