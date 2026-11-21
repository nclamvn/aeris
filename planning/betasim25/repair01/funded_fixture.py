"""ALREADY_FUNDED_LEDGER_DATA, never a real admission or execution permit.

Actual Budget.admit(mock=True), guards, accounting, MemberStage, writer, pack
and reader execute. Only isolated test DATA flags model an existing producer;
all OS processes are fatal and ADB command capture is explicitly synthetic.
"""
from pathlib import Path
from contextlib import contextmanager, ExitStack
from unittest.mock import patch
import hashlib, importlib.util, json, os, sys, tempfile

ROOT=Path(__file__).resolve().parents[3]
HERE=Path(__file__).resolve().parent
CID='19493346618306db86024d017840d586c92f48fa50a251181bcbf1b4f687a8f3'
CANDIDATE=ROOT/'evidence/nativejournal17/candidates'/CID
sys.dont_write_bytecode=True
sys.path[:0]=[str(CANDIDATE/'source'),str(ROOT)]
os.environ['AERIS_REPOSITORY_ROOT']=str(ROOT)
from aeris_runtime import emulator as ORIGINAL, metadata_budget as MB
from aeris_runtime import metadata_campaign as MC, integrated_release as IR, inventory
from aeris_runtime.campaign import Campaign
from aeris_runtime.member_pack import read_reference


class BoundaryStop(RuntimeError):pass


def overlay(name):
    path=HERE/(name+'.py');module_name='aeris_runtime.repair01_'+name
    spec=importlib.util.spec_from_file_location(module_name,path)
    module=importlib.util.module_from_spec(spec);sys.modules[module_name]=module
    spec.loader.exec_module(module)
    return module


@contextmanager
def funded(*,seed=True):
    with tempfile.TemporaryDirectory(prefix='component-',dir=HERE)as name,ExitStack()as stack:
        stack.enter_context(patch.dict(os.environ,{'AERIS_REPOSITORY_ROOT':str(ROOT),'AERIS_CANDIDATE_DIR':str(CANDIDATE),'AERIS_CANDIDATE_SHA256':CID}))
        home=Path(name);case=home/'evidence/betarc01/m4701';case.mkdir(parents=True)
        def actual():
            return {'metadataBytes':sum(p.stat().st_blocks*512 for p in home.rglob('*')if p.is_file())}
        budget=MB.MetadataBudget(case/'metadata-budget',inventory=actual,free=lambda:2**40,mock=True)
        with patch.object(IR,'enabled',return_value=False),patch.object(MC,'enabled',return_value=False):
            budget.admit()
        refused=False
        try:budget.require_real_actor()
        except ValueError as error:
            assert 'REAL_ACTOR_REQUIRES' in str(error);refused=True
        assert refused
        if seed:
            # Explicit test DATA. No production admit/guard/read method is stubbed.
            with budget._locked():
                state=budget._state();state['mockOnly']=False
                state['fixtureScope']='ALREADY_FUNDED_LEDGER_DATA_NOT_ADMISSION'
                state['releaseEscrow']={'release':CID}
                budget._save(state)
            budget.mock=False
        clock=Campaign.create(case/'campaign-clock.json',budget)
        yield {'home':home,'case':case,'budget':budget,'clock':clock,
               'inventory':actual,'mockGuardRefusedBeforeSeed':refused,
               'scope':'ALREADY_FUNDED_LEDGER_DATA_NOT_ANDROID_QUALIFICATION'}


def run_startup(module,world,*,cold=False,receipt_fsync_fault=False,capture_failure=False,boundary_reason='STOP_BEFORE_ANY_HEALTH_THREADS_OR_EMULATOR'):
    budget=world['budget'];spec=json.loads((ROOT/'planning/betasimrc02/runtime-betasim25/fresh-emulator-spec.json').read_bytes())
    calls=[];returned=[];faults=[];fsync=MB.os.fsync
    def capture(b,owner,argv,**kwargs):
        assert b is budget and owner=='guardian';calls.append(argv)
        if argv==[spec['ADB'],'start-server']:
            if capture_failure:budget.begin_failure_drain(RuntimeError('SYNTHETIC_ADB_OS_CAPTURE_FAILURE'))
            return {'stdout':b'','stderr':module.ADB_STARTUP_STDERR if cold else b'',
                    'exit':7 if capture_failure else 0,'captureComplete':True,
                    'failure':RuntimeError('SYNTHETIC_ADB_OS_CAPTURE_FAILURE')if capture_failure else None}
        assert argv==[spec['ADB'],'devices']
        frame=sys._getframe(1)
        while frame is not None and not(frame.f_code.co_name=='run'and frame.f_globals is vars(module)):
            frame=frame.f_back
        assert frame is not None;returned.append(frame.f_locals['adb_preparation'])
        raise BoundaryStop(boundary_reason)
    def sync(fd):
        current=getattr(budget.local,'member_publication',None)
        if receipt_fsync_fault and not faults and current is not None and Path(current[0]).name=='adb-server-setup.json':
            faults.append(True);raise OSError('SYNTHETIC_ADB_RECEIPT_FSYNC_FAILURE')
        return fsync(fd)
    with patch.object(MB,'capture_command',side_effect=capture),\
         patch.object(module.subprocess,'Popen',side_effect=AssertionError('NO_REAL_OS_PROCESS_ALLOWED'))as process,\
         patch.object(MB.os,'fsync',side_effect=sync):
        result=module.run(spec,world['case']/'guardian',world['clock'].path,world['inventory'],seconds=180,budget=budget)
    assert process.call_count==0
    failure=json.loads((world['case']/'guardian/failure.json').read_bytes())
    return {'exit':result,'failure':failure,'calls':calls,'returned':returned,
            'faultInjected':bool(faults),'realOSProcessCalls':process.call_count}
