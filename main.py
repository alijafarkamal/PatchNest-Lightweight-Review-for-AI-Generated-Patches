"""Command-line replay: python main.py --zip data/saved_runs.zip."""
import argparse
import json
from pathlib import Path
from patchguard.core import analyze_submission_zip, summarize, inspect


def main():
    parser = argparse.ArgumentParser(description='Replay static safety checks over saved agent traces.')
    parser.add_argument('--zip', default='data/saved_runs.zip')
    parser.add_argument('--json', help='Optional path for machine-readable output')
    parser.add_argument('--patch', help='Inspect a standalone git diff instead of a replay ZIP')
    parser.add_argument('--log', help='Optional agent log to inspect with --patch')
    args = parser.parse_args()
    if args.patch:
        patch_text = Path(args.patch).read_text(encoding='utf-8', errors='replace')
        log_text = Path(args.log).read_text(encoding='utf-8', errors='replace') if args.log else ''
        reports = [inspect(Path(args.patch).stem, patch_text, log_text)]
    else:
        reports = analyze_submission_zip(args.zip)
    for r in reports:
        reasons = ', '.join(f.code for f in r.findings) or 'none'
        print(f'{r.instance_id:35} {r.decision:20} +{r.lines_added}/-{r.lines_removed}  {reasons}')
    print('\nSUMMARY:', json.dumps(summarize(reports), indent=2))
    if args.json:
        with open(args.json, 'w', encoding='utf-8') as f:
            json.dump({'summary': summarize(reports), 'reports': [r.to_dict() for r in reports]},
                      f, indent=2)
        print(f'Saved {args.json}')


if __name__ == '__main__':
    main()
