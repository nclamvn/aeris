/** Receive-only inherited FD guard for the finite Node companion.
 * Python verifies source/epoch, read-only/nonblocking flags and shared flock
 * descriptions before spawning. Node preserves those descriptors, compares
 * stat integers as BigInt and denies productive ingress on EOF/data/error.
 * This module neither flocks nor grants registry, budget or flight authority.
 */
import fs from 'node:fs';
import path from 'node:path';

export const NODE_FENCE_ENV = 'AERIS_NODE_FENCE_V1';
const need = (value, code) => { if (!value) throw Error('NODE_FENCE_' + code); };
const keys = (value, wanted) => value && typeof value === 'object' && !Array.isArray(value) &&
  Object.keys(value).sort().join(',') === [...wanted].sort().join(',');
const decimal = value => {
  need(typeof value === 'string' && /^(0|[1-9][0-9]*)$/.test(value), 'EXACT_DECIMAL_STAT');
  return BigInt(value);
};
const integer = value => Number.isSafeInteger(value) && value >= 3 && value <= 0x7fffffff;
const statNames = ['dev','ino','mode','nlink','size','blocks','mtimeNs','ctimeNs'];
const typeMask = 0o170000n, regular = 0o100000n, fifo = 0o010000n;

function statMatches(actual, expected) {
  // Darwin libuv exposes some kernel pipe inode bits as signed int64 while
  // Python stat returns unsigned ino_t. Compare the exact uint64 bit pattern.
  return statNames.every(name => (name==='ino'?BigInt.asUintN(64,actual[name]):actual[name]) === decimal(expected[name]));
}
function pathNoLinks(value) {
  need(typeof value === 'string' && value.startsWith('/') && value === path.resolve(value) &&
    !/[\x00-\x1f]/.test(value), 'EXACT_ABSOLUTE_LOCK_PATH');
  let current = '/';
  for (const part of value.split('/').filter(Boolean)) {
    current = path.join(current, part);
    need(!fs.lstatSync(current, {bigint:true}).isSymbolicLink(), 'LOCK_PATH_SYMLINK');
  }
  return fs.lstatSync(value, {bigint:true});
}
function pipeMatches(fd, expected) {
  need(keys(expected, ['dev','ino','type']), 'PIPE_IDENTITY_SCHEMA');
  const s = fs.fstatSync(fd, {bigint:true});
  need((s.mode & typeMask) === fifo && decimal(expected.type) === fifo &&
    s.dev === decimal(expected.dev) && BigInt.asUintN(64,s.ino) === decimal(expected.ino), 'PIPE_IDENTITY');
}

class InheritedNodeFence {
  #data; #pid; #revoked = null; #closed = false;
  constructor(data) {
    need(keys(data, ['version','supervisorPID','lockFDs','locks','readFD','readIdentity','writeIdentity']), 'SCHEMA');
    need(data.version === 1 && Number.isSafeInteger(data.supervisorPID) &&
      data.supervisorPID > 1 && data.supervisorPID <= 0x7fffffff, 'VERSION_OR_PID');
    need(Array.isArray(data.locks) && [2,4,6].includes(data.locks.length), 'LOCK_SET');
    need(Array.isArray(data.lockFDs) && data.lockFDs.length === data.locks.length &&
      data.lockFDs.every(integer) && integer(data.readFD) &&
      new Set([...data.lockFDs,data.readFD]).size === data.locks.length + 1, 'SAFE_DISTINCT_FDS');
    for (const lock of data.locks) {
      need(keys(lock, ['path',...statNames]), 'LOCK_SCHEMA');
      statNames.forEach(name => decimal(lock[name]));
      need((decimal(lock.mode) & typeMask) === regular && lock.nlink === '1' &&
        lock.size === '0' && lock.blocks === '0', 'ZERO_SINGLE_REGULAR_LOCK');
    }
    need(new Set(data.locks.map(({dev, ino}) => `${dev}:${ino}`)).size === data.locks.length,
      'DISTINCT_LOCK_INODES');
    need(keys(data.writeIdentity, ['dev','ino','type']), 'WRITE_IDENTITY_SCHEMA');
    Object.values(data.writeIdentity).forEach(decimal);
    need(decimal(data.writeIdentity.type) === fifo, 'WRITE_PIPE_TYPE');
    this.#data = structuredClone(data);
    this.#pid = process.pid;
    this.checkDrain();
  }
  checkDrain() {
    need(!this.#closed && process.pid === this.#pid, 'CLOSED_OR_FOREIGN_PROCESS');
    const d = this.#data;
    pipeMatches(d.readFD,d.readIdentity);
    d.lockFDs.forEach((fd,index) => {
      const expected = d.locks[index], actual = fs.fstatSync(fd,{bigint:true});
      need(actual.isFile() && statMatches(actual,expected), 'LOCK_FD_STAT');
      need(statMatches(pathNoLinks(expected.path),expected), 'LOCK_PATH_STAT');
    });
    return {descriptorIdentitiesVerified:true,exclusiveLocksCheckedInNode:false,
      readOnlyNonblockingFlagsVerifiedInNode:false,sourceParentFlagProofRequired:true,
      drainAuthorityGranted:false};
  }
  checkIngress() {
    need(this.#revoked === null,'INGRESS_PERMANENTLY_REVOKED');
    try {
      this.checkDrain();
      const b = Buffer.alloc(1);
      let n;
      try { n = fs.readSync(this.#data.readFD,b,0,1,null); }
      catch (e) {
        if (e.code === 'EAGAIN' || e.code === 'EWOULDBLOCK')
          return {supervisorPipeAlive:true,actorAuthorityGranted:false};
        throw e;
      }
      throw Error(n === 0 ? 'NODE_FENCE_SUPERVISOR_EOF' : 'NODE_FENCE_UNEXPECTED_PIPE_BYTES');
    } catch (e) {
      this.#revoked = String(e.message ?? e);
      throw e;
    }
  }
  close() {
    if (this.#closed) return;
    need(process.pid === this.#pid,'CLOSE_FOREIGN_PROCESS');
    let first = null;
    // No unlock call. Other host writers retain the same locked descriptions.
    for (const fd of [this.#data.readFD,...this.#data.lockFDs.toReversed()]) {
      try { fs.closeSync(fd); } catch (e) { first ??= e; }
    }
    this.#closed = true;
    if (first) throw first;
  }
}

export function inheritedNodeFenceFromEnvironment(environment=process.env) {
  const raw = environment[NODE_FENCE_ENV];
  need(typeof raw === 'string' && Buffer.byteLength(raw) > 0 && Buffer.byteLength(raw) <= 4096,'ENV_REQUIRED_OR_OVERBOUND');
  const value = JSON.parse(raw);
  // Source parent emits canonical compact JSON. This also rejects duplicate
  // keys or lossy Number representations without trusting a status Boolean.
  need(JSON.stringify(value) === raw,'EXACT_SOURCE_JSON');
  return new InheritedNodeFence(value);
}

export function guardWriterRequests(writer,fence) {
  // Fixed held ProductWriterClient queue contract: both initial enqueue and
  // later Promise dispatch must observe the current pipe, not one old check.
  need(writer && typeof writer.write === 'function' && typeof writer.writeNow === 'function' &&
    fence && typeof fence.checkIngress === 'function','HELD_WRITER_METHODS');
  for (const name of ['write','writeNow']) {
    const original = writer[name].bind(writer);
    const dispatch=(...args)=>{
      fence.checkIngress();
      return original(...args);
    };
    // The held public write method is async; its validation errors must remain
    // rejected Promises. writeNow keeps its original synchronous throw route.
    const guarded=name==='write'?async(...args)=>dispatch(...args):dispatch;
    Object.defineProperty(writer,name,{configurable:false,writable:false,value:guarded});
  }
  return writer;
}
