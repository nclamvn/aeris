# Appended to the exact source-verified AVD guard by the capsule assembler.

def selected_spec(owner):
    """Bind the profile document and index to the exact Workbench ZIP."""
    from polygon_capsule import read_regular
    from .integrated_release import config
    from .runtime_zip import selected_candidate
    base, manifest, spec_raw = selected_candidate(owner.candidate_archive, owner.digest)
    _need(base == owner.candidate and owner.spec_path == owner.repo / config()['profileSpec'],
          'SELECTED_RUNTIME_AND_SPEC_PATH')
    _need(owner.manifest == manifest and owner.spec_raw == spec_raw
          and owner.specSHA256 == hashlib.sha256(spec_raw).hexdigest(),
          'SELECTED_RUNTIME_AND_SPEC_SHA')
    original, info = read_regular(owner.spec_path, 131072, immutable=False)
    _need(info.st_nlink == 1 and original == spec_raw, 'SELECTED_PROFILE_ORIGINAL_DRIFT')
    import json
    spec = json.loads(spec_raw)
    _need(spec == owner.spec, 'SELECTED_PROFILE_DATA_DRIFT')
    return spec


def verify_selected_spec(owner):
    from importlib import import_module
    import sys
    module = sys.modules[__name__]
    contract = import_module('planning.betasimrc02.runtime-betasim25-repair02.profile_contract')
    relative = str(Path(contract.__file__).relative_to(owner.repo))
    _need(hashlib.sha256(Path(contract.__file__).read_bytes()).hexdigest() ==
          owner.manifest['productInputClosure']['pins'][relative], 'HELD_PROFILE_CONTRACT')
    spec = selected_spec(owner)
    result = contract.validate_spec(spec, owner.repo, module)
    archived_index = __loader__.source['avd-index.ini']
    _need(archived_index == expected_index(owner.repo), 'SELECTED_INDEX_EXACT_BYTES')
    return result


def verify_selected_pre_guardian(owner):
    verify_selected_spec(owner)
    return verify_pre_guardian(owner.repo, owner.spec)


def selected_spec_raw(owner):
    selected_spec(owner)
    return owner.spec_raw


def selected_fresh_case(owner):
    from .paths import repository
    from .release_plan_h13 import ASSET, case_root, role

    _need(owner.repo == repository(), 'EXACT_FRESH_REPOSITORY')
    from . import release_plan_h13 as release
    raw = release.__loader__.asset(ASSET)
    _need(hashlib.sha256(raw).hexdigest() == owner.manifest['sourceSHA256'][ASSET],
          'HELD_FRESH_ROLE_PLAN')
    import json
    held = json.loads(raw)['roles']['fresh-install']
    _need(held == role('fresh-install') and held['kind'] == held['driver'] == 'forensic'
          and held['stepId'] == 'install' and held['seconds'] == 180, 'FRESH_ROLE_AND_SECONDS')
    return case_root('fresh-install')


def rehearse(owner):
    """Reverify the retained reader origins and the selected profile bytes."""
    from importlib import import_module
    import sys
    readers = import_module('planning.betasimrc02.runtime-betasim25-repair02.reader_contract')
    graph = owner.manifest['productInputClosure']
    _need(owner.manifest['productSourceSHA256'] == graph['pins'], 'ORIGINAL_READER_GRAPH')
    self_raw = readers._bootstrap_module_bytes(owner, Path(readers.__file__))
    adapter, protocol, replay, admission = readers.adapter, readers.protocol, readers.replay, readers.admission
    _need(adapter.protocol is protocol and adapter.Contract is protocol.Contract
          and adapter.FreshInstallRunner is protocol.FreshInstallRunner
          and adapter.Original is protocol.Original and adapter.read_index is replay.read_index
          and adapter.selected_fresh_case is admission.selected_fresh_case, 'HELD_READER_OBJECTS')
    _need(admission.SECONDS == 180 and admission.FRESH_ARTIFACT_CAP == 40 * 2**20
          and admission.FRESH_METADATA_CAP == 101 * 2**20, 'ORIGINAL_FRESH_GUARDS')
    readers._verify_loaded(readers, readers.__name__, Path(readers.__file__), self_raw)
    for name, relative in readers.MODULES:
        path = owner.repo / relative
        raw = readers._bootstrap_module_bytes(owner, path)
        readers._verify_loaded(sys.modules[name], name, path, raw)
        _need(readers.held_read(owner, path) == raw, 'ORIGINAL_READER_CHANGED')
    dynamic = Path(protocol.__file__).absolute().with_name('replay.py')
    _need(dynamic == owner.repo / 'planning/betaandroid01/fresh/replay.py', 'RUNNER_DYNAMIC_REPLAY_ORIGIN')
    readers.held_read(owner, dynamic)
    from .fresh_transport import verify_selected_receiver
    receiver = owner.repo / readers.RECEIVER
    readers.held_read(owner, receiver, 16384)
    verify_selected_receiver(owner)
    _need(owner.root == selected_fresh_case(owner), 'EXACT_FRESH_CASE')
    return verify_selected_spec(owner)
