"""Source-fenced completed diagnostics and one new physical-byte envelope.
No old evidence is deleted, discounted, archived or made execution authority.
"""
from pathlib import Path
from contextlib import contextmanager
import fcntl, hashlib, json, os, re, shutil, stat, subprocess, time, sys, threading
ROOT = Path(__file__).resolve().parents[3]
ENVELOPE_ROOT = ROOT / 'evidence/betasim-g3-life'
EVIDENCE = ENVELOPE_ROOT / 'runtime-betasim25-repair02'
TERMINAL = ENVELOPE_ROOT / 'runtime-betasim25-repair02-terminal.json'
_COHORT_BINDING: tuple | None = None
_ATTEMPT_BINDING: tuple | None = None
_IO_LOCK_STATE: tuple | None = None
LIMIT = 1608 * 1024
BLOCK = 4096
SEAL = 'evidence/betasim-g3-life/closed-diagnostics01.json'
SEAL_SHA = '7808a1047caa0ea07da5028253c35d5375f840792d6ee5b82a601e7a7a3b9330'
CLOSED = {'evidence/betasim-g3-gate': 2 * 2 ** 20, 'evidence/betasim-g3-reader': 2 ** 20}
RETAINED_HISTORY = {'fresh-install-stderr01.log': {'sha256': 'e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855', 'bytes': 0, 'physicalBytes': 0, 'mode': 384}, 'handoff-index01.json': {'sha256': '8e31714851c66c3167bd30ee7f1bd7f067cce91083a7c406a785f67bf976d6eb', 'bytes': 1541, 'physicalBytes': 4096, 'mode': 384}, 'runtime-lifecycle23-terminal.json': {'sha256': 'ef77feb88780a3d49a56a28cb7b512875b0f0916800ea69a4f655590d3bd2365', 'bytes': 941, 'physicalBytes': 4096, 'mode': 384}, 'sdk-first-stdout01.log': {'sha256': 'e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855', 'bytes': 0, 'physicalBytes': 0, 'mode': 384}, 'history-rehearsal01.json': {'sha256': 'c1deeab4a4af7948b931dc58131b63b6dc7a84587385c3d12003f19d0fb3e39f', 'bytes': 346, 'physicalBytes': 4096, 'mode': 384}, 'writer.lock': {'sha256': 'e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855', 'bytes': 0, 'physicalBytes': 0, 'mode': 384}, 'closed-diagnostics01.json': {'sha256': '7808a1047caa0ea07da5028253c35d5375f840792d6ee5b82a601e7a7a3b9330', 'bytes': 17948, 'physicalBytes': 20480, 'mode': 420}, 'failed-slots-baseline01.json': {'sha256': '4b085b069efe1b4068cba4271ce5094186e3dd0217d0ea26dd1a0e14c5194a2d', 'bytes': 15845, 'physicalBytes': 16384, 'mode': 420}, 'entry-builder-verification01.json': {'sha256': '51d942d069230ca4ae024c27d7f171b518137e7d1e00c798330f35270b538d70', 'bytes': 4579, 'physicalBytes': 8192, 'mode': 384}, 'candidate-publication01.json': {'sha256': '2c136f8ed175fd0c92a2a0b1feaa319e7ae5bfb395f26cb2812a624f5d456334', 'bytes': 50376, 'physicalBytes': 53248, 'mode': 384}, 'fresh-install-root-result01.json': {'sha256': '82c58a0106a41a509e242c87702f86c59f050128611cb79b20d241fa4daedca3', 'bytes': 953, 'physicalBytes': 4096, 'mode': 384}, 'fresh-install-stdout01.log': {'sha256': 'ff292b486f35aca3a4bbbd18d32f4ad45c1a1e10e417532ca9d7f5cef3e2187a', 'bytes': 316, 'physicalBytes': 4096, 'mode': 384}, 'sdk-first-root-result01.json': {'sha256': 'abf695c15f57cda557546138babb5253bf1a4aa7b4d055b1a0d2f40df847642d', 'bytes': 939, 'physicalBytes': 4096, 'mode': 384}, 'sdk-first-launch-intent01.json': {'sha256': '6c0b2a1f38ac63b17389e0070f4c55dbca482ba4f9101804c2c0a15a121f7818', 'bytes': 954, 'physicalBytes': 4096, 'mode': 384}, 'sdk-first-stderr01.log': {'sha256': '904f6fa57014ba203f3e1db32835b920f713371c8c11c450b6590d8782a163fe', 'bytes': 4070, 'physicalBytes': 4096, 'mode': 384}, 'runtime-budget20-terminal.json': {'sha256': 'e8e7de3f7fed496d6f1a8b9540270b23c58ef32744c45bed0e20d254e9fe69b2', 'bytes': 817, 'physicalBytes': 4096, 'mode': 384}, 'final-readback01.json': {'sha256': '463707f5d78df26254f38d397540dd432bc031c1398c5be715afcf4c0952cbbf', 'bytes': 16985, 'physicalBytes': 20480, 'mode': 384}, 'packaging-preview01.json': {'sha256': '860f303808d5029b5449193273ed87086f2f3c0192c1d0062aefe8d73318b5be', 'bytes': 715, 'physicalBytes': 4096, 'mode': 384}, 'run-role.py': {'sha256': '8d1827b9eae47deefd171d08706f122668ed1cae8d37d76068a337451733e4d2', 'bytes': 6077, 'physicalBytes': 8192, 'mode': 384}, 'runtime-genesis17-terminal.json': {'sha256': '3411d774f3d47e1573568f8f37bf272d26f4abb08598aa2e03c24f202e4d5763', 'bytes': 1991, 'physicalBytes': 4096, 'mode': 384}, 'fresh-install-launch-intent01.json': {'sha256': '2a0843043708558a6d9b82e9cdd13c9b873d2b19ec2bc963a9add6457c99f001', 'bytes': 966, 'physicalBytes': 4096, 'mode': 384}, 'fresh-install-readback01.json': {'sha256': '4a4a98101be45264a47c45f46457f95b40a15f44304b4e68b861443b027bfe14', 'bytes': 6270, 'physicalBytes': 8192, 'mode': 384}, 'contractor-mock01.json': {'sha256': '3561b023e7bce6c950ca52aa375ac53e7d583f45f09bc287a23ea2f75bce7480', 'bytes': 388, 'physicalBytes': 4096, 'mode': 384}, 'runtime-builder-verification01.json': {'sha256': 'ec8b4c8fa7f5ec3facadec0aeba2accc5d93c354466c5b98078fefd834903e39', 'bytes': 3124, 'physicalBytes': 4096, 'mode': 384}, 'history-431416858284375/result.json': {'sha256': '9dcd76a1b60b1dba0b2017c215f955ec5f25930090068560a35e44782dc26fa1', 'bytes': 7552, 'physicalBytes': 8192, 'mode': 384}, 'history-431416858284375/original-checker.stderr': {'sha256': 'e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855', 'bytes': 0, 'physicalBytes': 0, 'mode': 384}, 'history-431416858284375/original-checker.stdout': {'sha256': 'd84706254c38cdafd293ce9c0a1c23116a071afc44b037682fa289a5b99c536d', 'bytes': 1169, 'physicalBytes': 4096, 'mode': 384}, 'drain06/final-verification01.json': {'sha256': 'eefac918578dbd201227441f18ce95628e757424a49111e60ebfd814f82b880a', 'bytes': 7276, 'physicalBytes': 8192, 'mode': 384}, 'drain06/handoff-index01.json': {'sha256': 'd4978e0c60d14de8ef57519be59a2c4018d7a9a3b0a55799b5e182601fdcda04', 'bytes': 2948, 'physicalBytes': 4096, 'mode': 384}, 'drain06/entry-budget01.json': {'sha256': '4dcf75828451ca7a857ac7910dc5607f7d264d34952147a65ea4b39d7cc08999', 'bytes': 395, 'physicalBytes': 4096, 'mode': 384}, 'drain06/contractor-final-mock01.json': {'sha256': '4fbdbe3e5330f100d32d6db0768a5881756a78665b1b10759b902e64ed18d6b0', 'bytes': 839, 'physicalBytes': 4096, 'mode': 384}, 'drain06/source-correction01.json': {'sha256': '80f9b7ab0e5c4c0eb1e0b909d99051a6e32f164bd23ebaa0f47615b94ef557a0', 'bytes': 82087, 'physicalBytes': 86016, 'mode': 384}, 'drain06/retained-slots01.json': {'sha256': '51819bf2abc6aafa9536404b8064f703f229acbe30f63d6cdae2cf072fa5fa77', 'bytes': 27164, 'physicalBytes': 28672, 'mode': 384}, 'drain06/integration-builder-verification01.json': {'sha256': '7ee481895831ba5160631a6558b891fd6a12e252fbce5057a344c52f7476e7cd', 'bytes': 9342, 'physicalBytes': 12288, 'mode': 384}, 'drain06/core-builder-verification02.json': {'sha256': '3af4adec7b64d2ca55a2a99a33d23caad9b67594118297d890f15b48fa5a4984', 'bytes': 1772, 'physicalBytes': 4096, 'mode': 384}, 'drain06/contractor-final-stdout01.log': {'sha256': 'e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855', 'bytes': 0, 'physicalBytes': 0, 'mode': 384}, 'drain06/entry01.json': {'sha256': 'e9ddccd6b00df5fd6eeaa407bc375e9018f77735f3ab22cd58ecad9ee9436d05', 'bytes': 40724, 'physicalBytes': 40960, 'mode': 384}, 'drain06/core-builder-verification01.json': {'sha256': 'eb73f1c645473436ee849ced15d76536ea95206b89017085f2519d783f6ec8ac', 'bytes': 1111, 'physicalBytes': 4096, 'mode': 384}, 'drain06/contractor-final-stderr01.log': {'sha256': 'd99e869f59d62c1c4965c37b05cc3a67ff4a40c807f3fdc93a79dcce1c2c9973', 'bytes': 151, 'physicalBytes': 4096, 'mode': 384}, 'drain06/packaging-preview01.json': {'sha256': '025d7fc8906cee62661c9b95cc9d377a7b4dc6d90729cfdbe7d0780639392913', 'bytes': 3090, 'physicalBytes': 4096, 'mode': 384}, 'history-431312490699166/result.json': {'sha256': '943c4c2335a51ee37a40403c27c24208a96636dd95524602178921084dd63472', 'bytes': 7552, 'physicalBytes': 8192, 'mode': 384}, 'history-431312490699166/original-checker.stderr': {'sha256': 'e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855', 'bytes': 0, 'physicalBytes': 0, 'mode': 384}, 'history-431312490699166/original-checker.stdout': {'sha256': '5a8036962bb219996a73924a09c47fd83ce873e7ae7dde00d3e4d60f7e18a4f3', 'bytes': 1169, 'physicalBytes': 4096, 'mode': 384}, 'history-431960159295458/result.json': {'sha256': 'ae97548d7b14a6a2673f4e319c5e860046f164b942293edac5e6a7274cd17fb8', 'bytes': 7552, 'physicalBytes': 8192, 'mode': 384}, 'history-431960159295458/original-checker.stderr': {'sha256': 'e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855', 'bytes': 0, 'physicalBytes': 0, 'mode': 384}, 'history-431960159295458/original-checker.stdout': {'sha256': 'd84706254c38cdafd293ce9c0a1c23116a071afc44b037682fa289a5b99c536d', 'bytes': 1169, 'physicalBytes': 4096, 'mode': 384}, 'qa/post-run01.json': {'sha256': 'a07d86cb5a9973d5d4ba88066faf53f2d5ba78b2e60cbab0ab6185a9e9334a18', 'bytes': 8388, 'physicalBytes': 12288, 'mode': 384}, 'qa/verification01.json': {'sha256': 'cfdb9708cbbf091722ab126ee1b0b27782002764ba168373bc8e7f3c8bf36fdd', 'bytes': 7533, 'physicalBytes': 8192, 'mode': 384}, 'qa/packaging-gate01.json': {'sha256': '40a8b2bded4362341da3e48b7c7d0d2ec8b9ec99165e86e804b2515c3fbe20b8', 'bytes': 57043, 'physicalBytes': 57344, 'mode': 384}, 'runtime-budget20/root-stderr.raw10': {'sha256': '6a7e7044b6bc45a2a73b2a70c3b4ae38c75989f20f7b2eeb501a9a5e6709c140', 'bytes': 1654, 'physicalBytes': 4096, 'mode': 384}, 'runtime-budget20/control.pack10': {'sha256': '439559c3602b3fd38976194c1a58604448251d68258c822481ba4f6047e5617e', 'bytes': 1753, 'physicalBytes': 4096, 'mode': 384}, 'meta10107/final-verification01.json': {'sha256': 'f828fa5d8feff50d7d755a4242e200acd3b3d4ae60f3a1c02b6d42659b846ffd', 'bytes': 5212, 'physicalBytes': 8192, 'mode': 384}, 'meta10107/handoff-index01.json': {'sha256': '6e9c99c51f6de4a40b62b0c38c9960b21d634ae0096b51538f8463481b667cc2', 'bytes': 1204, 'physicalBytes': 4096, 'mode': 384}, 'meta10107/preservation-before01.json': {'sha256': 'd9e7dc776c2be867ee2f8890c1dffed6364b24800c74441b2e777a44d5668853', 'bytes': 1797, 'physicalBytes': 4096, 'mode': 384}, 'meta10107/builder-readiness01.json': {'sha256': '65b838c465192cbfe1aae84b3f4525b3aba51cbf856079ffa96c6dab270d9185', 'bytes': 1800, 'physicalBytes': 4096, 'mode': 384}, 'meta10107/metadata101-authorization01.json': {'sha256': 'e6bd43e9559cb223636e83c03cb2ac149e52be175c05d9a37ccb6b2bc4a9ee8b', 'bytes': 852, 'physicalBytes': 4096, 'mode': 384}, 'meta10107/storage-preimage01.json': {'sha256': '4c3ab0269e61e03a634d7cbd1f114b14f247fca50f7eaa89a332a9d1d848c141', 'bytes': 579, 'physicalBytes': 4096, 'mode': 384}, 'meta10107/candidate-publication01.json': {'sha256': 'c45344a9a8d4584e57415d3b85417a975fe77777f21d4535b77f89d6daa09f6f', 'bytes': 3919, 'physicalBytes': 4096, 'mode': 384}, 'meta10107/roles.ajz07': {'sha256': '7df5a73e1173d7ae80a68fe080990f97c47c6d27052c3db40ffe9b51de40065e', 'bytes': 2480, 'physicalBytes': 4096, 'mode': 384}, 'meta10107/contractor-mock01.json': {'sha256': '4bc4627cf6b5bdf080b29fa02163fd567d832fc2052f5ef53f5c5b12a640b9cf', 'bytes': 1071, 'physicalBytes': 4096, 'mode': 384}, 'boot08/qa-reference02.json': {'sha256': 'eb470ae3831acf24a6857d18494eb0198c4f115e2d6ff68b5ca4528693c6be8f', 'bytes': 1513, 'physicalBytes': 4096, 'mode': 384}, 'boot08/preparation-publication.ajz08': {'sha256': 'e2a2148653cf16ef90b30756c1b08b0671f3c69ebcc3491726e2282c12b0b424', 'bytes': 5932, 'physicalBytes': 8192, 'mode': 384}, 'boot08/diagnostic1152-authorization01.json': {'sha256': '7f14da2e66e0d81c707f11c57f96a62af0d5ce2c11ef2d297a00c9fe9969098a', 'bytes': 899, 'physicalBytes': 4096, 'mode': 384}, 'boot08/integrity-incident01.json.gz': {'sha256': 'c6df5dff6b6c0b508aa59709d522776257da5bc9a6276fd2e52d4e6e90bc2125', 'bytes': 15671, 'physicalBytes': 16384, 'mode': 384}, 'boot08/qa-reference01.json': {'sha256': 'ceda1d203f26c21689453fc7e4e9ad546dfe8bd14641d1f91f9132d115384a5e', 'bytes': 1574, 'physicalBytes': 4096, 'mode': 384}, 'boot08/roles.ajz08': {'sha256': 'df7e8a272ad7e2720da1013d2d6042057eb20ed94aaacbcd8db1c8640e99ff69', 'bytes': 5849, 'physicalBytes': 8192, 'mode': 384}, 'qualify12/root-stderr.raw10': {'sha256': '350ebf19583c56a03b0d3e833d254a4a0346e785408b87ddb176e296780e3afc', 'bytes': 932, 'physicalBytes': 4096, 'mode': 384}, 'qualify12/qualification-plan02.json.gz': {'sha256': '3725321b816e0764f1f892e022c5725ffffde9b3eabca48b892002877d07d061', 'bytes': 4031, 'physicalBytes': 4096, 'mode': 384}, 'qualify12/full01.json.gz': {'sha256': '557cd1acf368b1709fe0449dcd92dc29eca3fc167be9d206716ab40b25017c11', 'bytes': 3324, 'physicalBytes': 4096, 'mode': 384}, 'qualify12/control.pack10': {'sha256': '7744fa48e42da51c1cc88e49fc4538e9638246140d26064fdc04f432a9f153ce', 'bytes': 5953, 'physicalBytes': 8192, 'mode': 384}, 'runtime-loader16/milestone-terminal.json': {'sha256': '7d78c84bab04091de0dcfefc1b0e05327579cd6559c87f2587db4fa5d23e9961', 'bytes': 2877, 'physicalBytes': 4096, 'mode': 384}, 'runtime-lifecycle23/raw-arena.bin': {'sha256': 'b1faf8b14a5d44c7d38922dfe03182fd731dcbed3bd2f2caf358a71fb5b3e865', 'bytes': 131072, 'physicalBytes': 131072, 'mode': 384}, 'runtime-lifecycle23/control.pack10': {'sha256': '7c1aef8e579ae5d4f7d9b9767d023822a4254830325b6dd20bb6699e6fd48787', 'bytes': 8192, 'physicalBytes': 8192, 'mode': 384}, 'boundary14/root-stderr.raw10': {'sha256': 'fcc42ba7b3946284e0713793b4778ab952fcbce0fd5607b3de3a8c4804b5ffa0', 'bytes': 1547, 'physicalBytes': 4096, 'mode': 384}, 'boundary14/milestone-terminal.json': {'sha256': 'd476826c9918891f0450144b16f4a1eabd1492dd73ec970630cdcc0ae3fc6db2', 'bytes': 6311, 'physicalBytes': 8192, 'mode': 384}, 'boundary14/offline-audit-receipt.json': {'sha256': '9e4cff5413c2393d822bbe9e17defc5f419d4743cc5041d5f5824a2eb7dbe1e3', 'bytes': 2804, 'physicalBytes': 4096, 'mode': 384}, 'boundary14/control.pack10': {'sha256': 'e7385f2829882962a6b559bcead9d031596a17dd3e2c3230c2cab7cc45f70799', 'bytes': 1965, 'physicalBytes': 4096, 'mode': 384}, 'history-431589570149250/result.json': {'sha256': 'a837871bdf56275cd818d09a6141fcb7405d2ad360fbd3d88b63954761d0d680', 'bytes': 7552, 'physicalBytes': 8192, 'mode': 384}, 'history-431589570149250/original-checker.stderr': {'sha256': 'e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855', 'bytes': 0, 'physicalBytes': 0, 'mode': 384}, 'history-431589570149250/original-checker.stdout': {'sha256': 'd84706254c38cdafd293ce9c0a1c23116a071afc44b037682fa289a5b99c536d', 'bytes': 1169, 'physicalBytes': 4096, 'mode': 384}, 'runtime-genesis17/root-stderr.raw10': {'sha256': '4bc0bf876e8fe69b3fd0b862d595edddf9684533212ed58db5e5f4e26fbcca92', 'bytes': 3480, 'physicalBytes': 4096, 'mode': 384}, 'runtime-genesis17/control.pack10': {'sha256': '9cff5ee66c1952f808c7d96faf5588c7d6d96a1988a7cf8e259cdaf1cb0e5ffc', 'bytes': 1891, 'physicalBytes': 4096, 'mode': 384}, 'stack11/final01/report.md': {'sha256': 'f73e11fb49cf360d8d777f139537c40f7e7eba22673edca9b297bf7a1d8d7035', 'bytes': 3445, 'physicalBytes': 4096, 'mode': 384}, 'stack11/final01/capture-bundle.json.gz': {'sha256': '85d4904fce3fa57882f6c217e30fff0486c135b74f61061884e9c43044837abc', 'bytes': 9293, 'physicalBytes': 12288, 'mode': 384}, 'qualify12/final01/report.md': {'sha256': '3cdd8ede0752df02b97b45a0de27830cfbecbd702663ccec689ab713a54bddaf', 'bytes': 3197, 'physicalBytes': 4096, 'mode': 384}, 'qualify12/final01/verification.json': {'sha256': '9e55c4fb7eb51c769e024552b25bb15a259666fc25df5a12db5db6602c7fab5e', 'bytes': 4008, 'physicalBytes': 4096, 'mode': 384}, 'boot08/completion02/report.md': {'sha256': '9de84afe4c9a7f7f6f2fd68bd08805ed2a0e6867b8681d1004cd3d3f88551714', 'bytes': 5089, 'physicalBytes': 8192, 'mode': 384}, 'boot08/completion02/verification.json': {'sha256': '39ffeecb2ee0c8618aa0b0552a021135e3669257395d07ffb420a23125befc78', 'bytes': 9580, 'physicalBytes': 12288, 'mode': 384}, 'boot08/pipeline09-final01/observations.json.gz': {'sha256': '70b57d248a2694fe0ca929adf02bca759e8f83b1c0baa1f6c580487f22b3d693', 'bytes': 1148, 'physicalBytes': 4096, 'mode': 384}, 'boot08/pipeline09-final01/report.md': {'sha256': '53e5a29f86dfac93ddc0c83c9d14dff95461f4931b198cd2f8bacf4b7c1b8f80', 'bytes': 5836, 'physicalBytes': 8192, 'mode': 384}, 'boot08/pipeline09-final01/admission-original.json': {'sha256': '781c64862124b5d41924904d9ed0ca35352fc472fcdad20c29e07ac39f246167', 'bytes': 17663, 'physicalBytes': 20480, 'mode': 384}, 'boot08/pipeline09-final01/verification.json': {'sha256': '65339ea195f6ea6159a8a29f9460b569a99ccd604dc1395947d96ddbd6f74659', 'bytes': 10627, 'physicalBytes': 12288, 'mode': 384}, 'boot08/history-442122615119791/result.bundle.gz': {'sha256': '5593f3704195de80e11950064240492b5d849a9077c3f39024616b6409cefca7', 'bytes': 4031, 'physicalBytes': 4096, 'mode': 384}, 'boot08/completion01/report.md': {'sha256': '0ee826f50073e4a8190db3a99b325a0398f469e3ed6a2acdcccf5fc9e0afa456', 'bytes': 4696, 'physicalBytes': 8192, 'mode': 384}, 'boot08/completion01/verification.json': {'sha256': 'd18a35e2fc1e35ba28ddd99bf1b5fee459d9ea9afbd021318cd3bf4e7bcbfdda', 'bytes': 9046, 'physicalBytes': 12288, 'mode': 384}, 'boot08/history-442527279183166/result.bundle.gz': {'sha256': '93bc7d0684346f93982e03d8cb2267ccd37d3347b0a9093a8f94dcd80ded9c2c', 'bytes': 4031, 'physicalBytes': 4096, 'mode': 384}, 'boot08/history-442353650583500/result.bundle.gz': {'sha256': '109ec859710cf29436d29d1f93435feae5fab84545128e471e740597ad02f816', 'bytes': 4031, 'physicalBytes': 4096, 'mode': 384}, 'meta10107/qa/packaging-gate02.json': {'sha256': '2b0d708f867b5de2f8781e53512674068ca14656002a6e9e461ab00e06143a72', 'bytes': 57665, 'physicalBytes': 61440, 'mode': 384}, 'meta10107/qa/verification02.json': {'sha256': 'f17fe7278b7ec3693db46f54971f02cf323a9b83f23e104f284e7eb80056cb31', 'bytes': 4112, 'physicalBytes': 8192, 'mode': 384}, 'meta10107/qa/verification01.json': {'sha256': '2285839e17bad972ccc557012357f6e2fa66f5881a06e81f99cbeecd4e7a3780', 'bytes': 16925, 'physicalBytes': 20480, 'mode': 384}, 'meta10107/qa/packaging-gate01.json': {'sha256': '8fb42c76f4e0301c285e01e2504f0ef71a0f402b11d18f81077d2ff282aa069d', 'bytes': 57470, 'physicalBytes': 61440, 'mode': 384}, 'meta10107/history-436693583279833/result.bundle.gz': {'sha256': '64348dee2f46154df7c258bf4054699f1c5f008f0014537bf250c0e1f1a12b90', 'bytes': 4025, 'physicalBytes': 4096, 'mode': 384}, 'store10/final01/report.md': {'sha256': 'd9529d14f26dc01a3f9f7501ed1f7d87ae155b9f69bee83fc4ad305434cf9a09', 'bytes': 3632, 'physicalBytes': 4096, 'mode': 384}, 'store10/final01/verification.json': {'sha256': '5c1fe92fce577fb60c50e4d16d78fed8791b100369678a96c511a7b991e8a990', 'bytes': 3972, 'physicalBytes': 4096, 'mode': 384}, 'unified13/final01/report.md': {'sha256': '91e0c743dfedca01ef79c41b745f58cadd047fb167aad6ef8f6cadca7a1d0b6c', 'bytes': 3508, 'physicalBytes': 4096, 'mode': 384}, 'unified13/final01/verification.json': {'sha256': '8b84a968b4f83a3f5ed2ffdd46740b23dbe0d47301541bb7a485e609845d5238', 'bytes': 2136, 'physicalBytes': 4096, 'mode': 384}, 'drain06/history-434665097204875/result.json': {'sha256': '43a856060f9da00db6e5f31516bac7b7e776b76e7e0e22b235ef80dd97846ba8', 'bytes': 7552, 'physicalBytes': 8192, 'mode': 384}, 'drain06/history-434665097204875/original-checker.stderr': {'sha256': 'e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855', 'bytes': 0, 'physicalBytes': 0, 'mode': 384}, 'drain06/history-434665097204875/original-checker.stdout': {'sha256': 'd84706254c38cdafd293ce9c0a1c23116a071afc44b037682fa289a5b99c536d', 'bytes': 1169, 'physicalBytes': 4096, 'mode': 384}, 'drain06/qa/verification01.json': {'sha256': '4d8edc30168c5c202310af711c1ab16cdb0938e3b5d1bd6510bc5d5669a7e84a', 'bytes': 16343, 'physicalBytes': 16384, 'mode': 384}, 'drain06/qa/packaging-gate01.json': {'sha256': 'ba23c7a69f7099a4eb628fe9a16ff00ea278950b3fbe7b3601f4a8a0bd354862', 'bytes': 57307, 'physicalBytes': 57344, 'mode': 384}, 'runtime-betasim25-terminal.json': {'sha256': '5b00b216b7d6202dfcf1aafd1934cb823f7b11952d0178e1cae3fb7e7d5cfa6f', 'bytes': 941, 'physicalBytes': 4096, 'mode': 384}, 'runtime-betasim25/raw-arena.bin': {'sha256': '14a3641c4d0e2ac4740cfdae5704920a691a37e0ba7425681a4a4951fd05512a', 'bytes': 131072, 'physicalBytes': 131072, 'mode': 384}, 'runtime-betasim25/control.pack10': {'sha256': '7358b03b5d751e15e41bddb259753a4d1e7c465a669a1422a3799426fea281ad', 'bytes': 16384, 'physicalBytes': 16384, 'mode': 384}, 'runtime-betasim25-repair01/control.pack10': {'sha256': 'e9a7df59e3ccc278402f597a61f904b7463795e469c2e78811906574ad8fed4d', 'bytes': 16384, 'physicalBytes': 16384, 'mode': 384}, 'runtime-betasim25-repair01/raw-arena.bin': {'sha256': '42fdf99da0ffe44997ab4dcc1ccbc192d79d8f258206a7f2f04a34a9d2b9ef6b', 'bytes': 131072, 'physicalBytes': 131072, 'mode': 384}, 'runtime-betasim25-repair01-terminal.json': {'sha256': 'd6f6f620a6c3a23b866714191ade4b96834c49c925e4e3628c98f23ce0350a5a', 'bytes': 941, 'physicalBytes': 4096, 'mode': 384}}
COHORT_NAMES = ('runtime-betasim25', 'runtime-betasim25-repair01', 'runtime-betasim25-repair02')
_IMPORTED_SOURCE = Path(__file__).read_bytes()
if compile(_IMPORTED_SOURCE, __file__, 'exec', dont_inherit=True, optimize=sys.flags.optimize) != sys._getframe().f_code:
    raise RuntimeError('LIFE_LIFECYCLE_LOADED_SOURCE_DRIFT')
OLD_CLI = ('planning/betasimrc02/g3gate/gate.py', 'planning/betasimrc02/g3reader/root.py', 'planning/betasimrc02/g3reader/fresh.py', 'planning/betasimrc02/g3merge/root.py', 'planning/betasimrc02/g3merge/fresh.py', 'planning/betasimrc02/runtime-capsule24/entry.py', 'planning/betasimrc02/runtime-lifecycle23/entry.py')

def need(v, n):
    if not v:
        raise ValueError('G3LIFE_LIFECYCLE_' + n)

def sha(raw):
    return hashlib.sha256(raw).hexdigest()

def decode(raw):

    def pairs(items):
        out = {}
        for k, v in items:
            need(k not in out, 'DUPLICATE_KEY')
            out[k] = v
        return out
    return json.loads(raw, object_pairs_hook=pairs)

def regular(p):
    need(not any((x.is_symlink() for x in [p, *p.parents])) and p.is_file(), 'REGULAR_NO_ALIAS')
    return p

def physical(root):
    need(not any((q.is_symlink() for q in [root, *root.parents])) and root.is_dir(), 'DIAGNOSTIC_ROOT')
    total = 0
    seen = set()
    for p in root.rglob('*'):
        st = p.lstat()
        need(not stat.S_ISLNK(st.st_mode), 'DIAGNOSTIC_ALIAS')
        need(stat.S_ISDIR(st.st_mode) or stat.S_ISREG(st.st_mode), 'DIAGNOSTIC_MEMBER_TYPE')
        if stat.S_ISREG(st.st_mode):
            need(st.st_nlink == 1, 'DIAGNOSTIC_NO_HARDLINK')
            key = (st.st_dev, st.st_ino)
            if key not in seen:
                seen.add(key)
                total += st.st_blocks * 512
    return total

def verify_retained_history():
    actual={};new_members=set()
    allowed={str(EVIDENCE.relative_to(ENVELOPE_ROOT))+'/control.pack10':16384,
             str(EVIDENCE.relative_to(ENVELOPE_ROOT))+'/raw-arena.bin':131072,
             str(TERMINAL.relative_to(ENVELOPE_ROOT)):4096}
    for p in ENVELOPE_ROOT.rglob('*'):
        st=p.lstat();need(not stat.S_ISLNK(st.st_mode)and(stat.S_ISDIR(st.st_mode)or stat.S_ISREG(st.st_mode)),'GLOBAL_DIAGNOSTIC_MEMBER_TYPE')
        if stat.S_ISDIR(st.st_mode):
            rel=p.relative_to(ENVELOPE_ROOT).as_posix()
            need(any(k.startswith(rel+'/')for k in RETAINED_HISTORY)or rel==EVIDENCE.name,'UNDECLARED_OR_RESERVED_COHORT_DIRECTORY')
            continue
        name=p.relative_to(ENVELOPE_ROOT).as_posix();need(st.st_nlink==1,'GLOBAL_DIAGNOSTIC_NO_ALIAS')
        if name in RETAINED_HISTORY:
            actual[name]={'sha256':sha(p.read_bytes()),'bytes':st.st_size,'physicalBytes':st.st_blocks*512,'mode':stat.S_IMODE(st.st_mode)}
        else:
            need(name in allowed and st.st_size<=allowed[name]and st.st_blocks*512<=allowed[name],'FINITE_INITIAL_COHORT_MEMBER_ONLY')
            new_members.add(name)
    need(actual==RETAINED_HISTORY,'RETAINED_HISTORY_MEMBERSHIP_BYTES_MODE_PHYSICAL')
    need(physical(ENVELOPE_ROOT)<=LIMIT,'GLOBAL_OLD_AND_NEW_PHYSICAL_CAP')
    return {'retainedFiles':len(actual),'retainedPhysicalBytes':sum(v['physicalBytes']for v in actual.values()),'immutableInPlace':True,'maximumReservedCohorts':3,'repairCohortsActorAuthorized':False,'oldEvidenceCreditBytes':0,'failedOwnerRefundBytes':0}

def closed_writers():
    raw = regular(ROOT / SEAL).read_bytes()
    need(len(raw) <= 32768 and sha(raw) == SEAL_SHA, 'SOURCE_HELD_CLOSED_SEAL')
    v = decode(raw)
    need(v['format'] == 'aeris-g3life-closed-diagnostic-writers' and type(v['version']) is int and (v['version'] == 1) and (v['scope'] == 'SOURCE_FENCED_COMPLETED_DIAGNOSTIC_WRITERS_ONLY') and (type(v['futureBytes']) is int) and (v['futureBytes'] == 0) and (set(v['roots']) == set(CLOSED)), 'CLOSED_SEAL_SCHEMA')
    obs = v['observation']
    need(obs['activeOriginalSourceProcesses'] == [] and obs['allActualBytesRemainCurrentMetadata'] is True and (obs['oldFailedEscrowRefundAuthorized'] is False) and (obs['oldLocalLedgerClaimedClosed'] is False), 'NO_OLD_ESCROW_REFUND')
    entry = v['entryBaselineRef']
    need(sha(regular(ROOT / entry['path']).read_bytes()) == entry['sha256'], 'ENTRY_BASELINE_SHA')
    result = []
    pids = set()
    for name, maximum in CLOSED.items():
        row = v['roots'][name]
        need(row['capBytes'] == maximum and type(row['files']) is dict and row['files'], 'ORIGINAL_HARD_CAP')
        root = ROOT / name
        actual = {}
        for p in root.rglob('*'):
            st = p.lstat()
            need(not stat.S_ISLNK(st.st_mode) and (stat.S_ISREG(st.st_mode) or stat.S_ISDIR(st.st_mode)), 'CLOSED_MEMBER_TYPE')
            if stat.S_ISREG(st.st_mode):
                actual[str(p.relative_to(ROOT))] = sha(regular(p).read_bytes())
        need(actual == row['files'], 'CLOSED_MEMBERSHIP_OR_SHA_DRIFT:' + name)
        amount = physical(root)
        need(amount <= maximum, 'ORIGINAL_DIAGNOSTIC_CAP')
        for ref in row['producerClosureRefs']:
            need(sha(regular(ROOT / ref['path']).read_bytes()) == ref['sha256'], 'PRODUCER_CLOSURE_ORIGINAL')
        need(type(row['producerPIDs']) is list and row['producerPIDs'], 'PRODUCER_IDENTITY')
        for pid in row['producerPIDs']:
            need(type(pid) is int and pid > 1, 'PRODUCER_PID')
            pids.add(pid)
        result.append({'root': name, 'allocatedBytes': amount, 'capBytes': maximum, 'remainingReserveBytes': 0, 'retiredFutureWriter': True})
    for pid in pids:
        try:
            os.kill(pid, 0)
        except ProcessLookupError:
            pass
        else:
            raise ValueError('G3LIFE_LIFECYCLE_PRODUCER_STILL_PRESENT:' + str(pid))
    q = subprocess.run(['/bin/ps', '-axo', 'pid=,command='], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=2)
    need(q.returncode == 0 and (not q.stderr) and (len(q.stdout) <= 2 ** 20), 'PRODUCER_PROCESS_OBSERVATION')
    for line in q.stdout.decode('utf-8', 'strict').splitlines():
        for name in OLD_CLI:
            need(re.search('(?:^|\\s)(?:' + re.escape(str(ROOT)) + '/)?' + re.escape(name) + '(?:\\s|$)', line) is None, 'OLD_WRITING_CLI_ACTIVE')
    return {'format': 'aeris-g3drain-closed-writer-current-verification', 'roots': result, 'futureBytes': 0, 'actualBytesStillCharged': True, 'oldEscrowCredit': False}

@contextmanager
def envelope_locked():
    global _IO_LOCK_STATE
    if _IO_LOCK_STATE is not None:
        owner,thread,fd=_IO_LOCK_STATE
        need(owner==os.getpid()and thread==threading.get_ident(),'LOCK_NOT_INHERITED_OR_FOREIGN_THREAD')
        st=os.fstat(fd);path=ENVELOPE_ROOT/'writer.lock'
        need(stat.S_ISREG(st.st_mode)and st.st_nlink==1 and(st.st_dev,st.st_ino)==(path.stat().st_dev,path.stat().st_ino),'REENTRANT_ORIGINAL_LOCK')
        yield
        return
    need(not any(p.is_symlink()for p in[ENVELOPE_ROOT,*ENVELOPE_ROOT.parents])and ENVELOPE_ROOT.is_dir(),'EXISTING_ENVELOPE_ROOT')
    need(physical(ENVELOPE_ROOT)<=LIMIT,'NEW_CUMULATIVE_DIAGNOSTIC_CAP')
    fd=os.open(ENVELOPE_ROOT/'writer.lock',os.O_RDWR|os.O_NOFOLLOW,384)
    try:
        st=os.fstat(fd);need(stat.S_ISREG(st.st_mode)and st.st_nlink==1,'WRITER_LOCK_IDENTITY')
        fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB);_IO_LOCK_STATE=(os.getpid(),threading.get_ident(),fd)
        yield
    finally:
        _IO_LOCK_STATE=None;os.close(fd)

def _candidate(candidate):
    need(type(candidate)is str and re.fullmatch('[a-f0-9]{64}',candidate)is not None and candidate!='0'*64 and candidate==os.environ.get('AERIS_CANDIDATE_SHA256'),'EXACT_COHORT_CANDIDATE')
    return candidate

def _cohort_identity():
    st=EVIDENCE.lstat()
    need(stat.S_ISDIR(st.st_mode) and not any(p.is_symlink()for p in[EVIDENCE,*EVIDENCE.parents]),'COHORT_DIRECTORY_NO_ALIAS')
    return (st.st_dev,st.st_ino,stat.S_IMODE(st.st_mode))

def arm_attempt(candidate):
    """Called by held Root only after original scope/source/resource/power gates."""
    global _ATTEMPT_BINDING
    _candidate(candidate)
    need(_ATTEMPT_BINDING is None,'ATTEMPT_NO_REARM')
    _ATTEMPT_BINDING=(os.getpid(),threading.get_ident(),candidate,sha(_IMPORTED_SOURCE),'ARMED')
    return {'candidateSHA256':candidate,'attemptArmed':True,'actorsAuthorized':False}

def _attempt(candidate):
    need(_ATTEMPT_BINDING==(os.getpid(),threading.get_ident(),_candidate(candidate),sha(_IMPORTED_SOURCE),'ARMED'),'QUALIFIED_ATTEMPT_BINDING_REQUIRED')

def initialize_cohort(candidate):
    """Genesis or the NEXT verified normally closed role, never ACTIVE retry."""
    global _COHORT_BINDING
    _attempt(candidate)
    verify_retained_history()
    with envelope_locked():
        need(_COHORT_BINDING is None and not EVIDENCE.is_symlink(),'EXCLUSIVE_COHORT_NO_ADOPTION')
        need(not TERMINAL.exists() and not TERMINAL.is_symlink(),'COHORT_ALREADY_TERMINAL')
        if EVIDENCE.exists():
            from . import administrative as A,diagnostic_pack as D,factored_control as F
            from aeris_runtime.metadata_campaign import verify_completed_prefix
            state=D.decode(A.PACK.read_bytes(),expected_context=A.context(),allow_active=False);D.verify_ranges(state)
            count=len(state['completed']);need(0<count<len(F.ROLES),'NORMAL_PREFIX_NEXT_ROLE_ONLY')
            oldpid=state['cursor']['writerPID'];need(oldpid!=os.getpid(),'NO_SECOND_ATTEMPT_IN_SAME_CONTROLLER')
            try:os.kill(oldpid,0)
            except ProcessLookupError:pass
            else:raise ValueError('LIFECYCLE23_PREVIOUS_CONTROLLER_STILL_PRESENT')
            proof=verify_completed_prefix(F.ROLES[count],candidate)
            need(proof['completed']==count and proof['nextRole']==F.ROLES[count]and proof.get('actorsAuthorized')is False,'ORIGINAL_ESCROW_NORMAL_PREFIX_NOT_WRITER_AUTHORITY')
        else:EVIDENCE.mkdir(mode=0o700)
        for path in(EVIDENCE,ENVELOPE_ROOT):
            fd=os.open(path,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
            try:os.fsync(fd)
            finally:os.close(fd)
        _COHORT_BINDING=(os.getpid(),threading.get_ident(),candidate,_cohort_identity(),sha(_IMPORTED_SOURCE))
    return {'candidateSHA256':candidate,'path':str(EVIDENCE),'genesisDurable':True,'flightAcceptance':False}

@contextmanager
def locked():
    with envelope_locked():
        _attempt(os.environ.get('AERIS_CANDIDATE_SHA256'))
        need(type(_COHORT_BINDING)is tuple and len(_COHORT_BINDING)==5 and _COHORT_BINDING==(os.getpid(),threading.get_ident(),_candidate(os.environ.get('AERIS_CANDIDATE_SHA256')),_cohort_identity(),sha(_IMPORTED_SOURCE)),'COHORT_DURABLE_PROCESS_BINDING_REQUIRED')
        need(not TERMINAL.exists() and not TERMINAL.is_symlink(),'COHORT_TERMINAL_NO_MORE_WRITES')
        yield

def write_terminal(candidate,raw):
    """Fixed sibling terminal needs the existing envelope, never child genesis."""
    global _ATTEMPT_BINDING
    _attempt(candidate)
    need(type(raw)is bytes and 0<len(raw)<=8192,'SOLE_TERMINAL8K')
    from .typed_diagnostic import decode,validate_record
    from .diagnostic_pack import typed_strings
    strings=typed_strings();logical=decode(raw,strings);value=json.loads(logical);validate_record('terminal',value,strings)
    need(len(raw)<=4096 and len(logical)<=8192 and type(value)is dict and value.get('candidateSHA256')==candidate and value.get('flightAcceptance',False)is False,'SOLE_TYPED_TERMINAL_CANONICAL_CANDIDATE')
    _ATTEMPT_BINDING=(*_ATTEMPT_BINDING[:4],'CONSUMED')
    return _write_exact(TERMINAL,raw,append=False,expected_offset=0,terminal=True)

def publish(name, files):
    raise ValueError('BUDGET20_GENERIC_PUBLICATION_NOT_IN_FUNDED_PROFILE')

_POISONED: set[str] = set()
def administrative_writer_profile():
    """Conditional physical profile, not permission to run on an unknown FS."""
    need(type(_POISONED)is set and all(type(x)is str for x in _POISONED),'WRITER_MUTABLE_STATE')
    return {'fixedOffset':True,'physicalBlockBytes':BLOCK,'filesystemBlockBytes':os.statvfs(ENVELOPE_ROOT).f_frsize,'poisoned':bool(_POISONED),'singleWriterLock':True}

def write_new(path,raw,*,append=False,expected_offset=None):
    raise ValueError('LIFECYCLE23_CONTROL_AND_RAW_REQUIRE_VERSIONED_SOURCE_WRITERS')

def _write_exact(path,raw,*,append,expected_offset,terminal):
    from .early_epoch import check_ingress
    check_ingress()
    path=Path(path).absolute();need(type(raw)is bytes and len(raw)<=LIMIT and type(append)is bool,'FINITE_ADMIN_BYTES')
    need(((not terminal and path.is_relative_to(EVIDENCE)and path!=EVIDENCE and len(path.relative_to(EVIDENCE).parts)<=3)or(terminal and path==TERMINAL))and not any(x.is_symlink()for x in[path,*path.parents]),'ADMIN_FIXED_DIAGNOSTIC_SCOPE')
    need(str(path)not in _POISONED,'POISONED_PUBLICATION_NO_RETRY')
    need(expected_offset is None or(type(expected_offset)is int and expected_offset>=0),'TYPED_EXPECTED_PREFIX')
    with envelope_locked()if terminal else locked():
        if terminal:need(not append and expected_offset==0 and len(raw)<=8192,'SOLE_TERMINAL_EXCLUSIVE')
        if append:
            need(path.is_file()and path.stat().st_nlink==1,'APPEND_EXISTING_ORIGINAL');before=path.stat();old_size=before.st_size;old_physical=before.st_blocks*512
            need(old_size<=LIMIT and old_physical<=((old_size+BLOCK-1)//BLOCK)*BLOCK,'SOURCE_ORIGINAL_ALLOCATION_PROFILE')
        else:
            need(not path.exists(),'EXCLUSIVE_DIAGNOSTIC_NO_RETRY');before=None;old_size=0;old_physical=0
        need(expected_offset is None or expected_offset==old_size,'ORIGINAL_EXPECTED_PREFIX_NO_UNKNOWN_TAIL')
        final_size=old_size+len(raw);need(final_size<=LIMIT,'ADMIN_LOGICAL_CAP')
        allocated_bound=((final_size+BLOCK-1)//BLOCK)*BLOCK;charge=max(0,allocated_bound-old_physical)
        if not terminal:
            need(path.parent==EVIDENCE and path.name in('control.pack10','root-stdout.raw10','root-stderr.raw10'),'FINITE_FRESH_MEMBER_PATH')
            if path.name=='control.pack10':need(final_size<=4096,'FRESH_TYPED_PACK4K')
            else:
                sibling=EVIDENCE/('root-stderr.raw10'if path.name=='root-stdout.raw10'else'root-stdout.raw10')
                other=sibling.stat().st_size if sibling.exists()else 0
                need(final_size+other<=131072,'FRESH_RAW_AGGREGATE128K')
            need(physical(EVIDENCE)+charge<=140*1024,'FRESH_TOTAL_FAILURE140K')
        need(physical(ENVELOPE_ROOT)+charge<=LIMIT,'NEW_CUMULATIVE_DIAGNOSTIC_CAP');need(shutil.disk_usage(ROOT).free-charge>=10*2**30+256*2**20,'ORIGINAL_DISK_FLOOR')
        path.parent.mkdir(parents=True,exist_ok=True);fd=None
        try:
            flags=os.O_RDWR|os.O_NOFOLLOW|(0 if append else os.O_CREAT|os.O_EXCL)
            fd=os.open(path,flags,0o600);st=os.fstat(fd)
            identity=lambda q:(q.st_dev,q.st_ino,q.st_mode,q.st_nlink,q.st_size,q.st_blocks,q.st_mtime_ns,q.st_ctime_ns)
            need(stat.S_ISREG(st.st_mode)and st.st_nlink==1 and st.st_size==old_size,'FIXED_OFFSET_ORIGINAL')
            if before is not None:need(identity(st)==identity(before),'ORIGINAL_CHANGED_BEFORE_OPEN')
            prefix=os.pread(fd,old_size,0);need(len(prefix)==old_size,'ORIGINAL_PREFIX_COMPLETE')
            # Extend only our NEW unobserved sparse suffix before writing inside
            # EOF. This prevents APFS sequential-append preallocation. No shrink
            # or error cleanup ever removes original or unexpected tail bytes.
            os.ftruncate(fd,final_size)
            view=memoryview(raw);offset=old_size
            while view:
                written=os.pwrite(fd,view,offset);need(type(written)is int and 0<written<=len(view),'ADMIN_PARTIAL_WRITE');offset+=written;view=view[written:]
            need(os.fstat(fd).st_size==final_size and os.pread(fd,old_size,0)==prefix,'ORIGINAL_SUFFIX_OR_PREFIX_CHANGED')
            # No truncation is used, including on errors. Every observed byte,
            # partial append and unexpected suffix stays available for replay.
            os.fsync(fd);after=os.fstat(fd);need(after.st_size==final_size and after.st_blocks*512<=allocated_bound,'SOURCE_ALLOCATED_HIGHWATER_BOUND')
            need(identity(after)==identity(path.stat()),'ORIGINAL_REPLACED_DURING_PUBLICATION')
            parent=path.parent
            while True:
                directory=os.open(parent,os.O_RDONLY|os.O_DIRECTORY)
                try:os.fsync(directory)
                finally:os.close(directory)
                if parent==(ENVELOPE_ROOT if terminal else EVIDENCE):break
                parent=parent.parent
            need(physical(ENVELOPE_ROOT)<=LIMIT,'NEW_CUMULATIVE_DIAGNOSTIC_CAP')
            return {'path':str(path.relative_to(ROOT)),'bytes':final_size,'sha256':sha(os.pread(fd,final_size,0))}
        except BaseException:
            _POISONED.add(str(path));raise
        finally:
            if fd is not None:os.close(fd)
