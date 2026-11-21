import {scene,clearLocal,audio} from '/ui.mjs';
import * as T from '/vendor/three.module.js';

const $=id=>document.getElementById(id);
const section=(parent,html)=>{const node=document.createElement('div');node.className='auto-section';node.innerHTML=html;parent.append(node);return node;};
const planPanel=section(document.querySelector('.mission-pane'),`
 <h2>AUTO · khảo sát / corridor</h2>
 <p class="small">Mẫu nhỏ tại Home SITL · địa hình phẳng giả định · từng phiên tối đa 120 s model.</p>
 <label for="auto-kind">Nhiệm vụ demo</label><select id="auto-kind"><option value="polygon">Khảo sát vùng nhỏ</option><option value="corridor">Corridor tuyến ngắn</option></select>
 <button id="auto-plan" class="primary">Tạo phương án AUTO demo</button>
 <button id="auto-use-kml">Dùng KML đã nhập và tham số bên trên</button>
 <p id="auto-plan-status" class="small">Chưa chọn phương án AUTO.</p>
 <button id="auto-upload" disabled>Upload và đối chiếu readback</button>
 <p id="auto-upload-status" role="status">Chỉ upload khi disarmed và preflight đạt.</p>`);
// Place the AUTO entry before the offline editor while retaining the original editor.
document.querySelector('.mission-pane .pane-heading').after(planPanel);
const flightPanel=section(document.querySelector('.fly-pane'),`
 <h2>AUTO đã đối chiếu</h2><p id="auto-progress" role="status">Chưa có mission readback.</p>
 <button id="auto-run" class="primary" disabled>Bắt đầu AUTO đã duyệt</button>
 <button id="auto-flight" class="primary" disabled>Cất cánh và bay AUTO đã duyệt</button>
 <p class="small">Upload lúc disarmed, cất cánh 5 m từ Preflight, rồi bắt đầu AUTO. RTL cuối tuyến trả về và hạ cánh.</p>
 <h2>Camera / gimbal ảo</h2><canvas id="payload-world" width="320" height="180" aria-label="Khung hình camera ảo từ cảnh 3D"></canvas>
 <p id="payload-live-status" class="small">RGB dựng 3D · chờ pose SITL mới · ảnh thực 0</p>
 <button id="payload-grant" disabled>Nhận quyền payload ảo</button>
 <div class="form-grid"><label>Pitch · độ<input id="gimbal-pitch" type="number" min="-90" max="0" step="5" value="-90"></label><label>Yaw · độ<input id="gimbal-yaw" type="number" min="-180" max="180" step="5" value="0"></label></div>
 <div class="inline"><button id="gimbal-apply" disabled>Đặt góc gimbal</button><button id="payload-capture" disabled>Chụp khung hình ảo</button></div>
 <button id="payload-revoke" disabled>Nhả quyền payload</button><p id="payload-status" role="status">Chưa có quyền payload.</p>`);
const reviewPanel=section(document.querySelector('.review-pane'),`
 <h2>Hồ sơ AUTO / camera ảo</h2><p class="small">Kết quả mission, lệnh gimbal và capture được đọc riêng với tính toàn vẹn raw.</p>
 <button id="auto-review">Đọc review AUTO vừa chạy</button><pre id="auto-report">Chưa có hồ sơ mới.</pre>`);
const approvedLaunch=document.createElement('button');approvedLaunch.id='approved-launch';approvedLaunch.className='primary';
approvedLaunch.textContent='Upload, cất cánh và bay AUTO đã duyệt';approvedLaunch.disabled=true;
$('takeoff').before(approvedLaunch);

let bootstrap=null,state=null,mission=null,grant=null,busy=false,loading=false,viewCamera=null,renderer=null,renderAt=0,physicsReceivedAt=0;
const setMessage=text=>{$('message').textContent=text;};
const readable=value=>JSON.stringify(value,(key,item)=>key==='pixels'?'[RGB bytes retained in original capture]':item,2);
const audioStatus=document.createElement('p');audioStatus.id='audio-measure';audioStatus.className='small';
document.querySelector('.camera-tools')?.append(audioStatus);
if(!audioStatus.isConnected)$('audio').parentElement.append(audioStatus);
let analyser=null,audioSamples=null;
setInterval(()=>{
 if(audio.context&&!analyser){analyser=audio.context.createAnalyser();analyser.fftSize=1024;
  const silent=audio.context.createGain();silent.gain.value=0;audio.master.connect(analyser);analyser.connect(silent).connect(audio.context.destination);
  audioSamples=new Float32Array(analyser.fftSize);
 }
 let rms=0;if(analyser){analyser.getFloatTimeDomainData(audioSamples);rms=Math.sqrt(audioSamples.reduce((s,v)=>s+v*v,0)/audioSamples.length);}
 const value={source:'WEB_AUDIO_GRAPH_NOT_MICROPHONE',run:state?.run??null,frame:state?.physics?.frame??null,
  enabled:audio.enabled,context:audio.context?.state??'NOT_CREATED',rms,actualHeraAcoustics:false};
 audioStatus.dataset.qa=JSON.stringify(value);
 audioStatus.textContent=audio.enabled?`Âm tổng hợp · ${value.context} · RMS ${rms.toFixed(4)}`:'Âm tổng hợp đang tắt';
},250);
async function get(route){const r=await fetch('/api/'+route,{cache:'no-store'}),d=await r.json();if(!r.ok)throw Error(d.error);return d;}
async function post(route,body){const r=await fetch('/api/auto/'+route,{method:'POST',headers:{'content-type':'application/json','x-aeris-token':bootstrap.token},body:JSON.stringify(body)}),d=await r.json();if(!r.ok)throw Error(d.error);return d;}
function identity(){if(!state?.owned||!state.controllerActive)throw Error('Cần phiên SITL hiện tại do cockpit này mở.');return{session:state.session,boot:state.boot};}
async function run(operation){if(busy)return;busy=true;paint();try{await operation();}catch(e){setMessage('AUTO/payload chưa hoàn tất: '+e.message);}finally{busy=false;await poll();}}
const inputFromEditor=()=>({kind:$('auto-kind').value,kml:$('kml').value,featureId:$('feature').value,
 options:{altitudeAglM:Number($('plan-alt').value),speedMS:Number($('plan-speed').value),frontOverlapPct:Number($('front-overlap').value),sideOverlapPct:Number($('side-overlap').value),headingDeg:Number($('heading').value),corridorWidthM:Number($('corridor-width').value),datumAcknowledged:$('flat-ack').checked}});
async function plan(input){
 const d=await post('plan',{input,expectedHead:state?.workspace?.head??''});mission=d.mission;
 const record=d.workspace.plan;
 $('kml').value=record.kml;
 const choice=document.createElement('option');choice.value=record.plan.featureId;choice.textContent=record.plan.feature.name??record.plan.featureId;
 $('feature').replaceChildren(choice);
 for(const [key,id] of [['altitudeAglM','plan-alt'],['speedMS','plan-speed'],['frontOverlapPct','front-overlap'],['sideOverlapPct','side-overlap'],['headingDeg','heading'],['corridorWidthM','corridor-width']])$(id).value=record.plan.options[key];
 $('flat-ack').checked=record.plan.options.datumAcknowledged===true;
 $('auto-plan-status').textContent=`${mission.kind} · ${mission.items} mục MAVLink · ${mission.estimatedFlightSeconds.toFixed(1)} s dự toán · SHA ${mission.sha256.slice(0,12)}`;
 setMessage('Đã lưu phương án AUTO mới. Cần upload và readback trong phiên hiện tại.');
}
$('auto-plan').onclick=()=>run(()=>plan({kind:$('auto-kind').value}));
$('auto-use-kml').onclick=()=>run(()=>plan(inputFromEditor()));
$('auto-upload').onclick=()=>run(async()=>{if(!mission)throw Error('Tạo phương án trước.');await post('upload',{...identity(),input:mission.input,expectedSHA256:mission.sha256});setMessage('Upload/readback được đối chiếu. Tiếp tục Preflight → cất cánh.');});
$('auto-run').onclick=()=>run(async()=>{clearLocal();await post('auto',{...identity(),missionSHA256:mission.sha256});setMessage('AUTO đã được quan sát trên ArduPilot. Theo dõi tuyến và giữ LAND sẵn sàng.');});
$('auto-flight').onclick=()=>run(async()=>{clearLocal();await post('auto-flight',{...identity(),missionSHA256:mission.sha256});setMessage('Đã quan sát cất cánh, LOITER và AUTO từ một lần duyệt. Theo dõi NAV và RTL/hạ cánh.');});
approvedLaunch.onclick=()=>run(async()=>{
 clearLocal();document.querySelector('[data-tab="fly"]').click();
 await post('upload-fly',{...identity(),input:mission.input,expectedSHA256:mission.sha256});
 setMessage('Đã đối chiếu readback, cất cánh, LOITER và AUTO. Theo dõi NAV và RTL/hạ cánh.');
});
$('payload-grant').onclick=()=>run(async()=>{const d=await post('payload-grant',{...identity(),challenge:state.challenge});grant=d.grant;setMessage('Đã nhận quyền payload ảo cho phiên hiện tại.');});
$('payload-revoke').onclick=()=>run(async()=>{await post('payload-revoke',identity());grant=null;});
$('gimbal-apply').onclick=()=>run(async()=>{await post('gimbal',{...identity(),grant,challenge:state.challenge,pitchDeg:Number($('gimbal-pitch').value),yawDeg:Number($('gimbal-yaw').value)});});
$('payload-capture').onclick=()=>run(async()=>{
 const result=await post('capture',{...identity(),grant,challenge:state.challenge});
 $('payload-status').textContent='Đã lưu capture ảo gắn pose/clock. Ảnh camera thật 0.';
 $('auto-report').textContent=readable(result);
});
$('auto-review').onclick=()=>run(async()=>{
 const current=await get('state');
 $('auto-report').textContent=readable({run:current.run,auto:current.auto,review:current.review,actualImages:0});
});
function paint(){
 const active=state?.owned&&state.controllerActive, auto=state?.auto, v=state?.vehicle;
 const ready=v?.preflight?.length&&v.preflight.every(c=>c.pass);
 approvedLaunch.disabled=busy||!active||!mission||v?.armed!==false||!ready||state?.physics?.ground!==true||auto?.state!=='NOT_UPLOADED';
 $('auto-plan').disabled=$('auto-use-kml').disabled=busy||!!state?.controllerActive;
 $('auto-upload').disabled=busy||!active||!mission||v?.armed!==false||!ready;
 $('auto-run').disabled=busy||!active||!mission||auto?.missionSHA256!==mission.sha256||!auto?.readbackMatches||v?.armed!==true||v?.mode!=='LOITER';
 $('auto-flight').disabled=busy||!active||!mission||auto?.missionSHA256!==mission.sha256||!auto?.readbackMatches||v?.armed!==false||!ready||!!state?.physics?.ground===false;
 $('auto-upload-status').textContent=auto?.readbackMatches?'Readback khớp · '+auto.missionSHA256.slice(0,12):'Chưa có readback được đối chiếu trong phiên này.';
 $('auto-progress').textContent=auto?`${auto.state??'Đã chọn'} · mục ${v?.mission?.current??'—'} · ${auto.reachedNavigationSeq?.length??0}/${auto.requiredNavigationSeq?.length??0} NAV đã quan sát`:'Chưa có mission readback.';
 const payload=auto?.payload;
 if(!active||!payload?.grantActive)grant=null;
 $('payload-grant').disabled=busy||!active||!!grant;
 for(const id of ['gimbal-apply','payload-capture','payload-revoke'])$(id).disabled=busy||!active||!grant;
 if(!grant)$('payload-status').textContent='Chưa có quyền payload · '+(payload?.reason??'nhận riêng theo phiên');
 else $('payload-status').textContent=`Quyền payload ảo · ${payload?.captures??0} capture · ảnh thực 0`;
}
async function poll(){if(loading)return;loading=true;try{
 const next=await get('state');if(state?.session!==next.session||state?.boot!==next.boot)grant=null;
 if(next.owned&&!next.pendingStart&&$('message').textContent.startsWith('Kết quả mở phiên chưa rõ.'))setMessage('Đã xác nhận đúng phiên SITL sở hữu; không có yêu cầu mở lại.');
 if(next.physics&&next.physics.frame!==state?.physics?.frame)physicsReceivedAt=performance.now();state=next;paint();
 }catch(e){grant=null;setMessage('Không đọc được trạng thái AUTO: '+e.message);}finally{loading=false;}}
window.addEventListener('blur',()=>{if(grant){grant=null;post('payload-revoke',identity()).catch(()=>{});}});
document.addEventListener('visibilitychange',()=>{if(document.hidden&&grant){grant=null;post('payload-revoke',identity()).catch(()=>{});}});
new MutationObserver(()=>{if(document.body.dataset.pane!=='fly'&&grant){grant=null;post('payload-revoke',identity()).catch(()=>{});}}).observe(document.body,{attributes:true,attributeFilter:['data-pane']});

function drawPayload(now){
 requestAnimationFrame(drawPayload);
 if(now-renderAt<150||document.hidden||!renderer||!scene.ready)return;renderAt=now;
 const p=state?.physics;
 if(!p||!state?.controllerActive||!Number.isFinite(p.serverAgeMs?.high)
     ||p.serverAgeMs.high<0||p.serverAgeMs.high+now-physicsReceivedAt>500){
  $('payload-live-status').textContent='RGB dựng 3D · pose đã cũ hoặc phiên đã đóng · ảnh thực 0';
  renderer.clear();return;
 }
 $('payload-live-status').textContent='RGB dựng 3D · pose SITL mới · ảnh thực 0';
 const g=state.auto?.payload?.gimbal??{pitchDeg:-90,yawDeg:0};
 const pitch=(g.pitchDeg??-90)*Math.PI/180;
 const forward=new T.Vector3(0,0,-1).applyQuaternion(scene.root.quaternion);
 const yaw=Math.atan2(forward.x,-forward.z)+(g.yawDeg??0)*Math.PI/180;
 viewCamera.position.set(p.position[1],-p.position[2]+.05,-p.position[0]);
 const direction=new T.Vector3(Math.sin(yaw)*Math.cos(pitch),Math.sin(pitch),-Math.cos(yaw)*Math.cos(pitch));
 viewCamera.up.set(-Math.sin(yaw)*Math.sin(pitch),Math.cos(pitch),Math.cos(yaw)*Math.sin(pitch));
 viewCamera.lookAt(viewCamera.position.clone().add(direction));
 const visible=scene.root.visible;scene.root.visible=false;
 try{renderer.render(scene.scene,viewCamera);}finally{scene.root.visible=visible;}
}
try{
 bootstrap=await get('bootstrap');mission=await get('auto/plan');
 if(mission)$('auto-plan-status').textContent=`${mission.kind} · ${mission.items} mục · SHA ${mission.sha256.slice(0,12)}`;
 viewCamera=new T.PerspectiveCamera(55,320/180,.03,1200);
 renderer=new T.WebGLRenderer({canvas:$('payload-world'),antialias:true});renderer.setSize(320,180,false);
 renderer.outputColorSpace=T.SRGBColorSpace;renderer.toneMapping=T.ACESFilmicToneMapping;
 await poll();setInterval(poll,150);requestAnimationFrame(drawPayload);
}catch(e){setMessage('Chưa khởi tạo được AUTO cockpit: '+e.message);}
