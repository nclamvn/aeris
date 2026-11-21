"""Independent boundary tests use real source_pin/read_index, no actor creation."""
from pathlib import Path
import hashlib
import json
import os
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from planning.betasimrc02.g3reader import reader_contract as reader

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[3]
def sha(raw):return hashlib.sha256(raw).hexdigest()

class ActualBoundedReaderQA(unittest.TestCase):
    def fixture(self):
        ctx=tempfile.TemporaryDirectory(prefix='codex-tmp-reader-qa-20261108-',dir=HERE)
        self.addCleanup(ctx.cleanup);repo=Path(ctx.name).resolve();p=repo/'source.py';p.write_bytes(b'actual retained source bytes\n')
        owner=SimpleNamespace(repo=repo,manifest={'productSourceSHA256':{'source.py':sha(p.read_bytes())}})
        return owner,p

    def test_real_reader_returns_exact_bytes(self):
        owner,p=self.fixture()
        self.assertEqual(reader.held_read(owner,p),p.read_bytes())
        self.assertIs(reader.adapter.read_index,reader.replay.read_index)

    def test_real_reader_rejects_wrong_hash_and_unheld_file(self):
        owner,p=self.fixture();owner.manifest['productSourceSHA256']['source.py']='f'*64
        with self.assertRaisesRegex(ValueError,'INPUT_PIN'):reader.held_read(owner,p)
        owner.manifest['productSourceSHA256'].clear()
        with self.assertRaisesRegex(ValueError,'UNDECLARED_READ'):reader.held_read(owner,p)

    def test_real_reader_rejects_missing_empty_large_and_nonregular(self):
        owner,p=self.fixture();p.unlink()
        with self.assertRaises(FileNotFoundError):reader.held_read(owner,p)
        p.write_bytes(b'')
        with self.assertRaisesRegex(ValueError,'FRESH_INDEX_FILE_SCOPE'):reader.held_read(owner,p)
        p.write_bytes(b'x'*131073)
        with self.assertRaisesRegex(ValueError,'FRESH_INDEX_FILE_SCOPE'):reader.held_read(owner,p)
        p.unlink();p.mkdir()
        with self.assertRaises((ValueError,OSError)):reader.held_read(owner,p)

    def test_real_reader_rejects_symlink_ancestor_and_hardlink(self):
        owner,p=self.fixture();link=p.parent/'alias.py';link.symlink_to(p)
        owner.manifest['productSourceSHA256']['alias.py']=sha(p.read_bytes())
        with self.assertRaisesRegex(ValueError,'NO_SOURCE_ALIAS'):reader.held_read(owner,link)
        d=p.parent/'actual';d.mkdir();(d/'source.py').write_bytes(b'alias ancestor')
        a=p.parent/'alias';a.symlink_to(d,target_is_directory=True)
        owner.manifest['productSourceSHA256']['alias/source.py']=sha(b'alias ancestor')
        with self.assertRaisesRegex(ValueError,'NO_SOURCE_ALIAS'):reader.held_read(owner,a/'source.py')
        os.link(p,p.parent/'second.py')
        with self.assertRaisesRegex(ValueError,'FRESH_INDEX_FILE_SCOPE'):reader.held_read(owner,p)

    def test_relative_escape_and_invalid_read_bound_rejected(self):
        owner,p=self.fixture()
        with self.assertRaisesRegex(ValueError,'RELATIVE_PATH'):
            reader.held_read(owner,p.parent/'..'/'outside.py')
        with self.assertRaisesRegex(ValueError,'READ_OUTSIDE_REPOSITORY'):
            reader.held_read(owner,p.parent.parent/'outside.py')
        for maximum in [True,0,-1,131073,'1']:
            with self.subTest(maximum=maximum),self.assertRaisesRegex(ValueError,'READ_BOUND'):
                reader.held_read(owner,p,maximum)
        with self.assertRaisesRegex(ValueError,'SOURCE_BOUND'):reader.held_read(owner,p,1)

class LoadedOriginQA(unittest.TestCase):
    def test_wrong_module_origin_and_loaded_function_code_rejected(self):
        module=reader.replay;path=Path(module.__file__).absolute();raw=path.read_bytes()
        with patch.object(module,'__file__',str(path.with_name('wrong.py'))):
            with self.assertRaisesRegex(ValueError,'MODULE_ORIGIN'):
                reader._verify_loaded(module,module.__name__,path,raw)
        original=module.read_index
        def foreign(*args,**kwargs):return b'never read'
        foreign.__module__=module.__name__
        with patch.object(module,'read_index',foreign):
            with self.assertRaisesRegex(ValueError,'FUNCTION_ORIGIN'):
                reader._verify_loaded(module,module.__name__,path,raw)

    def test_contextmanager_wrapped_metadata_cannot_hide_foreign_closure(self):
        import contextlib
        module=reader.avd_gate;path=Path(module.__file__).absolute();raw=path.read_bytes()
        original=module._directory.__wrapped__
        @contextlib.contextmanager
        def foreign(*args,**kwargs):
            yield None
        foreign.__module__=module.__name__
        foreign.__wrapped__=original
        with patch.object(module,'_directory',foreign):
            with self.assertRaises(ValueError):reader._verify_loaded(module,module.__name__,path,raw)

    def test_foreign_symbol_cannot_be_omitted_from_module_verification(self):
        module=reader.replay;path=Path(module.__file__).absolute();raw=path.read_bytes()
        def foreign(*args,**kwargs):return b'never read'
        self.assertNotEqual(foreign.__module__,module.__name__)
        with patch.object(module,'read_index',foreign):
            with self.assertRaises(ValueError):reader._verify_loaded(module,module.__name__,path,raw)

if __name__=='__main__':unittest.main()
