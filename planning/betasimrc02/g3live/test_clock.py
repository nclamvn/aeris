"""Actual arithmetic gate, synthetic two-clock inputs, no runtime actors."""
from pathlib import Path
import copy, os, sys, unittest

ROOT = Path(__file__).resolve().parents[3]
os.environ['AERIS_REPOSITORY_ROOT'] = str(ROOT)
sys.path[:0] = [str(Path(__file__).resolve().parent / 'runtime/source'), str(ROOT)]
from aeris_runtime.g3_clock import validate_guest_consumption


class GuestClock(unittest.TestCase):
    def setUp(self):
        self.context = {'run': 'g3-reboot', 'epoch': 'a'*32, 'boot': 'b'*32}
        self.p = dict(self.context, id=1, hostReceiveNs=10_000_000_000,
                      offsetLowNs=9_000_000_000, offsetHighNs=9_001_000_000,
                      uncertaintyNs=1_000_000, clockResponseSequence=1,
                      clockResponseSHA256='c'*64, clockPublicationSequence=2,
                      clockPublicationSHA256='d'*64,
                      publicationCompleteHostNs=10_001_000_000)

    def verify(self, p=None, request=9_900_000_000, completed=10_010_000_000,
               guest=1_020_000_000):
        return validate_guest_consumption(self.context, p or self.p, request, completed, guest)

    def test_large_clock_offset_is_converted_not_directly_subtracted(self):
        q = self.verify()
        self.assertEqual(q['hostNowLowNs'], 10_020_000_000)
        self.assertEqual(q['hostNowHighNs'], 10_021_000_000)
        self.assertFalse(q['flightAcceptance'])

    def test_negative_offset_is_valid(self):
        p = dict(self.p, offsetLowNs=-9_000_000_000, offsetHighNs=-8_999_000_000)
        self.assertEqual(self.verify(p, guest=19_020_000_000)['hostNowLowNs'], 10_020_000_000)

    def test_worst_case_interval_enforces_250ms(self):
        with self.assertRaisesRegex(ValueError, '250MS'):
            self.verify(guest=1_250_000_000)

    def test_future_and_too_old_request_refuse(self):
        for request in (10_022_000_000, 8_000_000_000):
            with self.subTest(request=request), self.assertRaises(ValueError):
                self.verify(request=request)

    def test_ack_cannot_precede_publication_or_be_in_future(self):
        for completed in (10_000_000_000, 10_030_000_000):
            with self.subTest(completed=completed), self.assertRaises(ValueError):
                self.verify(completed=completed)

    def test_context_reference_schema_and_boolean_forgery_refuse(self):
        mutations = [{'boot':'f'*32}, {'uncertaintyNs':2}, {'id':True},
                     {'clockResponseSHA256':'0'*64}, {'clockResponseSequence':3},
                     {'offsetHighNs':8_000_000_000}, {'extra':1}]
        for change in mutations:
            with self.subTest(change=change), self.assertRaises(ValueError):
                self.verify(dict(self.p, **change))

    def test_clock_bounds_refuse_overflow(self):
        with self.assertRaises(ValueError):
            self.verify(guest=2**63-1)


if __name__ == '__main__':
    unittest.main()
