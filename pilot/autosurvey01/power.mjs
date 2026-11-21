import {spawn} from 'node:child_process';
import {randomBytes} from 'node:crypto';
import {fileURLToPath} from 'node:url';

/** One owned process, one fresh nonce per read, unchanged 1000 ms deadline. */
export class NativePower {
  constructor({launch=spawn,now=()=>performance.now(),deadlineMs=1000,onEvidence=()=>{}}={}) {
    if(deadlineMs!==1000)throw Error('POWER_FIXED_DEADLINE');
    this.launch=launch;this.now=now;this.deadlineMs=deadlineMs;this.onEvidence=onEvidence;
    this.child=null;this.pending=null;this.sequence=0;this.nativeNs=null;this.buffer='';this.stderr='';this.error=null;this.closed=false;
  }
  fail(code,detail={}) {
    if(this.error)return;
    const p=this.pending;
    const data={code,pid:this.child?.pid??null,nonce:p?.nonce??null,
      elapsedMs:p?this.now()-p.at:null,stderr:this.stderr,...detail};
    this.error=Object.assign(Error('POWER_OBSERVATION_'+code),{diagnostic:data});
    if(p){clearTimeout(p.timer);this.pending=null;p.reject(this.error);}
    try{this.onEvidence('HOST_POWER_REJECTED',data);}catch{}
    this.child?.kill('SIGTERM');
  }
  start() {
    if(this.child)return;
    this.child=this.launch(fileURLToPath(new URL('./power-read',import.meta.url)),[],{stdio:['pipe','pipe','pipe']});
    const child=this.child;
    child.on('error',e=>this.fail('PROCESS_ERROR',{message:e.message,systemCode:e.code}));
    child.on('exit',(code,signal)=>{if(!this.closed)this.fail('PROCESS_EXIT',{exitCode:code,signal});});
    child.stderr.on('data',b=>{this.stderr=(this.stderr+b).slice(-2048);});
    child.stdout.on('data',b=>{
      if(this.error||this.closed)return;
      this.buffer+=b.toString();if(this.buffer.length>4096)return this.fail('RESPONSE_BOUND');
      let i;while((i=this.buffer.indexOf('\n'))>=0){const raw=this.buffer.slice(0,i);this.buffer=this.buffer.slice(i+1);
        const p=this.pending;try{
          const r=JSON.parse(raw),elapsedMs=p?this.now()-p.at:Infinity;
          if(!p||r.nonce!==p.nonce||r.pid!==child.pid||r.sequence!==this.sequence+1
             ||elapsedMs<0||elapsedMs>1000||!/^\d+$/.test(r.nativeNs)
             ||this.nativeNs!==null&&BigInt(r.nativeNs)<this.nativeNs)throw Error('IDENTITY_CLOCK_OR_DEADLINE');
          if(r.known!==true||typeof r.AC!=='boolean'||!Number.isInteger(r.batteryPercent)
             ||r.batteryPercent<0||r.batteryPercent>100)throw Error('UNKNOWN_OR_INVALID_SOURCE');
          this.sequence=r.sequence;this.nativeNs=BigInt(r.nativeNs);
          const evidence={...r,elapsedMs,deadlineMs:1000,source:'OWNED_IOKIT_NONCE_RESPONSE',nodeReceiveNs:String(process.hrtime.bigint())};
          this.onEvidence('HOST_POWER_OBSERVED',evidence);
          clearTimeout(p.timer);this.pending=null;p.resolve({AC:r.AC,batteryPercent:r.batteryPercent,observation:evidence});
        }catch(e){this.fail(e.message,{raw});return;}
      }
    });
  }
  read() {
    if(this.closed||this.error)return Promise.reject(this.error??Error('POWER_READER_CLOSED'));
    if(this.pending)return Promise.reject(Error('POWER_READ_ALREADY_PENDING_NO_RETRY'));
    this.start();
    return new Promise((resolve,reject)=>{
      const nonce=randomBytes(16).toString('hex');
      this.pending={nonce,at:this.now(),resolve,reject};
      this.pending.timer=setTimeout(()=>this.fail('DEADLINE',{deadlineMs:1000}),1000);
      this.child.stdin.write(nonce+'\n',e=>{if(e)this.fail('REQUEST_WRITE',{message:e.message});});
    });
  }
  async close() {
    if(this.closed)return;this.closed=true;
    if(this.pending){clearTimeout(this.pending.timer);this.pending.reject(Error('POWER_READER_CLOSED'));this.pending=null;}
    const child=this.child;if(!child||child.exitCode!=null||child.signalCode!=null)return;
    await new Promise((resolve,reject)=>{
      const timer=setTimeout(()=>{child.kill('SIGTERM');reject(Error('POWER_READER_CLOSE_DEADLINE'));},1000);
      child.once('exit',(code,signal)=>{clearTimeout(timer);if(code!==0||signal)reject(Error('POWER_READER_CLOSE_NOT_ZERO'));else resolve();});
      child.stdin.end();
    });
  }
}
