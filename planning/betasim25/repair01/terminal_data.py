"""Field-bound terminal DATA used to expose enrichment size, not a live trace.

These values respect individual fail_case field bounds. Their combination is a
conservative synthetic fixture; a separate actual fail_case caller test must
establish reachable correlations between optional references and error counts.
"""

CID='19493346618306db86024d017840d586c92f48fa50a251181bcbf1b4f687a8f3'


def late_terminal_fields(count=5):
    assert type(count)is int and 0<=count<=8
    def ref(path):return {'path':path,'bytes':4096,'sha256':'a'*64}
    names=('check-stage-diagnostic','guardian-exceptional-disposal',
           'preserve-hosthealth-ipc-client','host-disk-observer-stop',
           'preserve-host-disk-attribution','writer-close',
           'native-observer-close','resource-monitor-close')
    return {
        'format':'aeris-product-owner-terminal','version':2,
        'status':'FAILED_PHYSICAL_DISPOSAL_RECORDED_NOT_ACCEPTANCE',
        'candidateSHA256':CID,'primaryFailure':'p'*768,
        'guardianCause':{'scope':'ORIGINAL_GUARDIAN_FAILURE_FILE_NOT_NORMAL_CLOSE_OR_FLIGHT_ACCEPTANCE',
            'ref':ref('guardian/failure.json'),'failurePrefix':'g'*256,
            'failurePrefixIsComplete':False,'candidateSHA256':CID,
            'originalHostNs':10**15,'flightAcceptance':False},
        'secondaryErrors':[{'step':n,'error':'e'*160}for n in names[:count]],
        'APGroundProven':False,'APStarted':False,
        'normalCompletedClosureClaimed':False,'flightAcceptance':False,
        'automaticRetry':False,'writerTraceRef':ref('reports/product-writer-stage15.bin'),
        'ownerErrorRef':ref('reports/owner-error.txt'),
        'finalOriginalUIRef':ref('reports/ui-failure-final.json'),
        'lastCommandRef':None,'commandRoot':None,
        'guardianClosurePath':'guardian/closure.json',
        'guardianProcessClosureRef':ref('observer/diagnostic-57917/close.json'),
        'guardianProcessClosurePath':'observer/diagnostic-57917/close.json',
        'cleanupSteps':[]}
