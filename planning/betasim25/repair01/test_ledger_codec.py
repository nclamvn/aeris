"""Pure proposed representation tests, not source/runtime qualification."""
from pathlib import Path
import copy,json,sys,unittest
sys.path.insert(0,str(Path(__file__).resolve().parent))
import ledger_codec as C
ROOT=Path(__file__).resolve().parents[3]

class LedgerCodec(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.state=json.loads((ROOT/'evidence/betarc01/m4701/metadata-budget/metadata-ledger.json').read_bytes())
    def value(self,count):
        value=copy.deepcopy(self.state)
        for index in range(count):
            prefix='sessions/'+('a'if index%2==0 else'b')*64+'/lifecycle-proofs/'
            value['fileHighWater'][prefix+f'{index:064x}'+'.json.pending']={'owner':'lifecycle','bytes':16384}
        return value
    def test_original_legacy_semantics_and_byte_roundtrip(self):
        raw=C.canonical(self.state);self.assertEqual(C.decode_original(raw),self.state)
        self.assertEqual(C.canonical(C.decode_original(raw)),raw)
    def test_finite_290_row_projection_roundtrip_not_ratio_assumption(self):
        value=self.value(290);raw=C.encode_semantic(value)
        self.assertLessEqual(len(raw),65536);self.assertGreater(len(C.canonical(value)),65536)
        self.assertEqual(C.decode_original(raw),value)
        self.assertEqual(C.encode_semantic(C.decode_original(raw)),raw)
    def test_partial_common_prefix_does_not_change_plain_path(self):
        value=self.value(3);value['fileHighWater']['sessions/a/lifecycle/segment-000000.bin']={'owner':'lifecycle','bytes':8192}
        self.assertEqual(C.decode_original(C.encode_semantic(value)),value)
    def test_duplicate_prefix_or_full_path_or_noncanonical_original_refuses(self):
        good=json.loads(C.encode_semantic(self.value(2)))
        for change in('prefix','row','pretty'):
            doc=copy.deepcopy(good)
            if change=='prefix':doc['highWaterGroups'].append(copy.deepcopy(doc['highWaterGroups'][0]))
            elif change=='row':doc['highWaterGroups'][0]['rows']*=2
            raw=(json.dumps(doc,indent=2)+'\n').encode()if change=='pretty'else C.canonical(doc)
            with self.subTest(change=change),self.assertRaises(ValueError):C.decode_original(raw)
    def test_wrong_digest_owner_type_path_or_semantic_join_refuses(self):
        good=json.loads(C.encode_semantic(self.value(2)))
        for change in('digest','bool','owner','path','sha','len'):
            doc=copy.deepcopy(good);row=doc['highWaterGroups'][0]['rows'][0]
            if change=='digest':row[0]='_'*43
            elif change=='bool':row[2]=True
            elif change=='owner':row[1]=None
            elif change=='path':doc['highWaterGroups'][0]['prefix']='sessions/../lifecycle-proofs/'
            elif change=='sha':doc['semanticSHA256']='0'*64
            elif change=='len':doc['semanticBytes']=float(doc['semanticBytes'])
            with self.subTest(change=change),self.assertRaises(ValueError):C.decode_original(C.canonical(doc))
    def test_nonfactorable_oversize_is_refusal_not_fake_fit(self):
        value=self.value(0);value['unknownDiagnostic']='x'*65536
        with self.assertRaisesRegex(ValueError,'PHYSICAL_64K_BOUND'):C.encode_semantic(value)

if __name__=='__main__':unittest.main()
