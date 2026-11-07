import android.os.SystemClock;
import android.system.*;
import java.io.*;
import java.nio.*;
import java.nio.channels.*;
import java.nio.charset.StandardCharsets;
import java.util.*;
import java.util.concurrent.TimeUnit;

/** Emulator-only helper. No Activity, receiver, archive or flight authority. */
public final class AndroidRecovery06 {
    static final String PACKAGE="vn.rtr.aeris.betasim09",ROOT="/data/user/0/"+PACKAGE+"/files";
    static void need(boolean v,String n)throws Exception{RecoveryCore06.need(v,n);}
    static RecoveryCore06.Fact fact(StructStat s){return new RecoveryCore06.Fact(s.st_dev,s.st_ino,s.st_nlink,s.st_uid,s.st_mode,s.st_size,s.st_blocks*512);}
    static String small(String path,int max)throws Exception{try(FileInputStream in=new FileInputStream(path)){byte[] b=new byte[max+1];int at=0,n;while(at<b.length&&(n=in.read(b,at,b.length-at))>0)at+=n;need(at>0&&at<=max,"PROC_BOUND");return new String(b,0,at,StandardCharsets.US_ASCII).trim();}}
    static long ticks()throws Exception{String s=small("/proc/self/stat",4096);int end=s.lastIndexOf(')');need(s.startsWith(android.os.Process.myPid()+" (")&&end>0,"PROC_IDENTITY");String[] f=s.substring(end+2).split(" +");need(f.length>=20,"PROC_START");return RecoveryCore06.num(f[19]);}
    static final class Out extends FileOutputStream{
        final FileDescriptor owned;Out(FileDescriptor d){super(d);owned=d;}
        public void close()throws IOException{super.close();if(owned.valid())try{Os.close(owned);}catch(Exception e){throw new IOException("RECOVERY06_FD_CLOSE",e);}}
    }
    static final class FS implements RecoveryCore06.FS{
        final String boot;final long tick;
        FS()throws Exception{boot=small("/proc/sys/kernel/random/boot_id",64);tick=ticks();}
        String path(String name)throws Exception{
            need(!name.startsWith("/")&&!name.contains("..")&&!name.contains("\\"),"PATH_COMPONENT");String p=ROOT+(name.isEmpty()?"":"/"+name);need(new File(p).getCanonicalPath().equals(p),"NO_PATH_ALIAS");return p;
        }
        public RecoveryCore06.Fact fact(String name)throws Exception{return AndroidRecovery06.fact(Os.lstat(path(name)));}
        public byte[] read(String name,int maximum)throws Exception{return readPath(path(name),maximum,uid());}
        static byte[] readPath(String p,int max,long uid)throws Exception{
            RecoveryCore06.Fact before=AndroidRecovery06.fact(Os.lstat(p));need(before.regular()&&before.links==1&&before.size>=0&&before.size<=max&&(uid<0||before.uid==uid),"REGULAR_BOUNDED_READ");
            FileDescriptor fd=Os.open(p,OsConstants.O_RDONLY|OsConstants.O_NOFOLLOW,0);
            try{need(before.identity(AndroidRecovery06.fact(Os.fstat(fd))),"OPEN_READ_IDENTITY");byte[] b=new byte[(int)before.size];int at=0;while(at<b.length){int n=Os.read(fd,b,at,b.length-at);need(n>0,"TORN_READ");at+=n;}StructStat after=Os.fstat(fd);need(after.st_size==b.length&&before.identity(AndroidRecovery06.fact(after))&&before.identity(AndroidRecovery06.fact(Os.lstat(p))),"READ_CHANGED");return b;}finally{Os.close(fd);}
        }
        Out open(String name,int flags)throws Exception{
            String p=path(name);RecoveryCore06.Fact before=(flags&OsConstants.O_CREAT)==0?fact(name):null;FileDescriptor fd=Os.open(p,flags|OsConstants.O_NOFOLLOW,0600);
            try{RecoveryCore06.Fact opened=AndroidRecovery06.fact(Os.fstat(fd));need(opened.regular()&&opened.links==1&&opened.uid==uid()&&(opened.mode&0777)==0600&&opened.identity(fact(name))&&(before==null||before.identity(opened)),"OUTPUT_DESCRIPTOR_IDENTITY");return new Out(fd);}catch(Exception e){Os.close(fd);throw e;}
        }
        public RecoveryCore06.Handle lock()throws Exception{Out out=open(RecoveryCore06.GUARD,OsConstants.O_RDWR);return new RecoveryCore06.Handle(out.getChannel(),out);}
        public void exclusive(String name,byte[] b)throws Exception{try(Out out=open(name,OsConstants.O_WRONLY|OsConstants.O_CREAT|OsConstants.O_EXCL)){out.write(b);out.getFD().sync();}}
        public void append(byte[] b)throws Exception{try(Out out=open(RecoveryCore06.INDEX,OsConstants.O_WRONLY|OsConstants.O_APPEND)){out.write(b);out.getFD().sync();}}
        public void sync(String name)throws Exception{String p=path(name);RecoveryCore06.Fact before=fact(name);need(before.directory()&&before.uid==uid(),"SYNC_DIRECTORY");FileDescriptor fd=Os.open(p,OsConstants.O_RDONLY|OsConstants.O_NONBLOCK|OsConstants.O_NOFOLLOW,0);try{need(before.identity(AndroidRecovery06.fact(Os.fstat(fd))),"SYNC_IDENTITY");Os.fsync(fd);need(before.identity(fact(name)),"SYNC_NAMESPACE_CHANGED");}finally{Os.close(fd);}}
        public void mkdirProof()throws Exception{
            String p=path("recovery06");if(!new File(p).exists()){Os.mkdir(p,0700);sync("");}need(fact("recovery06").directory()&&fact("recovery06").uid==uid()&&new File(p).list()!=null&&new File(p).list().length==0,"PROOF_DIRECTORY_EMPTY");
        }
        void count(File p,long[] all)throws Exception{need(++all[2]<=8192,"ENTRY_BOUND");StructStat s=Os.lstat(p.getPath());need(s.st_uid==uid(),"PRIVATE_OWNER");all[1]+=s.st_blocks*512;if(OsConstants.S_ISREG(s.st_mode)){need(s.st_nlink==1,"NO_HARDLINK");all[0]+=s.st_size;}else{need(OsConstants.S_ISDIR(s.st_mode),"REGULAR_OR_DIRECTORY_ONLY");File[] files=p.listFiles();need(files!=null,"LIST");for(File f:files)count(f,all);}}
        public void capacity(int reserve)throws Exception{
            long[] all={0,0,0};count(new File(ROOT),all);need(all[0]+reserve<=512L*1024*1024&&all[1]+reserve<=160L*1024*1024,"WHOLE_NATIVE_QUOTA");long[] input={0,0,0};
            for(String n:new String[]{"product-input01","product-input-archives17","product-input-registry17","product-input-lifecycle17","recovery06"})if(new File(ROOT+"/"+n).exists())count(new File(ROOT+"/"+n),input);need(input[0]+reserve<=64L*1024*1024,"INPUT_AND_RECOVERY64MIB");
        }
        public boolean proofExists()throws Exception{try{fact(RecoveryCore06.PROOF);return true;}catch(ErrnoException e){if(e.errno==OsConstants.ENOENT)return false;throw e;}}
        public String boot(){return boot;}public long uid(){return Os.getuid();}public long pid(){return android.os.Process.myPid();}public long startTicks(){return tick;}
    }
    static void run(String[] a)throws Exception{
        need(a.length==7&&(a[0].equals("RECOVER")||a[0].equals("CONTEND")),"ARGS");String mode=a[0],planPath=a[1],boot=a[2],jar=a[5],apkPath=a[6];
        need(planPath.matches("/data/local/tmp/aeris-recovery06-[a-f0-9]{32}/plan.record")&&jar.equals(planPath.replace("plan.record","recovery06.jar"))&&apkPath.matches("/data/app/[A-Za-z0-9_~+=-]+/vn[.]rtr[.]aeris[.]betasim09-[A-Za-z0-9_~+=-]+/base[.]apk"),"STAGED_PATHS");
        byte[] planBytes=FS.readPath(planPath,8192,-1);Map<String,String> p=RecoveryCore06.plan(planBytes);FS fs=new FS();need(fs.boot().equals(boot)&&!boot.equals(p.get("producerBoot"))&&fs.uid()==RecoveryCore06.num(p.get("privateUID"))&&Os.geteuid()==fs.uid(),"BOOT_ACTUAL_UID");
        need(RecoveryCore06.sha(FS.readPath(jar,256*1024,-1)).equals(p.get("helperSHA"))&&RecoveryCore06.sha(FS.readPath(apkPath,2*1024*1024, -1)).equals(p.get("apk")),"STAGED_HELPER_AND_INSTALLED_APK_SHA");
        for(String dir:new String[]{"/data/user/0/"+PACKAGE,ROOT,ROOT+"/product-input-lifecycle17"}){StructStat s=Os.lstat(dir);need(OsConstants.S_ISDIR(s.st_mode)&&s.st_uid==fs.uid(),"EXACT_PRIVATE_DIRECTORIES");}
        RecoveryCore06.Fact guard=fs.fact(RecoveryCore06.GUARD);RecoveryCore06.checkGuard(guard,p);need(guard.dev==RecoveryCore06.num(a[3])&&guard.ino==RecoveryCore06.num(a[4]),"EXTERNALLY_BOUND_GUARD");
        if(mode.equals("CONTEND")){
            long start=SystemClock.elapsedRealtimeNanos();boolean busy=false;try(RecoveryCore06.Handle h=fs.lock()){
                while(SystemClock.elapsedRealtimeNanos()-start<RecoveryCore06.ACQUIRE){try(FileLock l=h.channel.tryLock()){if(l!=null){System.out.print("UNEXPECTED_ACQUIRED\n");return;}}busy=true;Thread.sleep(1);}
                need(busy&&guard.identity(fs.fact(RecoveryCore06.GUARD)),"CONTENDER_IDENTITY");System.out.print("COLLISION "+fs.pid()+" "+fs.startTicks()+" "+start+" "+SystemClock.elapsedRealtimeNanos()+"\n");System.exit(3);
            }return;
        }
        RecoveryCore06.Contender child=(deadline)->{
            String[] args={"/system/bin/env","CLASSPATH="+jar,"/system/bin/app_process","/system/bin","AndroidRecovery06","CONTEND",planPath,boot,a[3],a[4],jar,apkPath};long start=SystemClock.elapsedRealtimeNanos();Process proc=new ProcessBuilder(args).start();
            if(!proc.waitFor(Math.max(1,(deadline-SystemClock.elapsedRealtimeNanos())/1_000_000),TimeUnit.MILLISECONDS)){proc.destroyForcibly();proc.waitFor();throw new IOException("RECOVERY06_CONTENDER_DEADLINE");}
            String out=stream(proc.getInputStream()),err=stream(proc.getErrorStream());String[] f=out.trim().split(" ");need(err.isEmpty()&&out.endsWith("\n")&&f.length==5&&f[0].equals("COLLISION")&&RecoveryCore06.num(f[1])>0&&RecoveryCore06.num(f[2])>0&&RecoveryCore06.num(f[3])>=start&&RecoveryCore06.num(f[4])>=RecoveryCore06.num(f[3]),"ACTUAL_CHILD_COLLISION");
            Map<String,String> result=new HashMap<>();result.put("startedNs",f[3]);result.put("finishedNs",f[4]);result.put("pid",f[1]);result.put("exit",""+proc.exitValue());return result;
        };
        Map<String,String> result=RecoveryCore06.recover(fs,planBytes,child,SystemClock::elapsedRealtimeNanos,(stage)->{});System.out.print(RecoveryCore06.encode("AERIS_RECOVERY06_COMMITTED_V1",result));
    }
    static String stream(InputStream in)throws Exception{ByteArrayOutputStream out=new ByteArrayOutputStream();byte[] b=new byte[512];int n;while((n=in.read(b))!=-1){out.write(b,0,n);need(out.size()<=2048,"CHILD_CAPTURE_BOUND");}return new String(out.toByteArray(),StandardCharsets.US_ASCII);}
    public static void main(String[] args){try{run(args);}catch(Throwable e){String n=e.getMessage();System.err.println(n!=null&&n.matches("[A-Z0-9_]{1,96}")?n:"RECOVERY06_REFUSED_"+e.getClass().getSimpleName());System.exit(2);}}
    private AndroidRecovery06(){}
}
