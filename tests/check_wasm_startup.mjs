import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import vm from 'node:vm';

const source = readFileSync(new URL('../wasm/shell.html', import.meta.url), 'utf8');
const startup = source.match(/<!-- Module must be defined BEFORE[\s\S]*?<script>([\s\S]*?)<\/script>/)[1];
function body(name) {
    const start = source.indexOf(`async function ${name}(`);
    const end = source.indexOf('\n}\n', start) + 2;
    assert.ok(start >= 0 && end > start);
    return source.slice(start, end);
}
function fixture(wasm = WebAssembly) {
    const listeners = new Map();
    const timeouts = new Map();
    const intervals = new Map();
    const messages = [];
    const canvas = { addEventListener() {}, style: {} };
    let id = 0;
    const window = {
        WebAssembly: wasm,
        addEventListener(type, handler) {
            listeners.set(type, [...(listeners.get(type) || []), handler]);
        },
        removeEventListener(type, handler) {
            listeners.set(type, (listeners.get(type) || []).filter(fn => fn !== handler));
        },
        setTimeout(fn, delay) { assert.equal(delay, 90000); timeouts.set(++id, fn); return id; },
        clearTimeout(key) { timeouts.delete(key); },
        setInterval(fn) { intervals.set(++id, fn); return id; },
        clearInterval(key) { intervals.delete(key); },
    };
    const context = vm.createContext({
        window,
        document: { getElementById() { return canvas; } },
        console: { log() {}, warn() {}, error(...args) { messages.push(args); } },
    });
    vm.runInContext(startup, context);
    return {
        window, context, timeouts, intervals, messages,
        emit(type, event) {
            for (const fn of [...(listeners.get(type) || [])]) fn(event);
        },
        expire() { for (const fn of [...timeouts.values()]) fn(); },
        assertClean() {
            assert.equal(timeouts.size, 0);
            assert.equal(intervals.size, 0);
        },
    };
}
const engine = 'https://example.test/pvz-portable.4fcabfae03cdb8eb290f5c169659bcd94fcc6c08.js';
const script = { tagName: 'SCRIPT', src: engine };

{
    const f = fixture();
    const phases = [];
    const ready = f.window.waitForModuleReady(text => phases.push(text));
    f.emit('load', { target: script });
    for (const update of f.intervals.values()) update();
    assert.match(phases[0], /Downloading engine JavaScript/);
    assert.match(phases[1], /Loading and compiling WebAssembly/);
    f.context.Module.onRuntimeInitialized();
    await ready;
    assert.equal(f.window.runtimeStartup.status, 'ready');
    f.context.Module.onAbort('late failure');
    assert.equal(f.window.runtimeStartup.status, 'ready');
    f.assertClean();
}
for (const fail of [
    f => f.emit('error', { target: script }),
    f => f.emit('error', { filename: engine, message: 'SyntaxError: unsupported syntax' }),
    f => f.context.Module.onAbort('failed to asynchronously prepare wasm: Failed to fetch'),
    f => f.emit('unhandledrejection', { reason: new WebAssembly.CompileError('unsupported feature') }),
    f => f.emit('unhandledrejection', {
        reason: { message: 'runtime initialization threw', stack: `Error\n at ${engine}:1:123` },
    }),
]) {
    const f = fixture();
    const ready = f.window.waitForModuleReady();
    fail(f);
    await assert.rejects(ready, /download failed|could not initialize|startup aborted|initialization failed/);
    assert.equal(f.window.runtimeStartup.status, 'failed');
    f.context.Module.onRuntimeInitialized();
    assert.equal(f.window.runtimeStartup.status, 'failed');
    assert.ok(f.messages.length > 0);
    f.assertClean();
}
{
    const f = fixture(null);
    await assert.rejects(f.window.waitForModuleReady(), /does not support WebAssembly/);
    f.assertClean();
}
for (const loaded of [false, true]) {
    const f = fixture();
    if (loaded) f.emit('load', { target: script });
    f.emit('error', { target: { tagName: 'SCRIPT', src: 'https://example.test/jszip.js' } });
    f.emit('unhandledrejection', { reason: new Error('unrelated importer error') });
    assert.equal(f.window.runtimeStartup.status, 'pending');
    const first = f.window.waitForModuleReady();
    f.expire();
    await assert.rejects(first, loaded ? /Loading and compiling WebAssembly.*90 seconds/ :
        /Downloading engine JavaScript.*90 seconds/);
    f.assertClean();
    assert.equal(f.window.runtimeStartup.status, 'pending');
    // The per-attempt timeout never rejects or cancels the underlying initialization.
    f.context.Module.onRuntimeInitialized();
    await f.window.waitForModuleReady();
    f.assertClean();
}
function gameFixture() {
    const f = fixture();
    vm.runInContext(`
        function element() {
            const classes = new Set(['ready']);
            return { style: {}, textContent: '', value: 'selected',
                classList: { add(c) { classes.add(c); }, remove(c) { classes.delete(c); },
                             contains(c) { return classes.has(c); } } };
        }
        var dropZone=element(), loadStatus=element(), fileInput=element(), resourceZipInput=element();
        var elements={'canvas-container':element(), 'upload-screen':element()};
        document.getElementById = id => elements[id];
        document.body=element();
        var collectedFiles=new Map([['main.pak', { size: 1, arrayBuffer: async () => new ArrayBuffer(1) }]]);
        var saveFsReadyPromise=null, savesMounted=false, lastSaveSyncAt=0, gameStarted=false;
        var writes=0, mounts=0, saveSyncs=0, calls=0;
        Module.FS={ mkdir() {}, writeFile() { ++writes; }, mount() { ++mounts; },
                    syncfs(populate, cb) { ++saveSyncs; cb(null); } };
        Module.IDBFS={};
        Module.callMain=() => { ++calls; };
        function resizeCanvas() {}
        function startSaveAutosync() {}
        ${body('ensureSaveFsReady')}
        ${body('startGame')}
    `, f.context);
    return f;
}
{
    const f = gameFixture();
    const attempt = f.context.startGame();
    f.emit('error', { target: script });
    await attempt;
    assert.match(f.context.loadStatus.textContent, /Engine JavaScript download failed/);
    assert.equal(f.context.dropZone.classList.contains('ready'), true);
    assert.equal(f.context.collectedFiles.size, 1);
    assert.equal(f.context.writes + f.context.mounts + f.context.saveSyncs, 0);
    f.assertClean();
}
{
    const f = gameFixture();
    const attempt = f.context.startGame();
    f.expire();
    await attempt;
    assert.match(f.context.loadStatus.textContent, /90 seconds.*tap Start Game again/);
    assert.equal(f.context.dropZone.classList.contains('ready'), true);
    assert.equal(f.context.dropZone.style.pointerEvents, '');
    assert.equal(f.context.collectedFiles.size, 1);
    assert.equal(f.context.fileInput.value, 'selected');
    assert.equal(f.context.writes + f.context.mounts + f.context.saveSyncs, 0);
    assert.equal(f.context.gameStarted, false);
    f.context.Module.onRuntimeInitialized();
    await f.context.startGame();
    assert.equal(f.context.calls, 1);
    assert.equal(f.context.writes, 1);
    assert.equal(f.context.mounts, 1);
    assert.equal(f.context.saveSyncs, 1);
    assert.equal(f.context.gameStarted, true);
    assert.equal(f.context.collectedFiles.size, 0);
    f.assertClean();
}
{
    const f = gameFixture();
    const first = f.context.ensureSaveFsReady();
    f.expire();
    await assert.rejects(first, /90 seconds/);
    assert.equal(f.context.saveFsReadyPromise, null);
    assert.equal(f.context.mounts + f.context.saveSyncs, 0);
    f.context.Module.onRuntimeInitialized();
    await Promise.all([f.context.ensureSaveFsReady(), f.context.ensureSaveFsReady()]);
    assert.equal(f.context.mounts, 1);
    assert.equal(f.context.saveSyncs, 1);
}
console.log('Passed: actual shell detects engine download/evaluation and WASM initialization failures; unrelated errors are ignored; stalled phases time out per attempt without cancelling late success; retry preserves selected resources and saves, and successful initialization mounts/syncs only once.');
