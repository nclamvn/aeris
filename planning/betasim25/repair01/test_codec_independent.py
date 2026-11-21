"""Independent pure representation QA; no source/candidate/actor qualification."""
from pathlib import Path
import copy,hashlib,json,sys,unittest
sys.path.insert(0,str(Path(__file__).resolve().parent))
import ledger_codec as C
ROOT=Path(__file__).resolve().parents[3]

class CodecIndependent(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw=(ROOT/'evidence/betarc01/m4701/metadata-budget/metadata-ledger.json').read_bytes()
        cls.original=json.loads(cls.raw)
    def projection(self,n):
        state=copy.deepcopy(self.original)
        for i in range(n):
            prefix='sessions/'+('M'if i%2 else'N')*64+'/lifecycle-proofs/'
            state['fileHighWater'][prefix+hashlib.sha256(('UNSEEN_'+str(i)).encode()).hexdigest()+'.json.pending']={'owner':'lifecycle','bytes':16384}
        return state
    def test_legacy_and290_lossless_preserve_all_semantic_fields(self):
        self.assertEqual(C.decode_original(self.raw),self.original)
        self.assertEqual(C.canonical(C.decode_original(self.raw)),self.raw)
        value=self.projection(290);before=copy.deepcopy(value)
        raw=C.encode_semantic(value);expanded=C.decode_original(raw)
        self.assertEqual(expanded,value);self.assertEqual(value,before)
        self.assertEqual(C.encode_semantic(expanded),raw)
        self.assertGreater(len(C.canonical(value)),65536)
        for name in('remaining','normalReserve','normalCleanupReserve','inFlight','counters',
                    'closingOwners','failureRecords','writes','leaseActors','entryInventory'):
            self.assertEqual(expanded[name],self.original[name],name)
        self.assertEqual(len(expanded['remaining']),14)
        # Explicit additional reserve DATA, not a compression-ratio assumption
        # or a claim that this is the full source-derived future terminal.
        value['failureTerminalOriginal']={'originalBytes':23461,'terminal':{'opaqueReserveDATA':'x'*23461}}
        reserved=C.encode_semantic(value)
        self.assertLessEqual(len(reserved),65536)
        self.assertEqual(C.decode_original(reserved),value)
        value['extraUnfactoredFutureDATA']='x'*10000
        with self.assertRaisesRegex(ValueError,'PHYSICAL_64K_BOUND'):C.encode_semantic(value)
    def test_wrapper_adversarial_encoding_order_types_and_integrity(self):
        good=json.loads(C.encode_semantic(self.projection(4)))
        variants=[]
        def altered(label,mutate):
            v=copy.deepcopy(good);mutate(v);variants.append((label,C.canonical(v)))
        altered('prefix-order',lambda v:v['highWaterGroups'].reverse())
        altered('row-order',lambda v:v['highWaterGroups'][0]['rows'].reverse())
        altered('empty-rows',lambda v:v['highWaterGroups'][0].update(rows=[]))
        altered('duplicate-prefix',lambda v:v['highWaterGroups'].append(copy.deepcopy(v['highWaterGroups'][0])))
        altered('duplicate-path',lambda v:v['highWaterGroups'][0]['rows'].append(copy.deepcopy(v['highWaterGroups'][0]['rows'][0])))
        altered('wrong-suffix',lambda v:v['highWaterGroups'][0].update(suffix='.json'))
        altered('parent-prefix',lambda v:v['highWaterGroups'][0].update(prefix='sessions/../lifecycle-proofs/'))
        altered('noncanonical-padbits',lambda v:v['highWaterGroups'][0]['rows'][0].__setitem__(0,'A'*42+'B'))
        altered('explicit-padding',lambda v:v['highWaterGroups'][0]['rows'][0].__setitem__(0,'A'*43+'='))
        altered('byte-bool',lambda v:v['highWaterGroups'][0]['rows'][0].__setitem__(2,True))
        altered('byte-float',lambda v:v['highWaterGroups'][0]['rows'][0].__setitem__(2,16384.0))
        altered('owner-injection',lambda v:v['highWaterGroups'][0]['rows'][0].__setitem__(1,'../guardian'))
        altered('semantic-length-float',lambda v:v.update(semanticBytes=float(v['semanticBytes'])))
        altered('semantic-sha',lambda v:v.update(semanticSHA256='0'*64))
        altered('schema-extra',lambda v:v.update(authority=True))
        variants.extend([('duplicate-json',b'{"version":2,'+C.canonical(good)[1:]),
                         ('nonfinite-json',b'{"unknown":NaN,'+C.canonical(good)[1:]),
                         ('noncanonical-json',json.dumps(good,indent=1).encode())])
        for label,raw in variants:
            with self.subTest(label=label),self.assertRaises(ValueError):C.decode_original(raw)
    def test_exact_bound_and_unfactorable_or_invalid_path_refuse(self):
        with self.assertRaises(ValueError):C.decode_original(b' '*65537)
        for path in('/absolute','sessions/../outside','a\x00b'):
            value=self.projection(0);value['fileHighWater'][path]={'owner':'guardian','bytes':0}
            with self.subTest(path=path),self.assertRaises(ValueError):C.encode_semantic(value)
        value=self.projection(0);value['opaque']='x'*65536
        with self.assertRaisesRegex(ValueError,'PHYSICAL_64K_BOUND'):C.encode_semantic(value)
        value['opaque']='x'*262144
        with self.assertRaisesRegex(ValueError,'SEMANTIC_BOUND'):C.encode_semantic(value)

if __name__=='__main__':unittest.main()
