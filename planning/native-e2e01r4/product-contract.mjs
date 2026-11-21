/** Actual product projection only. Never creates a server or a mock bridge. */
import fs from 'node:fs';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import {createHash} from 'node:crypto';
import {productUIProjection} from '../betasimrc02/product/server-codec09c.mjs';
import {htmlProjection} from '../../pilot/betaworkbench05/ui-projection.mjs';
const area=path.dirname(fileURLToPath(import.meta.url));
const repo=path.resolve(area,'../..');
const hash=b=>createHash('sha256').update(b).digest('hex');
const ui=productUIProjection();
const html=htmlProjection(false).replaceAll('Beta Workbench05','AERIS Simulation');
const views=[...html.matchAll(/data-view="([^"]+)"/g)].map(x=>x[1]);
if(JSON.stringify(views)!=='["plan","preflight","fly","review"]')throw Error('EXACT_NATIVE_PRODUCT_VIEWS');
if(html.includes('src="/mock-native.mjs"')||!ui.source.includes('mountBeta')||!ui.source.includes('nativeStorage'))throw Error('NATIVE_PRODUCT_NOT_MOCK_PROJECTION');
const files=['planning/betasimrc02/product/server-codec09c.mjs','pilot/betaworkbench05/ui-projection.mjs','pilot/workbench02/project-ui.mjs','pilot/workbench01/index.html','pilot/workbench01/ui.mjs','pilot/workbench01/ui.css','pilot/betaworkbench05/beta.css','planning/nativejournal17/product/beta-client-codec09.mjs','planning/nativejournal17/product/media-panel.mjs','planning/betasim-integrated01/product/native-channel.mjs','planning/betasim-integrated01/product/desktop-payload.mjs'];
const result={status:'STRUCTURAL_SOURCE_BINDING_PASS_NOT_ANDROID_ACCEPTANCE',mockHostStarted:false,serverStarted:false,nativeProjection:true,mockBridgeIncluded:false,views,htmlSHA256:hash(html),projectedClientSHA256:hash(ui.source),sources:Object.fromEntries(files.map(n=>[n,hash(fs.readFileSync(path.join(repo,n)))])),bridge:'NativeWB02',nativeInputBridge:'NativeFlightInput',productOrigin:'http://127.0.0.1:8896',mediaOrigin:'http://127.0.0.1:8895',emulatorRuntime:'NOT_CHECKED'};
fs.writeFileSync(path.join(area,'product-ui-binding.json'),JSON.stringify(result,null,2)+'\n');
console.log(JSON.stringify({status:result.status,views,mockBridgeIncluded:false}));
