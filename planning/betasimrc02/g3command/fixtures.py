"""Real mock budget/OnceStore; replace only the OS child/pipe surface."""
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from contextlib import ExitStack
import os
import time
from .overlay import load_overlay, BASE_SHA

android, _ = load_overlay()
from aeris_runtime.metadata_budget import MetadataBudget
from aeris_runtime.once_reader import read_ref


class Peer:
    def __init__(self, replies, *, after_spawn=None):
        self.replies = list(replies)
        self.argv = []
        self.children = []
        self.after_spawn = after_spawn

    def __call__(self, argv, **kwargs):
        self.argv.append(argv)
        if not self.replies:
            raise AssertionError('UNEXPECTED_OS_DISPATCH')
        out, err, code = self.replies.pop(0)
        streams = []
        for raw in (out, err):
            read, write = os.pipe()
            if len(raw) > 4096:
                raise AssertionError('FIXTURE_PIPE_ATOMIC_SIZE')
            os.write(write, raw)
            os.close(write)
            streams.append(os.fdopen(read, 'rb', buffering=0))
        child = SimpleNamespace(stdout=streams[0], stderr=streams[1], returncode=code,
            poll=lambda: code, wait=lambda **kw: code, terminate=lambda: None,
            kill=lambda: None)
        self.children.append(child)
        if self.after_spawn:
            self.after_spawn()
        return child

    def assert_closed(self):
        assert all(c.stdout.closed and c.stderr.closed for c in self.children)


def make(root, cls=None, *, now=time.monotonic_ns, tag='AERIS_PRODUCT_STATUS'):
    root = Path(root)
    scope = root/'evidence/betarc01/m2701'
    scope.mkdir(parents=True)
    budget = MetadataBudget(scope/'metadata-budget', lambda: {'metadataBytes': 0},
                           mock=True, free=lambda: 64*2**30)
    # Genuine integrated budget/escrow algorithms, in a synthetic mock-only
    # namespace. Never route fixture admission to the real failed campaign.
    from aeris_runtime import metadata_campaign as campaign, integrated_release
    original = campaign.Escrow
    shared = scope.parent/'release-g3-reader'
    with ExitStack() as stack:
        stack.enter_context(patch.object(campaign, 'Escrow',
            side_effect=lambda root, release, plan: original(root, release, plan, mock=True)))
        stack.enter_context(patch.object(campaign, 'metadata_root', return_value=shared))
        stack.enter_context(patch.object(integrated_release, 'metadata_root', return_value=shared))
        stack.enter_context(patch.object(integrated_release, 'bound_candidate',
                                        return_value=(None, BASE_SHA, None)))
        budget.admit()
    device = (cls or android.AndroidDevice)('/mock/adb', 'emulator-5582',
        scope/'sessions/test/android-api', budget=budget, observer_tag=tag, now=now)
    return budget, device


def originals(device):
    row = device.last_command
    return {'row': row, 'argv': read_ref(device.root, row['argvRef']),
            'stdout': read_ref(device.root, row['stdoutRef']),
            'stderr': read_ref(device.root, row['stderrRef']),
            'receipt': read_ref(device.root, device.last_command_ref)}
