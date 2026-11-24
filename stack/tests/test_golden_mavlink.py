"""JS encoder (host companion) frames must decode bit-exactly with the Python framer (transport observer)."""
import json,unittest,sys
from pathlib import Path
S=Path(__file__).resolve().parents[1];sys.path.insert(0,str(S/'runtime'))
from pilot.betaintegrated01.control01.mavlink import Framer,DEFINITIONS,crc
G=json.loads((S/'tests/golden/mavlink-frames.json').read_text())
# Finding F-1 (ADR-116): the Python observer pins an older dialect for three mission messages.
# JS (common.xml with extensions) allows longer payloads. CRC extras agree. Not yet observed on SITL.
KNOWN_DIVERGENCE={42:((2,6,28),(2,18,28)),44:((4,5,221),(4,9,221)),47:((3,4,153),(3,8,153))}
def payload_len(f):
    raw=bytes.fromhex(f['hex']);return raw[1]
def py_accepts(f):return f['version']==1 or payload_len(f)<=DEFINITIONS[f['id']][1]
class GoldenMavlink(unittest.TestCase):
    def test_dialect_tables_agree(self):
        for f in G['frames']:
            self.assertIn(f['id'],DEFINITIONS,f['name'])
            if f['id'] in KNOWN_DIVERGENCE:
                self.assertEqual((DEFINITIONS[f['id']],(f['min'],f['max'],f['crcExtra'])),KNOWN_DIVERGENCE[f['id']],'F-1 changed: '+f['name']);continue
            self.assertEqual(DEFINITIONS[f['id']],(f['min'],f['max'],f['crcExtra']),'dialect mismatch '+f['name'])
    def test_every_frame_decodes_exactly(self):
        t=0
        for f in filter(py_accepts,G['frames']):
            raw=bytes.fromhex(f['hex']);t+=1
            out=Framer().feed(raw,t)
            self.assertEqual(len(out),1,f['name']);o=out[0]
            self.assertEqual((o['id'],o['wireSequence'],o['system'],o['component'],o['wireVersion']),(f['id'],f['seq'],255,190,f['version']))
            self.assertEqual(o['wireHex'],f['hex'])
    def test_stream_of_all_frames(self):
        fr=Framer();got=[];t=1;ok=list(filter(py_accepts,G['frames']));buf=b''.join(bytes.fromhex(f['hex']) for f in ok)
        for i in range(0,len(buf),97):got+=fr.feed(buf[i:i+97],t);t+=1
        self.assertEqual([g['wireHex'] for g in got],[f['hex'] for f in ok])
    def test_f1_extension_frames_are_rejected_today(self):
        long=[f for f in G['frames'] if not py_accepts(f)]
        self.assertTrue(long and all(f['id'] in KNOWN_DIVERGENCE for f in long))
        for f in long:
            with self.assertRaisesRegex(ValueError,'PAYLOAD_LENGTH'):Framer().feed(bytes.fromhex(f['hex']),1)
    def test_corruption_is_rejected(self):
        raw=bytearray(bytes.fromhex(G['frames'][3]['hex']));raw[-3]^=1
        with self.assertRaises(ValueError):Framer().feed(bytes(raw),1)
    def test_crc_matches_heartbeat_reference(self):
        # MAVLink v2 HEARTBEAT seq0 sys255 comp190, payload from the JS golden set, recomputed independently
        f=next(x for x in G['frames'] if x['id']==0 and x['version']==2);raw=bytes.fromhex(f['hex'])
        self.assertEqual(int.from_bytes(raw[-2:],'little'),crc(raw[1:-2],50))
if __name__=='__main__':unittest.main()
