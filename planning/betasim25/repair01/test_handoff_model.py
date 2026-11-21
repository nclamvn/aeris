"""Planning arithmetic only. No actors, ownership transition, or file writes."""
from pathlib import Path
import copy,sys,unittest
sys.path.insert(0,str(Path(__file__).resolve().parent))
import handoff_model as M
ROOT=Path(__file__).resolve().parents[3]

class HandoffModel(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw=(ROOT/'evidence/betarc01/m4701/metadata-budget/metadata-ledger.json').read_bytes()
        cls.model=M.residual_from_original(cls.raw)
    def test_exact_conservation_and_no_quarantine_refund(self):
        m=self.model
        self.assertEqual(m['regularInitial'],m['regularRetained']+sum(m['spentByOwner'].values()))
        self.assertEqual(m['emergencyInitial'],m['emergencyRemaining']+m['emergencySpent'])
        self.assertEqual(m['quarantine'],{M.QUARANTINE:{'external_task':36864}})
        self.assertFalse(m['actorAuthority'])
    def test_original_is_required_not_edited_equivalent_dictionary(self):
        with self.assertRaisesRegex(ValueError,'ORIGINAL_LEDGER_SHA'):
            M.residual_from_original(self.raw+b' ')
    def test_guardian_net_and_campaign_bound_are_not_an_admission(self):
        r=M.same_purpose_requirement(self.model,'guardian',3133440,normal=139264,cleanup=65536)
        self.assertEqual((r['netGeneralRequiredBytes'],r['marginBytes']),(2928640,4096))
        self.assertTrue(r['capacityFits']);self.assertFalse(r['actorAuthority'])
        r=M.same_purpose_requirement(self.model,'campaign',978944,normal=0,cleanup=0)
        self.assertEqual(r['marginBytes'],57344)
    def test_tag_growth_or_wrong_owner_refuses(self):
        for owner,n,c in[('guardian',139265,65536),('external_task',139264,0),('guardian',139264,65537)]:
            with self.subTest(owner=owner,n=n,c=c),self.assertRaisesRegex(ValueError,'NO_TAG_REPURPOSE'):
                M.same_purpose_requirement(self.model,owner,3133440,normal=n,cleanup=c)
    def test_known_emergency_overruns_stay_visible(self):
        r=M.failure_tail(self.model,phase='FAILED_DATA_DRAIN',emergency=(('commands',135168,'OnceStore.command_bytes'),('closure',229376,'source closure ceiling')))
        self.assertFalse(r['capacityFits']);self.assertEqual(len(r['blockers']),2)
        self.assertFalse(r['originalQuarantineReusable'])
    def test_already_read_requirement_is_live_lease_not_emergency_or_permission(self):
        r=M.failure_tail(self.model,phase='FAILED_DATA_DRAIN',pre_funded=(('commands',135168,'OnceStore.command_bytes'),('command_receipts',4096,'OnceStore.receipt')))
        self.assertTrue(r['capacityFits']);self.assertFalse(r['runtimeImplemented'])
        self.assertFalse(r['normalWorkloadQualified']);self.assertFalse(r['actorAuthority'])
        self.assertEqual(sum(v['bytes']for v in r['preFundedRequirements']),139264)
    def test_unknown_or_oversized_ledger_bound_refuses_or_reports_failure(self):
        with self.assertRaisesRegex(ValueError,'FINITE_LEDGER_BOUND_REQUIRED'):
            M.ledger_headroom(ordinary_state_bytes=17061,original_terminal_bytes=None,entry_overhead_bytes=300)
        r=M.ledger_headroom(ordinary_state_bytes=64000,original_terminal_bytes=4265,entry_overhead_bytes=300)
        self.assertFalse(r['fits']);self.assertFalse(r['sourceBoundQualified'])

if __name__=='__main__':unittest.main()
