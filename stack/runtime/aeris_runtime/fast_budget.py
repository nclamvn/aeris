"""Fast-lane publication budget (ADR-116): the TransportHub interface without escrow.

Keeps the sealed semantics that matter for the flight path:
- one publication at a time per evidence root (process lock);
- late publication FAILS (no retry, no extension): TimeoutError('PUBLICATION_TOTAL_DEADLINE');
- evidence root must be a real directory with no symlinked component.
Disk floor and per-write forecast stay with the journal DiskGuard, unchanged.
"""
from contextlib import contextmanager
from pathlib import Path
import os,threading,time
class LocalPublicationBudget:
    _locks={};_guard=threading.Lock()
    def __init__(self,evidence):
        p=Path(evidence).absolute()
        if not p.is_dir() or any(x.is_symlink() for x in [p,*p.parents]):raise ValueError('FAST_EVIDENCE_ROOT')
        self.evidence=p.resolve();self.actor_pid=None
        with LocalPublicationBudget._guard:self._lock=LocalPublicationBudget._locks.setdefault(str(self.evidence),threading.Lock())
    @classmethod
    def attach(cls,root):return cls(root)
    def require_real_actor(self):
        self.actor_pid=os.getpid()
    def _deadline(self,deadline_ns):
        if type(deadline_ns) is not int:raise ValueError('PUBLICATION_DEADLINE_TYPE')
        if time.monotonic_ns()>deadline_ns:raise TimeoutError('PUBLICATION_TOTAL_DEADLINE')
    @contextmanager
    def publication(self,*,deadline_ns):
        self._deadline(deadline_ns)
        wait=max(0.0,(deadline_ns-time.monotonic_ns())/1e9)
        if not self._lock.acquire(timeout=wait):raise TimeoutError('PUBLICATION_TOTAL_DEADLINE')
        try:
            yield self
            self._deadline(deadline_ns)
        finally:self._lock.release()
