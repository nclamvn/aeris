    area=repo/'planning/native-e2e01r4/runtime'
    capsule,item=read_regular(area/'polygon-capsule.zip',52*1024,immutable=True)
    require(sha(capsule)=='e23325f97829dc4905fce3f7f60d4a6b20fcb32083ea1b9e0367f3e3afa85e69','RETAINED_R4_BYTES')
    with ZipFile(BytesIO(capsule))as package:bootstrap=json.loads(package.read('manifest.json'))['bootstrap']
    charged=item.st_blocks*512;seen=set()
    for name,pin in bootstrap.items():
        wrapper,item=read_regular(area/name,16384,immutable=False);require(sha(wrapper)==pin,'RETAINED_R4_BOOTSTRAP');key=(item.st_dev,item.st_ino)
        if key not in seen:seen.add(key);charged+=item.st_blocks*512
    spec,item=read_regular(area/'emulator-spec.json',65536,immutable=True);require(sha(spec)=='1f336497a3b9f5951cc15219f82b45d8b1f4f6202dd09b1000aad6910b34e5b9'and item.st_nlink==1,'RETAINED_R4_SPEC');charged+=item.st_blocks*512
    alias=area/'e23325f97829dc4905fce3f7f60d4a6b20fcb32083ea1b9e0367f3e3afa85e69/native.apk';body,item=read_regular(alias,156275,immutable=True)
    original,olditem=read_regular(repo/'evidence/nativejournal17/candidates/99a987c3efafb146bdd3c241787602e4b4d305ead11ce1e6a21164b9f735656d/native.apk',156275,immutable=True)
    require(sha(body)==sha(original)=='6ead6b3d0173d94a35c77d60748225bf10fb337fc1ed60eee389f1e3c7b8d20f'and(item.st_dev,item.st_ino)==(olditem.st_dev,olditem.st_ino),'RETAINED_R4_PAID_NATIVE_INODE');charged+=alias.parent.stat().st_blocks*512
    prefix=repo/'evidence/betarc01/reports/native-e2e01r4-supervisor'
    terminal,info=read_regular(prefix.with_suffix('.terminal'),4096,immutable=False);require(sha(terminal)=='a089ec7b2807efb33d9cc96466001ead344568eb7edf93a58c2510e9ac48ccc0','RETAINED_R4_CAPTURE')
    record=json.loads(terminal);require(record['rootExit']==1 and record['captureComplete']is True,'RETAINED_R4_CLOSED_CAPTURE')
    for pid in(record['rootPID'],record['controllerPID']):
        try:os.kill(pid,0)
        except ProcessLookupError:continue
        raise ValueError('RETAINED_R4_PRODUCER_PRESENT')
    diagnostic=sum(prefix.with_suffix('.'+n).stat().st_blocks*512 for n in('control','stdout','stderr','terminal'))
    result.append({'name':'native-e2e01r4','sha256':sha(capsule),'artifactBytes':charged,'diagnosticActualBytes':diagnostic,'spentAttempts':1,'failedOwnerRefundBytes':0})
