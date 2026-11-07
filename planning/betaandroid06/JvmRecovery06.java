import java.io.*;
import java.nio.*;
import java.nio.channels.*;
import java.nio.file.*;
import java.util.*;
import java.util.concurrent.TimeUnit;

/** Host test adapter. Its results never attest Android. */
public final class JvmRecovery06 {
    static final class FS implements RecoveryCore06.FS {
        final Path root; final String boot; final long uid; final String fault;
        FS(Path r,String b,String f)throws Exception{root=r;boot=b;fault=f;uid=10126; /* Synthetic fixture UID, not host/Android attestation. */}
        Path path(String n)throws Exception{Path p=root.resolve(n);RecoveryCore06.need(p.toFile().getCanonicalFile().toPath().equals(p.toAbsolutePath()),"JVM_NO_ALIAS");return p;}
        public RecoveryCore06.Fact fact(String n)throws Exception{
            Map<String,Object> a=Files.readAttributes(path(n),"unix:dev,ino,nlink,uid,mode,size",LinkOption.NOFOLLOW_LINKS);
            return new RecoveryCore06.Fact(num(a,"dev"),num(a,"ino"),num(a,"nlink"),uid,num(a,"mode"),num(a,"size"),num(a,"size"));
        }
        long num(Map<String,Object>a,String k){return((Number)a.get(k)).longValue();}
        public byte[] read(String n,int max)throws Exception{
            RecoveryCore06.Fact f=fact(n);RecoveryCore06.need(f.regular()&&f.links==1&&f.size<=max,"JVM_BOUNDED_READ");byte[] raw=Files.readAllBytes(path(n));RecoveryCore06.need(raw.length==f.size&&f.identity(fact(n)),"JVM_READ_CHANGED");return raw;
        }
        public RecoveryCore06.Handle lock()throws Exception{FileChannel c=FileChannel.open(path(RecoveryCore06.GUARD),StandardOpenOption.WRITE,LinkOption.NOFOLLOW_LINKS);return new RecoveryCore06.Handle(c,c);}
        public void exclusive(String n,byte[] bytes)throws Exception{try(FileChannel f=FileChannel.open(path(n),StandardOpenOption.WRITE,StandardOpenOption.CREATE_NEW,LinkOption.NOFOLLOW_LINKS)){ByteBuffer b=ByteBuffer.wrap(bytes);while(b.hasRemaining())RecoveryCore06.need(f.write(b)>0,"JVM_WRITE");f.force(true);}Files.setPosixFilePermissions(path(n),java.nio.file.attribute.PosixFilePermissions.fromString("rw-------"));}
        public void append(byte[] bytes)throws Exception{
            try(FileChannel f=FileChannel.open(path(RecoveryCore06.INDEX),StandardOpenOption.WRITE,StandardOpenOption.APPEND,LinkOption.NOFOLLOW_LINKS)){
                ByteBuffer b=ByteBuffer.wrap(fault.equals("torn-close")?Arrays.copyOf(bytes,31):bytes);while(b.hasRemaining())RecoveryCore06.need(f.write(b)>0,"JVM_APPEND");f.force(true);
            }
            if(fault.equals("torn-close"))throw new IOException("INJECTED_TORN_CLOSE");
        }
        public void sync(String n)throws Exception{try(FileChannel f=FileChannel.open(path(n),StandardOpenOption.READ,LinkOption.NOFOLLOW_LINKS)){f.force(true);}}
        public void mkdirProof()throws Exception{Path p=path("recovery06");if(!Files.exists(p,LinkOption.NOFOLLOW_LINKS)){Files.createDirectory(p);sync("");}RecoveryCore06.need(Files.isDirectory(p,LinkOption.NOFOLLOW_LINKS)&&p.toFile().list().length==0,"JVM_PROOF_DIRECTORY");}
        public void capacity(int reserve)throws Exception{if(fault.equals("quota"))throw new IOException("INJECTED_QUOTA");RecoveryCore06.need(reserve<65536,"JVM_RESERVE");}
        public boolean proofExists()throws Exception{return Files.exists(path(RecoveryCore06.PROOF),LinkOption.NOFOLLOW_LINKS);}
        public String boot(){return boot;}public long uid(){return uid;}public long pid(){return ProcessHandle.current().pid();}public long startTicks(){return 1;}
    }
    public static void main(String[] a)throws Exception{
        RecoveryCore06.need(a.length>=3,"JVM_ARGS");Path root=Paths.get(a[1]);String boot=a[2];
        if(a[0].equals("contend")){
            long start=System.nanoTime();try(FileChannel c=FileChannel.open(root.resolve(RecoveryCore06.GUARD),StandardOpenOption.WRITE,LinkOption.NOFOLLOW_LINKS)){
                boolean busy=false;while(System.nanoTime()-start<RecoveryCore06.ACQUIRE){try(FileLock l=c.tryLock()){if(l!=null){System.out.print("ACQUIRED\n");return;}}busy=true;Thread.sleep(1);}RecoveryCore06.need(busy,"JVM_COLLISION");System.out.print("COLLISION\n");System.exit(3);
            }return;
        }
        RecoveryCore06.need(a[0].equals("recover")&&a.length==5,"JVM_MODE");String fault=a[4];FS fs=new FS(root,boot,fault);
        RecoveryCore06.Contender child=(deadline)->{
            long started=System.nanoTime();Process p=new ProcessBuilder(System.getProperty("java.home")+"/bin/java","-cp",System.getProperty("java.class.path"),"JvmRecovery06","contend",root.toString(),boot).start();
            if(!p.waitFor(Math.max(1,(deadline-System.nanoTime())/1_000_000),TimeUnit.MILLISECONDS)){p.destroyForcibly();p.waitFor();throw new IOException("JVM_CHILD_DEADLINE");}
            String out=read(p.getInputStream()),err=read(p.getErrorStream());RecoveryCore06.need(out.equals("COLLISION\n")&&err.isEmpty(),"JVM_ORIGINAL_COLLISION_OUTPUT");Map<String,String> m=new HashMap<>();m.put("startedNs",""+started);m.put("finishedNs",""+System.nanoTime());m.put("pid",""+p.pid());m.put("exit",""+p.exitValue());return m;
        };
        final long[] injected={0};java.util.function.LongSupplier clock=()->System.nanoTime()+injected[0];
        RecoveryCore06.Fault f=(stage)->{
            if(fault.equals("stale")&&stage.equals("after-first-read"))injected[0]=RecoveryCore06.FRESH;
            if(fault.equals("backwards")&&stage.equals("after-first-read"))injected[0]=-RecoveryCore06.FRESH;
            if(fault.equals("slow-prepare")&&stage.equals("after-proof-dir-sync"))injected[0]=RecoveryCore06.COMMIT;
            if(fault.equals("late-commit")&&stage.equals("after-close-file-sync"))injected[0]=RecoveryCore06.COMMIT;
            if(fault.equals("replaced-lock")&&stage.equals("after-first-read")){Files.move(root.resolve(RecoveryCore06.GUARD),root.resolve("old.lock"));Files.createFile(root.resolve(RecoveryCore06.GUARD));}
            if(fault.equals(stage))throw new IOException("INJECTED_"+stage);
        };
        Map<String,String> result=RecoveryCore06.recover(fs,Files.readAllBytes(Paths.get(a[3])),child,clock,f);System.out.print(RecoveryCore06.encode("JVM_MOCK_RESULT_NOT_ANDROID",result));
    }
    static String read(InputStream in)throws Exception{byte[] b=new byte[4097];int at=0,n;while((n=in.read(b,at,b.length-at))>0){at+=n;RecoveryCore06.need(at<b.length,"JVM_CHILD_OUTPUT_BOUND");}return new String(b,0,at,java.nio.charset.StandardCharsets.US_ASCII);}
}
