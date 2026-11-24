/** Observation-only lifecycle seam. No transport, timers, commands or authority. */
const HASH=/^[a-f0-9]{64}$/;
const equal=(a,b)=>JSON.stringify(a)===JSON.stringify(b);
function scope(value){
 if(!value||typeof value.run!=='string'||!value.run||typeof value.session!=='string'||!value.session
    ||typeof value.boot!=='string'||!value.boot||!HASH.test(value.missionSHA256))throw Error('BETA_TERMINAL_SCOPE');
 return Object.freeze({run:value.run,session:value.session,boot:value.boot,missionSHA256:value.missionSHA256});
}
export class ManagedTerminal {
 constructor({clock,close,record,observeCurrent}){
  if([clock,close,record,observeCurrent].some(f=>typeof f!=='function'))throw Error('BETA_TERMINAL_PROVIDERS');
  Object.assign(this,{clock,close,record,observeCurrent});this.bound=null;this.phase='IDLE';this.last=-1;this.attempts=0;
 }
 now(){const n=this.clock();if(!Number.isFinite(n)||n<0||n<this.last)throw Error('BETA_TERMINAL_CLOCK');this.last=n;return n;}
 checkAuto(identity){
  const next=scope(identity);
  if(this.phase!=='IDLE'&&(this.phase!=='OBSERVING'||!equal(this.bound,next)))throw Error('BETA_TERMINAL_ALREADY_BOUND');
  return next;
 }
 arm(identity){const next=this.checkAuto(identity);this.bound=next;this.now();this.phase='OBSERVING';}
 retire(reason){if(this.phase==='CLOSING')throw Error('BETA_TERMINAL_CLOSE_PENDING');this.phase='RETIRED';this.reason=reason;}
 eligible(q,now){
  if(!q||!equal(scope(q.identity),this.bound)||q.busy||q.fault||q.manualObligation||q.authorityUncertain)return false;
  const c=q.completion;
  if(!c||c.complete!==true||c.autoObserved!==true||c.groundDisarmed!==true||c.nearHome!==true
     ||c.expectedTerminalRTL!==true||c.modeInterruption||!Array.isArray(c.missingNavigation)
     ||c.missingNavigation.length!==0)return false;
  for(const id of ['0','33','245']){
   const at=q.samples?.[id];if(!Number.isFinite(at)||now-at<0||now-at>250)return false;
  }
  return q.rxProof?.durable===true&&HASH.test(q.rxProof.sha256);
 }
 async observe(q){
  if(this.phase!=='OBSERVING')return{attempted:false,phase:this.phase};
  const now=this.now();
  if(!equal(scope(q.identity),this.bound)){this.retire('IDENTITY_CHANGED');return{attempted:false,phase:this.phase};}
  if(!this.eligible(q,now))return{attempted:false,phase:this.phase};
  const originalSamples={...q.samples};
  this.phase='CLOSING';this.attempts++;
  try{
   await this.record({identity:this.bound,observedHostMs:now,originalSampleHostMs:{...originalSamples},
    originalRX:{...q.rxProof},completion:structuredClone(q.completion),noFlightCommand:true,authorityRestorable:false});
   // Re-read identity, authority, completion and RX after the durable barrier.
   // A new observation does not excuse the original intent aging beyond250ms.
   const after=this.now();for(const id of ['0','33','245'])if(after-originalSamples[id]>250)throw Error('BETA_TERMINAL_STALE_AFTER_COMMIT');
   if(!this.eligible(this.observeCurrent(),after))throw Error('BETA_TERMINAL_CHANGED_DURING_COMMIT');
   const result=await this.close();this.phase='CLOSED';return{attempted:true,phase:this.phase,result};
  }catch(error){this.phase='FAILED';this.reason=error.message;throw error;}
 }
 snapshot(){return{phase:this.phase,attempts:this.attempts,bound:this.bound,reason:this.reason??null,authorityRestorable:false};}
}
