"""Original framing and registry checks, explicitly bound fresh genesis only."""
from pathlib import Path
import argparse,hashlib,json,sys
R=Path(__file__).resolve().parents[2];sys.path[:0]=[str(R),str(R/'planning/nativejournal17')]
from planning.betarc01.tar_profile_h7.reader import native_tar,hash_file
from planning.betaandroid02.archive_index import verify_archive_index
from receiver17 import need
def main():
 p=argparse.ArgumentParser()
 for n in('backup','backup-sha','expected-head','candidate-sha','authorization-sha'):p.add_argument('--'+n,required=True)
 p.add_argument('--selected-closed',action='append',default=[]);a=p.parse_args();scan=native_tar(a.backup,a.backup_sha,allow_empty_active=True)
 v=verify_archive_index(scan,a.expected_head,source_candidate=a.candidate_sha,archive_receivers={},require_selected_closed=a.selected_closed,fresh_authorization=a.authorization_sha)
 need(v['counters']['reservedArchives']==v['counters']['committedArchives']==v['counters']['reservedRequests']==v['counters']['committedReceipts']==0,'FRESH_QUALIFICATION_NO_ARCHIVE_OR_ADMIN')
 v.update(sourceVerifierSHA256=hash_file(Path(__file__).with_name('archive_index.py')),sourceTarVerifierSHA256=hash_file(R/'planning/betarc01/tar_profile_h7/reader.py'),tarTransportProfile=scan['transportProfile'],freshGenesisAuthorizationSHA256=a.authorization_sha)
 raw=(json.dumps(v,sort_keys=True,separators=(',',':'))+'\n').encode();need(len(raw)<=65536,'ARCHIVE_PROOF64K');sys.stdout.buffer.write(raw)
if __name__=='__main__':main()
