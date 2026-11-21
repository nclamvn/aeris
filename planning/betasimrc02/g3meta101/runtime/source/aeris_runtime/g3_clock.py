"""Conservative host/guest clock conversion at planned AP context retirement.

Offsets are HOST minus GUEST from the existing durable ClockOwner Publication.
This arithmetic gate is not source authentication: cold acceptance must replay
the referenced response/publication in the original clock journal.
"""
import re

FRESH_NS = 250_000_000
REQUEST_NS = 2_000_000_000


def need(ok, reason):
    if not ok:
        raise ValueError('G3_CLOCK_' + reason)


def validate_publication_clock(config, request, publication, completed_host_ns, now_guest_ns):
    """AP-side adapter for a source-bound retirement request/ack pair."""
    need(type(request) is dict and request.get('format') ==
         'aeris-g3-context-retirement-request' and type(request.get('version')) is int
         and request['version'] == 1 and request.get('kind') in
         ('AP_REBOOT', 'LINK_LOSS', 'NATIVE_RESTART'), 'RETIREMENT_REQUEST')
    need(all(request.get(k) == config.get(k) for k in ('run', 'epoch', 'boot')),
         'RETIREMENT_CONTEXT')
    return validate_guest_consumption(config, publication, request.get('requestedHostNs'),
                                     completed_host_ns, now_guest_ns)


def verify_publication_original(out, context, publication, *, expected_anchor,
                                source_amendment, maximum_seconds,
                                observed_host_ns):
    """Join the actual bounded-correlator replay, not a supplied SHA summary."""
    from .audit.clock_receiver import verify_clock
    proof = verify_clock(out, context['run'], context['epoch'], context['boot'],
                         expected_anchor=expected_anchor,
                         source_amendment=source_amendment,
                         maximum_seconds=maximum_seconds)
    need(type(publication) is dict and all(publication.get(k) == context[k]
         for k in ('run', 'epoch', 'boot')), 'COLD_PUBLICATION_CONTEXT')
    seq = publication.get('clockPublicationSequence')
    need(type(seq) is int and seq in proof['publications'], 'COLD_PUBLICATION_PRESENT')
    item = proof['publications'][seq]
    row = item['data']
    need(item['recordSHA256'] == publication.get('clockPublicationSHA256') and
         row['responseSequence'] == publication.get('clockResponseSequence') and
         row['responseSHA256'] == publication.get('clockResponseSHA256'),
         'COLD_ORIGINAL_RESPONSE_PUBLICATION_JOIN')
    need(all(type(publication.get(k)) is int and publication[k] == row[k]
             for k in ('id', 'hostReceiveNs', 'offsetLowNs', 'offsetHighNs')) and
         type(publication.get('uncertaintyNs')) is int and
         publication['uncertaintyNs'] == row['offsetHighNs'] - row['offsetLowNs'],
         'COLD_ORIGINAL_BRACKET')
    complete = publication.get('publicationCompleteHostNs')
    need(type(complete) is int and type(observed_host_ns) is int and
         row['publicationBeginHostNs'] <= complete <= observed_host_ns and
         0 <= observed_host_ns - publication['hostReceiveNs'] <= FRESH_NS,
         'COLD_DURABLE_PUBLICATION_BEFORE_RETIREMENT')
    return {'clockIntegrity': proof['integrity'], 'publicationSequence': seq,
            'publicationSHA256': item['recordSHA256'],
            'correlatorMatchedResponses': proof['matched'],
            'originalCorrelatorReplay': True, 'authorityRestorable': False,
            'flightAcceptance': False}


def validate_guest_consumption(context, publication, request_host_ns,
                               completed_host_ns, now_guest_ns):
    fields = {'run', 'epoch', 'boot', 'id', 'hostReceiveNs', 'offsetLowNs',
              'offsetHighNs', 'uncertaintyNs', 'clockResponseSequence',
              'clockResponseSHA256', 'clockPublicationSequence',
              'clockPublicationSHA256', 'publicationCompleteHostNs'}
    need(type(publication) is dict and set(publication) == fields,
         'EXACT_DURABLE_PUBLICATION')
    need(type(context) is dict and all(type(context.get(k)) is str and
         context[k] and publication[k] == context[k] for k in ('run', 'epoch', 'boot')),
         'CONTEXT')
    numeric = fields - {'run', 'epoch', 'boot', 'clockResponseSHA256',
                        'clockPublicationSHA256'}
    need(all(type(publication[k]) is int for k in numeric) and
         all(type(x) is int for x in (request_host_ns, completed_host_ns, now_guest_ns)),
         'INTEGER_NO_BOOLEAN')
    need(all(0 <= publication[k] < 2**63 for k in numeric - {'offsetLowNs', 'offsetHighNs'})
         and all(-2**63 < publication[k] < 2**63 for k in ('offsetLowNs', 'offsetHighNs'))
         and all(0 <= x < 2**63 for x in (request_host_ns, completed_host_ns, now_guest_ns)),
         'CLOCK_BOUND')
    need(publication['id'] > 0 and
         publication['clockResponseSequence'] < publication['clockPublicationSequence'],
         'PUBLICATION_FOLLOWS_RESPONSE')
    need(all(type(publication[k]) is str and re.fullmatch('[a-f0-9]{64}', publication[k])
             and publication[k] != '0' * 64
             for k in ('clockResponseSHA256', 'clockPublicationSHA256')),
         'ORIGINAL_REFERENCE_HASHES')
    low, high = publication['offsetLowNs'], publication['offsetHighNs']
    need(low <= high and high - low == publication['uncertaintyNs'], 'OFFSET_INTERVAL')
    begin, end = now_guest_ns + low, now_guest_ns + high
    need(0 <= begin <= end < 2**63, 'MAPPED_HOST_CLOCK')
    need(publication['hostReceiveNs'] <= publication['publicationCompleteHostNs'] <=
         completed_host_ns <= begin and request_host_ns <= completed_host_ns,
         'DURABLE_ACK_CAUSALITY')
    need(begin >= request_host_ns and end - request_host_ns <= REQUEST_NS,
         'REQUEST_FRESH_2S_WORST_CASE')
    need(end - publication['hostReceiveNs'] <= FRESH_NS,
         'PUBLICATION_FRESH_250MS_WORST_CASE')
    return {'hostNowLowNs': begin, 'hostNowHighNs': end,
            'clockMaximumAgeNs': end - publication['hostReceiveNs'],
            'requestMaximumAgeNs': end - request_host_ns,
            'requiresColdPublicationReplay': True, 'flightAcceptance': False,
            'authorityRestorable': False}
