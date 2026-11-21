"""Genuine validator DATA for the actual publication continuation.
No fake C0 directory, virtual filesystem, admission PASS callback or actor.
The proposed manifest is explicitly NOT a signed/published/accepted candidate.
"""
from pathlib import Path
from types import SimpleNamespace
import copy,hashlib,importlib,json,os,sys
ROOT=Path(__file__).resolve().parents[4];AREA=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(AREA/'runtime/source'),str(ROOT)];os.environ['AERIS_REPOSITORY_ROOT']=str(ROOT);sys.dont_write_bytecode=True
E=importlib.import_module('planning.betasimrc02.runtime-genesis17.entry')
R=importlib.import_module('planning.betasimrc02.runtime-genesis17.reader_contract')
H=importlib.import_module('planning.betasimrc02.runtime-genesis17.history_phase')
L=importlib.import_module('planning.betasimrc02.runtime-genesis17.lifecycle')
def checked_context():
 from aeris_runtime.candidate import load
 from aeris_runtime.entry import module_origin_receipt
 from aeris_runtime.integrated_release import config,roles
 from aeris_runtime.pipeline_contract import require_closed_contract
 from aeris_runtime.product_inputs import validate,CONTRACT
 from aeris_runtime.monitor import host_power
 from aeris_runtime.paths import PACKAGE_ROOT
 base_id='d6e30e16af351450cd94f1d2dd19e1eef138ae78fa937b13cc60248f5dbed0b1';base=ROOT/'evidence/nativejournal17/candidates'/base_id
 original=load(base,base_id)  # Real old candidate/native verification, not new acceptance.
 graph=validate();contract=require_closed_contract();origin=module_origin_receipt(AREA/'runtime')
 proposed=copy.deepcopy(original);proposed['sourceSHA256']={'aeris_runtime/'+str(p.relative_to(PACKAGE_ROOT)):hashlib.sha256(p.read_bytes()).hexdigest()for p in PACKAGE_ROOT.rglob('*')if p.is_file()and'__pycache__'not in p.parts};proposed['productInputClosure']=graph;proposed['productSourceSHA256']=graph['pins']
 spec=ROOT/config()['profileSpec'];raw=spec.read_bytes();reader=R.rehearse(SimpleNamespace(repo=ROOT,manifest=proposed,spec_path=spec,specSHA256=hashlib.sha256(raw).hexdigest(),spec=json.loads(raw)))
 preserved=E.owned_preserved_failed_slot(graph);admission=E.admission_assess('fresh-install');power=host_power();eligibility=H.support_contract(graph)
 q=E.supervisor_prefix_budget(['fresh-install'],'fresh-install',allocated=L.physical(L.ENVELOPE_ROOT),source_eligibility=eligibility)
 candidate=hashlib.sha256(json.dumps(proposed,sort_keys=True,separators=(',',':')).encode()).hexdigest()
 args=SimpleNamespace(candidate=candidate,role='fresh-install',through='fresh-install',inspect_prefix_budget=False,node=None,image=None,storage_anchor=None,storage_anchor_sha=None,accepted_short=None,accepted_short_sha=None,old_fault=None,old_fault_sha=None,gate_proof=[],approved_source=[])
 return {'args':args,'planned':roles()['fresh-install'],'selected':ROOT/'evidence/nativejournal17/candidates'/candidate,'contract':contract,'reader':reader,'preserved':preserved,'admission':admission,'power':power,'q':q,'source_eligibility':eligibility,'fixtureProvenance':{'kind':'GENUINE_PROPOSED_SOURCE_VALIDATOR_DATA_NOT_CANDIDATE_QUALIFICATION','oldCandidateVerified':base_id,'stageModuleOrigins':origin,'candidatePublished':False,'actorStarted':False}}
