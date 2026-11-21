/** Shared source-bound changed-state arithmetic. No actor, write or authority. */
import {selectedFromDescriptor, bounded} from '../continuation_h13/release-plan-h13.mjs';
import path from 'node:path';
import {createHash} from 'node:crypto';

const sha = bytes => createHash('sha256').update(bytes).digest('hex');
const canonical = value => value === null || typeof value !== 'object' ? JSON.stringify(value)
  : Array.isArray(value) ? '[' + value.map(canonical).join(',') + ']'
  : '{' + Object.keys(value).sort().map(key => JSON.stringify(key) + ':' + canonical(value[key])).join(',') + '}';
const need = (condition, name) => { if (!condition) throw Error('H11_STATE_' + name); };
const open = '08774b1ad5e0452abbf1f6ebf17c11b2';
const anchors = {
  g108: {
    edition: '08', raw: '22d649b6f80a7e8d828a4d1b01d701973924c97e0c9f536480ac4a7d95cfa4b9',
    head: '8645628b1ab0016f96bcfeb6673981d431473bf9f87c737b37aa73602dc08e47',
    direct: 3, files: 86,
  },
  g109: {
    edition: '10', raw: '184b84e9afc7789cf8020e8ee08a0cb4690e2d124cea6977a1ae8f43375ee92a',
    head: 'ff73c82d281a015d2c5e22bc2a61aef820912d5670db6d02ff467cabfe6341e2',
    direct: 4, files: 90,
  },
};

export function validateState(state, slot) {
  const anchor = slot ? anchors[slot] : Object.values(anchors).find(
    value => state?.format === 'aeris-current-private-state' + value.edition + '-counts');
  need(anchor && state?.format === 'aeris-current-private-state' + anchor.edition + '-counts'
    && state.version === 1 && state.anchorRawSHA256 === anchor.raw && state.registryHead === anchor.head,
  'SCHEMA_ANCHOR');
  need(Number.isSafeInteger(state.lifetimeGenerations) && state.archivedGenerations === 8
    && Array.isArray(state.directGenerations) && state.directGenerations.length === anchor.direct
    && new Set(state.directGenerations).size === anchor.direct
    && state.directGenerations.every(generation => /^[a-f0-9]{32}$/.test(generation))
    && state.directGenerations.includes(open)
    && state.lifetimeGenerations === state.archivedGenerations + anchor.direct
    && state.inputRecords === 0 && state.newCaseMaximumGenerations === 2
    && state.authorityRestorable === false, 'COUNTS');
  return state;
}

export function expectedAfterCase(state) {
  validateState(state);
  return {
    lifetimeGenerations: state.lifetimeGenerations + state.newCaseMaximumGenerations,
    directGenerations: state.directGenerations.length + state.newCaseMaximumGenerations,
    archivedGenerations: state.archivedGenerations,
  };
}

export function stateFromDescriptor(descriptor) {
  const {plan, manifest, manifestPath} = selectedFromDescriptor(descriptor);
  const role = plan.roles['native-gate'];
  const ref = descriptor.continuationH11;
  const anchor = anchors[role.slot];
  need(anchor && descriptor.releasePlanH13.role === 'native-gate'
    && role.newGenerations === ref?.state?.newCaseMaximumGenerations,
  'PLAN_NATIVE_SCOPE_AND_COUNTS');
  const logical = 'aeris_runtime/assets/current-state' + anchor.edition + '-originals.json';
  need(ref?.format === 'aeris-current' + anchor.edition + '-source-bound-state-reference'
    && ref.version === 1 && ref.assetSourcePath === logical
    && manifest.sourceSHA256?.[logical] === ref.assetSHA256, 'SELECTED_ASSET_SHA');
  const bytes = bounded(path.join(path.dirname(manifestPath), 'source', logical), 65536);
  need(sha(bytes) === ref.assetSHA256, 'ASSET_BYTES');
  const value = JSON.parse(bytes);
  need(value.format === 'aeris-current-private-state' + anchor.edition && value.version === 1
    && value.raw?.sha256 === ref.state?.anchorRawSHA256 && value.APKSHA256 === descriptor.native?.APK_SHA256
    && value.nativeSourceSHA256 === descriptor.native?.sourceSHA256
    && canonical(value.state) === canonical(ref.state), 'EXACT_SHARED_STATE');
  need(canonical(ref.quarantine) === canonical(value.quarantine)
    && canonical(value.quarantine) === canonical({
      generation: open, registryDisposition: 'OPEN', semanticDisposition: 'OPEN_ZERO',
      bytes: 23, records: 0, head: '0'.repeat(64), closeProven: false, authorityRestorable: false,
    }), 'EXACT_OPEN_QUARANTINE_NOT_CLOSED');
  const state = validateState(value.state, role.slot);
  const files = value.table?.files;
  need(files && Object.keys(files).length === anchor.files
    && Object.keys(value.table?.directories ?? {}).length === 9, 'EXACT_OBSERVATION_TABLE');
  const direct = Object.keys(files).filter(name => /^files\/product-input01\/[a-f0-9]{32}\.aj02$/.test(name))
    .map(name => name.slice(-37, -5)).sort();
  const archived = Object.keys(files).filter(name => /^files\/product-input-archives17\/[a-f0-9]{64}\/[a-f0-9]{32}\.aj02$/.test(name));
  need(canonical(direct) === canonical([...state.directGenerations].sort())
    && archived.length === state.archivedGenerations, 'STATE_TABLE_COUNTS');
  return state;
}
