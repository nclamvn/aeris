"""Compile exact held originals using the proposed production dispatch adapter."""
import importlib.util,json
from pathlib import Path
from tempfile import TemporaryDirectory
from seal import draft,publish,load,sha,BASE_PATH,AREA,use_selected

def main():
 base,_,_,_,raw=draft()
 with TemporaryDirectory(prefix='.drivers-',dir=AREA)as temp:
  archive=Path(temp)/'draft.zip';publish(archive,raw)
  data=load(archive,sha(raw),BASE_PATH,base)
  with use_selected(archive,data[1]):
   from aeris_runtime.runtime_zip import driver_program
   from aeris_runtime.product_inputs import validate
   from aeris_runtime.integrated_release import config,roles
   from aeris_runtime import candidate
   from aeris_runtime.paths import repository
   repo=repository()
   graph=validate(base['productInputClosure'])
   spec=importlib.util.spec_from_file_location('held_driver_catalogue',repo/'planning/betasimrc02/runtime-betasim25-repair02/driver_loader.py')
   loader=importlib.util.module_from_spec(spec);spec.loader.exec_module(loader)
   checked=[]
   for driver,module,relative in loader.DRIVERS:
    if driver=='forensic':relative='planning/betasimrc02/runtime-betasim25-repair02/fresh.py'
    original=loader.original(repo/relative,graph,repo)
    program=driver_program(original,driver)
    compile(program,str(repo/relative),'exec',dont_inherit=True)
    checked.append({'driver':driver,'source':relative,'originalSHA256':sha(original),'programSHA256':sha(program)})
   assert len(checked)==6 and {r['driver']for r in roles().values()}=={r['driver']for r in checked}
  result={'status':'SIX_EXACT_HELD_PROGRAMS_COMPILE','candidateDraftSHA256':sha(raw),'checked':checked,'actorsStarted':False,'executedDriverCLI':False,'sourceGraphInputs':len(graph['pins'])}
  (AREA/'driver-program-qualification.json').write_text(json.dumps(result,sort_keys=True,indent=2)+'\n')
  print(json.dumps(result,sort_keys=True))
if __name__=='__main__':main()
