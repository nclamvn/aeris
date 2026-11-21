"""Exact sealed reader, explicit temporary filesystem boundary, no permits."""
import importlib.util,json,os,tempfile
from pathlib import Path
from unittest.mock import patch
from sealed_selection import AREA,BASE_PATH,HERE,PIN,selection
with selection()as(base,s):
 sp=importlib.util.spec_from_file_location('asset_reader_test',HERE/'polygon_capsule.py');m=importlib.util.module_from_spec(sp);sp.loader.exec_module(m)
 parent=m.parent_sources(BASE_PATH,base);rows=[]
 with tempfile.TemporaryDirectory(prefix='.asset-reader-',dir=AREA)as tmp:
  root=Path(tmp)
  for name in('polygon_capsule.py','launcher.py','polygon-capsule.zip'):(root/name).write_bytes((HERE/name).read_bytes())
  (root/'polygon-capsule.zip').chmod(0o444);folder=root/PIN;folder.mkdir();apk=folder/'native.apk';os.link(BASE_PATH/'native.apk',apk)
  with patch.object(m,'__file__',str(root/'polygon_capsule.py')),patch.object(m,'parent_sources',return_value=parent):
   assert m.load(root/'polygon-capsule.zip',PIN,BASE_PATH,base)[1]==s;rows.append('real_sealed_reader_shared_apk_byte_inode_pass')
   apk.unlink();apk.write_bytes((BASE_PATH/'native.apk').read_bytes());apk.chmod(0o444)
   try:m.load(root/'polygon-capsule.zip',PIN,BASE_PATH,base)
   except ValueError as e:assert 'NATIVE_ASSET_EXISTING_CHARGED_INODE'in str(e)
   else:raise AssertionError('unbudgeted duplicate accepted')
   rows.append('same_bytes_new_unaccounted_inode_refused')
   apk.unlink();os.link(BASE_PATH/'native.apk',apk);extra=folder/'extra';extra.write_text('unknown')
   try:m.load(root/'polygon-capsule.zip',PIN,BASE_PATH,base)
   except ValueError as e:assert 'NATIVE_ASSET_SINGLE_MEMBER'in str(e)
   else:raise AssertionError('extra member accepted')
   extra.unlink();rows.append('unlisted_asset_member_refused')
   apk.unlink();apk.symlink_to(BASE_PATH/'native.apk')
   try:m.load(root/'polygon-capsule.zip',PIN,BASE_PATH,base)
   except(ValueError,OSError):pass
   else:raise AssertionError('symlink accepted')
   rows.append('alias_path_refused')
 report={'status':'PASS_SEALED_NATIVE_ASSET_READER_NO_AUTHORITY','checks':rows,'parentDecoder':'ORIGINAL_SOURCE_ALREADY_VALIDATED_THEN_MOCKED_FOR_FIXTURE_PATH_ONLY','APKBytesReal':True,'authorityGranted':False,'actorsStarted':False,'scratchRemoved':not root.exists()}
 (AREA/'asset-reader-mock.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report))
