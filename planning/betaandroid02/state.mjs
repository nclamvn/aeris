import{need}from'../betasim-integrated01/product/mission.mjs';
export function stateFromDescriptor(d){
 const a=d.continuationH11;
 need(a?.format==='aeris-fresh-native-g1-anchor'&&a.version===1&&a.APK_SHA256===d.native.APK_SHA256
 &&a.nativeSourceSHA256===d.native.sourceSHA256&&Array.isArray(a.directGenerations)&&a.directGenerations.length===0
 &&a.archivedGenerations===0&&a.lifetimeGenerations===0&&a.newCaseMaximumGenerations===2
 &&/^[a-f0-9]{64}$/.test(a.genesisAuthorizationSHA256)&&/^[a-f0-9]{64}$/.test(a.anchorRawSHA256),'FRESH_G1_EXACT_GENESIS_STATE');
 return a;
}
export function expectedAfterCase(a){return{lifetimeGenerations:a.lifetimeGenerations+2,directGenerations:2,archivedGenerations:0};}
