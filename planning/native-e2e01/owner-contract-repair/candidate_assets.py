"""Keep executable ZIP identity separate from the frozen compatibility source dir."""
from pathlib import Path

def candidate_apk(owner):
 archive=owner.candidate_archive
 if archive is None:
  return Path(owner.candidate)/'native.apk'
 if not isinstance(archive,Path)or archive.suffix!='.zip'or not archive.is_absolute():
  raise ValueError('ACTUAL_OWNER_EXECUTABLE_ARCHIVE_REQUIRED')
 # WorkbenchRuntime.candidate intentionally points at the frozen base directory.
 # Only candidate_archive identifies this selected executable software package.
 return archive.parent/owner.digest/'native.apk'
