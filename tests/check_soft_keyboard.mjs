import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';

const source = readFileSync(new URL('../src/SexyAppFramework/platform/default/Input.cpp', import.meta.url), 'utf8');
function bridge(name) {
    const body = source.match(new RegExp(`EM_JS\\(void, ${name}, \\(\\), \\{([\\s\\S]*?)\\n\\}\\);`));
    assert.ok(body, `Missing ${name} bridge`);
    return new Function('document', 'Module', body[1]);
}
const start = bridge('WasmStartSoftKeyboard');
const stop = bridge('WasmStopSoftKeyboard');
let userGesture = false;
let focusedDuringGesture = false;
const listeners = new Map();
function element(id) {
    return {
        value: '', hidden: true, focusCalls: 0,
        addEventListener(type, handler) {
            const key = `${id}:${type}`;
            listeners.set(key, [...(listeners.get(key) || []), handler]);
        },
        focus() { ++this.focusCalls; focusedDuringGesture = userGesture; },
        blur() {},
        setSelectionRange() {},
    };
}
const input = element('input');
const button = element('button');
const canvas = element('canvas');
const document = {
    getElementById(id) {
        return { 'pvz-soft-keyboard': input, 'soft-keyboard-btn': button }[id];
    },
};
const Module = { canvas };
function dispatch(id, type) {
    userGesture = true;
    for (const handler of listeners.get(`${id}:${type}`) || []) handler({});
    userGesture = false;
}

for (let session = 0; session < 2; ++session) {
    start(document, Module);
    assert.equal(button.hidden, false);
    assert.equal(focusedDuringGesture, false);
    const state = Module.wasmSoftKeyboardState;
    input.value = 'Alex';
    dispatch('input', 'input');
    assert.deepEqual(state.pendingChars, [65, 108, 101, 120]);
    for (const [id, type] of [['button', 'click'], ['canvas', 'touchend']]) {
        dispatch(id, type);
        assert.equal(focusedDuringGesture, true);
        assert.equal(input.value, 'Alex');
        assert.equal(state.lastValue, 'Alex');
        assert.deepEqual(state.pendingChars, [65, 108, 101, 120]);
    }
    input.value = 'Ale';
    dispatch('input', 'input');
    assert.deepEqual(state.pendingKeys, [8]);
    stop(document, Module);
    assert.equal(button.hidden, true);
    assert.equal(state.active, false);
    assert.deepEqual(state.pendingChars, []);
    assert.deepEqual(state.pendingKeys, []);
    const focusCalls = input.focusCalls;
    dispatch('button', 'click');
    dispatch('canvas', 'touchend');
    assert.equal(input.focusCalls, focusCalls);
}
assert.equal(listeners.get('button:click').length, 1);
assert.equal(listeners.get('canvas:touchend').length, 1);
start(document, Module);
input.value = '2-6';
dispatch('button', 'click');
assert.equal(focusedDuringGesture, true);
dispatch('input', 'input');
assert.equal(input.value, '2-6');
assert.deepEqual(Module.wasmSoftKeyboardState.pendingChars, [50, 45, 54]);
stop(document, Module);
console.log('Passed: tap-triggered soft-keyboard focus preserves typed text and queued input, hides on close, ignores gameplay taps and installs listeners only once.');
