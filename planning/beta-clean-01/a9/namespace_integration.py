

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
        ('a8', 'betasim25-repair04', PARENT,
         'ec3df3a8607fbf48cf257a4a7f69b009a812fd13e083fb948309f3435c53deeb'),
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
    return result
