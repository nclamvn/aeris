"""Complete read/execute ingress for all six source-held driver kinds."""
from source_delta import exact

def apply(raw):
 before='''    else:
        edit(" os.environ.update(AERIS_REPOSITORY_ROOT=str(ROOT),AERIS_CANDIDATE_DIR=str(selected),AERIS_CANDIDATE_SHA256=a.candidate_sha,PYTHONDONTWRITEBYTECODE='1')\\n sys.path[:0]=[str(selected/'source'),str(ROOT)]",'''
 after='''    elif driver == 'observe':
        edit(" os.environ.update(AERIS_REPOSITORY_ROOT=str(ROOT),AERIS_CANDIDATE_DIR=str(candidate),AERIS_CANDIDATE_SHA256=a.candidate_sha,PYTHONDONTWRITEBYTECODE='1');sys.path[:0]=[str(candidate/'source'),str(ROOT)]",
             " from aeris_runtime.runtime_zip import bind_driver_paths\\n bind_driver_paths(candidate, a.candidate_sha)")
        edit("Path(a.spec),seconds=r['seconds'])\\n if a.inspect:print(json.dumps({'status':'G3_READONLY_INSPECTION_NO_ACTORS','forecast':forecast}));return",
             "Path(a.spec),seconds=r['seconds'],path_only=a.inspect)\\n if a.inspect:print(json.dumps(forecast));return")
    else:
        edit(" os.environ.update(AERIS_REPOSITORY_ROOT=str(ROOT),AERIS_CANDIDATE_DIR=str(selected),AERIS_CANDIDATE_SHA256=a.candidate_sha,PYTHONDONTWRITEBYTECODE='1')\\n sys.path[:0]=[str(selected/'source'),str(ROOT)]",'''
 raw=exact(raw,before,after)
 before="""        else:
            edit(\"\"\"if args.inspect:
"""
 after="""        else:
            edit('if args.seconds==760:verify_short(args.accepted_short,args.accepted_short_sha,manifest,args.candidate_sha,REPO)',
                 'if args.seconds==760 and not args.inspect:verify_short(args.accepted_short,args.accepted_short_sha,manifest,args.candidate_sha,REPO)')
            edit(\"\"\"if args.inspect:
"""
 return exact(raw,before,after)
