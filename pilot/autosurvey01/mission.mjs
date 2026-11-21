import {planMission} from '../aeris57/domain.mjs';
import {CAMERA, OPTIONS, sha, stable} from '../mapping51/common.mjs';
import {localFrame} from '../../app/core/survey.mjs';
import {compileQgc, makeQgcRequest} from '../../app/core/qgc.mjs';
import {SITL_WORLD} from '../../app/core/compiler.mjs';
import {assertMissionProfile} from '../../app/core/vehicle-profile.mjs';

export const DEMO_HOME = SITL_WORLD.home;
export const MAX_AUTO_FLIGHT_SECONDS = 55;
const frame = localFrame({lat:DEMO_HOME.lat,lon:DEMO_HOME.lon});

function coordinate(east, north) {
  const point = frame.reverse({x:east,y:north});
  return `${point.lon.toFixed(9)},${point.lat.toFixed(9)},0`;
}

export const DEMO_KML = Object.freeze({
  polygon: `<?xml version="1.0"?><kml xmlns="http://www.opengis.net/kml/2.2"><Document><Placemark><name>Demo AUTO polygon 12 × 10 m</name><Polygon><outerBoundaryIs><LinearRing><coordinates>${[[2,2],[14,2],[14,12],[2,12],[2,2]].map(p=>coordinate(...p)).join(' ')}</coordinates></LinearRing></outerBoundaryIs></Polygon></Placemark></Document></kml>`,
  corridor: `<?xml version="1.0"?><kml xmlns="http://www.opengis.net/kml/2.2"><Document><Placemark><name>Demo AUTO corridor 15 m</name><LineString><coordinates>${[[2,2],[17,2]].map(p=>coordinate(...p)).join(' ')}</coordinates></LineString></Placemark></Document></kml>`,
});

function simple(command, params, coordinateValue=null, altitude=0) {
  return {type:'SimpleItem', frame:coordinateValue?3:2, command, autoContinue:true,
    params:[...params, coordinateValue?.lat??0, coordinateValue?.lon??0, altitude]};
}

function distance(a,b) {
  const x=frame.forward({lat:a.lat,lon:a.lon}), y=frame.forward({lat:b.lat,lon:b.lon});
  return Math.hypot(x.x-y.x,x.y-y.y);
}

export async function createMission(input={}) {
  if (!input || !['polygon','corridor'].includes(input.kind)) throw Error('AUTO_DEMO_KIND');
  const options={...OPTIONS,altitudeAglM:10,speedMS:2,corridorWidthM:8,
    datumAcknowledged:true,...(input.options??{})};
  if (options.altitudeAglM!==10 || options.speedMS>4 || options.speedMS<2)
    throw Error('AUTO_DEMO_ORIGINAL_TIME_ENVELOPE');
  const kml=input.kml??DEMO_KML[input.kind];
  const planningRecord=await planMission({kml,featureId:input.featureId??'f-0001',
    options,camera:input.camera??CAMERA});
  const plan=planningRecord.plan;
  if (plan.feature.kind!==(input.kind==='polygon'?'Polygon':'LineString'))
    throw Error('AUTO_DEMO_GEOMETRY_KIND_MISMATCH');
  if (plan.legs.length>8) throw Error('AUTO_DEMO_LEG_BOUND');
  if (plan.metrics.minIntervalS+1e-9<plan.camera.minIntervalS)
    throw Error('AUTO_DEMO_CAMERA_CANNOT_KEEP_TRIGGER_INTERVAL');
  for (const leg of plan.legs) {
    for (const point of [leg.start,leg.end]) {
      const xy=frame.forward(point);
      if (Math.hypot(xy.x,xy.y)>30) throw Error('AUTO_DEMO_LOCAL_RADIUS_30M');
    }
  }
  let travel=0, previous=DEMO_HOME;
  for (const leg of plan.legs) {
    travel+=distance(previous,leg.start)+distance(leg.start,leg.end);
    previous=leg.end;
  }
  travel+=distance(previous,DEMO_HOME);
  const estimatedFlightSeconds=travel/options.speedMS+26+plan.legs.length*2;
  if (estimatedFlightSeconds>MAX_AUTO_FLIGHT_SECONDS)
    throw Error('AUTO_DEMO_TIME_BUDGET_NO_IMPLICIT_SCALING');

  // Both camera commands and NAV coordinates pass the existing QGC compiler.
  // The original locked profile ends in RTL. Autopilot performs the return/land.
  const items=[simple(22,[0,0,0,0],DEMO_HOME,options.altitudeAglM),
    simple(178,[1,options.speedMS,-1,0])];
  for (const leg of plan.legs) {
    items.push(simple(16,[0,0,0,0],leg.start,options.altitudeAglM),
      simple(206,[leg.lengthM/(leg.shots-1),0,1,0]),
      simple(16,[0,0,0,0],leg.end,options.altitudeAglM),
      simple(206,[0,0,0,0]));
  }
  items.push(simple(20,[0,0,0,0]));
  const rawPlan=JSON.stringify({fileType:'Plan',version:1,groundStation:'AERIS AUTO demo',
    mission:{version:2,firmwareType:3,vehicleType:2,cruiseSpeed:options.speedMS,
      hoverSpeed:options.speedMS,plannedHomePosition:[DEMO_HOME.lat,DEMO_HOME.lon,DEMO_HOME.amsl],items}});
  const request=makeQgcRequest(rawPlan), compiled=compileQgc(request);
  assertMissionProfile(compiled);
  const body={format:'aeris-autosurvey01-mission',version:1,kind:input.kind,
    planningRecord,compiled,estimatedFlightSeconds,routeDistanceM:travel,
    altitudeDatum:'RELATIVE_HOME_IN_SIMULATED_FLAT_WORLD',
    originalRuntimeMaximumModelSeconds:120,alignmentReserveSeconds:50,
    originalGuardProfile:true,simulationOnly:true,actualImages:0,
    uploaded:false,executionProven:false};
  return {...body,id:plan.sha256,sha256:sha(body)};
}

export function validateMission(mission) {
  if (!mission || mission.format!=='aeris-autosurvey01-mission' || mission.version!==1)
    throw Error('AUTO_MISSION_FORMAT');
  const {sha256,id,...body}=mission;
  if (sha(body)!==sha256 || id!==mission.planningRecord?.plan?.sha256)
    throw Error('AUTO_MISSION_HASH');
  const actual=compileQgc(mission.compiled.sourceRequest);
  assertMissionProfile(actual);
  if (stable(actual)!==stable(mission.compiled) || mission.simulationOnly!==true
      || mission.actualImages!==0 || mission.estimatedFlightSeconds>MAX_AUTO_FLIGHT_SECONDS)
    throw Error('AUTO_MISSION_COMPILED_DRIFT');
  return actual;
}
