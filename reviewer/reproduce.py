#!/usr/bin/env python3
"""Reproduce the self-contained R51-SR1 evidence without network access."""
from pathlib import Path
import argparse, csv, hashlib, json, subprocess, sys

ROOT = Path(__file__).resolve().parent
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--core-only', action='store_true', help='Standard-library calculations; omit predictive model refits')
parser.add_argument('--gem-raw-dir', type=Path, help='Optional exact authorized provider workbook directory')
args = parser.parse_args()
if args.core_only and args.gem_raw_dir:
    parser.error('--gem-raw-dir cannot be combined with --core-only')

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

manifest = json.loads((ROOT/'FILE_MANIFEST.json').read_text())
for row in manifest['files']:
    path = ROOT/row['path']
    if not path.is_file() or digest(path) != row['sha256']:
        raise AssertionError('Release file missing or changed: '+row['path'])

logs = ROOT/'run_logs'
logs.mkdir(exist_ok=True)
checks = []

def run(name, relative, *extra):
    proc = subprocess.run([sys.executable, str(ROOT/relative), *map(str,extra)],
                          cwd=ROOT, capture_output=True, text=True)
    log = logs/(name+'.txt')
    log.write_text(proc.stdout+proc.stderr)
    checks.append({'module':name,'exit_code':proc.returncode,'log':'run_logs/'+log.name})
    print(name+': '+('PASS' if proc.returncode == 0 else 'FAIL'), flush=True)
    if proc.returncode:
        raise RuntimeError('Replay failed; inspect '+str(log))
    return proc.stdout

def compare_tables(module):
    compared = []
    for expected in sorted((ROOT/module/'expected').glob('*.csv')):
        actual = ROOT/module/'results'/expected.name
        if not actual.is_file():
            raise AssertionError('Missing calculated table: '+str(actual))
        with actual.open(newline='',encoding='utf-8-sig') as a, expected.open(newline='',encoding='utf-8-sig') as b:
            if list(csv.reader(a)) != list(csv.reader(b)):
                raise AssertionError('Calculated rows differ: '+module+'/'+expected.name)
        compared.append(expected.name)
    return compared

run('aggregate','aggregate/replay.py')
run('ledger','ledger/audit.py')
ledger_tables = compare_tables('ledger')
run('monthly','monthly/replay_s20.py')
run('effect_robustness','effect_robustness/code/run_all.py')
inst = ROOT/'institutional_temporal/outputs'
frozen_inst = {p.name:digest(p) for p in inst.iterdir() if p.is_file()}
run('institutional','institutional_temporal/code/build_institutional_case.py')
run('temporal_transfer','institutional_temporal/code/run_temporal_transfer.py')
for name, sha in frozen_inst.items():
    if digest(inst/name) != sha:
        raise AssertionError('Institutional/transfer output changed: '+name)
run('uk','uk/replay.py')
run('clinical','clinical/replay.py')
run('matched_abstention','matched_abstention/replay.py')
policy_tables = compare_tables('matched_abstention')
math = json.loads(run('mathematics','mathematics/verify_math.py'))
assert math['status'] == 'PASS' and math['total'] == 296506
if args.core_only:
    run('legacy_restored','legacy/restored/code/replay.py')
    run('legacy_information','legacy/information_recovery/code/build.py')
    run('legacy_information_verify','legacy/information_recovery/code/verify.py')
    run('legacy_recheck','legacy/information_recovery/code/verify_recheck.py')
    run('clinical_flags','legacy/clinical_review_flags/verify.py')
else:
    extra = ['--gem-raw-dir',str(args.gem_raw_dir.resolve())] if args.gem_raw_dir else []
    run('legacy_full','legacy/run_all.py',*extra)

qa = {'status':'PASS','version':'R51-SR1','python':sys.version.split()[0],
      'release_files_verified':len(manifest['files']),'modules':checks,
      'ledger_reference_tables':ledger_tables,'matched_abstention_reference_tables':policy_tables,
      'institutional_transfer_files_unchanged':len(frozen_inst),
      'mathematical_assertions':math['total'],
      'predictive_refit':not args.core_only,'gem_original_source_replay':bool(args.gem_raw_dir),
      'browser_tests':'archived code and logs supplied; not run',
      'eia_22_original_workbooks':'optional parser supplied; not run by this command',
      'scope':'Selected-field, derived-label and aggregate calculations; not independent institutional or outcome validation.'}
(ROOT/'REPLAY_QA.json').write_text(json.dumps(qa,indent=2)+'\n')
print(json.dumps({k:v for k,v in qa.items() if k not in ('modules','ledger_reference_tables','matched_abstention_reference_tables')},indent=2))
