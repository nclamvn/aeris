"""Exact Guardian accounting for a committed console prefix."""

from dataclasses import dataclass

BLOCK = 4096


@dataclass(frozen=True)
class GuardianEnvelope:
    normal_budget: int
    active_peak: int
    console_lease: int
    protected: int
    general: int

    def __post_init__(self):
        amounts = (self.normal_budget, self.active_peak, self.console_lease, self.protected, self.general)
        if any(type(n) is not int or n < 0 or n % BLOCK for n in amounts):
            raise ValueError('GUARDIAN_BLOCK_ACCOUNTING')
        if self.console_lease > self.active_peak or self.protected > self.active_peak - self.console_lease:
            raise ValueError('GUARDIAN_PURPOSE_HOLD_MISMATCH')

    def cut(self, *, durable_console_bytes=0, normal_spent=0):
        """Reconcile the same debit in the normal budget and the console lease.

        The caller must supply bytes proved by the same fsynced record and
        debited from both counters. Pending or quarantined leases get no credit.
        """
        amounts = (durable_console_bytes, normal_spent)
        if (any(type(n) is not int or n < 0 or n % BLOCK for n in amounts)
                or not durable_console_bytes <= min(normal_spent, self.console_lease)
                or normal_spent > min(self.general, self.normal_budget)):
            raise ValueError('GUARDIAN_EXACT_DEBIT_REQUIRED')
        residual_normal = self.normal_budget - normal_spent
        residual_console = self.console_lease - durable_console_bytes
        fixed_peak = self.active_peak - self.console_lease
        general_left = self.general - normal_spent
        needed = residual_normal + residual_console + fixed_peak - self.protected
        return {
            'requiredGeneralBytes': needed, 'availableGeneralBytes': general_left,
            'deficitBytes': max(0, needed - general_left),
            'remainingConsoleLeaseBytes': residual_console,
            'verifiedOverlapBytes': durable_console_bytes,
            'roleAndConsoleDeficitBytes': max(0, residual_normal + residual_console - self.protected - general_left),
            'bestCaseDeficitAfterAllRemainingConsoleOverlapBytes':
                max(0, needed - general_left - residual_console),
        }

    def after_console_commit(self, path, lease, before, after):
        """A single append joins source context, pack prefix and both debits."""
        from .member_pack import read_reference

        if (before['phase'] != 'LIVE' or after['phase'] != 'LIVE'
                or before['sourceIdentity'] != after['sourceIdentity']
                or before['leaseActors'][lease] != after['leaseActors'][lease]):
            raise ValueError('GUARDIAN_CONSOLE_LEASE_OR_PHASE')
        old = before['logicalMemberRefs']['console.txt']
        new = after['logicalMemberRefs']['console.txt']
        if (old['member'] != 'console.txt' or new['member'] != 'console.txt'
                or old['context'] != new['context']
                or new['context']['sourceSHA256'] != after['sourceIdentity']
                or old['failureOnly'] or new['failureOnly'] or old['memberSealed']
                or new['physicalBytes'] <= old['physicalBytes']
                or new['logicalBytes'] <= old['logicalBytes']):
            raise ValueError('GUARDIAN_CONSOLE_COMMIT_IDENTITY')
        old_bytes, new_bytes = (read_reference(path, ref) for ref in (old, new))
        if not new_bytes.startswith(old_bytes):
            raise ValueError('GUARDIAN_CONSOLE_APPEND_MISMATCH')
        new_blocks = (new['physicalBytes'] + BLOCK - 1) // BLOCK
        old_blocks = (old['physicalBytes'] + BLOCK - 1) // BLOCK
        charge = (new_blocks - old_blocks) * BLOCK
        left_before = before['inFlight'][lease]['guardian']
        left_after = after['inFlight'][lease]['guardian']
        normal_before = before['normalProfileAllocatedBytes']
        normal_after = after['normalProfileAllocatedBytes']
        if (not 0 <= left_after <= left_before <= self.console_lease
                or left_before - left_after != charge or normal_after - normal_before != charge):
            raise ValueError('GUARDIAN_CONSOLE_COMMIT_DEBIT_MISMATCH')
        return self.cut(durable_console_bytes=charge, normal_spent=normal_after)
