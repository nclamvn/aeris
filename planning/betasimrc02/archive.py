"""One explicit fresh-release administrative archive, never input/flight.

No Activity is opened. Unknown PREVIEW/APPLY outcomes stay pending failures;
there is no resend, rollback, producer recovery or evidence deletion.
"""
from pathlib import Path
import base64,json,sys,time
from planning.betarc01.archive.common_rc01 import canonical,decode,need,sha
from planning.betarc01.archive_h6.maintenance_rc01 import enrolled_admin,_conserved
from planning.betarc01.tar_profile_h7.reader import native_tar
from .archive_receiver import bind_sources

def receiver_result(owner,case,capture,checkpoint,backup,proof_sha):
 """Reject partial/tampered/substituted independent output before ADMIN."""
 need(capture['failure']is None and capture['captureComplete']is True and capture['exit']==0 and not capture['stderr'],
  'FRESH_RECEIVER_COMPLETE_EXIT0_NO_RETRY')
 result=decode(capture['stdout'])
 need(result.get('format')=='aeris-journal17-fresh-cold-receiver-result'and result.get('version')==1
  and result.get('readOnly')is True and result.get('actorsStarted')is False and result.get('authorityRestorable')is False,'RECEIVER_SCOPE')
 report_raw=base64.b64decode(result['reportBase64'],validate=True);plan=base64.b64decode(result['planBase64'],validate=True)
 need(0<len(report_raw)<=32768 and 0<len(plan)<=4096 and sha(report_raw)==result['reportSHA256']
  and sha(plan)==result['planSHA256'],'RECEIVER_ORIGINAL_SHA_BOUNDS')
 report=decode(report_raw)
 need(report['backupSHA256']==backup['sha256']and report['backupBytes']==backup['bytes']
  and report['coldProofSHA256']==proof_sha and report['expectedHostRegistryHead']==checkpoint['registryHead']
  and report['oldAPKSHA256']==owner.manifest['native']['APK_SHA256']
  and report['oldSourceSHA256']==report['newSourceSHA256']==owner.manifest['native']['sourceSHA256']
  and report['rootApprovedUsedSources']==checkpoint['approvedSources']and report['authorityRestorable']is False,
  'RECEIVER_EXACT_RELEASE_BACKUP_HEAD_SOURCES')
 # Rebuild the exact native plan from the original report, not a separate
 # receiver-authored string with another set of generations or authorities.
 fields=[('package',owner.manifest['native']['package']),('oldAPK',report['oldAPKSHA256']),
  ('oldSource',report['oldSourceSHA256']),('newSource',report['newSourceSHA256']),
  ('backup',report['backupSHA256'],str(report['backupBytes'])),('receiver',sha(report_raw)),
  ('cold',proof_sha),('expectedHead',checkpoint['registryHead'])]
 lines=['AERIS_JOURNAL_LIFECYCLE17\t1',*['\t'.join(x)for x in fields]]
 lines+=['\t'.join(('generation',x['generation'],str(x['bytes']),x['sha256'],x['disposition'],x['proofSHA256']))for x in report['originals']]
 need(plan==('\n'.join([*lines,'end',''])).encode('ascii'),'RECEIVER_EXACT_PLAN_REPORT_JOIN')
 return report_raw,plan,report

def perform(owner,case,anchor_path,anchor_sha,node,additional,*,deadline_ns):
 from aeris_runtime.fresh_storage import anchor,replay
 from aeris_runtime.fresh_qualification import require_sdk_pair
 from aeris_runtime.integrated_release import step
 from aeris_runtime.native17 import PACKAGE
 from aeris_runtime.metadata_budget import capture_command,encoded
 row=step(owner.root.name)
 need(row['kind']=='archive-unused'and not case.get('APStarted')and not case['resources'].children
  and case.get('companion')is None and case['device'].observer.process is None
  and not case.get('maintenanceAttemptedRC01'),'EXPLICIT_ONCE_ARCHIVE_WITHOUT_ACTIVITY_AP')
 case['maintenanceAttemptedRC01']=True
 require_sdk_pair(owner.manifest,owner.digest)
 checkpoint=anchor(owner,anchor_path,anchor_sha);checkpoint,_=bind_sources(owner,checkpoint,additional)
 d=case['device'];d.command(['shell','am','force-stop',PACKAGE],deadline_ns=deadline_ns)
 cold_before=d._cold_absence(deadline_ns)
 path_ref,digest_ref=d._installed_sha(owner.manifest['native']['APK_SHA256'],deadline_ns)
 with d.budget.operation({'commands':16385+16384,'command_receipts':4096+8192}):
  backup=d._export_private(case['context']['run'],case['root']/'native-restart-metadata.tar',
   deadline_ns=deadline_ns,metadata_only=True,maximum_bytes=64*2**20,product_full_closed=True)
 cold_after=d._cold_absence(deadline_ns)
 scan=native_tar(backup['path'],backup['sha256'])
 need(len(scan['journals'])==row['selectedCount'],'NO_EXTRA_OR_MISSING_ACTIVE_GENERATION')
 current=replay(owner,backup,checkpoint,tuple(scan['journals']))
 need(current['pendingTransactions']==0 and current['allArchiveReceiversVerified']is True,'COMPLETE_CLOSED_CURRENT_STORAGE')
 case['maintenanceCurrentProofRC01']=current
 proof={'format':'aeris-journal17-original-cold-backup','version':1,
  'candidatePath':str(owner.candidate),'candidateSHA256':owner.digest,'androidEvidenceRoot':str(d.root),
  'coldBeforeRef':cold_before,'coldAfterRef':cold_after,'installedPathRef':path_ref,'installedSHARef':digest_ref,
  'backupCaptureRef':backup['captureReceiptRef'],'backupSHA256':backup['sha256'],'backupBytes':backup['bytes']}
 path=owner.root/'reports/native17-cold-backup-proof.json';owner.write(path.name,proof);proof_sha=sha(encoded(proof))
 argv=[sys.executable,'-B',str(owner.repo/'planning/betasimrc02/archive_receiver.py'),
  '--backup',backup['path'],'--cold-proof',str(path),'--cold-proof-sha',proof_sha,
  '--checkpoint',anchor_path,'--checkpoint-sha',anchor_sha]
 for ref in additional:argv+=['--approved-source',canonical(ref).decode()]
 owner.budget.tick('commands');started=time.monotonic_ns()
 with owner.budget.operation({'commands':65536+4096+8192,'external_task':65536+4096+8192}):
  captured=capture_command(owner.budget,'external_task',argv,deadline_ns=deadline_ns,stdout_limit=65536,stderr_limit=4096)
 for stream in('stdout','stderr'):owner.budget.write('external_task',owner.root/('reports/maintenance-receiver-'+stream+'.bin'),captured[stream])
 owner.write('maintenance-receiver-capture.json',{'argv':argv,'startedHostNs':started,'finishedHostNs':time.monotonic_ns(),
  'exit':captured['exit'],'pid':captured['pid'],'captureComplete':captured['captureComplete'],
  'failure':None if captured['failure']is None else str(captured['failure']),
  'stdoutSHA256':sha(captured['stdout']),'stderrSHA256':sha(captured['stderr']),'authorityRestorable':False})
 raw,plan,report=receiver_result(owner,case,captured,checkpoint,backup,proof_sha)
 need([x['generation']for x in report['originals']]==sorted(scan['journals']),'RECEIVER_EXACT_SELECTED_GENERATIONS')
 owner.budget.write('external_task',owner.root/'reports/native17-receiver-original.json',raw)
 owner.budget.write('external_task',owner.root/'reports/native17-plan-original.txt',plan)
 case['backup17']=backup;case['receiver17']={'raw':raw,'value':report,'plan':plan,'reportSHA256':sha(raw),'planSHA256':sha(plan)}
 enrolled_admin(owner,case,'PREVIEW',deadline_ns=deadline_ns)
 enrolled_admin(owner,case,'APPLY',deadline_ns=deadline_ns)
 d.command(['shell','am','force-stop',PACKAGE],deadline_ns=deadline_ns);d._cold_absence(deadline_ns)
 after_export=d.export17('after-migration',deadline_ns=deadline_ns)
 ref={'path':str(owner.root/'reports/native17-receiver-original.json'),'bytes':len(raw),'sha256':sha(raw)}
 after_checkpoint={**checkpoint,'registryHead':case['admin17']['registryHead'],'archiveReceivers':[*checkpoint['archiveReceivers'],ref]}
 after=replay(owner,after_export,after_checkpoint,tuple(scan['journals']))
 after_scan=native_tar(after_export['path'],after_export['sha256'],allow_empty_active=True);_conserved(scan,after_scan)
 need(after['pendingTransactions']==0 and after['activeJournals']==0 and
  after['archivedJournals']==current['archivedJournals']+current['activeJournals'],'NORMAL_ARCHIVE_ALL_ORIGINALS')
 for counter,value in current['counters'].items():need(after['counters'][counter]>=value,'NO_COUNTER_REFUND')
 final={**after_checkpoint,'registryHead':after['registryHead'],'nativeTARSHA256':after_export['sha256'],'authorityRestorable':False}
 value={'format':'aeris-fresh-controlled-native-archive','version':1,
  'status':'ORIGINALS_ARCHIVED_WITHOUT_ACTIVITY_OR_FLIGHT_AWAITING_ROOT_REVIEW',
  'candidateSHA256':owner.digest,'before':current,'after':after,'originalPrivateBytesConserved':True,
  'pendingTransactions':0,'activityStarted':False,'APStarted':False,'authorityRestorable':False,'flightAcceptance':False}
 case['maintenanceRC01']=value;owner.write('maintenance-rc02.json',value)
 # Publication does not release the global escrow; managed SDK/Guardian exit0
 # and owner-terminal fsync must still happen, otherwise the campaign blocks.
 owner.write('native-storage-anchor-rc02.json',final)
 case['maintenanceObserverClosureRC01']=d.close_observer()
 return value
