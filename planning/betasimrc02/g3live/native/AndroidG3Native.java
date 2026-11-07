import android.os.SystemClock;
import android.system.Os;
import android.system.OsConstants;
import android.system.StructStat;
import java.io.*;
import java.nio.channels.*;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.util.*;
import org.json.JSONObject;

/** Source-only G3 helper. Requires a separately built/source-held engineering
 * helper before Android use; this task does not compile or execute it on Android.
 * No Activity, archive, flight command or permission restoration exists here. */
public final class AndroidG3Native {
    static final String PACKAGE="vn.rtr.aeris.betasim09";
    static final String ROOT="/data/user/0/"+PACKAGE+"/files";
    static final String INDEX="product-input-registry17/highwater.aj17";
    static final String GUARD="product-input-lifecycle17/guard.lock";
    static final String ZERO="0".repeat(64);
    static final byte[] MAGIC="AERIS_INPUT_JOURNAL_V2\n".getBytes(StandardCharsets.US_ASCII);
    static final long ACQUIRE=100_000_000L, COMMIT=200_000_000L,
        FRESH=250_000_000L, LEASE=2_000_000_000L;
    static void need(boolean b,String n)throws Exception{if(!b)throw new IOException("G3_NATIVE_"+n);}
    static String sha(byte[] b)throws Exception{
        StringBuilder s=new StringBuilder();for(byte x:MessageDigest.getInstance("SHA-256").digest(b))s.append(String.format(Locale.ROOT,"%02x",x&255));return s.toString();
    }
    static byte[] bytes(String s){return s.getBytes(StandardCharsets.US_ASCII);}
    static String small(String path,int max)throws Exception{return new String(readPath(path,max,false),StandardCharsets.US_ASCII).trim();}
    static byte[] readPath(String path,int max,boolean own)throws Exception{
        StructStat before=Os.lstat(path);need(OsConstants.S_ISREG(before.st_mode)&&before.st_nlink==1&&before.st_size>=0&&before.st_size<=max&&(!own||before.st_uid==Os.getuid()),"REGULAR_BOUNDED_READ");
        FileDescriptor fd=Os.open(path,OsConstants.O_RDONLY|OsConstants.O_NOFOLLOW,0);
        try{
            StructStat opened=Os.fstat(fd);same(before,opened);byte[] out=new byte[(int)before.st_size];int at=0;
            while(at<out.length){int n=Os.read(fd,out,at,out.length-at);need(n>0,"TORN_READ");at+=n;}
            same(opened,Os.fstat(fd));same(opened,Os.lstat(path));return out;
        }finally{Os.close(fd);}
    }
    static String proc(String path,int max)throws Exception{
        try(FileInputStream in=new FileInputStream(path)){
            ByteArrayOutputStream out=new ByteArrayOutputStream();byte[] b=new byte[512];int n;
            while((n=in.read(b))>=0){out.write(b,0,n);need(out.size()<=max,"PROC_BOUND");}
            return out.toString(StandardCharsets.US_ASCII).trim();
        }
    }
    static long ticks(int pid)throws Exception{
        String s=proc("/proc/"+pid+"/stat",4096);int end=s.lastIndexOf(')');
        need(s.startsWith(pid+" (")&&end>0,"PROC_PID");String[] f=s.substring(end+2).split(" +");
        need(f.length>=20&&f[19].matches("[1-9][0-9]{0,18}"),"PROC_START");return Long.parseLong(f[19]);
    }
    static void same(StructStat a,StructStat b)throws Exception{
        need(a.st_dev==b.st_dev&&a.st_ino==b.st_ino&&a.st_uid==b.st_uid&&a.st_mode==b.st_mode&&a.st_nlink==b.st_nlink&&a.st_size==b.st_size,"FILE_IDENTITY_CHANGED");
    }
    static String path(String relative)throws Exception{
        need(!relative.startsWith("/")&&!relative.contains("..")&&!relative.contains("\\"),"PATH");
        String p=ROOT+"/"+relative;need(new File(p).getCanonicalPath().equals(p),"PATH_ALIAS");return p;
    }
    static String boot()throws Exception{return proc("/proc/sys/kernel/random/boot_id",64);}
    static String json(Map<String,Object> map){
        StringBuilder out=new StringBuilder("{");boolean first=true;
        for(Map.Entry<String,Object> e:new TreeMap<>(map).entrySet()){
            if(!first)out.append(',');first=false;out.append(JSONObject.quote(e.getKey())).append(':');
            Object v=e.getValue();out.append(v instanceof String?JSONObject.quote((String)v):v.toString());
        }return out.append("}\n").toString();
    }
    static String record(String magic,Map<String,String> map){
        StringBuilder s=new StringBuilder(magic+"\n");for(var e:new TreeMap<>(map).entrySet())s.append(e.getKey()).append('\t').append(e.getValue()).append('\n');return s.toString();
    }
    static byte[] childBytes(InputStream in,int bound)throws Exception{
        ByteArrayOutputStream out=new ByteArrayOutputStream();byte[] b=new byte[256];int n;
        while((n=in.read(b))>=0){out.write(b,0,n);need(out.size()<=bound,"CONTENDER_OUTPUT_BOUND");}
        return out.toByteArray();
    }
    static String[] collision(String helperPath,String guardPath)throws Exception{
        Process child=new ProcessBuilder("/system/bin/env","CLASSPATH="+helperPath,"/system/bin/app_process","/system/bin","AndroidG3Native","CONTEND",guardPath).start();
        Exception primary=null;byte[] stdout=null,stderr=null;
        try{
            need(child.waitFor(100,java.util.concurrent.TimeUnit.MILLISECONDS),"CONTENDER100MS");
            stdout=childBytes(child.getInputStream(),256);stderr=childBytes(child.getErrorStream(),4096);
            need(child.exitValue()==3&&stderr.length==0,"COLLISION_EXIT");
            String[] values=new String(stdout,StandardCharsets.US_ASCII).trim().split(" ");need(values.length==2,"COLLISION_IDENTITY");return values;
        }catch(Exception failure){primary=failure;throw failure;}
        finally{
            Exception cleanup=null;
            try{
                if(child.isAlive()){child.destroy();if(!child.waitFor(50,java.util.concurrent.TimeUnit.MILLISECONDS)){child.destroyForcibly();need(child.waitFor(50,java.util.concurrent.TimeUnit.MILLISECONDS),"CONTENDER_OWNED_STOP100MS");}}
                need(!child.isAlive(),"CONTENDER_ORPHAN_FORBIDDEN");
                if(primary!=null){
                    if(stdout==null)stdout=childBytes(child.getInputStream(),256);
                    if(stderr==null)stderr=childBytes(child.getErrorStream(),4096);
                    System.err.print("G3_CONTENDER_STDOUT_BASE64="+Base64.getEncoder().encodeToString(stdout)+"\nG3_CONTENDER_STDERR_BASE64="+Base64.getEncoder().encodeToString(stderr)+"\n");
                }
            }catch(Exception failure){cleanup=failure;}
            for(Closeable stream:new Closeable[]{child.getInputStream(),child.getErrorStream(),child.getOutputStream()}){
                try{stream.close();}catch(Exception failure){if(cleanup==null)cleanup=failure;else cleanup.addSuppressed(failure);}
            }
            if(cleanup!=null){if(primary!=null)primary.addSuppressed(cleanup);else throw cleanup;}
        }
    }
    static String head(byte[] raw)throws Exception{
        String s=new String(raw,StandardCharsets.US_ASCII);need(s.startsWith("AERIS_JOURNAL_REGISTRY17_V1\n")&&s.endsWith("\n"),"INDEX_FRAME");
        String prev=ZERO;int n=0;
        for(String line:s.substring("AERIS_JOURNAL_REGISTRY17_V1\n".length()).split("\n")){
            String[] f=line.split("\t",-1);need(f.length==5&&f[0].equals(""+(++n))&&f[1].equals(prev),"INDEX_CHAIN");
            need(sha(bytes(String.join("\t",Arrays.copyOf(f,4)))).equals(f[4]),"INDEX_SHA");prev=f[4];
        }return prev;
    }
    static byte[] row(byte[] raw,String kind,String payload)throws Exception{
        int count=new String(raw,StandardCharsets.US_ASCII).split("\n").length;
        String prefix=count+"\t"+head(raw)+"\t"+kind+"\t"+Base64.getEncoder().encodeToString(bytes(payload));
        return bytes(prefix+"\t"+sha(bytes(prefix))+"\n");
    }
    static void recoveryTarget(byte[] raw,String gen,String nonce,StructStat journal)throws Exception{
        head(raw);boolean found=false,closed=false;String pending=null;int requests=0;
        Set<String> requested=new HashSet<>(),receipted=new HashSet<>();
        for(String line:new String(raw,StandardCharsets.US_ASCII).split("\n")){
            if(line.startsWith("AERIS_JOURNAL_REGISTRY17"))continue;
            String[] f=line.split("\t",-1);String kind=f[2];String[] v=new String(Base64.getDecoder().decode(f[3]),StandardCharsets.US_ASCII).split("\t",-1);
            if(kind.equals("GEN_BEGIN")||kind.equals("APPEND_BEGIN")||kind.equals("ARCHIVE_BEGIN")||kind.equals("ENROLL_BEGIN")){need(pending==null,"REGISTRY_PENDING");pending=kind;}
            else if(kind.equals("GEN_COMMIT")||kind.equals("APPEND_COMMIT")||kind.equals("ARCHIVE_COMMIT")||kind.equals("ENROLL_COMMIT")){need(pending!=null,"REGISTRY_COMMIT_WITHOUT_BEGIN");pending=null;}
            if(kind.equals("GEN_COMMIT")&&v.length==6&&v[1].equals(gen)){need(!found&&v[4].equals(""+journal.st_dev)&&v[5].equals(""+journal.st_ino),"GEN_ORIGINAL_INODE");found=true;}
            if(kind.equals("APPEND_BEGIN")&&v.length>0&&v[0].equals(gen))throw new IOException("G3_NATIVE_TARGET_USED_NO_RECOVERY");
            if(kind.equals("CLOSE")&&v.length>0&&v[0].equals(gen))closed=true;
            if(kind.equals("REQUEST_RESERVE")){need(v.length==3&&requested.add(v[0]),"REQUEST_REPLAY");requests++;}
            if(kind.equals("REQUEST_RECEIPT")){need(v.length==5&&receipted.add(v[1]),"REQUEST_RECEIPT_REPLAY");}
        }
        need(found&&!closed&&pending==null&&requested.equals(receipted)&&!requested.contains(nonce)&&requests<32,"OPEN_UNUSED_AND_REQUEST32");
    }
    static byte[] plus(byte[] a,byte[] b){byte[] out=Arrays.copyOf(a,a.length+b.length);System.arraycopy(b,0,out,a.length,b.length);return out;}
    static void syncDir(String relative)throws Exception{
        String p=relative.isEmpty()?ROOT:path(relative);FileDescriptor fd=Os.open(p,OsConstants.O_RDONLY|OsConstants.O_NOFOLLOW,0);
        try{Os.fsync(fd);}finally{Os.close(fd);}
    }
    static void write(String relative,byte[] raw,boolean append)throws Exception{
        String p=path(relative);int flags=OsConstants.O_WRONLY|OsConstants.O_NOFOLLOW|(append?OsConstants.O_APPEND:OsConstants.O_CREAT|OsConstants.O_EXCL);
        FileDescriptor fd=Os.open(p,flags,0600);
        try{
            StructStat s=Os.fstat(fd);need(OsConstants.S_ISREG(s.st_mode)&&s.st_nlink==1&&s.st_uid==Os.getuid(),"WRITE_IDENTITY");
            int at=0;while(at<raw.length){int n=Os.write(fd,raw,at,raw.length-at);need(n>0,"WRITE_TORN");at+=n;}Os.fsync(fd);
        }finally{Os.close(fd);}
        syncDir(relative.substring(0,relative.lastIndexOf('/')));
    }
    static void count(File p,long[] n)throws Exception{
        StructStat s=Os.lstat(p.getPath());need(s.st_uid==Os.getuid()&&++n[2]<=8192,"PRIVATE_ENTRY_OWNER_BOUND");n[1]+=s.st_blocks*512;
        if(OsConstants.S_ISREG(s.st_mode)){need(s.st_nlink==1,"PRIVATE_LINK");n[0]+=s.st_size;}
        else{need(OsConstants.S_ISDIR(s.st_mode),"PRIVATE_SPECIAL");File[] children=p.listFiles();need(children!=null,"PRIVATE_LIST");for(File f:children)count(f,n);}
    }
    static void capacity(int extra)throws Exception{
        long[] total={0,0,0};count(new File(ROOT),total);need(total[0]+extra<=512L*1024*1024&&total[1]+extra<=160L*1024*1024,"NATIVE_QUOTA");
        long[] input={0,0,0};for(String p:new String[]{"product-input01","product-input-archives17","product-input-registry17","product-input-lifecycle17"})if(new File(ROOT+"/"+p).exists())count(new File(ROOT+"/"+p),input);
        need(input[0]+extra<=64L*1024*1024,"INPUT_QUOTA64M");
    }
    static void absent(JSONObject b)throws Exception{
        int old=b.getInt("pid");need(!new File("/proc/"+old).exists(),"OLD_PID_PRESENT_OR_REUSED");
        File[] ps=new File("/proc").listFiles();need(ps!=null,"PROC_LIST");int self=android.os.Process.myPid();
        for(File f:ps)if(f.getName().matches("[1-9][0-9]*")){
            try{StructStat s=Os.stat(f.getPath());need(s.st_uid!=Os.getuid()||Integer.parseInt(f.getName())==self,"OTHER_SAME_UID_PRODUCER");}
            catch(android.system.ErrnoException e){if(e.errno!=OsConstants.ENOENT)throw e;}
        }
    }
    static void identity(String apk,String source,int pid)throws Exception{
        need(Os.getuid()>=10000&&Os.getuid()<=19999&&Os.getuid()==Os.geteuid(),"RUN_AS_UID");StructStat p=Os.stat("/proc/"+pid);need(p.st_uid==Os.getuid(),"PRODUCER_UID");
        StructStat guard=Os.lstat(path(GUARD));need(OsConstants.S_ISREG(guard.st_mode)&&guard.st_nlink==1&&guard.st_uid==Os.getuid()&&(guard.st_mode&0777)==0600&&guard.st_size==0,"ORIGINAL_GUARD_IDENTITY");
        Map<String,String> q=new TreeMap<>();q.put("apk",sha(readPath(apk,2*1024*1024,false)));q.put("nativeSource",source);q.put("package",PACKAGE);q.put("privateUID",""+Os.getuid());q.put("kernelBootUUID",boot());q.put("pid",""+pid);q.put("startTicks",""+ticks(pid));q.put("guardDev",""+guard.st_dev);q.put("guardIno",""+guard.st_ino);System.out.print(record("AERIS_G3_PRODUCER_IDENTITY_V1",q));
    }
    static void fence(String planPath,String planSHA,String helperPath)throws Exception{
        byte[] planRaw=readPath(planPath,8192,false);need(sha(planRaw).equals(planSHA),"PLAN_SHA");JSONObject p=new JSONObject(new String(planRaw,StandardCharsets.UTF_8)),b=p.getJSONObject("binding");
        need(p.getString("format").equals("aeris-g3-native-loss-plan")&&p.getInt("version")==1&&b.getString("package").equals(PACKAGE)&&b.getInt("privateUID")==Os.getuid()&&Os.getuid()==Os.geteuid(),"PLAN_SOURCE_UID");
        need(sha(readPath(helperPath,256*1024,false)).equals(p.getString("helperBinarySHA256"))&&sha(readPath(p.getString("installedAPKPath"),2*1024*1024,false)).equals(b.getString("APKSHA256")),"ACTUAL_HELPER_AND_APK_HASH");
        String gen=b.getString("generation"),nonce=b.getString("nonce");need(gen.matches("[a-f0-9]{32}")&&nonce.matches("[a-f0-9]{32}"),"GEN_NONCE");
        String journal="product-input01/"+gen+".aj02",guardPath=path(GUARD);StructStat guard=Os.lstat(guardPath);
        need(OsConstants.S_ISREG(guard.st_mode)&&guard.st_nlink==1&&guard.st_uid==Os.getuid()&&(guard.st_mode&0777)==0600&&guard.st_size==0,"GUARD_IDENTITY");
        need(guard.st_dev==b.getLong("guardDev")&&guard.st_ino==b.getLong("guardIno"),"EXTERNAL_GUARD_IDENTITY");
        long started=SystemClock.elapsedRealtimeNanos();Map<String,String> q=new TreeMap<>();
        for(String k:new String[]{"candidateSHA256","APKSHA256","nativeSourceSHA256","package","generation","processEpoch","producerKeyId","kernelBootUUID","pid","startTicks","privateUID","nonce"}){
            String dest=Map.of("candidateSHA256","candidate","APKSHA256","apk","nativeSourceSHA256","nativeSource","processEpoch","producerEpoch","producerKeyId","producerKey","kernelBootUUID","producerBoot","pid","producerPID","startTicks","producerStartTicks").getOrDefault(k,k);q.put(dest,b.get(k).toString());
        }
        q.put("currentBoot",boot());q.put("deathBasis",boot().equals(b.getString("kernelBootUUID"))?"SAME_KERNEL_START_IDENTITY_AND_EXCLUSIVE_GUARD":"NEW_KERNEL");
        q.put("helperPID",""+android.os.Process.myPid());q.put("helperStartTicks",""+ticks(android.os.Process.myPid()));q.put("guardDev",""+guard.st_dev);q.put("guardIno",""+guard.st_ino);q.put("guardUID",""+guard.st_uid);q.put("guardMode","600");q.put("guardLinks","1");q.put("guardBytes","0");q.put("acquireStartedNs",""+started);q.put("planSHA256",planSHA);q.put("helperSHA256",p.getString("helperSourceSHA256"));
        FileDescriptor fd=Os.open(guardPath,OsConstants.O_RDWR|OsConstants.O_NOFOLLOW,0);
        try(FileOutputStream stream=new FileOutputStream(fd)){
            FileLock lock=null;while(SystemClock.elapsedRealtimeNanos()<started+ACQUIRE&&lock==null){try{lock=stream.getChannel().tryLock();}catch(OverlappingFileLockException ignored){}if(lock==null)Thread.sleep(1);}
            need(lock!=null,"LOCK100MS");try(FileLock held=lock){
                long acquired=SystemClock.elapsedRealtimeNanos();need(acquired<started+ACQUIRE,"LOCK100MS");q.put("acquiredNs",""+acquired);same(guard,Os.fstat(fd));same(guard,Os.lstat(guardPath));absent(b);
                // Independent app_process contender must collide on this exact inode.
                long collisionStart=SystemClock.elapsedRealtimeNanos();String[] c=collision(helperPath,guardPath);long collisionEnd=SystemClock.elapsedRealtimeNanos();
                q.put("collisionPID",c[0]);q.put("collisionStartTicks",c[1]);q.put("collisionStartedNs",""+collisionStart);q.put("collisionFinishedNs",""+collisionEnd);q.put("collisionExit","3");
                StructStat originalIndex=Os.lstat(path(INDEX)),originalAJ=Os.lstat(path(journal));
                long first=SystemClock.elapsedRealtimeNanos();byte[] index=readPath(path(INDEX),8*1024*1024,true),aj=readPath(path(journal),32*1024*1024,true);same(guard,Os.lstat(guardPath));absent(b);
                byte[] again=readPath(path(INDEX),8*1024*1024,true),againAJ=readPath(path(journal),32*1024*1024,true);long second=SystemClock.elapsedRealtimeNanos();
                need(second<first+FRESH&&Arrays.equals(index,again)&&Arrays.equals(aj,againAJ)&&held.isValid(),"DOUBLE_READ250MS");need(sha(index).equals(p.getString("registrySHA256"))&&sha(aj).equals(p.getString("journalSHA256")),"EXTERNAL_ORIGINAL_HASH");
                same(originalIndex,Os.lstat(path(INDEX)));same(originalAJ,Os.lstat(path(journal)));
                q.put("firstReadNs",""+first);q.put("secondReadNs",""+second);q.put("registrySHAFirst",sha(index));q.put("registrySHASecond",sha(again));q.put("journalSHAFirst",sha(aj));q.put("journalSHASecond",sha(againAJ));
                q.put("uidProcessCountBefore","0");q.put("uidProcessCountAfter","0");q.put("oldPIDPresentBefore","0");q.put("oldPIDPresentAfter","0");q.put("lockValidBefore","1");q.put("lockValidAfter","1");q.put("preparedSHA256",ZERO);q.put("commitStartedNs","0");q.put("commitFinishedNs","0");
                if(p.getString("disposition").equals("RECOVER_UNUSED")){
                    need(Arrays.equals(aj,MAGIC),"RECOVERY_ONLY_EXACT_UNUSED");recoveryTarget(index,gen,nonce,originalAJ);long commitStart=SystemClock.elapsedRealtimeNanos();Map<String,Object> prepared=new TreeMap<>();
                    prepared.put("format","aeris-g3-native-recovery-prepared");prepared.put("version",1);prepared.put("candidateSHA256",b.getString("candidateSHA256"));prepared.put("generation",gen);prepared.put("planSHA256",planSHA);prepared.put("oldRegistrySHA256",sha(index));prepared.put("oldRegistryHead",head(index));prepared.put("authorityRestorable",false);prepared.put("nonce",nonce);prepared.put("helperPID",android.os.Process.myPid());prepared.put("guardDev",guard.st_dev);prepared.put("guardIno",guard.st_ino);prepared.put("acquiredNs",acquired);prepared.put("secondReadNs",second);prepared.put("commitStartedNs",commitStart);
                    byte[] proof=bytes(json(prepared));need(proof.length<=4096,"PROOF4096");String name="product-input-lifecycle17/request-"+nonce+".json";byte[] reserve=row(index,"REQUEST_RESERVE",nonce+"\tRECOVER\t0"),withReserve=plus(index,reserve);
                    byte[] receipt=row(withReserve,"REQUEST_RECEIPT",head(withReserve)+"\t"+nonce+"\t"+name+"\t"+proof.length+"\t"+sha(proof)),withReceipt=plus(withReserve,receipt);
                    byte[] close=row(withReceipt,"CLOSE",gen+"\t0\t"+MAGIC.length+"\t"+ZERO+"\tUNUSED\t"+sha(MAGIC)+"\t"+sha(proof));
                    capacity(proof.length+reserve.length+receipt.length+close.length+32768);need(SystemClock.elapsedRealtimeNanos()<Math.min(acquired+LEASE,commitStart+COMMIT),"COMMIT_ADMISSION200MS");
                    write(INDEX,reserve,true);write(name,proof,false);write(INDEX,receipt,true);write(INDEX,close,true);
                    need(Arrays.equals(readPath(path(INDEX),8*1024*1024,true),plus(withReceipt,close))&&Arrays.equals(readPath(path(journal),MAGIC.length,true),MAGIC),"COMMITTED_READBACK");
                    long end=SystemClock.elapsedRealtimeNanos();need(end<Math.min(acquired+LEASE,commitStart+COMMIT)&&held.isValid(),"COMMIT200MS");q.put("preparedSHA256",sha(proof));q.put("commitStartedNs",""+commitStart);q.put("commitFinishedNs",""+end);
                }else need(p.getString("disposition").equals("PRESERVE_OPEN"),"DISPOSITION");
                same(guard,Os.lstat(guardPath));absent(b);need(held.isValid(),"LOCK_LOST");
            }
            // Measure actual unlock completion after FileLock.close(), never intent.
            long released=SystemClock.elapsedRealtimeNanos();need(released<Long.parseLong(q.get("acquiredNs"))+LEASE,"LOCK_LEASE2S");q.put("releasedNs",""+released);
        }finally{if(fd.valid())Os.close(fd);}
        System.out.print(record("AERIS_G3_NATIVE_FENCE_V1",q));
    }
    public static void main(String[] a){try{
        if(a.length==4&&a[0].equals("IDENTITY"))identity(a[1],a[2],Integer.parseInt(a[3]));
        else if(a.length==4&&a[0].equals("FENCE"))fence(a[1],a[2],a[3]);
        else if(a.length==2&&a[0].equals("CONTEND")){
            try(FileOutputStream out=new FileOutputStream(Os.open(a[1],OsConstants.O_RDWR|OsConstants.O_NOFOLLOW,0))){
                try(FileLock lock=out.getChannel().tryLock()){if(lock!=null)throw new IOException("G3_NATIVE_UNEXPECTED_ACQUIRED");}
                System.out.print(android.os.Process.myPid()+" "+ticks(android.os.Process.myPid())+"\n");System.exit(3);
            }
        }else throw new IOException("G3_NATIVE_ARGS");
    }catch(Throwable e){System.err.println(e.getMessage());System.exit(2);}}
}
