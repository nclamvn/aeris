"""Actual reserve-only source boundary; no OS producer/SDK/native process."""
from contextlib import ExitStack
import hashlib,json,os,sys,tempfile
from pathlib import Path
from unittest.mock import patch
A=Path(__file__).resolve().parent;R=A.parents[1];sys.path[:0]=[str(R/'planning/native-console03'),str(R)]
from selected import selection
with selection()as(_,source),ExitStack()as stack:
 from aeris_runtime import metadata_budget as mb,metadata_campaign as mc,sdk_raw_console as raw
 from aeris_runtime.integrated_release import config
 home=Path(stack.enter_context(tempfile.TemporaryDirectory(prefix='.prelaunch-',dir=A)));stack.enter_context(patch.object(mb.MetadataBudget,'source_identity',lambda self:'1'*64));stack.enter_context(patch.object(mc,'metadata_root',lambda:home/'release'))
 case=home/config()['steps'][0]['slot'];case.mkdir();b=mb.MetadataBudget(case/'metadata-budget',inventory=lambda:{'metadataBytes':0},mock=True);assert b.admit()['admitted'];before=b.snapshot();reservation=None
 try:reservation=raw.reserve_console(b,[sys.executable,'-B','-c','raise SystemExit(0)']);accepted=True;error=None
 except Exception as e:accepted=False;error=type(e).__name__+':'+str(e)
 after=b.snapshot();result={'status':'ROOT_ONLY_RESERVATION_ACCEPTED_GAP'if accepted else'ROOT_ONLY_PRELAUNCH_REFUSED','sourceSHA256':hashlib.sha256(source['aeris_runtime/sdk_raw_console.py']).hexdigest(),'accepted':accepted,'error':error,'beforeLeaseCount':len(before['inFlight']),'afterLeaseCount':len(after['inFlight']),'rawPathCreated':(case/'guardian-sdk-raw').exists(),'SDKProducerStarted':False,'fixture':'ACTUAL_MOCK_METADATA_BUDGET_ROOT_NOT_GUARDIAN_CHILD','guardPatched':False}
 if reservation is not None and reservation.fd is not None:os.close(reservation.fd);reservation.fd=None
(A/'prelaunch-owner-result.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))
