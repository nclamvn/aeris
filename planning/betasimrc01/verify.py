"""Bounded self-verification with append-only original outputs; no runtime actors."""
from pathlib import Path
import datetime
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
EVIDENCE = ROOT/'evidence/betasimrc01'


def main():
    if shutil.disk_usage(ROOT).free < 10*2**30 + 64*2**20:
        raise SystemExit('DISK_FLOOR_PLUS_MOCK_RESERVE')
    EVIDENCE.mkdir(exist_ok=True)
    number = 1
    while (EVIDENCE/f'verification{number:02d}').exists(): number += 1
    out = EVIDENCE/f'verification{number:02d}'
    out.mkdir()
    commands = dict(
        contractAndOriginalReplay=[sys.executable,'-B','-m','unittest',
                                  'planning.betasimrc01.test_control','planning.betasimrc01.test_genesis','-v'],
        actualProductWithMockProviders=['node','--test','--test-reporter=tap',
                                       'planning/betaandroid01/terminal.test.mjs','planning/betaandroid01/session.test.mjs'],
        freshRunnerFaults=[sys.executable,'-B','-m','unittest','discover','-s',
                          'planning/betarc01/fresh-registry17','-p','test_*.py','-v'],
        readOnlyAdmission=[sys.executable,'-B',str(HERE/'audit.py')])
    results = {}
    for name, argv in commands.items():
        try:
            p = subprocess.run(argv,cwd=ROOT,capture_output=True,timeout=60,
                               env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'})
            status, stdout, stderr = p.returncode, p.stdout, p.stderr
        except subprocess.TimeoutExpired as error:
            status, stdout, stderr = None, error.stdout or b'', error.stderr or b''
        for suffix, raw in (('stdout',stdout),('stderr',stderr)):
            with (out/f'{name}-{suffix}.bin').open('xb') as f:
                f.write(raw);f.flush();os.fsync(f.fileno())
        results[name] = dict(argv=argv,exit=status,stdoutBytes=len(stdout),stderrBytes=len(stderr),
                             stdoutSHA256=hashlib.sha256(stdout).hexdigest(),
                             stderrSHA256=hashlib.sha256(stderr).hexdigest())
        if name == 'readOnlyAdmission' and status == 0:
            results[name]['audit'] = json.loads(stdout)
        if name != 'readOnlyAdmission':
            match = re.search(rb'Ran (\d+) tests?',stderr) or re.search(rb'# tests (\d+)',stdout)
            results[name]['scenarios'] = int(match[1]) if match else None
        print(json.dumps(dict(check=name,exit=status,scenarios=results[name].get('scenarios'))),flush=True)
    report = dict(format='aeris-betasimrc01-self-verification',version=1,
                  atUTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),
                  checks=results,independentReviewer=False,actualAndroid=False,actualSITL=False,
                  runtimeAcceptance=False,
                  overallStatus='NOT_READY_G0_BLOCKED',
                  codeMockStatus='PASS' if all(x['exit']==0 for x in results.values()) else 'FAIL',
                  uniqueScenarioCount=sum(x.get('scenarios') or 0 for x in results.values()),
                  sourcePins={str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest()
                              for p in sorted(HERE.glob('*')) if p.is_file()},
                  temporaryCompilerOrProjectCopiesCreated=False,
                  noHistoricalGateCredits=True)
    with (out/'report.json').open('x') as f:
        json.dump(report,f,indent=2);f.write('\n');f.flush();os.fsync(f.fileno())
    print(json.dumps(dict(report=str((out/'report.json').relative_to(ROOT)),
                          codeMockStatus=report['codeMockStatus'],
                          uniqueScenarios=report['uniqueScenarioCount'],
                          overallStatus=report['overallStatus'])))
    return 0 if report['codeMockStatus']=='PASS' else 1


if __name__ == '__main__': raise SystemExit(main())
