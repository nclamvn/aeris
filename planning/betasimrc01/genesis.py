"""Derive a fresh-release anchor from original install commands, not old m1905.

Readonly. This proves installation/genesis facts only. Signature, admission,
profile ownership and managed process closure remain separate mandatory gates.
"""
import hashlib
import json
import re
from types import SimpleNamespace

from planning.betaandroid01.fresh import runner as protocol
from planning.betaandroid01.fresh.replay import replay_private_tar
from .control import need


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def derive(report, manifest, *, candidate, candidate_path, certificate_sha,
           profile_sha, profile_proof_sha, adb, read_command, read_proof):
    """Readers must use the existing bounded command/receipt store verifier.

    A caller cannot supply a precomputed genesis head: it is recomputed by the
    existing Registry17 replay from the original TAR and bootstrap authorization.
    Test readers are expressly mock and grant no runtime qualification credit.
    """
    p = protocol
    expected = dict(candidateSHA256=candidate,
                    APKSHA256=manifest['native']['APK_SHA256'],
                    APKSourceSHA256=manifest['native']['sourceSHA256'],
                    APKCertificateSHA256=certificate_sha,
                    profileSHA256=profile_sha, ownedProfileProofSHA256=profile_proof_sha,
                    package=p.PACKAGE, serial=p.SERIAL, profileName='aeris-beta-m1',
                    authorityRestorable=False, flightAcceptance=False)
    need(all(type(report.get(k)) is type(v) and report[k] == v for k, v in expected.items()),
         'GENESIS_SELECTED_RELEASE')
    need(report['activityStarted'] is False and
         report['format'] == 'aeris-fresh-install-cold-verification', 'GENESIS_COLD_SCOPE')
    auth_raw = read_proof(report['authorizationRef'])
    need(sha(auth_raw) == report['authorizationSHA256'], 'GENESIS_AUTHORIZATION_SHA')
    auth = json.loads(auth_raw)
    need(all(auth.get(k) == v for k, v in expected.items()) and
         auth['purpose'] == 'ONE_FRESH_INIT_BEFORE_ACTIVITY', 'GENESIS_AUTH_BINDING')
    need(type(auth['privateUID']) is int and p.user_uid(auth['privateUID']), 'GENESIS_UID')
    uid, base = auth['privateUID'], auth['baseAPK']
    need(p.CODE_PATH.fullmatch(base.removesuffix('/base.apk')) is not None and
         base.endswith('/base.apk') and uid == report['privateUID'], 'GENESIS_INSTALL_IDENTITY')
    need(p.BOOT_UUID.fullmatch(report['kernelBootUUID']) is not None and
         report['kernelBootUUID'] == auth['kernelBootUUID'], 'GENESIS_BOOT')
    need(auth['originals'] == report['originals'][:len(auth['originals'])],
         'GENESIS_AUTH_ORIGINAL_PREFIX')
    cursor = 0
    last_finished = -1

    def raw(name, args):
        nonlocal cursor, last_finished
        need(cursor < len(report['originals']), 'GENESIS_ORIGINAL_MISSING:' + name)
        item = report['originals'][cursor]
        cursor += 1
        need(item['name'] == name, 'GENESIS_ORIGINAL_ORDER:' + name)
        row, argv, remote, out = read_command(item['ref'])
        target = list(args[1:] if args[:1] in (('shell',), ['shell']) else args)
        need(argv[:3] == [adb, '-s', p.SERIAL] and remote == target and
             row['exit'] == 0 and type(row['exit']) is int and
             row['captureComplete'] is True and row.get('failure') is None,
             'GENESIS_ORIGINAL_COMMAND:' + name)
        need(type(row['startedHostNs']) is int and type(row['endedHostNs']) is int and
             last_finished <= row['startedHostNs'] <= row['endedHostNs'],
             'GENESIS_ORIGINAL_ORDERED_CLOCK')
        last_finished = row['endedHostNs']
        need(item['stdoutSHA256'] == sha(out), 'GENESIS_ORIGINAL_STDOUT_SHA')
        return out

    def exact(name, args, value):
        need(raw(name, args) == value, 'GENESIS_OBSERVED:' + name)

    boot = (report['kernelBootUUID'] + '\n').encode()

    def cold(name):
        exact(name, ('shell', 'sh', '-c', p.COLD), b'ABSENT\n')

    def identity():
        exact('user-package', p.LIST_PACKAGE, ('package:' + p.PACKAGE + '\n').encode())
        exact('installed-path', p.PM_PATH, ('package:' + base + '\n').encode())
        observed_uid, version = p._package_state(raw('package-dump', p.DUMP_PACKAGE), base,
                                                SimpleNamespace(code_uid=uid, version_code=auth['versionCode']))
        need(observed_uid == uid and version == auth['versionCode'], 'GENESIS_PACKAGE_UID')
        exact('installed-apk-sha', ('shell', 'sha256sum', base),
              (expected['APKSHA256'] + '  ' + base + '\n').encode())
        facts = raw('private-stat', ('shell', 'sh', '-c', p.PRIVATE_STAT))
        need(facts == f'directory {uid} {uid} {auth["privateInode"]}\n'.encode(),
             'GENESIS_PRIVATE_INODE')
        exact('run-as-uid', ('shell', 'run-as', p.PACKAGE, 'id', '-u'), f'{uid}\n'.encode())

    exact('root-uid', ('shell', 'id', '-u'), b'0\n')
    exact('current-user', ('shell', 'am', 'get-current-user'), b'0\n')
    exact('boot-completed', ('shell', 'getprop', 'sys.boot_completed'), b'1\n')
    exact('profile', p.PROFILE, b'aeris-beta-m1\n')
    exact('boot', p.BOOT, boot)
    exact('package-not-installed', p.LIST_PACKAGE, b'')
    exact('private-domain-absent', ('shell', 'sh', '-c', p.PRIVATE_ABSENT), b'ABSENT\n')
    cold('cold-before-install')
    intent_raw = read_proof(auth['preinstallIntentRef'])
    intent = json.loads(intent_raw)
    need(all(intent.get(k) == v for k, v in expected.items()) and
         intent['originals'] == report['originals'][:cursor] and
         intent['automaticRetry'] is False, 'GENESIS_PREINSTALL_INTENT')
    exact('boot-before-install', p.BOOT, boot)
    # Fresh installer -R rejects replacement; this verifies the exact selected APK.
    apk = __import__('pathlib').Path(candidate_path) / 'native.apk'
    need(apk.is_absolute() and apk.parent.name == candidate, 'GENESIS_CANDIDATE_APK_PATH')
    installed = raw('install', p.install_args(apk))
    need(installed in (b'Success\n', b'Performing Streamed Install\nSuccess\n'),
         'GENESIS_INSTALL_SUCCESS')
    identity()
    cold('cold-before-bootstrap')
    need(raw('files-empty', ('shell', 'sh', '-c', p.FILES_EMPTY)) in (b'CONTENTS\n', b'ABSENT\n'),
         'GENESIS_FILES_EMPTY')
    exact('boot-before-bootstrap', p.BOOT, boot)
    ack = raw('fresh-init', p._broadcast_args(report['authorizationSHA256'], auth['requestNonce']))
    head = p._expected_head(report['authorizationSHA256'])
    p._broadcast_ok(ack, auth['requestNonce'], head)
    exact('administrative-cold-stop', p.FORCE_STOP, b'')
    exact('initial-boot-before', p.BOOT, boot)
    cold('initial-cold-before')
    identity()
    tar = raw('initial-private-tar', p.TAR)
    replay = p._replay_tar(tar, uid, report['authorizationSHA256'], head)
    need(replay == report['coldReplay'] and head == report['registryHead'], 'GENESIS_REPLAY')
    cold('initial-cold-after')
    exact('initial-boot-after', p.BOOT, boot)
    need(cursor == len(report['originals']), 'GENESIS_NO_EXTRA_COMMANDS')
    return dict(format='aeris-release-derived-genesis', candidateSHA256=candidate,
                APK_SHA256=expected['APKSHA256'], nativeSourceSHA256=expected['APKSourceSHA256'],
                profileSHA256=profile_sha, ownedProfileProofSHA256=profile_proof_sha,
                privateUID=uid, baseAPK=base, kernelBootUUID=report['kernelBootUUID'],
                authorizationSHA256=report['authorizationSHA256'], registryHead=head,
                privateTARSHA256=sha(tar), originalCommands=cursor,
                oldGenesisBindingRequired=False, activityStarted=False,
                authorityRestorable=False, flightAcceptance=False,
                scope='RAW_FRESH_INSTALL_GENESIS_ONLY_NOT_G1_OR_BETA_ACCEPTANCE')
