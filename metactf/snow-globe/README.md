# Snow Globe — MetaCTF

**Platform:** MetaCTF  
**Category:** Reverse Engineering / WASM

## Scenario

We're given a tiny WebAssembly binary (`snowglobe.wasm`, 215 bytes) and a Node.js runner (`runner.js`). The runner loads the WASM module, takes user input, and prints "the snow settles." if the guess is correct.

## Walkthrough

### Step 1 — Understand the runner

Reading `runner.js` showed:
- It imports a `host.mix` function into the WASM module
- It writes user input bytes into WASM memory
- It calls a `check` export and compares the return to the input length
- The `mix` function updates a state value: `Math.imul(state ^ byte, 0x9e3779b1) + 0x7f4a7c15`

### Step 2 — Disassemble the WASM binary

With no `wasm2wat` tooling available, we parsed the 215-byte binary manually in a hex dump. We identified:

- **Memory layout:** 1 page (64KB), with a 32-byte expected ciphertext block at offset 1036
- **Initial state:** `0x6A09E667` — recognizable as SHA-256's first hash constant (H0)
- **Check function logic:** Loops through each input byte, XORs it with a keystream byte derived from the current state `(state >>> 7) & 0xFF`, compares to the expected byte, then calls `host.mix` to update the state

### Step 3 — Extract the expected ciphertext

From the WASM data section at offset 1036, we extracted 32 bytes:

```
9f 1f 3e 7c ed 4a 0c 75 b2 2e bf 40 21 2a 81 c4
8b f3 93 81 28 f0 6f 0a 38 b8 32 83 09 a7 98 f9
```

### Step 4 — Reverse the stream cipher

The cipher is fully deterministic and invertible. At each position, the keystream byte depends only on the state, and the state is updated from all previous bytes. So we can recover each input byte:

```javascript
const expected = Buffer.from('9f1f3e7ced4a0c75b22ebf40212a81c48bf3938128f06f0a38b8328309a798f9', 'hex');

let state = 0x6A09E667;
let result = '';

for (let i = 0; i < 32; i++) {
    const keystream_byte = (state >>> 7) & 0xFF;
    const input_byte = expected[i] ^ keystream_byte;
    result += String.fromCharCode(input_byte);
    state = (Math.imul(state ^ input_byte, 0x9e3779b1) + 0x7f4a7c15) >>> 0;
}

console.log(result);
```

Running this produced the flag. We verified by feeding it back into `runner.js` — output: "the snow settles."

### Step 5 — Verification

```
$ node runner.js
Enter your guess: <flag>
the snow settles.
```

## Techniques

- **Manual WASM disassembly** — No tooling needed; the binary was small enough to parse from a hex dump
- **Stream cipher reversal** — XOR with a state-derived keystream is trivially invertible when the state update is deterministic
- **Constant recognition** — `0x6A09E667` is SHA-256's H0; `0x9e3779b1` is the golden ratio fractional used in hash functions
