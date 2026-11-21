"""Mock integration of the source delta through the existing launch transaction.

Production class methods are replaced only in this disposable subprocess.
The original A9 ZIP and its files stay unchanged. This is a draft integration
check and cannot qualify a release or a real actor.
"""

from contextlib import contextmanager
import importlib.util
import json
from pathlib import Path
import sys
import types
from unittest.mock import patch

AREA = Path(__file__).resolve().parent
A9 = AREA.parent / 'beta-clean-01/a9'
sys.path[:0] = [str(AREA), str(A9)]
from source_delta import apply
from build import initialize, BASE_PATH, BUNDLE
from polygon_capsule import load, sha


def import_file(name, path):
    spec=importlib.util.spec_from_file_location(name,path)
    module=importlib.util.module_from_spec(spec)
    sys.modules[name]=module
    spec.loader.exec_module(module)
    return module


adapter=import_file('draft_a9_adapter', A9/'test_launcher.py')
sys.path.insert(0,str(A9))
import launcher


def worker(home, mode, exercise):
    chosen=launcher.use_selected
    stages=[]

    @contextmanager
    def draft_selection(path,source):
        with chosen(path,source):
            from aeris_runtime import metadata_budget
            delta=apply(source)
            compiled=compile(delta['aeris_runtime/metadata_budget.py'],'<draft metadata_budget.py>','exec',dont_inherit=True)
            codes={c.co_name:c for c in compiled.co_consts if isinstance(c,types.CodeType)}
            methods={c.co_name:c for c in codes['MetadataBudget'].co_consts if isinstance(c,types.CodeType)}
            initial={c.co_name:c for c in codes['_BaselineClaim'].co_consts if isinstance(c,types.CodeType)}
            helper=import_file('aeris_runtime.prepared_admission',AREA/'prepared_admission.py')
            original_prepare,original_consume=helper.prepare,helper.consume

            def prepare(*args,**kwargs):
                result=original_prepare(*args,**kwargs)
                stages.append('prepare')
                return result

            def consume(*args,**kwargs):
                result=original_consume(*args,**kwargs)
                stages.append('consume')
                return result

            with patch.object(metadata_budget.MetadataBudget,'admit',
                              types.FunctionType(methods['admit'],vars(metadata_budget))), \
                 patch.object(metadata_budget.MetadataBudget,'admit_with_baseline',
                              types.FunctionType(methods['admit_with_baseline'],vars(metadata_budget))), \
                 patch.object(metadata_budget._BaselineClaim,'__init__',
                              types.FunctionType(initial['__init__'],vars(metadata_budget))), \
                 patch.object(helper,'inventory_roots',lambda inventory:(home,)), \
                 patch.object(helper,'prepare',prepare), patch.object(helper,'consume',consume):
                yield
    try:
        with patch.object(launcher,'use_selected',draft_selection):
            result=adapter.worker(home,mode,exercise)
        if mode=='valid':
            assert stages==['prepare','consume'],stages
        result['draftAdmissionStages']=stages
        result['draftMethodsSubstituted']=True
        result['releaseQualification']=False
        return result
    finally:
        sys.modules.pop('aeris_runtime.prepared_admission',None)


if __name__=='__main__':
    launch_fixture_worker=worker
    # The pinned test's subprocess entry must return to this file. Its root
    # guard and cleanup therefore refer to the milestone's disposable tree.
    body=adapter.suite_source()
    body=body.replace(b'A8 = HERE', ("A8 = Path("+repr(str(A9))+")").encode(),1)
    body=body.replace(b'REPO = HERE.parents[2]', b'REPO = A8.parents[2]', 1)
    namespace=globals()
    namespace['__file__']=str(AREA/'test_draft_transaction.py')
    exec(compile(body,namespace['__file__'],'exec'),namespace)
