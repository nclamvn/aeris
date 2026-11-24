import fs from 'node:fs';
import path from 'node:path';
import {createHash} from 'node:crypto';
import {registerHooks} from 'node:module';
import {pathToFileURL} from 'node:url';
import {inflateRawSync} from 'node:zlib';

const cfg = __AERIS_BINDING__;
const need = (ok, code) => { if (!ok) throw Error('AERIS_ZIP_NODE_' + code); };
const sha = bytes => createHash('sha256').update(bytes).digest('hex');
const exactArg = key => {
  const at = process.argv.indexOf(key);
  need(at >= 0 && at + 1 < process.argv.length && at === process.argv.lastIndexOf(key), 'ARG_' + key);
  return at + 1;
};
const candidate = exactArg('--candidate-sha');
need(process.argv[candidate] === cfg.digest && process.argv[exactArg('--manifest')] === cfg.manifest,
     'ARGV_IDENTITY');
need(!process.env.NODE_OPTIONS?.trim() && !process.env.NODE_PATH?.trim(), 'UNCONTROLLED_ENV');
need(fs.realpathSync(cfg.zip) === cfg.zip, 'ZIP_PATH');
const fd = fs.openSync(cfg.zip, fs.constants.O_RDONLY | fs.constants.O_NOFOLLOW | fs.constants.O_NONBLOCK);
let zip;
try {
  const before = fs.fstatSync(fd);
  need(before.isFile() && before.nlink === 1 && !(before.mode & 0o222)
       && before.size > 30 && before.size <= 52 * 1024, 'ZIP_ORIGINAL');
  zip = Buffer.alloc(before.size + 1);
  need(fs.readSync(fd, zip, 0, zip.length, 0) === before.size, 'ZIP_READ');
  zip = zip.subarray(0, before.size);
  const after = fs.fstatSync(fd);
  need(['ino','dev','size','mode','nlink','mtimeMs','ctimeMs'].every(k => before[k] === after[k]), 'ZIP_DRIFT');
} finally { fs.closeSync(fd); }
need(sha(zip) === cfg.digest && zip.readUInt32LE(0) === 0x04034b50
     && zip.readUInt16LE(6) === 0 && zip.readUInt16LE(8) === 8, 'ZIP_SHA_HEADER');
const end = 30 + zip.readUInt16LE(26);
const start = end + zip.readUInt16LE(28);
const length = zip.readUInt32LE(18);
need(zip.subarray(30, end).toString() === 'manifest.json' && start + length <= zip.length, 'ZIP_MANIFEST_POSITION');
const manifest = JSON.parse(inflateRawSync(zip.subarray(start, start + length), {maxOutputLength: 16384}));
need(manifest.base === cfg.base && manifest.resolved['node/node-fence.mjs'] === cfg.fenceSHA
     && manifest.resolved['node/companion.mjs'] === cfg.companionSHA, 'ZIP_BASE_AND_NODE');
need(fs.realpathSync(cfg.loader) === cfg.loader && sha(fs.readFileSync(cfg.loader)) === cfg.loaderSHA, 'LOADER_PIN');
// The retained loader authenticates the inherited directory and establishes its
// existing finite alias/source graph. The application retains the ZIP SHA.
process.argv[candidate] = cfg.base;
try { await import(pathToFileURL(cfg.loader).href); }
finally { process.argv[candidate] = cfg.digest; }
const target = pathToFileURL(path.join(path.dirname(cfg.loader), 'node-fence.mjs')).href;
const companion = pathToFileURL(path.join(path.dirname(cfg.loader), 'companion.mjs')).href;
registerHooks({load(url, context, nextLoad) {
  const loaded = nextLoad(url, context);
  if (url !== target && url !== companion) return loaded;
  const original = Buffer.from(loaded.source).toString('utf8');
  const needle = url === target ? '[2,4].includes(data.locks.length)' : 'if(descriptor.profileId!==';
  const replacement = url === target ? '[2,4,6].includes(data.locks.length)'
    : "if(descriptor.candidateSHA256!==arg('--candidate-sha'))throw Error('COMPANION_EXACT_CANDIDATE_ZIP');\n"+needle;
  need(original.indexOf(needle) >= 0 && original.indexOf(needle) === original.lastIndexOf(needle), 'NODE_PREIMAGE');
  const source = original.replace(needle, replacement);
  need(sha(source) === (url === target ? cfg.fenceSHA : cfg.companionSHA), 'NODE_SELECTED_SOURCE');
  return {...loaded, source};
}});
