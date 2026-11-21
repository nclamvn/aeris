"""One digest-bound supervisor for every driver in the authorized plan."""
import hashlib,importlib.util,json,re
from pathlib import Path
AREA=Path(__file__).resolve().parent;REPO=AREA.parents[1]
PREVIOUS=REPO/'planning/betarc01/beta-clean-01-supervisor-a9.py'
PIN='2855c5d7de453ebea0d9c6380e08da6e30d3141fc938ee3167db061be95ac849'

def produce(candidate_sha, runtime_name):
 raw=PREVIOUS.read_bytes()
 if hashlib.sha256(raw).hexdigest()!=PIN:raise ValueError('INTEGRATED02_SUPERVISOR_PREIMAGE')
 sp=importlib.util.spec_from_file_location('retained_a9_supervisor',PREVIOUS);m=importlib.util.module_from_spec(sp);sp.loader.exec_module(m)
 source=m.authorized_source()
 def edit(a,b):
  nonlocal source
  if source.count(a)!=1:raise ValueError('INTEGRATED02_SUPERVISOR_EXACT:'+a[:96])
  source=source.replace(a,b,1)
 edit("A7 = REPO / 'planning/beta-clean-01/a9'",f"A7 = REPO / 'planning/beta-sim-integrated02/{runtime_name}'")
 edit("SELECTED = '8b466a64e6a32f6eda692240b2c4e9fb9027efda5d15bc7e2e7de5e50421e1b8'",f'SELECTED = {candidate_sha!r}')
 edit("'owner': 'planning/betasimrc02/g3live/owner.py'}","'owner': 'planning/betasimrc02/g3live/owner.py',\n           'observe': 'planning/betasimrc02/g3live/reboot_owner.py'}")
 edit("    if authorization is not None and kind in ('forensic', 'sdk'):","""    if kind == 'observe':
        path, digest = inputs['oldFault']
        storage, storage_sha = inputs['storage']
        argv += ['--image', inputs['image'], '--old-fault', path, '--old-fault-sha', digest,
                 '--storage-anchor', storage, '--storage-anchor-sha', storage_sha]
    if kind == 'owner' and role == 'integrated':
        path, digest = inputs['acceptedShort']
        argv += ['--accepted-short', path, '--accepted-short-sha', digest]
    if authorization is not None and kind in ('forensic', 'sdk'):""")
 edit("    if role == FIRST[-1] and dispatchable:","    from aeris_runtime.integrated_release import roles\n    selected_row = roles()[role]\n    if selected_row['driver'] in ('owner', 'observe') and dispatchable:")
 edit("        require_prerequisites('polygon', args.gate_proof, manifest, SELECTED)","        if selected_row['driver'] == 'owner':\n            require_prerequisites(selected_row['kind'], args.gate_proof, manifest, SELECTED)")
 edit("    return {'node': node, 'storage': storage, 'image': args.image or ('sha256:' + '0' * 64),\n            'gates': args.gate_proof}","""    old_fault = None
    if selected_row['driver'] == 'observe':
        prior = REPO / 'evidence/betarc01' / roles()['ap-reboot']['slot'] / 'reports/owner-terminal.json'
        if dispatchable:
            original, info = read_regular(prior, 32768, immutable=False)
            need(info.st_nlink == 1, 'INTEGRATED02_FAULT_ORIGINAL')
            old_fault = str(prior), sha(original)
        else:
            old_fault = str(prior), '0' * 64
    accepted_short = None
    if role == 'integrated':
        if dispatchable:
            from aeris_runtime.mission16 import verify_short
            path = REPO / 'evidence/betarc01/reports/beta-sim-integrated02-r2-short-acceptance.json'
            original, info = read_regular(path, 32768, immutable=False)
            need(info.st_nlink == 1, 'INTEGRATED02_ORIGINAL_SHORT_RECEIPT')
            accepted_short = str(path), sha(original)
            verify_short(*accepted_short, manifest, SELECTED, REPO)
        else:
            accepted_short = str(REPO / 'evidence/betarc01/reports/beta-sim-integrated02-r2-short-acceptance.json'), '0' * 64
    return {'node': node, 'storage': storage, 'image': args.image or ('sha256:' + '0' * 64),
            'gates': args.gate_proof, 'oldFault': old_fault, 'acceptedShort': accepted_short}""")
 # Installation needs a free pair; later roles legitimately keep the owned AVD
 # running. SDK verifier still checks each exact original binary every time.
 edit('def installed_sdk(spec):','def installed_sdk(spec, *, first):')
 edit("    with socket.socket() as console, socket.socket() as transport:\n        console.bind(('127.0.0.1', 5582))\n        transport.bind(('127.0.0.1', 5583))", "    if first:\n        with socket.socket() as console, socket.socket() as transport:\n            console.bind(('127.0.0.1', 5582))\n            transport.bind(('127.0.0.1', 5583))")
 edit('sdk = installed_sdk(runtime.spec)','sdk = installed_sdk(runtime.spec, first=role == FIRST[0])')
 edit("and (args.role == FIRST[-1] or (not args.image and not args.gate_proof))", "and (args.role in ('polygon','corridor','link-loss','ap-reboot','ap-observation','native-restart','integrated') or (not args.image and not args.gate_proof))")
 source=source.replace('40 * 2**20 + 84 * 1024','40 * 2**20 + 404 * 1024')
 source=source.replace('betasim25-repair05-', 'beta-sim-integrated02-r2-')
 source=source.replace('beta-clean-01-supervisor-a9.py','beta-sim-integrated02-r2-supervisor.py')
 source=source.replace('SOURCE_VERIFIED_SIX_ROLE_STAGE','SOURCE_VERIFIED_FIFTEEN_ROLE_MILESTONE')
 source=source.replace('EXACT_SIX_ROLE_PLAN','EXACT_FIFTEEN_ROLE_PLAN')
 compile(source,'<integrated02 supervisor>','exec',dont_inherit=True)
 return source.encode()

if __name__=='__main__':
 import argparse
 p=argparse.ArgumentParser();p.add_argument('--candidate-sha',required=True);p.add_argument('--runtime-name',required=True);a=p.parse_args()
 raw=produce(a.candidate_sha,a.runtime_name)
 out=REPO/'planning/betarc01/beta-sim-integrated02-r2-supervisor.py'
 if out.exists():raise ValueError('NO_OVERWRITE_SUPERVISOR')
 out.write_bytes(raw)
 print(json.dumps({'path':str(out),'sha256':hashlib.sha256(raw).hexdigest(),'bytes':len(raw)}))
