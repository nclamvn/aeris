import java.io.*;
import java.nio.charset.StandardCharsets;
import java.nio.channels.*;
import java.security.MessageDigest;
import java.util.*;
import java.util.function.LongSupplier;

/** Finite recovery of one externally anchored, unused G110 journal. */
final class RecoveryCore06 {
    static final String GEN="bdee3859dfc841aaaa1e5e92e918e06d", ZERO=repeat('0',64);
    static final byte[] AJ="AERIS_INPUT_JOURNAL_V2\n".getBytes(StandardCharsets.US_ASCII);
    static final String INDEX="product-input-registry17/highwater.aj17", JOURNAL="product-input01/"+GEN+".aj02";
    static final String GUARD="product-input-lifecycle17/guard.lock", PROOF="recovery06/"+GEN+".record";
    static final long ACQUIRE=100_000_000L, COMMIT=200_000_000L, FRESH=250_000_000L, HOLD=2_000_000_000L;
    static final Set<String> KEYS=new TreeSet<>(Arrays.asList("attempt","candidate","apk","nativeSource","tar","table","registrySHA","registryHead","generation","producerBoot","producerPID","producerEpoch","producerKey","snapshot","genesisAuthorization","genesisHead","privateUID","helperSHA"));
    static final class Fact {
        final long dev,ino,links,uid,mode,size,allocated;
        Fact(long d,long i,long l,long u,long m,long s,long a){dev=d;ino=i;links=l;uid=u;mode=m;size=s;allocated=a;}
        boolean identity(Fact x){return dev==x.dev&&ino==x.ino&&links==x.links&&uid==x.uid&&mode==x.mode;}
        boolean regular(){return (mode&0170000)==0100000;}
        boolean directory(){return (mode&0170000)==0040000;}
    }
    static final class Handle implements AutoCloseable {
        final FileChannel channel; final Closeable close;
        Handle(FileChannel c,Closeable x){channel=c;close=x;}
        public void close()throws IOException{close.close();}
    }
    interface FS {
        Fact fact(String relative)throws Exception;
        byte[] read(String relative,int max)throws Exception;
        Handle lock()throws Exception;
        void exclusive(String relative,byte[] bytes)throws Exception;
        void append(byte[] bytes)throws Exception;
        void sync(String directory)throws Exception;
        void mkdirProof()throws Exception;
        void capacity(int reserve)throws Exception;
        boolean proofExists()throws Exception;
        String boot(); long uid(); long pid(); long startTicks();
    }
    interface Fault {void at(String stage)throws Exception;}
    interface Contender {Map<String,String> challenge(long deadline)throws Exception;}
    static final class Clock {
        final LongSupplier source;long last=-1;
        Clock(LongSupplier s){source=s;}
        long read()throws IOException{long n=source.getAsLong();need(n>=0&&n>=last,"MONOTONIC_CLOCK");last=n;return n;}
    }
    static void need(boolean value,String reason)throws IOException{if(!value)throw new IOException("RECOVERY06_"+reason);}
    static String repeat(char c,int n){char[] b=new char[n];Arrays.fill(b,c);return new String(b);}
    static String sha(byte[] b)throws Exception{byte[] h=MessageDigest.getInstance("SHA-256").digest(b);StringBuilder s=new StringBuilder();for(byte x:h)s.append(String.format(Locale.ROOT,"%02x",x&255));return s.toString();}
    static byte[] bytes(String x){return x.getBytes(StandardCharsets.US_ASCII);}
    static long num(String s)throws Exception{need(s!=null&&s.matches("0|[1-9][0-9]{0,18}"),"INTEGER");return Long.parseLong(s);}
    static String hash(String s)throws Exception{need(s!=null&&s.matches("[a-f0-9]{64}"),"HASH");return s;}
    static Map<String,String> plan(byte[] raw)throws Exception{
        String text=new String(raw,StandardCharsets.US_ASCII);need(Arrays.equals(bytes(text),raw)&&raw.length<=8192&&text.startsWith("AERIS_RECOVERY06_PLAN_V1\n")&&text.endsWith("\n"),"PLAN_FRAME");
        TreeMap<String,String> m=new TreeMap<>();String[] lines=text.split("\n",-1);
        for(int i=1;i<lines.length-1;i++){String[] f=lines[i].split("\t",-1);need(f.length==2&&m.put(f[0],f[1])==null,"PLAN_FIELDS");}
        need(m.keySet().equals(KEYS)&&m.get("generation").equals(GEN)&&m.get("attempt").matches("[a-f0-9]{32}")&&m.get("producerEpoch").matches("[a-f0-9]{32}"),"PLAN_SCOPE");
        for(String k:Arrays.asList("candidate","apk","nativeSource","tar","table","registrySHA","registryHead","producerKey","snapshot","genesisAuthorization","genesisHead","helperSHA"))hash(m.get(k));
        need(m.get("producerBoot").matches("[a-f0-9]{8}(-[a-f0-9]{4}){3}-[a-f0-9]{12}")&&num(m.get("producerPID"))>0&&num(m.get("privateUID"))>=10000&&num(m.get("privateUID"))<=19999,"PRODUCER_IDENTITY");
        need(text.equals(encode("AERIS_RECOVERY06_PLAN_V1",m)),"PLAN_CANONICAL");return m;
    }
    static String encode(String magic,Map<String,String> map){StringBuilder b=new StringBuilder(magic+"\n");for(Map.Entry<String,String> e:new TreeMap<>(map).entrySet())b.append(e.getKey()).append('\t').append(e.getValue()).append('\n');return b.toString();}
    static byte[] closeRow(byte[] original,Map<String,String> p,String proofSHA)throws Exception{
        String text=new String(original,StandardCharsets.US_ASCII);need(text.startsWith("AERIS_JOURNAL_REGISTRY17_V1\n")&&text.endsWith("\n")&&sha(original).equals(p.get("registrySHA")),"ORIGINAL_REGISTRY_SHA");
        String[] lines=text.split("\n",-1);need(lines.length==5,"EXACT_THREE_ORIGINAL_ROWS");String prior=ZERO;String[] kinds={"FRESH_INIT","GEN_BEGIN","GEN_COMMIT"};
        for(int i=1;i<=3;i++){
            String[] f=lines[i].split("\t",-1);need(f.length==5&&f[0].equals(""+i)&&f[1].equals(prior)&&f[2].equals(kinds[i-1]),"ORIGINAL_CHAIN");
            String prefix=String.join("\t",Arrays.copyOf(f,4));need(sha(bytes(prefix)).equals(f[4]),"ORIGINAL_ROW_SHA");byte[] payload=Base64.getDecoder().decode(f[3]);need(Base64.getEncoder().encodeToString(payload).equals(f[3]),"ORIGINAL_BASE64");String[] a=new String(payload,StandardCharsets.US_ASCII).split("\t",-1);
            if(i==1)need(a.length==1&&a[0].equals(p.get("genesisAuthorization"))&&f[4].equals(p.get("genesisHead")),"GENESIS_ANCESTRY");
            if(i==2)need(a.length==1&&a[0].equals(GEN),"GENERATION_BEGIN");
            if(i==3)need(a.length==6&&a[0].equals(prior)&&a[1].equals(GEN)&&a[2].equals(""+AJ.length)&&a[3].equals(ZERO)&&num(a[4])>=0&&num(a[5])>0,"GENERATION_COMMIT");prior=f[4];
        }
        need(prior.equals(p.get("registryHead")),"EXTERNAL_HEAD");hash(proofSHA);need(!proofSHA.equals(ZERO),"NONZERO_RECOVERY_PROOF");
        String payload=GEN+"\t0\t"+AJ.length+"\t"+ZERO+"\tUNUSED\t"+sha(AJ)+"\t"+proofSHA;
        String prefix="4\t"+prior+"\tCLOSE\t"+Base64.getEncoder().encodeToString(bytes(payload));return bytes(prefix+"\t"+sha(bytes(prefix))+"\n");
    }
    static void checkGuard(Fact f,Map<String,String> p)throws Exception{need(f.regular()&&f.links==1&&f.size==0&&(f.mode&0777)==0600&&f.uid==num(p.get("privateUID")),"EXISTING_GUARD");}
    static void checkOriginal(FS fs,Map<String,String> p,byte[] index)throws Exception{
        Fact aj=fs.fact(JOURNAL),in=fs.fact(INDEX);need(aj.regular()&&in.regular()&&aj.links==1&&in.links==1&&aj.uid==fs.uid()&&in.uid==fs.uid(),"ORIGINAL_IDENTITY");
        need(Arrays.equals(fs.read(JOURNAL,AJ.length),AJ)&&Arrays.equals(fs.read(INDEX,4096),index),"ORIGINALS_CHANGED");closeRow(index,p,repeat('a',64));
        String[] fields=new String(index,StandardCharsets.US_ASCII).split("\n")[3].split("\t");String[] a=new String(Base64.getDecoder().decode(fields[3]),StandardCharsets.US_ASCII).split("\t");need(aj.dev==num(a[4])&&aj.ino==num(a[5]),"COMMITTED_JOURNAL_INODE");
    }
    static void deadline(long now,long end,String why)throws Exception{need(now>=0&&now<end,why);}
    static Map<String,String> recover(FS fs,byte[] planBytes,Contender contender,LongSupplier now,Fault fault)throws Exception{
        Clock clock=new Clock(now);
        Map<String,String> p=plan(planBytes);need(fs.uid()==num(p.get("privateUID"))&&!fs.boot().equals(p.get("producerBoot"))&&fs.boot().matches("[a-f0-9]{8}(-[a-f0-9]{4}){3}-[a-f0-9]{12}"),"NEW_KERNEL_ACTUAL_UID");
        need(!fs.proofExists(),"EXISTING_RECOVERY_INSPECT_ONLY_NO_RETRY");Fact guard=fs.fact(GUARD);checkGuard(guard,p);long started=clock.read();
        try(Handle handle=fs.lock()){
            FileLock lock=null;
            while(clock.read()<started+ACQUIRE&&lock==null){try{lock=handle.channel.tryLock();}catch(OverlappingFileLockException busy){}if(lock==null)Thread.sleep(1);}
            need(lock!=null,"LOCK100MS");
            try(FileLock held=lock){
                long acquired=clock.read();deadline(acquired,started+ACQUIRE,"ACQUIRE_DEADLINE");long expires=acquired+HOLD;need(guard.identity(fs.fact(GUARD))&&held.isValid(),"LOCK_IDENTITY");
                Map<String,String> collision=contender.challenge(expires);deadline(clock.read(),expires,"LEASE_EXPIRED");
                need(collision.keySet().equals(new HashSet<>(Arrays.asList("startedNs","finishedNs","pid","exit")))&&collision.get("exit").equals("3")&&num(collision.get("pid"))!=fs.pid()&&num(collision.get("pid"))>0&&num(collision.get("startedNs"))>=acquired&&num(collision.get("finishedNs"))>=num(collision.get("startedNs")),"INDEPENDENT_LOCK_COLLISION");
                byte[] index=fs.read(INDEX,4096);long readAt=clock.read();checkOriginal(fs,p,index);Fact beforeAJ=fs.fact(JOURNAL),beforeIndex=fs.fact(INDEX);fault.at("after-first-read");checkOriginal(fs,p,index);
                deadline(clock.read(),readAt+FRESH,"DOUBLE_READ_FRESHNESS250MS");need(beforeAJ.identity(fs.fact(JOURNAL))&&beforeIndex.identity(fs.fact(INDEX))&&held.isValid()&&guard.identity(fs.fact(GUARD)),"FENCE_OR_ORIGINAL_REPLACED");
                TreeMap<String,String> proof=new TreeMap<>(p);proof.put("planSHA",sha(planBytes));proof.put("currentBoot",fs.boot());proof.put("recoveryPID",""+fs.pid());proof.put("recoveryStartTicks",""+fs.startTicks());proof.put("guardDev",""+guard.dev);proof.put("guardIno",""+guard.ino);proof.put("acquireStartedNs",""+started);proof.put("acquiredNs",""+acquired);proof.put("firstReadNs",""+readAt);proof.put("doubleReadFinishedNs",""+clock.read());proof.put("deathBasis","NEW_KERNEL_NOT_PID_ABSENCE");proof.put("disposition","UNUSED_EXTERNALLY_RECOVERED_NOT_SUCCESS");
                for(String k:collision.keySet())proof.put("collision"+Character.toUpperCase(k.charAt(0))+k.substring(1),collision.get(k));
                byte[] receipt=bytes(encode("AERIS_RECOVERY06_PREPARED_V1",proof)),row=closeRow(index,p,sha(receipt));need(receipt.length<=8192&&row.length<=4096,"PREPARED_AND_ROW_BOUND");fs.capacity(receipt.length+row.length+32768);long writing=clock.read();deadline(writing,expires,"LEASE_BEFORE_PREPARE");fs.mkdirProof();fault.at("before-proof");fs.exclusive(PROOF,receipt);fault.at("after-proof-file-sync");fs.sync("recovery06");fault.at("after-proof-dir-sync");
                checkOriginal(fs,p,index);need(Arrays.equals(fs.read(PROOF,8192),receipt)&&held.isValid()&&guard.identity(fs.fact(GUARD)),"FENCE_BEFORE_APPEND");deadline(clock.read(),Math.min(expires,writing+COMMIT),"COMMIT_ADMISSION200MS");fault.at("before-close-append");fs.append(row);fault.at("after-close-file-sync");fs.sync("product-input-registry17");fault.at("after-close-dir-sync");
                byte[] expected=new byte[index.length+row.length];System.arraycopy(index,0,expected,0,index.length);System.arraycopy(row,0,expected,index.length,row.length);need(Arrays.equals(fs.read(INDEX,8192),expected)&&Arrays.equals(fs.read(JOURNAL,AJ.length),AJ)&&held.isValid()&&guard.identity(fs.fact(GUARD)),"COMMITTED_READBACK");long end=clock.read();deadline(end,Math.min(expires,writing+COMMIT),"COMMIT_DEADLINE200MS");
                TreeMap<String,String> result=new TreeMap<>();result.put("proofSHA",sha(receipt));result.put("registrySHA",sha(expected));result.put("registryHead",new String(row,StandardCharsets.US_ASCII).trim().split("\t")[4]);result.put("commitStartedNs",""+writing);result.put("commitFinishedNs",""+end);result.put("status","UNUSED_RECOVERY_COMMITTED_NOT_FLIGHT");return result;
            }
        }
    }
    private RecoveryCore06(){}
}
