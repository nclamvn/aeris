    area=repo/'planning/native-e2e02/runtime';capsule,item=read_regular(area/'polygon-capsule.zip',52*1024,immutable=True)
    require(sha(capsule)=='557965382eb930487daae8b3732043cc0b2e43431dab79792ae8581b17868522','RETAINED_E2E02_BYTES')
    with ZipFile(BytesIO(capsule))as package:bootstrap=json.loads(package.read('manifest.json'))['bootstrap']
    charged=item.st_blocks*512;seen=set()
    for name,pin in bootstrap.items():
        body,item=read_regular(area/name,16384,immutable=False);require(sha(body)==pin,'RETAINED_E2E02_BOOTSTRAP');key=item.st_dev,item.st_ino
        if key not in seen:seen.add(key);charged+=item.st_blocks*512
    body,item=read_regular(area/'emulator-spec.json',65536,immutable=True);require(item.st_nlink==1,'RETAINED_E2E02_SPEC');charged+=item.st_blocks*512
    asset=area/'557965382eb930487daae8b3732043cc0b2e43431dab79792ae8581b17868522/native.apk';body,item=read_regular(asset,156275,immutable=True)
    original,olditem=read_regular(repo/'evidence/nativejournal17/candidates/99a987c3efafb146bdd3c241787602e4b4d305ead11ce1e6a21164b9f735656d/native.apk',156275,immutable=True)
    require(sha(body)==sha(original)=='6ead6b3d0173d94a35c77d60748225bf10fb337fc1ed60eee389f1e3c7b8d20f'and(item.st_dev,item.st_ino)==(olditem.st_dev,olditem.st_ino),'RETAINED_E2E02_PAID_NATIVE_INODE');charged+=asset.parent.stat().st_blocks*512
    require(not(repo/'evidence/betarc01/m7101').exists()and not(repo/'evidence/betarc01/reports/native-e2e02-ownership').exists(),'RETAINED_E2E02_SOURCE_ONLY')
    result.append({'name':'native-e2e02','sha256':sha(capsule),'artifactBytes':charged,'diagnosticActualBytes':0,'spentAttempts':0,'failedOwnerRefundBytes':0})
