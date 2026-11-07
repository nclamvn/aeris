#!/usr/bin/env python3
"""Materialize only the isolated Registry17 genesis variant from the held source."""
import argparse
import hashlib
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
NAME = 'JournalRegistry17.java'
PREIMAGE = ROOT/'native/nativejournal17/src/vn/rtr/aeris/mission'/NAME
PREIMAGE_SHA256 = 'e7fcbbd5de6fba57e87be538baac5e5ee765184ceb1e19e45d328dff8e92923f'

METHODS = r'''
 private static final String FRESH_INIT="FRESH_INIT",GUARD_DIRECTORY="product-input-lifecycle17";
 private static String freshAuthorization(String sha)throws IOException{hash(sha);if(ZERO.equals(sha))throw bad("FRESH_AUTHORIZATION_ZERO");return sha;}

 /** Sole allowed roots at genesis are the held guard and, on replay, the final index. */
 private void freshFootprint(boolean published)throws IOException{
  File[] entries=list(files);
  if(entries.length!=(published?2:1))throw bad("FRESH_PRIVATE_FOOTPRINT");
  boolean seenGuard=false,seenRegistry=false;
  for(File p:entries){
   if(p.getName().equals(GUARD_DIRECTORY)){directory(p);seenGuard=true;}
   else if(published&&p.equals(dir)){directory(p);seenRegistry=true;}
   else throw bad("FRESH_PRIVATE_FOOTPRINT");
  }
  if(!seenGuard||published!=seenRegistry)throw bad("FRESH_PRIVATE_FOOTPRINT");
  File guardDir=child(GUARD_DIRECTORY),lock=child(GUARD_DIRECTORY+"/guard.lock");
  File[] guards=list(guardDir);
  if(guards.length!=1||!guards[0].equals(lock))throw bad("FRESH_GUARD_FOOTPRINT");
  regular(lock);if(lock.length()!=0)throw bad("FRESH_GUARD_BYTES");
 }

 private State pristineFresh(String authorization)throws IOException{
  freshFootprint(true);
  State s=state(true);
  if(s.sequence!=1||!s.enrolled||!authorization.equals(s.freshAuthorization)
    ||s.enrollmentFields!=null||s.pending!=null||requestPending(s)
    ||s.rg!=0||s.cg!=0||s.rr!=0||s.cr!=0||s.ra!=0||s.ca!=0||s.rq!=0||s.cq!=0
    ||!s.members.isEmpty()||!s.batches.isEmpty()||!s.requests.isEmpty())
   throw bad("FRESH_BASELINE_MISMATCH_OR_ADVANCED");
  physical(s,true,false);
  return s;
 }

 /** Host authorization is a supplied digest, never inferred from an empty or old registry. */
 public Snapshot initializeFresh(String authorizationSHA256)throws IOException{
  writable();
  String authorization=freshAuthorization(authorizationSHA256);
  if(index.exists()){
   State prior=pristineFresh(authorization);
   try{
    // A complete published file can outlive a missing acknowledgement. Re-establish
    // both durability barriers before returning; never append a second genesis row.
    try(FileOutputStream out=boundary.append(index)){out.getFD().sync();}
    sync.directory(dir);sync.directory(files);
    State after=pristineFresh(authorization);
    if(!prior.indexFact.same(after.indexFact)||!prior.head.equals(after.head))
     throw bad("FRESH_REPLAY_IDENTITY");
    return new Snapshot(after,false);
   }catch(IOException error){poisoned=error;cache=null;throw error;}
  }

  freshFootprint(false);
  boundary.capacity(files,3L*ROW_MAX);
  String prefix=rowPrefix(1,ZERO,FRESH_INIT,fields(authorization));
  byte[] row=(prefix+"\t"+digest(prefix.getBytes(StandardCharsets.US_ASCII))+"\n").getBytes(StandardCharsets.US_ASCII);
  if(row.length>ROW_MAX)throw bad("FRESH_ROW4K");
  try{
   fault.at("registry-fresh-before-mkdir");
   if(!dir.mkdir())throw bad("DIRECTORY_EXCLUSIVE");
   sync.directory(files);
   fault.at("registry-fresh-after-mkdir-sync");
   File staged=child(DIRECTORY+"/highwater.fresh-pending");
   JournalGuard17.Fact stagedFact;
   try(FileOutputStream out=boundary.exclusive(staged)){
    stagedFact=boundary.fact(staged);
    out.write(MAGIC);
    fault.at("registry-fresh-after-magic-write");
    out.write(row);
    fault.at("registry-fresh-before-filesync");
    out.getFD().sync();
    fault.at("registry-fresh-after-filesync");
   }
   File[] pendingFiles=list(dir);
   if(pendingFiles.length!=1||!pendingFiles[0].equals(staged)
     ||!stagedFact.same(boundary.fact(staged))||staged.length()!=MAGIC.length+row.length
     ||!Arrays.equals(boundary.readRange(staged,0,MAGIC.length,MAGIC.length),MAGIC)
     ||!Arrays.equals(boundary.readRange(staged,MAGIC.length,row.length,ROW_MAX),row)
     ||index.exists()||!staged.renameTo(index)||!stagedFact.same(boundary.fact(index)))
    throw bad("FRESH_EXACT_PUBLICATION");
   fault.at("registry-fresh-after-publish");
   sync.directory(dir);
   sync.directory(files);
   fault.at("registry-fresh-after-dirsync");
   State committed=pristineFresh(authorization);
   if(!stagedFact.same(committed.indexFact))throw bad("FRESH_COMMITTED_IDENTITY");
   return new Snapshot(committed,false);
  }catch(IOException error){poisoned=error;cache=null;throw error;}
 }
'''


def materialize():
    original = PREIMAGE.read_bytes()
    if hashlib.sha256(original).hexdigest() != PREIMAGE_SHA256:
        raise ValueError('REGISTRY17_EXACT_LEGACY_PREIMAGE_REQUIRED')
    source = original.decode('utf-8')

    def replace(before, after):
        nonlocal source
        if source.count(before) != 1:
            raise ValueError('REGISTRY17_FRESH_EXACT_PATCH_CONTEXT')
        source = source.replace(before, after, 1)

    replace('boolean enrolled,initialRequestUnbound;',
            'boolean enrolled,initialRequestUnbound;String freshAuthorization;')
    replace(' private String append(State s,String type,List<String> f)throws IOException{',
            r''' private static String rowPrefix(long sequence,String previous,String type,List<String> f){
  String payload=String.join("\t",f);
  return sequence+"\t"+previous+"\t"+type+"\t"+Base64.getEncoder().encodeToString(payload.getBytes(StandardCharsets.US_ASCII));
 }
 private String append(State s,String type,List<String> f)throws IOException{''')
    replace(r'writable();String payload=String.join("\t",f);String prefix=(s.sequence+1)+"\t"+s.head+"\t"+type+"\t"+Base64.getEncoder().encodeToString(payload.getBytes(StandardCharsets.US_ASCII));',
            'writable();String prefix=rowPrefix(s.sequence+1,s.head,type,f);')
    replace('   if(type.equals("ENROLL_BEGIN")){',
            r'''   if(type.equals(FRESH_INIT)){
    if(s.sequence!=0||!ZERO.equals(s.head)||s.enrolled||s.pending!=null||f.size()!=1)throw bad("FRESH_INIT_ORDER_OR_FIELDS");
    s.freshAuthorization=freshAuthorization(f.get(0));
    s.enrolled=true;
   }
   else if(type.equals("ENROLL_BEGIN")){''')
    replace(' public Snapshot inspect(String expectedHostHead,boolean allowPending)throws IOException{',
            METHODS+' public Snapshot inspect(String expectedHostHead,boolean allowPending)throws IOException{')
    return source.encode('utf-8')


def main():
    parser = argparse.ArgumentParser(allow_abbrev=False)
    parser.add_argument('--output', required=True, type=Path)
    output = parser.parse_args().output.absolute()
    if (output.name != NAME or output.parent == HERE or not output.is_relative_to(HERE)
            or '..' in output.parts or not output.parent.is_dir()
            or any(p.is_symlink() for p in (output,*output.parents))):
        parser.error('output must be a new JournalRegistry17.java in an owned staging subdirectory')
    data = materialize()
    with output.open('xb') as stream:
        stream.write(data)
    print(hashlib.sha256(data).hexdigest())


if __name__ == '__main__':
    main()
