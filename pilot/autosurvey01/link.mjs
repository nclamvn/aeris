import {randomUUID, createHash} from 'node:crypto';
import {TrainingLink} from '../simtrain53/link.mjs';
import {SitlLink} from '../../services/sitl.mjs';
import {readbackEqual} from '../../app/core/compiler.mjs';
import {sha,stable} from '../mapping51/common.mjs';
import {createMission, validateMission} from './mission.mjs';
import {attestOriginal} from './attest.mjs';

const PAYLOAD_LIFETIME_MS=15000, MAX_CAPTURES=128;

export class AutoLink extends TrainingLink {
  constructor(out,run) {
    super(out,run);
    this.autoMission=null;
    this.autoPhase='NOT_UPLOADED';
    this.autoStarted=false;
    this.payloadGrant=null;
    this.payloadReason='NO_GRANT';
    this.gimbalPose={pitchDeg:-90,yawDeg:0};
    this.virtualCaptures=[];
    this.payloadHead='';
    this._terminalRecorded=false;
  }

  async attestAsync(){await attestOriginal(this);}

  // The unchanged parent calls this synchronously. Consume only a freshly
  // completed async proof, rather than blocking MAVLink's event loop again.
  attest(){
    if(!this._attestPermit||performance.now()-this.attestedAt>1000)
      throw Error('FRESH_ASYNC_ATTESTATION_REQUIRED');
    this._attestPermit=false;
  }

  async connect(){await this.attestAsync();return super.connect();}
  async prepare(){await this.attestAsync();return super.prepare();}

  preflight(){
    const checks=super.preflight();
    checks.push({id:'control-heartbeat',pass:this.transport==='connected'&&!this.ambiguous
      &&!!this.samples[0]&&this.clock()-this.samples[0].at>=0&&this.clock()-this.samples[0].at<=1500,
      detail:'Điều khiển: heartbeat ≤1,5 s; giữ nguyên guard native'});
    return checks;
  }

  compileRequest(request) {
    if (request?.format==='aeris-autosurvey01-request') {
      if (!this.autoMission || request.sha256!==this.autoMission.sha256)
        throw Error('AUTO_COMPILE_SELECTED_MISSION');
      return validateMission(this.autoMission);
    }
    return super.compileRequest(request);
  }

  async uploadAuto(mission) {
    const compiled=validateMission(mission);
    const source=mission.planningRecord;
    const regenerated=await createMission({kind:mission.kind,kml:source.kml,
      featureId:source.plan.featureId,options:source.plan.options,camera:source.plan.camera});
    if (stable(regenerated)!==stable(mission)) throw Error('AUTO_SOURCE_TO_WIRE_REGENERATION');
    this.checkControl();
    if (this.samples[0].fields.base_mode&128) throw Error('AUTO_UPLOAD_DISARMED_ONLY');
    if (this.autoMission || this.autoPhase!=='NOT_UPLOADED') throw Error('AUTO_UPLOAD_ONE_ATTEMPT');
    this.autoMission=structuredClone(mission);
    this.autoPhase='UPLOADING';
    this.record('AUTO_MISSION_SOURCE',{sha256:mission.sha256,kind:mission.kind,
      sourcePlanSHA256:mission.planningRecord.plan.sha256,compiled,
      mission:structuredClone(mission)},true);
    try {
      const result=await this.upload({format:'aeris-autosurvey01-request',sha256:mission.sha256});
      if (this.mission.state!=='verified' || !readbackEqual(compiled.items,this.mission.readback))
        throw Error('AUTO_EXACT_READBACK_REQUIRED');
      this.autoPhase='READBACK_VERIFIED';
      this.record('AUTO_MISSION_READBACK_VERIFIED',{missionSHA256:mission.sha256,
        count:compiled.items.length,readback:this.mission.readback,notExecution:true},true);
      return result;
    } catch(error) {
      this.autoPhase='UPLOAD_FAILED_NO_RETRY';
      this.revokePayload(error.message);
      throw error;
    }
  }

  async beginAuto(missionSHA) {
    this.checkControl();
    if (!this.autoMission || this.autoMission.sha256!==missionSHA || this.autoStarted
        || this.autoPhase!=='READBACK_VERIFIED' || this.mission.state!=='verified'
        || !readbackEqual(validateMission(this.autoMission).items,this.mission.readback))
      throw Error('AUTO_SELECTED_READBACK_AND_ONE_EXPLICIT_START');
    if (!(this.samples[0].fields.base_mode&128) || this.samples[0].fields.custom_mode!==5)
      throw Error('AUTO_ARMED_LOITER_AFTER_TAKEOFF_REQUIRED');
    this.requireConfiguration('auto');
    this.requireHome('auto');
    // Revoking manual input releases the real RC override before AUTO.
    this.authority.revoke('EXPLICIT_AUTO_MODE');
    this.autoStarted=true;
    this.autoPhase='AUTO_REQUESTED';
    this.record('AUTO_EXPLICIT_START',{missionSHA256:missionSHA,notExecution:true},true);
    try {
      const result=await SitlLink.prototype.command.call(this,'auto');
      this.autoPhase='AUTO_OBSERVED';
      this.record('AUTO_MODE_OBSERVED',{missionSHA256:missionSHA,mode:this.snapshot().mode},true);
      return result;
    } catch(error) {
      this.autoPhase='AUTO_OUTCOME_UNCONFIRMED';
      this.revokePayload(error.message);
      throw error;
    }
  }

  async takeoffAuto(missionSHA){
    const physics=this.checkControl();
    if(this._autoLaunchRequested||!this.autoMission||this.autoMission.sha256!==missionSHA
       ||this.autoPhase!=='READBACK_VERIFIED'||this.mission.state!=='verified'
       ||!readbackEqual(validateMission(this.autoMission).items,this.mission.readback))
      throw Error('AUTO_TAKEOFF_SELECTED_READBACK_ONE_APPROVAL');
    if(!physics.ground||this.samples[0].fields.base_mode&128)throw Error('AUTO_TAKEOFF_DISARMED_GROUND');
    const remainingModelSeconds=(144000-(physics.frame+1))/1200;
    const requiredModelSeconds=this.autoMission.estimatedFlightSeconds+17;
    if(remainingModelSeconds<requiredModelSeconds)throw Error('AUTO_COMPLETE_FLIGHT_TIME_BUDGET');
    this._autoLaunchRequested=true;
    this.record('AUTO_TAKEOFF_APPROVED',{missionSHA256:missionSHA,remainingModelSeconds,
      requiredModelSeconds,oneExplicitApproval:true,noCommandRetry:true},true);
    await this.prepare();
    return this.beginAuto(missionSHA);
  }

  receive(message) {
    super.receive(message);
    if (!this.autoMission || message.system!==42 || message.component!==1) return;
    if (this.ambiguous || this.transport==='disconnected') this.revokePayload('TRANSPORT_OR_BOOT');
    if (message.id===46 && this.autoStarted) {
      const item=this.autoMission.compiled.items[message.fields.seq];
      if (item?.command===16 && item.seq>0 && this._payloadLive()) {
        try {this._captureVirtual('OBSERVED_NAV_ITEM_REACHED');}
        catch(error){this.revokePayload(error.message);}
      }
    }
  }

  _payloadLive() {
    if (!this.payloadGrant) return false;
    if (this.payloadGrant.session!==this.sessionId || this.payloadGrant.boot!==this.boot
        || this.clock()<this.payloadGrant.created || this.clock()>this.payloadGrant.expires) {
      this.revokePayload('PAYLOAD_GRANT_EXPIRED_OR_IDENTITY_CHANGED');
      return false;
    }
    return true;
  }

  grantPayload(challenge) {
    this.checkControl();
    if (!this.authority.valid(challenge)) throw Error('PAYLOAD_CHALLENGE_200MS');
    const now=this.clock();
    this.payloadGrant={id:randomUUID(),session:this.sessionId,boot:this.boot,created:now,
      expires:now+PAYLOAD_LIFETIME_MS};
    this.payloadReason='EXPLICIT_VIRTUAL_PAYLOAD_GRANT';
    this.record('VIRTUAL_PAYLOAD_GRANTED',{...this.payloadGrant,virtualOnly:true,actualImages:0},true);
    return {grant:this.payloadGrant.id,expiresInMs:PAYLOAD_LIFETIME_MS,virtualOnly:true};
  }

  revokePayload(reason) {
    const had=!!this.payloadGrant;
    this.payloadGrant=null;
    this.payloadReason=reason;
    if (had&&!this.closed) this.record('VIRTUAL_PAYLOAD_REVOKED',{reason},true);
    return {revoked:true};
  }

  _payloadCommand(request) {
    this.checkControl();
    if (!request || !this._payloadLive() || request.session!==this.sessionId
        || request.boot!==this.boot || request.grant!==this.payloadGrant.id
        || !this.authority.valid(request.challenge)) {
      this.revokePayload('PAYLOAD_IDENTITY_LEASE_OR_FRESHNESS');
      throw Error('VIRTUAL_PAYLOAD_GRANT_REQUIRED');
    }
  }

  gimbal(request) {
    this._payloadCommand(request);
    const {pitchDeg,yawDeg}=request;
    if (!Number.isFinite(pitchDeg)||pitchDeg < -90||pitchDeg>20
        ||!Number.isFinite(yawDeg)||yawDeg < -180||yawDeg>180) throw Error('VIRTUAL_GIMBAL_RANGE');
    this.gimbalPose={pitchDeg,yawDeg};
    this.record('VIRTUAL_GIMBAL_POSE',{...this.gimbalPose,virtualOnly:true,
      session:this.sessionId,boot:this.boot},true);
    return {gimbal:{...this.gimbalPose},virtualOnly:true};
  }

  capture(request) {
    this._payloadCommand(request);
    return this._captureVirtual('EXPLICIT_VIRTUAL_CAPTURE');
  }

  _captureVirtual(reason) {
    const physics=this.checkControl();
    if (!this._payloadLive() || this.virtualCaptures.length>=MAX_CAPTURES)
      throw Error('VIRTUAL_CAPTURE_GRANT_OR_QUOTA');
    const width=32,height=24,pixels=Buffer.alloc(width*height*3);
    const north=physics.position[0],east=physics.position[1],heightM=-physics.position[2];
    for(let y=0;y<height;y++) for(let x=0;x<width;x++) {
      const offset=(y*width+x)*3;
      const stripe=Math.sin((x+east)*.6+this.gimbalPose.yawDeg/30)
        *Math.cos((y+north)*.4+this.gimbalPose.pitchDeg/45);
      pixels[offset]=Math.round(90+stripe*25);
      pixels[offset+1]=Math.round(105+stripe*30+Math.min(20,heightM));
      pixels[offset+2]=Math.round(76+stripe*20);
    }
    const row={index:this.virtualCaptures.length+1,previous:this.payloadHead,
      kind:'VIRTUAL_RGB_SAMPLE',source:'GENERATED_REFERENCE_PLANE_NOT_CAMERA_PHOTOGRAPH',
      virtualOnly:true,actualImages:0,reason,run:this.run,session:this.sessionId,boot:this.boot,
      missionSHA256:this.autoMission?.sha256??null,hostMonotonicNs:process.hrtime.bigint().toString(),
      utc:new Date().toISOString(),physicsFrame:physics.frame,positionNED:[...physics.position],
      quaternion:[...physics.quaternion],gimbal:{...this.gimbalPose},
      image:{width,height,encoding:'RGB8_BASE64',pixels:pixels.toString('base64'),
        sha256:createHash('sha256').update(pixels).digest('hex')}};
    const result={...row,sha256:sha(row)};
    this.record('VIRTUAL_IMAGE_GENERATED',result,true);
    this.virtualCaptures.push(result);
    this.payloadHead=result.sha256;
    return structuredClone(result);
  }

  autoStatus() {
    const required=this.autoMission?.compiled.items.filter(i=>i.seq>0&&i.command===16).map(i=>i.seq)??[];
    const reached=this.execution.reached.filter(i=>required.includes(i));
    const grantActive=this._payloadLive();
    return {missionSHA256:this.autoMission?.sha256??null,kind:this.autoMission?.kind??null,
      state:this.autoPhase,expectedItems:this.autoMission?.compiled.items.length??0,
      readbackMatches:this.mission.state==='verified',requiredNavigationSeq:required,
      reachedNavigationSeq:[...reached],allSurveyNavigationReached:required.length>0&&required.every(i=>reached.includes(i)),
      execution:structuredClone(this.execution),simulationOnly:true,actualImages:0,
      payload:{grantActive,expiresInMs:grantActive?Math.max(0,this.payloadGrant.expires-this.clock()):0,
        reason:this.payloadReason,gimbal:{...this.gimbalPose},captures:this.virtualCaptures.length,
        head:this.payloadHead,latest:this.virtualCaptures.at(-1)??null}};
  }

  async finishAutoLanding() {
    const physics=this.checkControl(), vehicle=this.snapshot();
    const status=this.autoStatus();
    if(status.missionSHA256&&!this.autoStarted&&physics.ground&&vehicle.armed===false){
      this.autoPhase='ABORTED_BEFORE_AUTO';
      this.revokePayload('EXPLICIT_GROUND_ABORT_BEFORE_AUTO');
      this.record('AUTO_ABORTED_BEFORE_START',{missionSHA256:status.missionSHA256,
        physics,observed:vehicle,notLandingAcceptance:true},true);
      return{ground:true,armed:false,allSurveyNavigationReached:false,abortedBeforeAuto:true};
    }
    const autoTerminal=vehicle.mode==='AUTO'&&this.autoStarted&&status.allSurveyNavigationReached
      &&this.execution.reached.includes(this.autoMission.compiled.items.length-1);
    if (!status.missionSHA256
        || !physics.ground || vehicle.armed!==false
        || !(['LAND','RTL'].includes(vehicle.mode)||autoTerminal))
      throw Error('AUTO_GROUND_DISARM_REQUIRED');
    this.autoPhase=this.autoStarted&&status.allSurveyNavigationReached
      ?'NAVIGATION_AND_LANDING_OBSERVED':'PARTIAL_GROUND_OBSERVED';
    this.revokePayload('AUTO_LANDING_AND_REVIEW');
    if (!this._terminalRecorded) {
      this.record('LAND_GROUND_DISARM_OBSERVED',{physics,observed:vehicle,
        origin:'AUTO_RTL_OBSERVED_READ_ONLY'},true);
      this.record('AUTO_TERMINAL_OBSERVED',{...this.autoStatus(),ground:true,armed:false},true);
      this._terminalRecorded=true;
    }
    return {ground:true,armed:false,allSurveyNavigationReached:status.allSurveyNavigationReached};
  }

  async closeTraining() {
    this.revokePayload('SESSION_CLOSED');
    return super.closeTraining();
  }
}
