"""Actual G3 dispatcher, mocked admission/authorization/actor boundary only."""
from pathlib import Path
from unittest.mock import patch
import contextlib, hashlib, importlib.util, io, json, os, sys, unittest

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
os.environ['AERIS_REPOSITORY_ROOT'] = str(ROOT)
sys.path[:0] = [str(HERE/'runtime/source'), str(ROOT)]


class RootDispatch(unittest.TestCase):
    def invoke(self, role='link-loss', extras=(), *, hold=False, inspect=False, admitted=True):
        path = HERE/'root.py'
        spec = importlib.util.spec_from_file_location('g3_root_test', path)
        m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(m)
        driver = HERE/('reboot_owner.py' if role=='ap-observation' else 'owner.py')
        pins = {str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest()
                for p in (path,driver)}
        selected=ROOT/'evidence/nativejournal17/candidates'/('a'*64)
        args=[str(path),'--candidate',str(selected),'--candidate-sha','a'*64,
              '--role',role,'--execute-authorization','mock-auth',
              '--execute-authorization-sha','b'*64,*extras]
        if inspect:args+=['--inspect']
        capture=[];previous=list(sys.path);stream=io.StringIO()
        try:
            with patch.dict(os.environ,{},clear=False), patch.object(sys,'argv',args), \
                 patch('aeris_runtime.candidate.load',return_value={
                    'label':'betasim-rc02-code-mock-hold' if hold else 'mock-new-g3',
                    'productInputClosure':{}}), \
                 patch('aeris_runtime.entry.module_origin_receipt'), \
                 patch('aeris_runtime.product_inputs.validate',return_value={'pins':pins}), \
                 patch('aeris_runtime.release_plan_h13.require_execution') as authorization, \
                 patch('planning.betasimrc02.g3live.admission.assess',return_value={
                    'diskWholeAdmitted':admitted,'artifactWholeAdmitted':True,
                    'metadataSourceInventoryAdmitted':True}), \
                 patch.object(m.runpy,'run_path',side_effect=lambda *a,**k:capture.append(list(sys.argv))), \
                 contextlib.redirect_stdout(stream):
                m.main()
                return capture,authorization.call_count,stream.getvalue()
        finally:sys.path[:]=previous

    def test_fault_dispatch_retains_source_role_run_profile_and_authorization(self):
        from aeris_runtime.release_plan_h13 import role
        for name in ('link-loss','ap-reboot','native-restart'):
            with self.subTest(name=name):
                calls,auth,_=self.invoke(name)
                self.assertEqual(len(calls),1);self.assertEqual(auth,1)
                self.assertEqual(calls[0][calls[0].index('--campaign-slot')+1],role(name)['slot'])
                self.assertEqual(calls[0][calls[0].index('--run')+1],role(name)['run'])
                self.assertEqual(calls[0][calls[0].index('--scenario')+1],str(HERE/'scenario.py'))
                self.assertEqual(calls[0][calls[0].index('--spec')+1],str(HERE/'fresh-emulator-spec.json'))

    def test_observer_has_its_own_driver_no_caller_run_or_duration(self):
        calls,auth,_=self.invoke('ap-observation')
        self.assertEqual(calls[0][0],str(HERE/'reboot_owner.py'))
        self.assertNotIn('--seconds',calls[0]);self.assertNotIn('--run',calls[0])
        self.assertEqual(auth,1)

    def test_code_mock_package_cannot_execute(self):
        with self.assertRaisesRegex(SystemExit,'CODE_MOCK_PACKAGE'):
            self.invoke(hold=True)

    def test_readonly_inspection_never_dispatches_or_authorizes(self):
        calls,auth,out=self.invoke(hold=True,inspect=True,admitted=False)
        self.assertEqual(calls,[]);self.assertEqual(auth,0)
        self.assertFalse(json.loads(out)['actorsStarted'])

    def test_refused_admission_and_role_override_do_not_dispatch(self):
        with self.assertRaisesRegex(ValueError,'ADMISSION'):
            self.invoke(admitted=False)
        for extra in (['--seconds','760'],['--campaign-slot','g541'],['--spec','foreign']):
            with self.subTest(extra=extra),self.assertRaisesRegex(ValueError,'OVERRIDE'):
                self.invoke(extras=extra)

    def test_duplicate_identity_refuses(self):
        with self.assertRaisesRegex(SystemExit,'DUPLICATE_IDENTITY'):
            self.invoke(extras=['--role','native-restart'])


if __name__=='__main__':unittest.main()
