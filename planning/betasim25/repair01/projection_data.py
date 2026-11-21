"""Conservative proposed source-schema DATA, not an unconditional source bound.

The 64-character class, 96-character diagnostic component, 14 cleanup steps and
signed63-bit numerics are declared fixture predicates. The current producer does
not enforce every one of these; they cannot become an admission proof until R1
implements/qualifies that contract. No fixture data grants a writer capability.
"""
import copy,hashlib
from ledger_codec import canonical

CID='19493346618306db86024d017840d586c92f48fa50a251181bcbf1b4f687a8f3'

def full_terminal_predicate_fixture():
    ref={'path':'diagnostics/'+'x'*96+'/close.json','bytes':2**63-1,'sha256':'f'*64}
    return {'format':'aeris-product-owner-terminal','version':2,
        'status':'FAILED_PHYSICAL_DISPOSAL_RECORDED_NOT_ACCEPTANCE',
        'candidateSHA256':CID,'primaryFailure':'\0'*768,
        'guardianCause':{'status':'SOURCE_BOUND_DIAGNOSTIC_ONLY','reason':'AUTHENTICATED_FAILURE_NOT_AUTHORITY',
            'failure':'\0'*640,'authority':False,'originalPrimaryClass':'A'*64,
            'originalPrimaryMessage':'\0'*256,'peerPID':2**31-1,
            'responseHostNs':2**63-1,'exchangeElapsedNs':2**63-1},
        'secondaryErrors':[{'step':'preserve-host-disk-attribution','error':'\0'*160}for _ in range(8)],
        'APGroundProven':False,'APStarted':False,'normalCompletedClosureClaimed':False,
        'flightAcceptance':False,'automaticRetry':False,
        'writerTraceRef':{**ref,'offset':0,'writeSequence':2**63-1,'coverage':'BOUNDED_NOT_FULL_HISTORY','authority':False},
        'ownerErrorRef':{**ref,'captureComplete':False,'originalBytes':2**63-1,'truncatedPrefixNotFullTrace':True},
        'finalOriginalUIRef':dict(ref),
        'lastCommandRef':{'format':'aeris-original-byte-ref','version':3,**ref,'offset':2**63-1},
        'commandRoot':'sessions/'+'a'*64+'/android-api-restart-'+str(2**63-1),
        'guardianClosurePath':'guardian/closure.json','guardianProcessClosureRef':dict(ref),
        'guardianProcessClosurePath':ref['path'],
        'cleanupSteps':[{'name':'preserve-host-disk-attribution','returned':True}for _ in range(14)],
        'guardianClosureLogicalReference':None,
        'guardianClosureOriginalDisposition':'VERIFIED_FAILURE_ONLY_VIA_SAME_CASE_LEDGER',
        'guardianFailureClosureLocator':{'format':'aeris-guardian-failure-ledger-locator','version':1,
            'ledger':'metadata-budget/metadata-ledger.json','member':'closure.json','referenceSHA256':'f'*64},
        'guardianFailureClosureReferenceError':'\0'*256}

def full_entry_predicate_fixture():
    terminal=full_terminal_predicate_fixture();raw=canonical(terminal)
    return {'format':'aeris-owner-failure-original','version':1,'candidateSHA256':CID,
        'sourceIdentity':'f'*64,'case':'m4801','originalBytes':len(raw),
        'originalSHA256':hashlib.sha256(raw).hexdigest(),'terminal':terminal}

def extend_high_water(state,count):
    value=copy.deepcopy(state)
    for index in range(count):
        prefix='sessions/'+('a'if index%2==0 else'b')*64+'/lifecycle-proofs/'
        value['fileHighWater'][prefix+f'{index:064x}'+'.json.pending']={'owner':'lifecycle','bytes':16384}
    return value

def actual_driver_no_hwm_projection(state,member_references):
    """Finite overapproximation pending R1 source-predicate enforcement.

    Root's loader-closure audit identifies ZERO BudgetFileIO/Lifecycle paths in
    the selected21 Workbench drivers. This function never invents legacy proof
    rows. It overapproximates all16 allowed simultaneous leases at five owners
    each, including baseline grant and both PID/time fields. It is DATA, not a
    proof that all16 or every optional field occur together in the actual script.
    """
    value=copy.deepcopy(state)
    if value['fileHighWater']:raise ValueError('PROJECTED_ACTUAL_DRIVER_EXPECTS_ZERO_HWM')
    grant=copy.deepcopy(next(iter(value['leaseActors'].values()))['baselineGrant'])
    value['logicalMemberRefs']=copy.deepcopy(member_references)
    value['failed']='A'*64+':'+'\0'*512
    value['failureTerminalOriginal']=full_entry_predicate_fixture()
    value['leaseActors']={};value['inFlight']={}
    for index in range(16):
        token=f'{index:016x}'
        value['leaseActors'][token]={'parentPID':2**31-1,'childPID':2**31-1,
            'reservedHostNs':2**63-1,'spawnedHostNs':2**63-1,'baselineGrant':grant}
        value['inFlight'][token]={owner:2**63-1 for owner in('commands','command_receipts','requests','dto','barriers')}
    value['normalDrainRevoked']={'rootPID':2**31-1,'slot':'m4801','release':CID,
        'sourceIdentity':'f'*64,'grantedHostNs':2**63-1,
        'enrolled':{str(2**31-1-index):f'{index:016x}'for index in range(16)},
        'chargedBytesByOwner':{owner:2**63-1 for owner in value['remaining']},
        'logicalBytesByOwner':{owner:2**63-1 for owner in value['remaining']}}
    value['ephemeralNamespaces']=['guardian/health.sock','reports/pw01.sock','reports/pw02.sock']
    value['runtimeEventDetailAllocatedBytes']=65536;value['runtimeEventDetailLogicalBytes']=65536
    value['runtimeEventDetailCount']=128;value['uiWorkloadCount']=128
    value['productDTOAllocatedBytes']={'nativeStatus':2**63-1,'media':2**63-1}
    value['productLifecycleAllocatedBytes']={'journal':2**63-1,'state':2**63-1}
    value['exports']={name:{'reservedBytes':2**63-1,'closed':False,'sha256':'f'*64}
        for name in('native-closed.tar','native-restart-metadata.tar','native-original-before-quarantine.tar',
            'product-full-raw.tar.gz','native-journal17-after-migration.tar','native-journal17-after-first-close.tar')}
    value['memberStageActive']={'lease':'f'*16,'member':'phase-timing.json','PID':2**31-1,'thread':2**63-1}
    value['normalCleanupReturned']={'guardian':65536}
    value['normalReserveReturned']={owner:2**63-1 for owner in value['normalReserve']}
    return value
