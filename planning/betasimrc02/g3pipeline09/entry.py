"""Source-side budget inspection only. Actual actor enforcement is also in
WorkbenchRuntime.bootstrap and Escrow claim/preview, before their side effects.
No source-only CLI result authorizes a profile, candidate or actor.
"""
from pathlib import Path
import argparse,json,sys
ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT));sys.dont_write_bytecode=True
from planning.betasimrc02.g3pipeline09.admission import assess
def main():
 p=argparse.ArgumentParser(allow_abbrev=False);p.add_argument('--role',default='fresh-install');a=p.parse_args()
 value=assess(a.role);print(json.dumps(value,sort_keys=True));return value
if __name__=='__main__':raise SystemExit(0 if main()['admitted']else 2)
