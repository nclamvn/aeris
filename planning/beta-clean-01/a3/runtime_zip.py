"""Candidate storage is separate from the native package it inherits."""

from pathlib import Path


def runtime_candidate(path, digest, loader):
    from polygon_capsule import BASE, load, need
    from .candidate import load as load_directory
    from .paths import repository

    archive = Path(path).absolute()
    base = repository() / 'evidence/nativejournal17/candidates' / BASE
    prefix = str(archive) + '!/aeris_runtime/'
    need(getattr(loader, 'path', '') == prefix + 'product_runtime.py',
         'WORKBENCH_EXECUTED_ARCHIVE_ORIGIN')
    frozen = load_directory(base, BASE)
    seal, source, _, _ = load(archive, digest, base, frozen)
    need(loader.source == source
         and loader.get_data(loader.path) == source['aeris_runtime/product_runtime.py'],
         'WORKBENCH_EXECUTED_ARCHIVE_BYTES')
    manifest = dict(frozen)
    manifest['sourceSHA256'] = {**frozen['sourceSHA256'], **{
        name: pin for name, pin in seal['resolved'].items() if name.startswith('aeris_runtime/')}}
    manifest['candidateCapsule'] = {'sha256': digest, 'baseSHA256': BASE, 'apkSHA256': seal['apk']}
    return base, manifest, source['emulator-spec.json']
