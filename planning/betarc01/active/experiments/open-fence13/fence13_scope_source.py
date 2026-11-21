"""Copied unchanged into the isolated candidate as its pre-actor slot boundary."""
import hashlib
import json
import os
from pathlib import Path
import sys

from .paths import PACKAGE_ROOT, repository

SLOT = 'm1805'
RUN = 'beta-rc01-forensic-fence13-qpush'
SPEC_SHA = 'ee08d7cfa112cc62a680e3e79ffc929e1b49c6d78decf8bbed3e9b7d70b7e2cb'
OWNER = 'planning/betarc01/active/experiments/open-fence13/owner_fence13_caps21.py'


def need(condition, name):
    if not condition:
        raise ValueError('FENCE13_CAPS21_'+name)


def scoped_root():
    return repository()/'evidence/betarc01'/SLOT


def check_owner_entry():
    need(Path(sys.argv[0]).absolute() == repository()/OWNER, 'EXACT_DRIVER_ONLY')


def check_role(name):
    need(name == 'forensic', 'FORENSIC_ROLE_ONLY')
    check_owner_entry()


def check_case(root, planning, spec, seconds):
    repo = repository()
    declared = repo/'evidence/nativejournal17/emulator-spec.json'
    need(Path(root).absolute() == scoped_root() and Path(planning).absolute() == repo/'planning/betarc01'
         and Path(spec).absolute() == declared and not any(p.is_symlink() for p in (declared,*declared.parents))
         and hashlib.sha256(declared.read_bytes()).hexdigest() == SPEC_SHA
         and type(seconds) is int and seconds == 180, 'EXACT_SLOT_SPEC_AND_DURATION')


def check_guardian_entry():
    pid = os.environ.get('AERIS_RUNTIME_OWNER_PID','')
    need(Path(sys.argv[0]).absolute() == PACKAGE_ROOT/'emulator.py'
         and pid == str(os.getppid()), 'EXACT_GUARDIAN_AND_PARENT')


def check_ledger(root):
    need(Path(root).absolute() == scoped_root()/'metadata-budget', 'EXACT_REAL_LEDGER')
    if Path(sys.argv[0]).absolute() == PACKAGE_ROOT/'emulator.py':
        check_guardian_entry()
    else:
        check_owner_entry()


def check_guardian(spec, root, campaign, inventory, seconds):
    check_guardian_entry()
    repo = repository()
    declared = repo/'evidence/nativejournal17/emulator-spec.json'
    check_case(inventory.evidence, inventory.planning, declared, seconds)
    need(Path(root).absolute() == scoped_root()/'guardian'
         and Path(campaign).absolute() == scoped_root()/'campaign-clock.json'
         and spec == json.loads(declared.read_bytes())
         and spec['argv'][3:5] == ['-port','5582']
         and inventory.avd == Path(spec['AVD']).resolve(), 'EXACT_OWNED_GUARDIAN_SPEC')
