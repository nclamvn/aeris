"""Independent lossless administrative storage checks. No actor launches."""
from pathlib import Path
from unittest.mock import patch
import base64,gzip,hashlib,json,os,sys,tempfile,unittest
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[3]
sys.path[:0]=[str(HERE.parent/'runtime/source'),str(ROOT)]
sys.dont_write_bytecode=True
from planning.betasimrc02.g3meta101 import history as H,lifecycle as L
sha=lambda raw:hashlib.sha256(raw).hexdigest()

def originals():
    # Genuine prior observation supplies codec fixture bytes only; it is not
    # current-candidate classification or new host/runtime admission.
    p=ROOT/'evidence/betasim-g3-life/history-431589570149250'
    return json.loads((p/'result.json').read_bytes()),(p/'original-checker.stdout').read_bytes(),(p/'original-checker.stderr').read_bytes()

class LosslessHistory(unittest.TestCase):
    def test_real_original_report_stdout_stderr_roundtrip_and_no_authority_change(self):
        result,out,err=originals();packed=H.encode_success_bundle(result,out,err)
        decoded,out2,err2=H.decode_success_bundle(packed)
        self.assertEqual(decoded,result);self.assertEqual(out2,out);self.assertEqual(err2,err)
        self.assertLessEqual(len(packed),4096);self.assertFalse(decoded['actorsAuthorized'])
        self.assertTrue(decoded['historicalEligibilityOnly']);self.assertEqual(decoded['historicalOriginalCheckerStatus'],'FAIL')
        body=json.loads(gzip.decompress(packed))
        for key,raw in [('stdout',out),('stderr',err)]:
            self.assertEqual(base64.b64decode(body[key]['base64']),raw);self.assertEqual(body[key]['bytes'],len(raw));self.assertEqual(body[key]['sha256'],sha(raw))

    def test_stream_hash_length_trailing_bomb_and_normal_size_refusals(self):
        result,out,err=originals();packed=H.encode_success_bundle(result,out,err)
        for field,value in [('bytes',len(out)+1),('sha256','0'*64)]:
            body=json.loads(gzip.decompress(packed));body['stdout'][field]=value
            bad=gzip.compress(json.dumps(body,separators=(',',':')).encode(),mtime=0)
            with self.assertRaisesRegex(ValueError,'SHA_OR_LENGTH'):H.decode_success_bundle(bad)
        with self.assertRaisesRegex(ValueError,'TRAILING'):H.decode_success_bundle(packed+b'trailing')
        bomb=gzip.compress(b'x'*(H.BUNDLE_JSON_MAX+1),mtime=0)
        with self.assertRaisesRegex(ValueError,'DECOMPRESS_BOUND'):H.decode_success_bundle(bomb)
        raw=os.urandom(8192);r={'rawOriginalReportSHA256':sha(raw),'actorsAuthorized':False,'historicalEligibilityOnly':True}
        with self.assertRaisesRegex(ValueError,'COMPRESSED_BOUND'):H.encode_success_bundle(r,raw,b'')

    def test_actual_reference_publication_scope_sha_and_flag_guards(self):
        result,out,err=originals();packed=H.encode_success_bundle(result,out,err)
        with tempfile.TemporaryDirectory(prefix='codex-tmp-meta101storage-20261109-',dir=HERE)as tmp:
            repo=Path(tmp);envelope=repo/'evidence/betasim-g3-life';root=envelope/'meta10107';root.mkdir(parents=True)
            with patch.object(L,'ROOT',repo),patch.object(L,'ENVELOPE_ROOT',envelope),patch.object(L,'EVIDENCE',root),patch.object(H,'ROOT',repo):
                refs=L.publish('history-1',{'result.bundle.gz':packed})
                ref={'report':refs['result.bundle.gz']['path'],'sha256':refs['result.bundle.gz']['sha256'],'historicalEligibilityOnly':True,'actorsAuthorized':False}
                self.assertEqual(H.read_success_reference(ref),(result,out,err))
                with self.assertRaisesRegex(ValueError,'SHA'):H.read_success_reference({**ref,'sha256':'0'*64})
                with self.assertRaisesRegex(ValueError,'SCHEMA'):H.read_success_reference({**ref,'actorsAuthorized':True})
                with self.assertRaisesRegex(ValueError,'SCOPE'):H.read_success_reference({**ref,'report':'elsewhere/result.bundle.gz'})
                self.assertLessEqual(L.physical(envelope),L.LIMIT)

    def test_admin_raw_journal_roundtrip_prefix_cap_and_wrong_candidate_no_actor(self):
        from planning.betasimrc02.g3meta101 import run_role as W
        from aeris_runtime.integrated_release import roles
        prefix=b'\x00\xff\nraw\x00';original=prefix+os.urandom(131072-len(prefix))
        record={'kind':'raw','version':1,'role':'fresh-install','candidate':'a'*64,'stream':'stdout','bytes':len(original),'sha256':sha(original),'data':base64.b64encode(original).decode()}
        frame=W.encode_record(record);decoded=W.decode_records(frame)
        self.assertEqual(decoded,[(record,len(frame))]);self.assertEqual(base64.b64decode(decoded[0][0]['data']),original)
        self.assertLessEqual(len(frame),W.FAILURE_ROLE_BYTES);self.assertGreater(len(frame),W.NORMAL_ROLE_BYTES)
        bad={**record,'sha256':'0'*64}
        with self.assertRaisesRegex(ValueError,'ORIGINAL_RAW_SHA'):W.decode_records(W.encode_record(bad))
        with self.assertRaisesRegex(ValueError,'WHOLE_FRAME'):W.decode_records(frame[:-1])
        order=list(roles());q=W.prefix_budget(order,'corridor',allocated=0,journal_bytes=0)
        self.assertEqual(q['remainingRoles'],7);self.assertEqual(q['originalTotalRawCaptureBytes'],131072)
        self.assertEqual(q['oneHistoryFailureAllowanceBytes'],32768);self.assertEqual(q['oneFailureRoleBytes'],160*1024)
        self.assertEqual(q['newDiagnosticQuotaBytes'],0);self.assertTrue(q['stopAtFirstFailure'])
        required=q['futurePhysicalUpperBoundBytes'];edge=2**20-required
        self.assertTrue(W.prefix_budget(order,'corridor',allocated=edge,journal_bytes=0)['admitted'])
        self.assertFalse(W.prefix_budget(order,'corridor',allocated=edge+1,journal_bytes=0)['admitted'])
        args=[str(Path(W.__file__)),'--inspect-prefix-budget','--candidate','a'*64]
        with patch.object(sys,'argv',args),patch.object(W,'existing_records',return_value=[({'kind':'intent','candidate':'b'*64,'role':'fresh-install'},1)]),patch.object(W.subprocess,'Popen')as actor:
            with self.assertRaisesRegex(ValueError,'JOURNAL_CANDIDATE_IDENTITY'):W.main()
            actor.assert_not_called()

if __name__=='__main__':unittest.main()
