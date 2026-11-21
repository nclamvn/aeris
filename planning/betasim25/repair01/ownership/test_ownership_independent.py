"""Independent actual functions and owned FS/Node FD fixtures, no admission."""
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import copy,hashlib,json,os,select,subprocess,sys,tempfile,time,unittest
sys.path.insert(0,str(Path(__file__).resolve().parent))
import test_ownership_builder as T
H=T.H;R=T.R;F=T.F
HERE=Path(__file__).resolve().parent
NODE=HERE.parent/'propagation/node'

class OwnershipIndependent(unittest.TestCase):
    def test_registry_cold_typed_tamper_replay_and_no_false_activation(self):
        with T.fixture()as(home,fence):
            receipt,secret=T.publish_data(home,fence)
            registry=home/'registry';original={p.name:p.read_bytes()for p in registry.iterdir()}
            prepared,head=H._read_registry(registry)
            self.assertEqual(head,receipt['registrySHA256']);self.assertFalse(receipt['actorAuthorityGranted'])
            self.assertEqual(H._ACTIVATIONS,{})
            cases=[('PREPARED.json','registryChargeBytes',24576.0),
                   ('COMMITTED.json','sequence',2.0),('PREPARED.json','authorityRestorable',0),
                   ('COMMITTED.json','activationSHA256','z'*64)]
            for name,key,value in cases:
                doc=json.loads(original[name]);doc[key]=value;(registry/name).write_bytes(H.canonical(doc))
                with self.subTest(field=key),self.assertRaises(ValueError):H._read_registry(registry)
                (registry/name).write_bytes(original[name])
            (registry/'SEALED.json').write_bytes(b'{"sequence":8,'+original['SEALED.json'][1:])
            with self.assertRaisesRegex(ValueError,'DUPLICATE'):H._read_registry(registry)
            (registry/'SEALED.json').write_bytes(original['SEALED.json'])
            with self.assertRaisesRegex(ValueError,'NO_REPLAY_OR_RESTART'):T.publish_data(home,fence)
            self.assertEqual(original,{p.name:p.read_bytes()for p in registry.iterdir()})
            self.assertEqual(H._ACTIVATIONS,{})

    def test_source_quarantine_purpose_cut_and_unissued_transition_refuse(self):
        model=T.model();state={'remaining':copy.deepcopy(model['general']),
            'normalReserve':copy.deepcopy(model['normalPurposeHolds']),
            'normalCleanupReserve':copy.deepcopy(model['cleanupPurposeHolds']),
            'closureRemaining':model['emergencyRemaining'],'closingOwners':model['closingSubcaps'],
            'phase':'LIVE','inFlight':{},'leaseActors':{},'handoffLineage':{
            'version':1,'predecessorLedgerSHA256':T.M.LEDGER_SHA,'quarantine':model['quarantine'],
            'oldSpentRegularBytes':40960,'oldSpentEmergencyBytes':53248,'registrySpentCampaignBytes':24576}}
        state['remaining']['campaign']-=24576
        original=copy.deepcopy(state);cut=R.project_funding(4096,state,8192)
        self.assertEqual(cut.owner_held,1089536+36864)
        self.assertEqual(cut.total,4096+sum(state['remaining'].values())+cut.owner_held+995328+8192)
        self.assertFalse(cut.as_dict()['actorAuthorityGranted']);self.assertEqual(state,original)
        for key,value in [('guardian',True),('campaign',-1),('external_task',991232.0)]:
            bad=copy.deepcopy(state);bad['remaining'][key]=value
            with self.subTest(owner=key),self.assertRaises(ValueError):R.project_funding(0,bad,0)
        bad=copy.deepcopy(state);bad['inFlight']=copy.deepcopy(model['quarantine'])
        with self.assertRaisesRegex(ValueError,'COUNTED_ONCE'):R.project_funding(0,bad,0)
        target=T.ROOT/'evidence/betarc01/m4801/metadata-budget'
        self.assertFalse(target.exists())
        with self.assertRaisesRegex(ValueError,'GENUINE_ROOT_PERMIT'):H.require_permit({'admitted':True},target)
        with T.fixture()as(home,fence):
            with self.assertRaisesRegex(ValueError,'EXACT_UNUSED_SLOT_CATALOGUE'):
                H.supervisor_spawn_kwargs(fence,root=target)
        self.assertFalse(target.exists())

    def test_cold_first_ledger_anchor_cannot_be_moved_or_use_wrong_context(self):
        with T.fixture()as(home,fence):
            receipt,_=T.publish_data(home,fence);prepared,head=H._read_registry(home/'registry')
            path=home/'first.json';context=SimpleNamespace(source='a'*64,candidate='b'*64)
            value={'format':'aeris-metadata-budget','version':3,'closed':True,'phase':'CLOSED',
                'sourceIdentity':context.source,'releaseEscrow':{'release':context.candidate},
                'handoffLineage':{'version':1,'epoch':prepared['epoch'],'registrySHA256':head,
                'predecessorLedgerSHA256':T.M.LEDGER_SHA,'quarantine':{T.M.QUARANTINE:{'external_task':36864}}}}
            path.write_bytes(H.canonical(value));H._normal_first_ledger_anchor(path,context,prepared,head)
            for change in('source','candidate','phase','head','quarantine'):
                bad=copy.deepcopy(value)
                if change=='source':bad['sourceIdentity']='f'*64
                elif change=='candidate':bad['releaseEscrow']['release']='f'*64
                elif change=='phase':bad['phase']='FAILURE_DRAIN'
                elif change=='head':bad['handoffLineage']['registrySHA256']='f'*64
                else:bad['handoffLineage']['quarantine']={}
                path.write_bytes(H.canonical(bad))
                with self.subTest(change=change),self.assertRaises(ValueError):H._normal_first_ledger_anchor(path,context,prepared,head)

    def node_case(self,kind):
        with T.fixture()as(home,fence):
            kw=fence.spawn_kwargs();argv=['/usr/local/bin/node',str(NODE/'independent-fixture.mjs'),kind,
                (T.ROOT/'planning/betasim-integrated01/product/writer-client.mjs').as_uri()]
            p=subprocess.Popen(argv,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,**kw)
            try:
                if kind=='actual-client-queue':
                    self.assertTrue(select.select([p.stdout],[],[],5)[0])
                    self.assertEqual(p.stdout.readline(),b'READY\n');fence.close_signal()
                    p.stdin.write(b'CONTINUE\n');p.stdin.flush()
                out,err=p.communicate(timeout=5)
                self.assertEqual(p.returncode,0,(out,err));self.assertEqual(err,b'')
                self.assertTrue(json.loads(out)['passed']);self.assertFalse(json.loads(out)['runtimeActors'])
            finally:
                if p.poll()is None:p.kill();p.wait(timeout=2)
                for stream in(p.stdin,p.stdout,p.stderr):
                    if not stream.closed:stream.close()
    def test_real_writer_client_queued_dispatch_eof_has_zero_frames(self):self.node_case('actual-client-queue')
    def test_node_exact_64bit_decimal_stat_and_fd_schema_negatives(self):self.node_case('unseen-stat-negatives')

if __name__=='__main__':unittest.main()
