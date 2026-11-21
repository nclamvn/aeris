"""Build and replay the C0 first-polygon review package."""

from io import BytesIO
import json
from pathlib import Path
import stat
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from identity import HERE, REPO, C0_SHA, c0, derive, need
from stage import selected_roles

PACKAGE = HERE / 'first-polygon-review.zip'
MANIFEST = 'manifest.json'


def inputs(base, manifest, parent, proof):
    from aeris_runtime.integrated_release import roles

    draft = derive(base, manifest, parent)
    need(proof['status'] == 'PASS_SOURCE_FIXTURE' and proof['parentC0SHA256'] == C0_SHA
         and proof['draftFilesSHA256'] == {p.relative_to(REPO).as_posix(): c0.sha(v) for p, v in draft.items()}
         and all(p.read_bytes() == v for p, v in draft.items()), 'STAGE_REHEARSAL_AND_DRAFT_JOIN')
    data = {p.relative_to(HERE / 'draft').as_posix(): v for p, v in draft.items()}
    data['stage.py'] = (HERE / 'stage.py').read_bytes()
    data['identity.py'] = (HERE / 'identity.py').read_bytes()
    binding = {
        'format': 'aeris-c0-first-polygon-review-package',
        'version': 1,
        'parentC0SHA256': C0_SHA,
        'baseCandidateSHA256': base.name,
        'c0ArchiveSHA256': parent['archiveSHA256'],
        'nativeAPKSHA256': parent['nativeAPKSHA256'],
        'predecessorEscrowSHA256': parent['predecessorEscrowSHA256'],
        'rolePlanSHA256': parent['rolePlanSHA256'],
        'roles': selected_roles(parent, roles()),
        'memberSHA256': {name: c0.sha(value) for name, value in data.items()},
        'actorAuthorityGranted': False,
    }
    return {**data, MANIFEST: c0.canonical(binding)}, binding


def build(data):
    output = BytesIO()
    with ZipFile(output, 'w', allowZip64=False) as archive:
        for name, raw in sorted(data.items()):
            info = ZipInfo(name)
            info.external_attr = (stat.S_IFREG | 0o444) << 16
            archive.writestr(info, raw, compress_type=ZIP_DEFLATED, compresslevel=9)
    return output.getvalue()


def verify(blob, data):
    with ZipFile(BytesIO(blob)) as archive:
        entries = archive.infolist()
        need(len(entries) == len(data) and {entry.filename for entry in entries} == set(data),
             'STAGE_PACKAGE_EXACT_MEMBERS')
        for entry in entries:
            expected = data[entry.filename]
            need(entry.compress_type == ZIP_DEFLATED and entry.file_size == len(expected)
                 and archive.read(entry) == expected, 'STAGE_PACKAGE_MEMBER_DRIFT:' + entry.filename)
        return json.loads(archive.read(MANIFEST))


def write_or_replay(blob):
    if not PACKAGE.exists():
        with PACKAGE.open('xb') as output:
            output.write(blob)
    info = PACKAGE.lstat()
    need(stat.S_ISREG(info.st_mode) and info.st_nlink == 1 and PACKAGE.read_bytes() == blob,
         'STAGE_EXISTING_PACKAGE_DIFFERENT')
    return info.st_blocks * 512
