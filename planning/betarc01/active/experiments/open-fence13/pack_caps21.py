#!/usr/bin/env python3
"""Ordinary immutable derivative for the single authorized 21/101 MiB m1805 slot."""
import argparse
from contextlib import contextmanager
import json
import os
from pathlib import Path
import subprocess
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
import pack_qpush as qpush
import pack_derivative as first

HERE,ROOT,ARTIFACTS=qpush.HERE,qpush.ROOT,qpush.ARTIFACTS
PARENT_SHA='8681fc419e6941690cc150a02e5a8c892130074cda969356f40d24f54b9b9afb'
PARENT=ARTIFACTS/PARENT_SHA
LABEL='open-fence13-m1805-caps21-101'
SLOT,RUN=qpush.SLOT,qpush.RUN
MIB=2**20
ASSETS=(*first.ASSETS,*(f'aeris_runtime/{name}' for name in (
    'candidate.py','metadata_budget.py','pipeline_contract.py','assets/resource-policy.json',
    'release_plan_h13.py','product_runtime.py','emulator.py','preview10.py')))
ADDED={'aeris_runtime/fence13_scope.py'}
digest=first.digest


def extra_inputs():
    return {str((HERE/name).relative_to(ROOT)) for name in
            ('owner_fence13_caps21.py','pack_caps21.py','fence13_scope_source.py')}


def need(value, reason):
    if not value:
        raise ValueError('FENCE13_CAPS21_PACK_'+reason)


@contextmanager
def stage(parent,previous,base,inputs,contract):
    graph=parent['productInputClosure']
    updated=inputs.discover(graph['entrypoints'],set(graph['readInputs']) | extra_inputs())
    need(updated['moduleInputs']==graph['moduleInputs']
         and all(updated['pins'].get(key)==value for key,value in graph['pins'].items()),'PARENT_GRAPH')
    with qpush.stage(previous,base,inputs,contract) as (source,_):
        need(all(digest((source/key).read_bytes())==value for key,value in parent['sourceSHA256'].items()),
             'REBUILT_EXACT_QPUSH')
        package=source/'aeris_runtime'

        def write(name, value):
            p=package/name
            if p.exists():
                p.chmod(0o600)
            p.write_bytes(value)

        def replace(name, old, new):
            raw=(package/name).read_bytes()
            old=old.encode()
            need(raw.count(old)==1,'EXACT_SOURCE_PREIMAGE:'+name)
            write(name,raw.replace(old,new.encode(),1))

        def insert(name, marker, addition):
            replace(name,marker,addition+marker)

        replace('candidate.py','CAP=20*MIB','CAP=21*MIB')
        replace('metadata_budget.py','CAP=100*MIB','CAP=101*MIB')
        insert('metadata_budget.py',"  if '..'in self.root.parts",
               '  if not mock:\n   from .fence13_scope import check_ledger\n   check_ledger(self.root)\n')
        replace('metadata_budget.py',' def require_real_actor(self):\n',
                ' def require_real_actor(self):\n  from .fence13_scope import check_ledger\n  check_ledger(self.root)\n')

        policy=json.loads((package/'assets/resource-policy.json').read_bytes())
        campaign=policy['campaign']
        short=policy['cases']['180']['budget']
        need((campaign['globalMetadataCapBytes'],campaign['newIsolatedAPKAndArchiveReserve'],
              short['categories']['globalMetadata'],short['categories']['newIsolatedAPKAndArchiveReserve'])
             ==(100*MIB,20*MIB,100*MIB,20*MIB),'RESOURCE_PREIMAGE')
        campaign.update(globalMetadataCapBytes=101*MIB,newIsolatedAPKAndArchiveReserve=21*MIB)
        campaign['taskHardPeakBytes']+=2*MIB
        short['categories'].update(globalMetadata=101*MIB,newIsolatedAPKAndArchiveReserve=21*MIB)
        for key in ('taskHardPeakBytes','requiredFreeBytes'):
            short[key]+=2*MIB
        write('assets/resource-policy.json',contract.encoded(policy))

        replace('pipeline_contract.py','type(cap)is not int or not 0<cap<2**63',
                'type(cap)is not int or cap!=21*2**20')
        replace('pipeline_contract.py','any(type(v)is not int or v!=cap for v in reserves.values())',
                "any(type(v)is not int for v in reserves.values())or reserves!={'campaign':cap,'180':cap,'760':20*2**20,'1960':20*2**20}")
        replace('pipeline_contract.py','cap!=100*2**20','cap!=101*2**20')
        replace('pipeline_contract.py',"any(c['budget']['categories']['globalMetadata']!=cap or ",
                "any(c['budget']['categories']['globalMetadata']!=(cap if n=='180'else 100*2**20) or ")
        replace('pipeline_contract.py',"for c in policy._DATA['cases'].values()):raise ValueError('HOST_METADATA_RESOURCE_POLICY_CAP_OR_RESERVE_MISMATCH')",
                "for n,c in policy._DATA['cases'].items()):raise ValueError('HOST_METADATA_RESOURCE_POLICY_CAP_OR_RESERVE_MISMATCH')")
        insert('release_plan_h13.py'," r=role(name);repo=repository();p=Path(path or'').absolute();",
               ' from .fence13_scope import check_role\n check_role(name)\n')
        insert('product_runtime.py','  self.repo=repository();self.candidate=Path(candidate).resolve();',
               '  from .fence13_scope import check_case,check_owner_entry\n  check_owner_entry();check_case(evidence,planning,spec,seconds)\n')
        replace('product_runtime.py',' def create_case(self,run,*,seconds):\n',
                ' def create_case(self,run,*,seconds):\n  from .fence13_scope import RUN\n  need(run==RUN,"EXACT_AUTHORIZED_FORENSIC_RUN")\n')
        insert('preview10.py',' from .mission16 import nominal_duration\n',
               ' from .fence13_scope import check_case\n check_case(evidence,planning,spec,seconds)\n')
        replace('emulator.py','def run(spec,root,campaign_clock,inventory,*,seconds,budget=None):\n global STOP,FAILED_DISPOSAL\n',
                'def run(spec,root,campaign_clock,inventory,*,seconds,budget=None):\n global STOP,FAILED_DISPOSAL\n from .fence13_scope import check_guardian\n check_guardian(spec,root,campaign_clock,inventory,seconds)\n')
        replace('emulator.py',
                "a=p.parse_args();spec=json.loads(Path(a.spec).read_bytes());signal.signal(signal.SIGTERM,stop);",
                "a=p.parse_args();from .fence13_scope import check_case,check_guardian_entry;check_guardian_entry();check_case(a.evidence,a.planning,a.spec,a.seconds);spec=json.loads(Path(a.spec).read_bytes());signal.signal(signal.SIGTERM,stop);")
        write('fence13_scope.py',(HERE/'fence13_scope_source.py').read_bytes())
        write('assets/product-input-closure.json',contract.encoded(updated))
        pins=json.loads((package/'assets/pipeline-writer-pins.json').read_bytes())
        pins['productInputClosure']=updated
        pins['sourceSHA256']=contract.source_pins(package)
        pins['sites']=contract.sites(package,include_source_sha=False)
        # Original policy verifier reads the new staged source and returns its exact expectation.
        child_env={**os.environ,'PYTHONPATH':os.pathsep.join((str(source),str(ROOT)))}
        health=subprocess.run([sys.executable,'-P','-B','-c',
            'import json; from aeris_runtime.pipeline_contract import health_contract; print(json.dumps(health_contract()))'],
            cwd=ROOT,env=child_env,check=True,capture_output=True,timeout=30)
        need(not health.stderr,'STAGED_HEALTH_STDERR')
        pins['healthContract']=json.loads(health.stdout)
        write('assets/pipeline-writer-pins.json',contract.encoded(pins))
        yield source,updated,child_env


def main():
    p=argparse.ArgumentParser(allow_abbrev=False)
    p.add_argument('mode',choices=('describe','preview','freeze'))
    p.add_argument('--qa-gate',type=Path)
    a=p.parse_args()
    if (a.mode=='describe')!=(a.qa_gate is None):
        p.error('preview and freeze require independent QA gate')
    os.environ.update(AERIS_REPOSITORY_ROOT=str(ROOT),AERIS_CANDIDATE_DIR=str(PARENT),
                      AERIS_CANDIDATE_SHA256=PARENT_SHA,PYTHONDONTWRITEBYTECODE='1')
    sys.path[:0]=[str(PARENT/'source'),str(ROOT)]
    from aeris_runtime import candidate, product_inputs, pipeline_contract
    parent=candidate.load(PARENT,PARENT_SHA)
    previous=candidate.load(qpush.PARENT,qpush.PARENT_SHA)
    base=candidate.load(first.PARENT,first.PARENT_SHA)
    pipeline_contract.require_closed_contract()
    receipt=PARENT/'native-build-receipt.json'
    with stage(parent,previous,base,product_inputs,pipeline_contract) as (source,graph,env):
        keys=set(parent['sourceSHA256'])|ADDED
        expected={'scope':'SOURCE_DESCRIPTION_NOT_INDEPENDENT_GATE_NOT_AUTHORIZATION',
                  'parentSHA256':PARENT_SHA,'sourceSHA256':{key:digest((source/key).read_bytes()) for key in sorted(keys)},
                  'nativeBuildReceiptSHA256':digest(receipt.read_bytes()),'productSourceSHA256':graph['pins']}
        if a.mode=='describe':
            command='from aeris_runtime.pipeline_contract import require_closed_contract; require_closed_contract()'
            out=subprocess.run([sys.executable,'-P','-B','-c',command],cwd=ROOT,env=env,
                               capture_output=True,check=True,timeout=30)
            need(not out.stdout and not out.stderr,'STAGED_CONTRACT_OUTPUT')
            print(json.dumps(expected,sort_keys=True))
            return
        command='''from pathlib import Path
import json,sys
from aeris_runtime.candidate import freeze
from aeris_runtime.pipeline_contract import require_closed_contract
require_closed_contract()
root, receipt, gate, label, mode=sys.argv[1:]
print(json.dumps(freeze(Path(root),Path(receipt),Path(gate),label=label,preview_only=mode=='preview'),sort_keys=True))
'''
        out=subprocess.run([sys.executable,'-P','-B','-c',command,str(ARTIFACTS),str(receipt),
                            str(a.qa_gate.resolve()),LABEL,a.mode],cwd=ROOT,env=env,
                           capture_output=True,check=False,timeout=60)
        if out.returncode:
            sys.stderr.buffer.write(out.stderr)
            raise SystemExit(out.returncode)
        need(not out.stderr,'STAGED_FREEZE_STDERR')
        print(out.stdout.decode().strip())


if __name__=='__main__':
    main()
