"""Check exact sibling changes at a closed-world launch checkpoint."""

from contextlib import contextmanager
import os
from pathlib import Path
import stat


def directory_identity(value):
    return value.st_dev, value.st_ino, value.st_mode


def scan_identity(value):
    return directory_identity(value), value.st_mtime_ns, value.st_ctime_ns


def entry_identity(value):
    if stat.S_ISDIR(value.st_mode):
        return directory_identity(value)
    return (*scan_identity(value), value.st_nlink, value.st_size)


@contextmanager
def directory_fd(path):
    flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
    opened = [os.open('/', flags)]
    try:
        for name in path.parts[1:]:
            opened.append(os.open(name, flags, dir_fd=opened[-1]))
        yield opened[-1]
    finally:
        for fd in reversed(opened):
            os.close(fd)


def read_children(path):
    with directory_fd(path) as fd:
        before = os.fstat(fd)
        entries = {}
        for name in os.listdir(fd):
            value = os.stat(name, dir_fd=fd, follow_symlinks=False)
            entries[name] = entry_identity(value)
        after = os.fstat(fd)
        with directory_fd(path) as reopened:
            if scan_identity(before) != scan_identity(after) or scan_identity(after) != scan_identity(os.fstat(reopened)):
                raise ValueError('NAMESPACE_PARENT_CHANGED_DURING_SCAN')
        return directory_identity(after), entries


class Namespace:
    def __init__(self, home, names, read_absence):
        self.home = home
        self.read_absence = read_absence
        self.originals = {name: read_absence(home / name) for name in names}
        parents = {Path(row[0]) for row in self.originals.values()}
        self.parents = {parent: read_children(parent) for parent in parents}
        self.owned = {}

    def adopt(self, name, *, regular=False):
        parent, _, tail = self.originals[name]
        path = self.home / name
        if len(tail) != 1 or path.parent != Path(parent) or name in self.owned:
            raise ValueError('NAMESPACE_CREATE_NOT_EXACT')
        value = path.lstat()
        type_matches = stat.S_ISREG(value.st_mode) and value.st_nlink == 1 if regular else stat.S_ISDIR(value.st_mode)
        if not type_matches:
            raise ValueError('NAMESPACE_OWNED_ENTRY_TYPE')
        self.owned[name] = entry_identity(value)

    def check(self, allowed=()):
        if set(allowed) != set(self.owned):
            raise ValueError('NAMESPACE_CREATION_STAGE')
        for parent, (identity, original) in self.parents.items():
            expected = dict(original)
            expected.update({Path(name).name: row for name, row in self.owned.items()
                             if (self.home / name).parent == parent})
            try:
                found_identity, actual = read_children(parent)
            except OSError as error:
                raise ValueError('NAMESPACE_PARENT_ALIAS_OR_MISSING') from error
            if identity != found_identity:
                raise ValueError('NAMESPACE_PARENT_REPLACED')
            if actual != expected:
                raise ValueError('NAMESPACE_UNDECLARED_OR_REPLACED_ENTRY')
        for name, original in self.originals.items():
            if name in allowed:
                continue
            try:
                current = self.read_absence(self.home / name)
            except (OSError, ValueError) as error:
                raise ValueError('NAMESPACE_ABSENCE_CHANGED') from error
            if (current[0], current[1][:3], current[2]) != (original[0], original[1][:3], original[2]):
                raise ValueError('NAMESPACE_ABSENCE_CHANGED')
        return True


class LaunchNamespace:
    """Accept creations only at the matching producer boundary in the first role."""

    def __init__(self, home, role):
        from .control_publications import authority_obligations
        from .inventory import _absence_original
        from .integrated_release import roles
        from . import polygon_admission as scope

        rows = roles()
        scope.require(role == scope.ROLES[0], 'FRESH_NAMESPACE_FIRST_ROLE')
        self.home = home
        self.role = role
        self.registry = scope.REGISTRY
        self.markers = tuple(row.path for row in authority_obligations(scope.control_context(role))
                             if row.role == role and row.kind in ('audit-handoff', 'audit-consumed'))
        scope.require(len(self.markers) == 2, 'FRESH_NAMESPACE_EXACT_AUDIT_MARKERS')
        self.directories = {'profile': scope.PROFILE, 'slot': 'evidence/betarc01/' + rows[role]['slot'],
                            'escrow': scope.ROOT}
        self.progression = (self.registry, *self.markers, *self.directories.values())
        self.guard = Namespace(home, (*self.progression[:4], scope.ROOT,
                               *('evidence/betarc01/' + row['slot'] for row in rows.values())),
                               _absence_original)
        self.created = []

    @property
    def profile_recorded(self):
        return self.directories['profile'] in self.created

    def revalidate(self):
        return self.guard.check(self.created)

    def _record(self, name, *, regular=False):
        from .polygon_admission import require

        require(len(self.created) < len(self.progression) and self.progression[len(self.created)] == name,
                'FRESH_NAMESPACE_PRODUCER_ORDER')
        self.guard.adopt(name, regular=regular)
        self.created.append(name)

    def registry_created(self):
        if not self.created:
            self._record(self.registry)
        self.revalidate()

    def audit_consumed(self, audit):
        from .polygon_admission import current, require
        from .selected_history import require_consumed

        require(audit == require_consumed(self.role, current().candidate), 'FRESH_NAMESPACE_EXACT_AUDIT')
        for marker in self.markers:
            self._record(marker, regular=True)
        self.revalidate()

    def record_directory(self, stage, path):
        from .polygon_admission import require

        name = self.directories[stage]
        require(Path(path) == self.home / name, 'FRESH_NAMESPACE_EXACT_DIRECTORY')
        self._record(name)
        self.revalidate()


def retained_campaigns():
    """Charge and bind both failed predecessors before screening the successor."""
    from io import BytesIO
    import json
    from zipfile import ZipFile
    from polygon_capsule import PARENT, read_regular, sha
    from .paths import repository
    from .polygon_admission import require

    campaigns = (
        ('a7', 'betasim25-repair03', '14864504580ee7b1dc156f882b946dac00ee374e3d16895c3b53414baf20b85e',
         'c2d123f26e3862134cd70efcd2970caf4dc517766620fff376c397664c091d1f'),
        ('a8', 'betasim25-repair04', '762c57d46eaf15ede9bc6dc1a7da830f08d3b471a91e604a2f736146b27670a6',
         'ec3df3a8607fbf48cf257a4a7f69b009a812fd13e083fb948309f3435c53deeb'),
        ('a9', 'betasim25-repair05', '8b466a64e6a32f6eda692240b2c4e9fb9027efda5d15bc7e2e7de5e50421e1b8',
         '7b1c90092bb97a8cc59eee0fd24e2cc6cd52cbad7c3e48220e8b72989fcfdedf'),
    )
    repo = repository()
    result = []
    for name, attempt, candidate, terminal in campaigns:
        area = repo / 'planning/beta-clean-01' / name
        raw, info = read_regular(area / 'polygon-capsule.zip', 52 * 1024, immutable=True)
        require(sha(raw) == candidate and info.st_nlink == 1, 'EXACT_RETAINED_CAPSULE:' + name)
        with ZipFile(BytesIO(raw)) as archive:
            bootstrap = json.loads(archive.read('manifest.json'))['bootstrap']
        held = info.st_blocks * 512
        for filename in ('launcher.py', 'polygon_capsule.py'):
            wrapper, item = read_regular(area / filename, 16 * 1024, immutable=False)
            require(sha(wrapper) == bootstrap[filename] and item.st_nlink == 1,
                    'EXACT_RETAINED_WRAPPER:' + name)
            held += item.st_blocks * 512
        prefix = repo / 'evidence/betarc01/reports' / (attempt + '-supervisor')
        terminal_raw, _ = read_regular(prefix.with_suffix('.terminal'), 4096, immutable=False)
        record = json.loads(terminal_raw)
        require(sha(terminal_raw) == terminal and record['candidateSHA256'] == candidate
                and record['rootExit'] == 1 and record['captureComplete'] is True,
                'EXACT_RETAINED_TERMINAL:' + name)
        actual = sum(prefix.with_suffix('.' + ext).stat().st_blocks * 512
                     for ext in ('control', 'stdout', 'stderr', 'terminal'))
        result.append({'name': name, 'sha256': candidate, 'artifactBytes': held,
                       'diagnosticActualBytes': actual, 'spentAttempts': 1, 'failedOwnerRefundBytes': 0})
    draft = repo / 'planning/beta-sim-integrated02/runtime'
    raw, item = read_regular(draft / 'polygon-capsule.zip', 52 * 1024, immutable=True)
    require(sha(raw) == 'de6bd86c63633bd3e2b1ea17d5f1d133a78791836ace262870af97d9b488ce85', 'EXACT_RETAINED_PREACTOR_V0')
    with ZipFile(BytesIO(raw)) as archive:
        bootstrap = json.loads(archive.read('manifest.json'))['bootstrap']
    allocated = item.st_blocks * 512
    for filename, pin in bootstrap.items():
        require(filename in ('launcher.py','polygon_capsule.py'), 'RETAINED_V0_BOOTSTRAP')
        wrapper, item = read_regular(draft / filename, 16384, immutable=False)
        require(sha(wrapper) == pin, 'EXACT_RETAINED_V0_WRAPPER')
        allocated += item.st_blocks * 512
    result.append({'name':'integrated02-v0', 'sha256':sha(raw), 'artifactBytes':allocated,
                   'diagnosticActualBytes':0, 'spentAttempts':0, 'failedOwnerRefundBytes':0,
                   'status':'READONLY_SCHEMA_REFUSED_NO_RUNTIME_SLOT'})
    area = repo / 'planning/beta-sim-integrated02/runtime-r1'
    capsule, item = read_regular(area / 'polygon-capsule.zip', 52*1024, immutable=True)
    require(sha(capsule)=='5be822c706b1fced0083a07a8b5b5b5b9d9b0edaa4646f7ac223a9edee88cf87','EXACT_RETAINED_R1')
    with ZipFile(BytesIO(capsule)) as package:
        bootstrap=json.loads(package.read('manifest.json'))['bootstrap']
    charged=item.st_blocks*512
    for name,pin in bootstrap.items():
        wrapper,item=read_regular(area/name,16384,immutable=False)
        require(name in ('launcher.py','polygon_capsule.py')and sha(wrapper)==pin,'RETAINED_R1_BOOTSTRAP')
        charged+=item.st_blocks*512
    prefix=repo/'evidence/betarc01/reports/beta-sim-integrated02-supervisor'
    terminal,item=read_regular(prefix.with_suffix('.terminal'),4096,immutable=False)
    value=json.loads(terminal)
    require(sha(terminal)=='59e9e54536144441890f47107e9efd454d6976829d11e7795d2644f59d039a18'and value['captureComplete']is True and value['rootExit']==1,'RETAINED_R1_COMPLETE_FAILURE')
    diagnostic=sum(prefix.with_suffix('.'+n).stat().st_blocks*512 for n in ('control','stdout','stderr','terminal'))
    result.append({'name':'integrated02-r1','sha256':sha(capsule),'artifactBytes':charged,'diagnosticActualBytes':diagnostic,'spentAttempts':1,'failedOwnerRefundBytes':0})
    area=repo/'planning/beta-sim-integrated02/runtime-r2'
    capsule,item=read_regular(area/'polygon-capsule.zip',52*1024,immutable=True)
    require(sha(capsule)=='a83f7c6983f7cf53bc44d9f5d7505489464458a968e8ee4066ea5c6e2c9c6cf2','EXACT_RETAINED_R2')
    with ZipFile(BytesIO(capsule))as package:bootstrap=json.loads(package.read('manifest.json'))['bootstrap']
    charged=item.st_blocks*512
    for name,pin in bootstrap.items():
        wrapper,item=read_regular(area/name,16384,immutable=False);require(sha(wrapper)==pin,'RETAINED_R2_BOOTSTRAP');charged+=item.st_blocks*512
    prefix=repo/'evidence/betarc01/reports/beta-sim-integrated02-r2-supervisor'
    terminal,item=read_regular(prefix.with_suffix('.terminal'),4096,immutable=False)
    require(sha(terminal)=='f201bbbb9e5c59f8daafc67fc96e3a4d5b07fa8a96c78613ca72b0dac1e750c9','RETAINED_R2_FAILURE_TERMINAL')
    diagnostic=sum(prefix.with_suffix('.'+n).stat().st_blocks*512 for n in('control','stdout','stderr','terminal'))
    result.append({'name':'integrated02-r2','sha256':sha(capsule),'artifactBytes':charged,'diagnosticActualBytes':diagnostic,'spentAttempts':1,'failedOwnerRefundBytes':0})
    area=repo/'planning/evidence-candidate04/runtime'
    capsule,item=read_regular(area/'polygon-capsule.zip',52*1024,immutable=True)
    require(sha(capsule)=='016f9e9f9d5afde7efda8501631c421cd46a5ec7578649439c48bba4e3308fdf','EXACT_RETAINED_C4')
    with ZipFile(BytesIO(capsule))as package:bootstrap=json.loads(package.read('manifest.json'))['bootstrap']
    charged=item.st_blocks*512
    for name,pin in bootstrap.items():
        wrapper,item=read_regular(area/name,16384,immutable=False);require(sha(wrapper)==pin,'RETAINED_C4_BOOTSTRAP');charged+=item.st_blocks*512
    result.append({'name':'evidence-candidate04','sha256':sha(capsule),'artifactBytes':charged,'diagnosticActualBytes':0,'spentAttempts':0,'failedOwnerRefundBytes':0})
    area=repo/'planning/artifact-storage06/runtime'
    capsule,item=read_regular(area/'polygon-capsule.zip',52*1024,immutable=True)
    require(sha(capsule)=='f5e5d77678c934a9773671d7a28a483b3ff30c8a9b4f10a70f2394070850b658','EXACT_RETAINED_C6')
    with ZipFile(BytesIO(capsule))as package:bootstrap=json.loads(package.read('manifest.json'))['bootstrap']
    charged=item.st_blocks*512
    for name,pin in bootstrap.items():
        wrapper,item=read_regular(area/name,16384,immutable=False);require(sha(wrapper)==pin,'RETAINED_C6_BOOTSTRAP');charged+=item.st_blocks*512
    prefix=repo/'evidence/betarc01/reports/artifact-storage06-supervisor'
    terminal,item=read_regular(prefix.with_suffix('.terminal'),4096,immutable=False)
    require(sha(terminal)=='431496c6b3886436d1525fc3edced07ef1f250561a12c684fa08694f27d4c6b5','EXACT_RETAINED_C6_FAILURE')
    diagnostic=sum(prefix.with_suffix('.'+n).stat().st_blocks*512 for n in('control','stdout','stderr','terminal'))
    result.append({'name':'artifact-storage06','sha256':sha(capsule),'artifactBytes':charged,'diagnosticActualBytes':diagnostic,'spentAttempts':1,'failedOwnerRefundBytes':0})
    area=repo/'planning/lock-contract07/runtime'
    capsule,item=read_regular(area/'polygon-capsule.zip',52*1024,immutable=True)
    require(sha(capsule)=='6658d8f4a7760f2374e6cad9a1a6e4a91237b0270ad9b20491d9d63a27a0675b','EXACT_RETAINED_C7')
    with ZipFile(BytesIO(capsule))as package:bootstrap=json.loads(package.read('manifest.json'))['bootstrap']
    charged=item.st_blocks*512
    for name,pin in bootstrap.items():
        wrapper,item=read_regular(area/name,16384,immutable=False);require(sha(wrapper)==pin,'RETAINED_C7_BOOTSTRAP');charged+=item.st_blocks*512
    prefix=repo/'evidence/betarc01/reports/lock-contract07-supervisor'
    terminal,item=read_regular(prefix.with_suffix('.terminal'),4096,immutable=False)
    require(sha(terminal)=='75464b8f17a10174dd14bf519e109154421cab4855b6a6fe3460c4e15bffea4c','EXACT_RETAINED_C7_FAILURE')
    diagnostic=sum(prefix.with_suffix('.'+n).stat().st_blocks*512 for n in('control','stdout','stderr','terminal'))
    result.append({'name':'lock-contract07','sha256':sha(capsule),'artifactBytes':charged,'diagnosticActualBytes':diagnostic,'spentAttempts':1,'failedOwnerRefundBytes':0})
    area=repo/'planning/source-zip08/runtime'
    capsule,item=read_regular(area/'polygon-capsule.zip',52*1024,immutable=True)
    require(sha(capsule)=='714d0b505b3ab5791f2ed2755f731add44d1341a626dadfeb980794a68099b29','EXACT_RETAINED_C8')
    with ZipFile(BytesIO(capsule))as package:bootstrap=json.loads(package.read('manifest.json'))['bootstrap']
    charged=item.st_blocks*512
    for name,pin in bootstrap.items():
        wrapper,item=read_regular(area/name,16384,immutable=False);require(sha(wrapper)==pin,'RETAINED_C8_BOOTSTRAP');charged+=item.st_blocks*512
    prefix=repo/'evidence/betarc01/reports/source-zip08-supervisor'
    terminal,item=read_regular(prefix.with_suffix('.terminal'),4096,immutable=False)
    require(sha(terminal)=='7b94b4df6633c4556a49bacaf5977eaf7e061ae92f66ab219f3610d24ae09098','EXACT_RETAINED_C8_FAILURE')
    diagnostic=sum(prefix.with_suffix('.'+n).stat().st_blocks*512 for n in('control','stdout','stderr','terminal'))
    result.append({'name':'source-zip08','sha256':sha(capsule),'artifactBytes':charged,'diagnosticActualBytes':diagnostic,'spentAttempts':1,'failedOwnerRefundBytes':0})
    area=repo/'planning/inventory09/runtime'
    capsule,item=read_regular(area/'polygon-capsule.zip',52*1024,immutable=True)
    require(sha(capsule)=='d0dd9865aabd75bcbd5aeae5d68c60b94b19aace81f553d5b488ac35a9c54912','EXACT_RETAINED_C9')
    with ZipFile(BytesIO(capsule))as package:bootstrap=json.loads(package.read('manifest.json'))['bootstrap']
    charged=item.st_blocks*512
    for name,pin in bootstrap.items():
        wrapper,item=read_regular(area/name,16384,immutable=False);require(sha(wrapper)==pin,'RETAINED_C9_BOOTSTRAP');charged+=item.st_blocks*512
    prefix=repo/'evidence/betarc01/reports/inventory09-supervisor'
    terminal,item=read_regular(prefix.with_suffix('.terminal'),4096,immutable=False)
    require(sha(terminal)=='17d2c9b0cba7423ad4ef271c2315c945b20ec3d5adb0eb3df6a5f0938d6943d7','EXACT_RETAINED_C9_FAILURE')
    diagnostic=sum(prefix.with_suffix('.'+n).stat().st_blocks*512 for n in('control','stdout','stderr','terminal'))
    result.append({'name':'inventory09','sha256':sha(capsule),'artifactBytes':charged,'diagnosticActualBytes':diagnostic,'spentAttempts':1,'failedOwnerRefundBytes':0})
    area=repo/'planning/capture10/runtime'
    capsule,item=read_regular(area/'polygon-capsule.zip',52*1024,immutable=True)
    require(sha(capsule)=='f9d92c2144fb0cda19a15ecf3bd6094780a6f7146d427a30a2472f753ca80e9b','RETAINED_C10_BYTES')
    with ZipFile(BytesIO(capsule))as package:bootstrap=json.loads(package.read('manifest.json'))['bootstrap']
    charged=item.st_blocks*512
    for name,pin in bootstrap.items():
        wrapper,item=read_regular(area/name,16384,immutable=False);require(sha(wrapper)==pin,'RETAINED_C10_BOOTSTRAP');charged+=item.st_blocks*512
    result.append({'name':'capture10','sha256':sha(capsule),'artifactBytes':charged,'diagnosticActualBytes':0,'spentAttempts':0,'failedOwnerRefundBytes':0})
    area=repo/'planning/package13/runtime'
    capsule,item=read_regular(area/'polygon-capsule.zip',52*1024,immutable=True)
    require(sha(capsule)=='507034f9d9e79130364bcf729da0333bca13c7603191ec4be2af78937b96e102','RETAINED_C13_BYTES')
    with ZipFile(BytesIO(capsule))as package:bootstrap=json.loads(package.read('manifest.json'))['bootstrap']
    charged=item.st_blocks*512
    for name,pin in bootstrap.items():
        wrapper,item=read_regular(area/name,16384,immutable=False);require(sha(wrapper)==pin,'RETAINED_C13_BOOTSTRAP');charged+=item.st_blocks*512
    spec,item=read_regular(area/'emulator-spec.json',65536,immutable=True);require(sha(spec)=='27d62078a9a6bc141da9edad8b0f458ee2484ee2c739c082915bca7c1de1f096','RETAINED_C13_SPEC')
    charged+=item.st_blocks*512
    result.append({'name':'package13','sha256':sha(capsule),'artifactBytes':charged,'diagnosticActualBytes':0,'spentAttempts':0,'failedOwnerRefundBytes':0})
    area=repo/'planning/package13r1/runtime'
    capsule,item=read_regular(area/'polygon-capsule.zip',52*1024,immutable=True)
    require(sha(capsule)=='e1bc634004553431d7e5d45a5ebfde53669cc16838ecd23eb167ef40156cab43','RETAINED_C13R1_BYTES')
    with ZipFile(BytesIO(capsule))as package:bootstrap=json.loads(package.read('manifest.json'))['bootstrap']
    charged=item.st_blocks*512
    for name,pin in bootstrap.items():
        wrapper,item=read_regular(area/name,16384,immutable=False);require(sha(wrapper)==pin,'RETAINED_C13R1_BOOTSTRAP');charged+=item.st_blocks*512
    spec,item=read_regular(area/'emulator-spec.json',65536,immutable=True);require(sha(spec)=='27d62078a9a6bc141da9edad8b0f458ee2484ee2c739c082915bca7c1de1f096','RETAINED_C13R1_SPEC');charged+=item.st_blocks*512
    prefix=repo/'evidence/betarc01/reports/package13r1-supervisor'
    terminal,item=read_regular(prefix.with_suffix('.terminal'),4096,immutable=False);require(sha(terminal)=='80489d7970efad3876145542992d9683041251c564dbea72e910a598ac6acd43','C13R1_ORIGINAL_FAILURE')
    record=json.loads(terminal);require(record['rootExit']==1 and record['captureComplete']is True,'C13R1_CAPTURE_COMPLETE')
    for pid in(record['rootPID'],record['controllerPID']):
        if _closed_before_current_boot(prefix,terminal):continue
        try:os.kill(pid,0)
        except ProcessLookupError:continue
        raise ValueError('C13R1_PUBLISHER_STILL_PRESENT')
    diagnostic=sum(prefix.with_suffix('.'+n).stat().st_blocks*512 for n in('control','stdout','stderr','terminal'))
    result.append({'name':'package13r1','sha256':sha(capsule),'artifactBytes':charged,'diagnosticActualBytes':diagnostic,'spentAttempts':1,'failedOwnerRefundBytes':0})
    area=repo/'planning/package13r2/runtime'
    capsule,item=read_regular(area/'polygon-capsule.zip',52*1024,immutable=True)
    require(sha(capsule)=='386b3997360e3168039dd04164035612afa26562e2cc5d771d5e972c3f532864','RETAINED_C13R2_BYTES')
    with ZipFile(BytesIO(capsule))as package:bootstrap=json.loads(package.read('manifest.json'))['bootstrap']
    charged=item.st_blocks*512
    for name,pin in bootstrap.items():
        wrapper,item=read_regular(area/name,16384,immutable=False);require(sha(wrapper)==pin,'RETAINED_C13R2_BOOTSTRAP');charged+=item.st_blocks*512
    spec,item=read_regular(area/'emulator-spec.json',65536,immutable=True);require(sha(spec)=='02a3415a8b61fbb7eff3d68227a5b3bd0d8b36fb9eb5d21559f0ca0abd6db44d','RETAINED_C13R2_SPEC');charged+=item.st_blocks*512
    prefix=repo/'evidence/betarc01/reports/shortqual12r2-supervisor'
    terminal,item=read_regular(prefix.with_suffix('.terminal'),4096,immutable=False);require(sha(terminal)=='e96a6f2f53e2c8d49d2c87f64130e01558c4489047eb48762a3c86ce7cb37a8f','C13R2_ORIGINAL_FAILURE')
    record=json.loads(terminal);require(record['rootExit']==1 and record['captureComplete']is True,'C13R2_CAPTURE_COMPLETE')
    for pid in(record['rootPID'],record['controllerPID']):
        if _closed_before_current_boot(prefix,terminal):continue
        try:os.kill(pid,0)
        except ProcessLookupError:continue
        raise ValueError('C13R2_PUBLISHER_STILL_PRESENT')
    diagnostic=sum(prefix.with_suffix('.'+n).stat().st_blocks*512 for n in('control','stdout','stderr','terminal'))
    result.append({'name':'package13r2','sha256':sha(capsule),'artifactBytes':charged,'diagnosticActualBytes':diagnostic,'spentAttempts':1,'failedOwnerRefundBytes':0})
    area=repo/'planning/hosthealth14/runtime'
    capsule,item=read_regular(area/'polygon-capsule.zip',52*1024,immutable=True)
    require(sha(capsule)=='3f95b917e41cf0d267d4e6ccda3f795de0cfdd8670fafd9a7144892ee2ba0067','RETAINED_H14_BYTES')
    with ZipFile(BytesIO(capsule))as package:bootstrap=json.loads(package.read('manifest.json'))['bootstrap']
    charged=item.st_blocks*512
    for name,pin in bootstrap.items():
        wrapper,item=read_regular(area/name,16384,immutable=False);require(sha(wrapper)==pin,'RETAINED_H14_BOOTSTRAP');charged+=item.st_blocks*512
    spec,item=read_regular(area/'emulator-spec.json',65536,immutable=True);require(sha(spec)=='4e8057168664d2f47e1ea37a4fc80eaacffa68f057b52408faf1746167851266','RETAINED_H14_SPEC');charged+=item.st_blocks*512
    prefix=repo/'evidence/betarc01/reports/hosthealth14-supervisor'
    terminal,item=read_regular(prefix.with_suffix('.terminal'),4096,immutable=False);require(sha(terminal)=='50c9872a0a30a2844ef9ed2b7622864d741450c2c5ec3df8682bfceaef274983','H14_ORIGINAL_FAILURE')
    record=json.loads(terminal);require(record['rootExit']==1 and record['captureComplete']is True,'H14_CAPTURE_COMPLETE')
    for pid in(record['rootPID'],record['controllerPID']):
        if _closed_before_current_boot(prefix,terminal):continue
        try:os.kill(pid,0)
        except ProcessLookupError:continue
        raise ValueError('H14_PUBLISHER_STILL_PRESENT')
    require(not(repo/'evidence/betarc01/m6301').exists()and not(repo/'evidence/betarc01/reports/hosthealth14-ownership').exists(),'H14_PRE_SLOT_NO_NEW_OWNER')
    diagnostic=sum(prefix.with_suffix('.'+n).stat().st_blocks*512 for n in('control','stdout','stderr','terminal'))
    result.append({'name':'hosthealth14','sha256':sha(capsule),'artifactBytes':charged,'diagnosticActualBytes':diagnostic,'spentAttempts':1,'failedOwnerRefundBytes':0})
    area=repo/'planning/nativecockpit15/runtime'
    capsule,item=read_regular(area/'polygon-capsule.zip',52*1024,immutable=True)
    require(sha(capsule)=='50fb47c185b442eaefa1255a799fb6e2a422142568cdf19ff4f4f80abf05dcc1','RETAINED_N15_BYTES')
    with ZipFile(BytesIO(capsule))as package:bootstrap=json.loads(package.read('manifest.json'))['bootstrap']
    charged=item.st_blocks*512
    for name,pin in bootstrap.items():
        wrapper,item=read_regular(area/name,16384,immutable=False);require(sha(wrapper)==pin,'RETAINED_N15_BOOTSTRAP');charged+=item.st_blocks*512
    spec,item=read_regular(area/'emulator-spec.json',65536,immutable=True);require(sha(spec)=='2f11577283f36cdfb375bc6e92edf788a320388ab7f8bd6e096477df6f207024','RETAINED_N15_SPEC');charged+=item.st_blocks*512
    prefix=repo/'evidence/betarc01/reports/nativecockpit15-supervisor'
    terminal,item=read_regular(prefix.with_suffix('.terminal'),4096,immutable=False);require(sha(terminal)=='84580a393836ade97a369e755c3e3f9ef3f36958a667bc1a3d2c5ed8e56d5f23','N15_ORIGINAL_FAILURE')
    record=json.loads(terminal);require(record['rootExit']==1 and record['captureComplete']is True,'N15_CAPTURE_COMPLETE')
    for pid in(record['rootPID'],record['controllerPID']):
        if _closed_before_current_boot(prefix,terminal):continue
        try:os.kill(pid,0)
        except ProcessLookupError:continue
        raise ValueError('N15_PUBLISHER_STILL_PRESENT')
    require(not(repo/'evidence/betarc01/m6401').exists()and not(repo/'evidence/betarc01/reports/nativecockpit15-ownership').exists(),'N15_PRE_SLOT_NO_NEW_OWNER')
    diagnostic=sum(prefix.with_suffix('.'+n).stat().st_blocks*512 for n in('control','stdout','stderr','terminal'))
    result.append({'name':'nativecockpit15','sha256':sha(capsule),'artifactBytes':charged,'diagnosticActualBytes':diagnostic,'spentAttempts':1,'failedOwnerRefundBytes':0})
    area=repo/'planning/nativecockpit15r1/runtime'
    capsule,item=read_regular(area/'polygon-capsule.zip',52*1024,immutable=True)
    require(sha(capsule)=='088065d8fc71caf9340a91031318475323e81f657eba38cb83933b874bbc0a0b','RETAINED_N15R1_BYTES')
    with ZipFile(BytesIO(capsule))as package:bootstrap=json.loads(package.read('manifest.json'))['bootstrap']
    charged=item.st_blocks*512
    for name,pin in bootstrap.items():
        wrapper,item=read_regular(area/name,16384,immutable=False);require(sha(wrapper)==pin,'RETAINED_N15R1_BOOTSTRAP');charged+=item.st_blocks*512
    spec,item=read_regular(area/'emulator-spec.json',65536,immutable=True);require(sha(spec)=='caa5cb50f1926e226e32f4a2cfbb507a5f3ec9db1333bf488babc31827ef24f8','RETAINED_N15R1_SPEC');charged+=item.st_blocks*512
    require(not(repo/'evidence/betarc01/m6501').exists()and not(repo/'evidence/betarc01/reports/nativecockpit15r1-ownership').exists(),'N15R1_UNATTEMPTED')
    result.append({'name':'nativecockpit15r1','sha256':sha(capsule),'artifactBytes':charged,'diagnosticActualBytes':0,'spentAttempts':0,'failedOwnerRefundBytes':0})
    area=repo/'planning/native-e2e01/runtime'
    capsule,item=read_regular(area/'polygon-capsule.zip',52*1024,immutable=True)
    require(sha(capsule)=='2f6945fbb9db7185860e35e9180fa1c40620958dc43694c6741f4c984cec0675','RETAINED_NATIVE_E2E01_BYTES')
    with ZipFile(BytesIO(capsule))as package:bootstrap=json.loads(package.read('manifest.json'))['bootstrap']
    charged=item.st_blocks*512
    for name,pin in bootstrap.items():
        wrapper,item=read_regular(area/name,16384,immutable=False);require(sha(wrapper)==pin,'RETAINED_NATIVE_E2E01_BOOTSTRAP');charged+=item.st_blocks*512
    spec,item=read_regular(area/'emulator-spec.json',65536,immutable=True);require(sha(spec)=='32e96ded2662ba70690c2be1389a493c44aac4f3ed4c3f0cc8484fb02f0ac22a','RETAINED_NATIVE_E2E01_SPEC');charged+=item.st_blocks*512
    require(not(repo/'evidence/betarc01/m6601').exists()and not(repo/'evidence/betarc01/reports/native-e2e01-ownership').exists(),'NATIVE_E2E01_PREFLIGHT_ONLY')
    result.append({'name':'native-e2e01','sha256':sha(capsule),'artifactBytes':charged,'diagnosticActualBytes':0,'spentAttempts':0,'failedOwnerRefundBytes':0})
    area=repo/'planning/native-e2e01r1/runtime'
    capsule,item=read_regular(area/'polygon-capsule.zip',52*1024,immutable=True)
    require(sha(capsule)=='3700fffa8d024097de492b705bf26734c9849b6ec20c5a721a369456be8cea9e','RETAINED_NATIVE_E2E01_BYTES')
    with ZipFile(BytesIO(capsule))as package:bootstrap=json.loads(package.read('manifest.json'))['bootstrap']
    charged=item.st_blocks*512
    for name,pin in bootstrap.items():
        wrapper,item=read_regular(area/name,16384,immutable=False);require(sha(wrapper)==pin,'RETAINED_NATIVE_E2E01_BOOTSTRAP');charged+=item.st_blocks*512
    spec,item=read_regular(area/'emulator-spec.json',65536,immutable=True);require(sha(spec)=='f1b3247178ad5221869ba0e9c44a893418da56b3276cebae95db8015369b0f13','RETAINED_NATIVE_E2E01_SPEC');charged+=item.st_blocks*512
    require(not(repo/'evidence/betarc01/m6701').exists()and not(repo/'evidence/betarc01/reports/native-e2e01r1-ownership').exists(),'NATIVE_E2E01_PREFLIGHT_ONLY')
    result.append({'name':'native-e2e01r1','sha256':sha(capsule),'artifactBytes':charged,'diagnosticActualBytes':0,'spentAttempts':0,'failedOwnerRefundBytes':0})
    area=repo/'planning/native-e2e01r2/runtime'
    capsule,item=read_regular(area/'polygon-capsule.zip',52*1024,immutable=True)
    require(sha(capsule)=='48dfc86857ce76bf93ce87614df949789462eae6abbefa1123d798644da159a6','RETAINED_NATIVE_E2E01_BYTES')
    with ZipFile(BytesIO(capsule))as package:bootstrap=json.loads(package.read('manifest.json'))['bootstrap']
    charged=item.st_blocks*512
    for name,pin in bootstrap.items():
        wrapper,item=read_regular(area/name,16384,immutable=False);require(sha(wrapper)==pin,'RETAINED_NATIVE_E2E01_BOOTSTRAP');charged+=item.st_blocks*512
    spec,item=read_regular(area/'emulator-spec.json',65536,immutable=True);require(sha(spec)=='ee27253d0100a9a058121b0bb4274d1932262728f4f125c1a317cf714e03e3de','RETAINED_NATIVE_E2E01_SPEC');charged+=item.st_blocks*512
    require((repo/'evidence/betarc01/m6801').is_dir()and(repo/'evidence/betarc01/reports/native-e2e01r2-ownership').is_dir(),'NATIVE_E2E01R2_RETAINED_FAILURE')
    prefix=repo/'evidence/betarc01/reports/native-e2e01r2-supervisor'
    terminal,info=read_regular(prefix.with_suffix('.terminal'),4096,immutable=False)
    require(sha(terminal)=='70f9a93a88ce562d766777397c99ec9994f90114b9f4c296be8a16fb8fa960e1','R2_EXACT_FAILED_CAPTURE')
    record=json.loads(terminal);require(record['rootExit']==1 and record['captureComplete']is True,'R2_CAPTURE_COMPLETE')
    for pid in(record['rootPID'],record['controllerPID']):
        try:os.kill(pid,0)
        except ProcessLookupError:continue
        raise ValueError('R2_FAILED_PRODUCER_PRESENT')
    diagnostic=sum(prefix.with_suffix('.'+n).stat().st_blocks*512 for n in('control','stdout','stderr','terminal'))
    result.append({'name':'native-e2e01r2','sha256':sha(capsule),'artifactBytes':charged,'diagnosticActualBytes':diagnostic,'spentAttempts':1,'failedOwnerRefundBytes':0})
    area=repo/'planning/native-e2e01r3/runtime'
    capsule,item=read_regular(area/'polygon-capsule.zip',52*1024,immutable=True)
    require(sha(capsule)=='dddc81eaad0d1dd012747af81f2ffdabc5cca0581c4797ed306aac138b02b1dc','RETAINED_R3_BYTES')
    with ZipFile(BytesIO(capsule))as package:bootstrap=json.loads(package.read('manifest.json'))['bootstrap']
    charged=item.st_blocks*512
    for name,pin in bootstrap.items():
        wrapper,item=read_regular(area/name,16384,immutable=False);require(sha(wrapper)==pin,'RETAINED_R3_BOOTSTRAP');charged+=item.st_blocks*512
    spec,item=read_regular(area/'emulator-spec.json',65536,immutable=True);require(sha(spec)=='1f336497a3b9f5951cc15219f82b45d8b1f4f6202dd09b1000aad6910b34e5b9','RETAINED_R3_SPEC');charged+=item.st_blocks*512
    alias=area/'dddc81eaad0d1dd012747af81f2ffdabc5cca0581c4797ed306aac138b02b1dc'/'native.apk';body,item=read_regular(alias,156275,immutable=True)
    original,olditem=read_regular(repo/'evidence/nativejournal17/candidates/99a987c3efafb146bdd3c241787602e4b4d305ead11ce1e6a21164b9f735656d/native.apk',156275,immutable=True)
    require(sha(body)==sha(original)=='6ead6b3d0173d94a35c77d60748225bf10fb337fc1ed60eee389f1e3c7b8d20f'and(item.st_dev,item.st_ino)==(olditem.st_dev,olditem.st_ino),'RETAINED_R3_KNOWN_CHARGED_NATIVE_INODE')
    charged+=alias.parent.stat().st_blocks*512
    require(not(repo/'evidence/betarc01/m6901').exists()and not(repo/'evidence/betarc01/reports/native-e2e01r3-ownership').exists(),'R3_PREFLIGHT_ONLY')
    result.append({'name':'native-e2e01r3','sha256':sha(capsule),'artifactBytes':charged,'diagnosticActualBytes':0,'spentAttempts':0,'failedOwnerRefundBytes':0})
    area=repo/'planning/native-e2e01r4/runtime'
    capsule,item=read_regular(area/'polygon-capsule.zip',52*1024,immutable=True)
    require(sha(capsule)=='e23325f97829dc4905fce3f7f60d4a6b20fcb32083ea1b9e0367f3e3afa85e69','RETAINED_R4_BYTES')
    with ZipFile(BytesIO(capsule))as package:bootstrap=json.loads(package.read('manifest.json'))['bootstrap']
    charged=item.st_blocks*512;seen=set()
    for name,pin in bootstrap.items():
        wrapper,item=read_regular(area/name,16384,immutable=False);require(sha(wrapper)==pin,'RETAINED_R4_BOOTSTRAP');key=(item.st_dev,item.st_ino)
        if key not in seen:seen.add(key);charged+=item.st_blocks*512
    spec,item=read_regular(area/'emulator-spec.json',65536,immutable=True);require(sha(spec)=='1f336497a3b9f5951cc15219f82b45d8b1f4f6202dd09b1000aad6910b34e5b9'and item.st_nlink==1,'RETAINED_R4_SPEC');charged+=item.st_blocks*512
    alias=area/'e23325f97829dc4905fce3f7f60d4a6b20fcb32083ea1b9e0367f3e3afa85e69/native.apk';body,item=read_regular(alias,156275,immutable=True)
    original,olditem=read_regular(repo/'evidence/nativejournal17/candidates/99a987c3efafb146bdd3c241787602e4b4d305ead11ce1e6a21164b9f735656d/native.apk',156275,immutable=True)
    require(sha(body)==sha(original)=='6ead6b3d0173d94a35c77d60748225bf10fb337fc1ed60eee389f1e3c7b8d20f'and(item.st_dev,item.st_ino)==(olditem.st_dev,olditem.st_ino),'RETAINED_R4_PAID_NATIVE_INODE');charged+=alias.parent.stat().st_blocks*512
    prefix=repo/'evidence/betarc01/reports/native-e2e01r4-supervisor'
    terminal,info=read_regular(prefix.with_suffix('.terminal'),4096,immutable=False);require(sha(terminal)=='a089ec7b2807efb33d9cc96466001ead344568eb7edf93a58c2510e9ac48ccc0','RETAINED_R4_CAPTURE')
    record=json.loads(terminal);require(record['rootExit']==1 and record['captureComplete']is True,'RETAINED_R4_CLOSED_CAPTURE')
    for pid in(record['rootPID'],record['controllerPID']):
        try:os.kill(pid,0)
        except ProcessLookupError:continue
        raise ValueError('RETAINED_R4_PRODUCER_PRESENT')
    diagnostic=sum(prefix.with_suffix('.'+n).stat().st_blocks*512 for n in('control','stdout','stderr','terminal'))
    result.append({'name':'native-e2e01r4','sha256':sha(capsule),'artifactBytes':charged,'diagnosticActualBytes':diagnostic,'spentAttempts':1,'failedOwnerRefundBytes':0})
    area=repo/'planning/native-e2e02/runtime';capsule,item=read_regular(area/'polygon-capsule.zip',52*1024,immutable=True)
    require(sha(capsule)=='557965382eb930487daae8b3732043cc0b2e43431dab79792ae8581b17868522','RETAINED_E2E02_BYTES')
    with ZipFile(BytesIO(capsule))as package:bootstrap=json.loads(package.read('manifest.json'))['bootstrap']
    charged=item.st_blocks*512;seen=set()
    for name,pin in bootstrap.items():
        body,item=read_regular(area/name,16384,immutable=False);require(sha(body)==pin,'RETAINED_E2E02_BOOTSTRAP');key=item.st_dev,item.st_ino
        if key not in seen:seen.add(key);charged+=item.st_blocks*512
    body,item=read_regular(area/'emulator-spec.json',65536,immutable=True);require(item.st_nlink==1,'RETAINED_E2E02_SPEC');charged+=item.st_blocks*512
    asset=area/'557965382eb930487daae8b3732043cc0b2e43431dab79792ae8581b17868522/native.apk';body,item=read_regular(asset,156275,immutable=True)
    original,olditem=read_regular(repo/'evidence/nativejournal17/candidates/99a987c3efafb146bdd3c241787602e4b4d305ead11ce1e6a21164b9f735656d/native.apk',156275,immutable=True)
    require(sha(body)==sha(original)=='6ead6b3d0173d94a35c77d60748225bf10fb337fc1ed60eee389f1e3c7b8d20f'and(item.st_dev,item.st_ino)==(olditem.st_dev,olditem.st_ino),'RETAINED_E2E02_PAID_NATIVE_INODE');charged+=asset.parent.stat().st_blocks*512
    require(not(repo/'evidence/betarc01/m7101').exists()and not(repo/'evidence/betarc01/reports/native-e2e02-ownership').exists(),'RETAINED_E2E02_SOURCE_ONLY')
    result.append({'name':'native-e2e02','sha256':sha(capsule),'artifactBytes':charged,'diagnosticActualBytes':0,'spentAttempts':0,'failedOwnerRefundBytes':0})
    return result

def _closed_before_current_boot(prefix,original):
    import json
    from polygon_capsule import prior_boot_source,sha
    return prior_boot_source(json.loads(original)['rootPID'],prefix.with_suffix('.terminal'),sha(original))
