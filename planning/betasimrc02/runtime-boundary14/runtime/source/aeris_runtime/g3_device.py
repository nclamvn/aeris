"""Typed, once-only native helper commands through the original Android IO guard.

No arbitrary shell string or fallback. Missing unbuilt helper fails before a
command is dispatched. The source-only task tests this boundary with mock IO.
"""
from pathlib import Path
import hashlib,json,re,time
from .native17 import AndroidDomain17
from .metadata_budget import encoded
from .g3_native import need,sha

PREFIX='planning/betasimrc02/g3live/native/'

class G3NativeDevice(AndroidDomain17):
    def bind_g3_native(self,owner,case,nonce):
        from .release_plan_h13 import role_for_slot
        need(type(nonce)is str and re.fullmatch('[a-f0-9]{32}',nonce),'HELPER_NONCE')
        need(owner.case is case and case['device']is self and
             role_for_slot(owner.root.name)[1]['kind']=='native-restart'and
             self.serial=='emulator-5582'and not hasattr(self,'_g3_binding'),'EXACT_NATIVE_RESTART_DEVICE')
        pins=owner.manifest['productInputClosure']['pins'];names=('AndroidG3Native.java','helper-build.json','native-g3.jar','identity.sh','run.sh');files={}
        for name in names:
            relative=PREFIX+name;p=owner.repo/relative
            need(relative in pins and p.is_file()and not any(q.is_symlink()for q in[p,*p.parents]),'HELPER_NOT_BUILT_OR_HELD_NO_COMMAND:'+name)
            need(sha(p.read_bytes())==pins[relative],'SOURCE_HELD_HELPER_SHA:'+name);files[name]=p
        build=json.loads(files['helper-build.json'].read_bytes())
        need(build['sourceSHA256']==pins[PREFIX+'AndroidG3Native.java']and build['binarySHA256']==pins[PREFIX+'native-g3.jar']and
             build['wrapperSHA256']=={n:pins[PREFIX+n]for n in('identity.sh','run.sh')}and build['developmentOnly']is True,'HELPER_BUILD_SOURCE_BINDING')
        self._g3_binding={'owner':owner,'case':case,'nonce':nonce,'guest':'/data/local/tmp/aeris-g3-native-'+nonce,
             'files':files,'pins':pins,'attempted':set(),'active':None,'installedAPK':None,'pid':None,'plan':None,'planSHA':None}
        return self._g3_binding

    def g3_set_identity(self,pid,installed_apk):
        b=self._g3_binding
        need(type(pid)is int and pid>0 and type(installed_apk)is str and
             re.fullmatch('/data/app/[A-Za-z0-9_~+=/-]+/base[.]apk',installed_apk),'IDENTITY_COMMAND_SOURCE')
        need(b['installedAPK']is None,'IDENTITY_ONCE');b.update(installedAPK=installed_apk,pid=pid)

    def g3_set_plan(self,path,digest):
        b=self._g3_binding;p=Path(path).absolute()
        need(b['plan']is None and p==b['case']['root']/'product/reports/g3-native-plan.json'and p.is_file()and not p.is_symlink()and
             0<p.stat().st_size<=8192 and sha(p.read_bytes())==digest,'EXACT_SOURCE_HELD_PLAN')
        b.update(plan=p,planSHA=digest)

    def _g3_arguments(self,operation):
        b=self._g3_binding;g=b['guest']
        if operation=='mkdir':return ['shell','mkdir','-m','0755',g],256
        if operation.startswith('push:'):
            name=operation[5:];need(name in('native-g3.jar','identity.sh','run.sh'),'HELPER_PUSH_NAME')
            return ['push',str(b['files'][name]),g+'/'+name],4096
        if operation=='chmod':return ['shell','chmod','0444',*[g+'/'+n for n in('native-g3.jar','identity.sh','run.sh')]],256
        if operation=='identity':
            need(b['pid']is not None and b['installedAPK']is not None,'IDENTITY_NOT_BOUND')
            return ['shell','run-as',self.APPLICATION_PACKAGE,'sh',g+'/identity.sh',str(b['pid']),b['installedAPK'],b['owner'].manifest['native']['sourceSHA256']],4096
        if operation=='push-plan':
            need(b['plan']is not None,'PLAN_NOT_BOUND');return ['push',str(b['plan']),g+'/plan.json'],4096
        if operation=='chmod-plan':return ['shell','chmod','0444',g+'/plan.json'],256
        if operation.startswith('hash:'):
            name=operation[5:];need(name in('native-g3.jar','identity.sh','run.sh','plan.json'),'HELPER_HASH_NAME')
            return ['shell','sha256sum',g+'/'+name],256
        if operation=='fence':
            need(b['planSHA']is not None,'PLAN_NOT_BOUND')
            return ['shell','run-as',self.APPLICATION_PACKAGE,'sh',g+'/run.sh',b['nonce'],b['planSHA']],16384
        need(False,'UNKNOWN_HELPER_OPERATION')

    def g3_command(self,operation,*,deadline_ns):
        b=self._g3_binding;need(b['active']is None and operation not in b['attempted'],'HELPER_OPERATION_NO_RETRY')
        args,maximum=self._g3_arguments(operation);b['attempted'].add(operation)
        b['active']={'args':args,'maximum':maximum,'consumed':False}
        try:return self.command(args,deadline_ns=deadline_ns,maximum_bytes=maximum)
        finally:b['active']=None

    def _command_bound(self,args):
        b=getattr(self,'_g3_binding',None)
        if b is not None and b['active']is not None:
            cap=b['active'];need(args==cap['args']and cap['consumed']is False,'EXACT_HELPER_CAPABILITY')
            cap['consumed']=True;return cap['maximum']
        return super()._command_bound(args)


class AndroidNativeLossTransport:
    """Concrete orchestration using original Device/OnceStore command capture.

    The helper and build binding must already be source-held by the candidate.
    There is no automatic compiler/download or alternate shell on missing input.
    """
    def __init__(self,owner,case):self.owner=owner;self.case=case;self.prepared=None

    def prepare(self,*,deadline_ns):
        import secrets
        from .once_reader import read_ref
        d=self.case['device'];probe=self.case['native']
        need(type(d)is G3NativeDevice and probe.latest is not None and probe.last_ref is not None,'G3_EXACT_DEVICE_AND_OLD_OBSERVATION')
        snapshot=probe.latest;inp=snapshot['input'];need(inp['configured']is False and inp['pending']is False and inp['failed']is False,'PREFAULT_INPUT_NOT_CONFIGURED')
        nonce=secrets.token_hex(16);b=d.bind_g3_native(self.owner,self.case,nonce)
        path_ref,apk_ref=d._installed_sha(self.owner.manifest['native']['APK_SHA256'],deadline_ns)
        from .status15_reader import command
        _,_,_,path_raw=command(d.store.root,path_ref);apk_path=path_raw.decode().strip()[8:]
        d.g3_set_identity(snapshot['pid'],apk_path)
        for op in('mkdir','push:native-g3.jar','push:identity.sh','push:run.sh','chmod'):d.g3_command(op,deadline_ns=deadline_ns)
        hashes={}
        for name,key in(('native-g3.jar','helper'),('identity.sh','identity-wrapper')):
            raw=d.g3_command('hash:'+name,deadline_ns=deadline_ns)
            expected=b['pins'][PREFIX+name];need(raw==f'{expected}  {b["guest"]}/{name}\n'.encode(),'REMOTE_HELPER_SHA')
            hashes[key]=d.last_command_ref
        identity_raw=d.g3_command('identity',deadline_ns=deadline_ns);identity_ref=d.last_command_ref
        from .g3_native import record
        identity=record(identity_raw,'AERIS_G3_PRODUCER_IDENTITY_V1')
        need(identity['pid']==str(snapshot['pid'])and identity['apk']==self.owner.manifest['native']['APK_SHA256']and identity['nativeSource']==self.owner.manifest['native']['sourceSHA256'],'OLD_PRODUCER_IDENTITY')
        observation=json.loads(read_ref(d.store.root,probe.last_ref))
        self.prepared={'nonce':nonce,'guest':b['guest'],'snapshot':snapshot,
          'oldObservationRef':probe.last_ref,'oldSnapshotRef':observation['snapshotRef'],'oldACKRef':observation['ACKRef'],
          'preIdentityCommandRef':identity_ref,'identity':identity,'installedPathRef':path_ref,'installedSHARef':apk_ref,
          'installedAPKPath':apk_path,'remoteHashRefs':hashes}
        return self.prepared

    def capture(self,owner,case,*,deadline_ns):
        from .g3_native import record, file_ref, INDEX, MAGIC
        import tarfile
        need(owner is self.owner and case is self.case and self.prepared is not None,'PREFAULT_IDENTITY_CAPTURE_REQUIRED')
        p=self.prepared;d=case['device'];probe=case['native'];b=d._g3_binding
        need(probe.latest is not None and probe.probe_generation==1 and probe.latest['input']['configured']is False and probe.latest['input']['pending']is False,'LOST_FIRST_PRODUCER_BEFORE_NEW_ACTIVITY')
        d._cold_absence(deadline_ns)
        with d.budget.operation({'commands':16385+16384,'command_receipts':4096+8192}):
            before=d._export_private(case['context']['run'],case['root']/'native-closed.tar',deadline_ns=deadline_ns,product_full_closed=True)
        d._cold_absence(deadline_ns)
        # Capture-only hot path: seek TAR headers and read only the exact EMPTY
        # target and bounded registry for the native plan. Full file/index/root
        # replay happens after actors + SDK exit0, never in the input schedule.
        need(before.get('captureComplete')is True,'COMPLETE_BEFORE_CAPTURE')
        old=p['snapshot'];identity=p['identity'];generation=old['input']['journal']['generation'];journal='files/product-input01/'+generation+'.aj02'
        checkpoint=case.get('storageAnchorRC02')or case['g3StorageCheckpoint'];selected={};seen=set();entries=0
        with tarfile.open(before['path'],'r:')as tar:
            for member in tar:
                entries+=1;need(entries<=8192 and member.name not in seen,'BOUNDED_CAPTURE_TAR_HEADER');seen.add(member.name)
                if member.name in(INDEX,journal):
                    limit=8*2**20 if member.name==INDEX else len(MAGIC)
                    need(member.isfile()and not member.pax_headers and 0<member.size<=limit,'USED_OR_PENDING_TARGET_REQUIRES_OFFLINE_REVIEW')
                    selected[member.name]=tar.extractfile(member).read(limit+1)
        need(set(selected)=={INDEX,journal}and selected[journal]==MAGIC,'EXACT_EMPTY_NATIVE_TARGET_NO_HOT_PAIRING_REPLAY')
        binding={'candidateSHA256':owner.digest,'APKSHA256':owner.manifest['native']['APK_SHA256'],
          'nativeSourceSHA256':owner.manifest['native']['sourceSHA256'],'package':d.APPLICATION_PACKAGE,
          'generation':generation,'processEpoch':old['processEpoch'],'producerKeyId':old['input']['producerKeyId'],
          'kernelBootUUID':identity['kernelBootUUID'],'pid':old['pid'],'startTicks':int(identity['startTicks']),
          'privateUID':int(identity['privateUID']),'guardDev':int(identity['guardDev']),'guardIno':int(identity['guardIno']),'nonce':p['nonce']}
        disposition='RECOVER_UNUSED' # actual native helper validates full index/request32 under the lock
        source=owner.manifest['productInputClosure']['pins'][PREFIX+'AndroidG3Native.java']
        built=json.loads(b['files']['helper-build.json'].read_bytes())
        plan={'format':'aeris-g3-native-loss-plan','version':1,'binding':binding,'context':case['context'],
          'registryHead':checkpoint['registryHead'],'disposition':disposition,'helperSourceSHA256':source,
          'helperBinarySHA256':built['binarySHA256'],'installedAPKPath':p['installedAPKPath'],
          'beforeTARSHA256':before['sha256'],'registrySHA256':sha(selected[INDEX]),
          'journalSHA256':sha(selected[journal]),'authorityRestorable':False}
        reports=case['root']/'product/reports';plan_path=reports/'g3-native-plan.json'
        owner.budget.write('external_task',plan_path,encoded(plan));d.g3_set_plan(plan_path,sha(encoded(plan)))
        for op in('push-plan','chmod-plan'):d.g3_command(op,deadline_ns=deadline_ns)
        hashes=dict(p['remoteHashRefs'])
        for name,key in(('run.sh','run-wrapper'),('plan.json','plan')):
            raw=d.g3_command('hash:'+name,deadline_ns=deadline_ns)
            expected=sha(encoded(plan))if name=='plan.json'else b['pins'][PREFIX+name]
            need(raw==f'{expected}  {b["guest"]}/{name}\n'.encode(),'REMOTE_PLAN_OR_WRAPPER_SHA');hashes[key]=d.last_command_ref
        d.g3_command('fence',deadline_ns=deadline_ns);fence_ref=d.last_command_ref
        after=d.export17('after-first-close',deadline_ns=deadline_ns);d._cold_absence(deadline_ns)
        source_ref=reports/'g3-helper-source.java';build_ref=reports/'g3-helper-build.json'
        owner.budget.write('external_task',source_ref,b['files']['AndroidG3Native.java'].read_bytes())
        owner.budget.write('external_task',build_ref,b['files']['helper-build.json'].read_bytes())
        return {'format':'aeris-g3-native-interruption-capture','version':1,'candidateSHA256':owner.digest,
          'context':case['context'],'binding':binding,'guest':p['guest'],'authorityRestorable':False,
          **{k:p[k]for k in('oldObservationRef','oldSnapshotRef','oldACKRef','preIdentityCommandRef','installedPathRef','installedSHARef','installedAPKPath')},
          'fenceCommandRef':fence_ref,'faultHostNs':case['faultRC01']['requestHostNs'],
          'helperSourceRef':file_ref(source_ref,case['root'],65536),'helperSourceSHA256':source,
          'helperBuildRef':file_ref(build_ref,case['root'],8192),'remoteHashRefs':hashes,
          'planRef':file_ref(plan_path,case['root'],8192),'planSHA256':sha(encoded(plan)),
          'before':file_ref(before['path'],case['root']),'after':file_ref(after['path'],case['root']),
          'recoveryDisposition':disposition,'currentGeneration':None}
