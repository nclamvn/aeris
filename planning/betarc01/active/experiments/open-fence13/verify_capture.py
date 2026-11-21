"""Verify a finite same-boot Android FileChannel witness from original host captures."""
import json
import re
import sys

WAIT_NS = 100_000_000
HOLD_NS = 2_000_000_000
MAX_CAPTURE = 2048
TOKEN = re.compile(r'[a-f0-9]{32}')
UUID = re.compile(r'[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}')
UINT = re.compile(r'0|[1-9][0-9]{0,18}')


def need(ok, reason):
    if not ok:
        raise ValueError(reason)


def number(value):
    need(UINT.fullmatch(value), 'CLOCK_OR_ID_FORMAT')
    result = int(value)
    need(result < 2**63, 'CLOCK_OR_ID_BOUND')
    return result


def capture(value, mode, stages, exit_code, identity):
    need(type(value) is dict and set(value) == {'stdout', 'stderr', 'exitCode', 'nonce'}, 'CAPTURE_FIELDS')
    need(type(value['exitCode']) is int and value['exitCode'] == exit_code and value['stderr'] == '', 'PROCESS_RESULT')
    raw, nonce = value['stdout'], value['nonce']
    need(type(nonce) is str and TOKEN.fullmatch(nonce) and type(raw) is str and raw.isascii()
         and 0 < len(raw) <= MAX_CAPTURE and raw.endswith('\n') and '\r' not in raw, 'CAPTURE_FRAMING')
    rows = []
    lines = raw[:-1].split('\n')
    need(len(lines) == len(stages), 'CAPTURE_LINE_COUNT')
    for line, expected in zip(lines, stages):
        fields = line.split(' ')
        need(len(fields) == 13, 'LINE_FIELD_COUNT')
        tag, challenge, observed_mode, stage, uid, boot, pid, ticks, dev, ino, start, at, deadline = fields
        need((tag, challenge, observed_mode, stage) == ('FENCE13', nonce, mode, expected)
             and (number(uid), boot, number(dev), number(ino)) == identity, 'EXACT_NONCE_MODE_STAGE_AND_INODE')
        process = number(pid), number(ticks)
        start, at, deadline = map(number, (start, at, deadline))
        need(min(process) > 0 and 0 < start <= at and start <= deadline, 'PROCESS_CLOCK_ORDER')
        rows.append((process, start, at, deadline))
    need(all(row[:2] == rows[0][:2] for row in rows), 'PROCESS_IDENTITY_DRIFT')
    return rows


def verify(payload):
    need(type(payload) is dict and set(payload) == {'expected', 'holder', 'contender', 'after'}, 'WITNESS_FIELDS')
    identity = payload['expected']
    need(type(identity) is dict and set(identity) == {'uid', 'bootUUID', 'dev', 'ino'}
         and all(type(identity[key]) is int for key in ('uid', 'dev', 'ino'))
         and 10000 <= identity['uid'] <= 19999 and 0 <= identity['dev'] < 2**63
         and 0 < identity['ino'] < 2**63 and type(identity['bootUUID']) is str
         and UUID.fullmatch(identity['bootUUID']), 'EXPECTED_KERNEL_IDENTITY')
    exact = identity['uid'], identity['bootUUID'], identity['dev'], identity['ino']
    acquired, released = capture(payload['holder'], 'HOLD', ('ACQUIRED', 'RELEASED'), 0, exact)
    collision, = capture(payload['contender'], 'CONTEND', ('COLLISION',), 3, exact)
    again, again_release = capture(payload['after'], 'CONTEND', ('ACQUIRED', 'RELEASED'), 0, exact)
    need(len({payload[role]['nonce'] for role in ('holder', 'contender', 'after')}) == 3
         and len({row[0][0] for row in (acquired, collision, again)}) == 3, 'INDEPENDENT_PROCESS_AND_CHALLENGE')
    _, holder_start, holder_at, expires = acquired
    _, _, released_at, released_expiry = released
    _, try_start, try_end, try_deadline = collision
    _, after_start, after_at, after_expiry = again
    _, _, after_release_at, after_release_expiry = again_release
    need(holder_at - holder_start < WAIT_NS and expires == holder_at + HOLD_NS
         and released_expiry == expires and released_at >= expires, 'HOLDER_INTERVAL')
    need(holder_at <= try_start < try_deadline <= try_end < expires and try_deadline - try_start == WAIT_NS,
         'CONTENDER_NOT_INSIDE_HELD_INTERVAL')
    need(released_at <= after_start <= after_at and after_at - after_start < WAIT_NS
         and after_expiry == after_at == after_release_expiry and after_release_at >= after_at, 'AFTER_RELEASE_INTERVAL')
    return {'status': 'LOCK_COMPATIBILITY_WINDOW_OBSERVED', 'holderPid': acquired[0][0],
            'contenderPid': collision[0][0], 'reacquirePid': again[0][0],
            'heldDuringIndependentCollision': True, 'sameInodeReacquiredAfterExpiry': True,
            'continuousRecoveryCustodyProven': False, 'archiveAuthorized': False, 'flightAuthorized': False}


if __name__ == '__main__':
    raw = sys.stdin.buffer.read(16385)
    need(0 < len(raw) <= 16384, 'INPUT_BOUND')
    def unique_pairs(pairs):
        result = dict(pairs)
        need(len(result) == len(pairs), 'DUPLICATE_JSON_KEY')
        return result
    print(json.dumps(verify(json.loads(raw, object_pairs_hook=unique_pairs)), indent=2))
