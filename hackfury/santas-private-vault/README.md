# Santa's Private Vault

**Platform:** HackFury  
**Category:** Blockchain / Smart Contract  
**Difficulty:** Easy  

## Challenge

A Solidity smart contract (`SantaVault`) stores a secret phrase as a `private` variable. The lead elf claimed "private means nobody can read it." Given the verified source code and a block-explorer export (transactions + storage snapshot), recover the secret without guessing.

## Solution

### The Misconception

In Solidity, `private` only prevents **other contracts** from calling a getter. It does **not** hide the data — all on-chain storage is publicly readable via `eth_getStorageAt`. Nothing on a public blockchain is truly secret.

### Storage Layout Analysis

From the contract source, state variables are declared in this order:

| Slot | Variable | Type | Size |
|------|----------|------|------|
| 0 | `owner` + `locked` | address + bool | 20 + 1 bytes (packed) |
| 1 | `unlockAttempts` | uint256 | 32 bytes |
| 2 | `secret` | string | 32 bytes (short-string encoding) |
| 3 | `trustedElves` | mapping | slot reserved (values at keccak256) |

### Reading the Storage Snapshot

The chain export provides raw storage via `eth_getStorageAt`:

**Slot 0** — `0x000000000000000000000001e1678bbe72289e21c5b25079ff0fc934e8f0edcf`
- Last 20 bytes → owner: `0xe1678bbe72289e21c5b25079ff0fc934e8f0edcf`
- Next byte (`01`) → locked: true

**Slot 1** — `0x03` → unlockAttempts = 3 (three failed guesses by elves)

**Slot 2** — `0x4861636b467572797b707231763474335f31735f6e30745f7333637233747d3e`
- Solidity short-string encoding: data in high bytes, `length * 2` in the lowest byte
- Last byte `0x3e` = 62 → string length = 31 bytes
- First 31 bytes decoded: `HackFury{pr1v4t3_1s_n0t_s3cr3t}`

The same hex also appears in the constructor's `input` field of the contract creation transaction, confirming the value.

## Answers

| # | Question | Answer |
|---|----------|--------|
| 1 | What does `private` actually do in Solidity? | Only restricts access from other contracts; the value is still public |
| 2 | Which JSON-RPC method reads raw storage? | `eth_getStorageAt` |
| 3 | Vault owner address | `0xe1678bbe72289e21c5b25079ff0fc934e8f0edcf` |
| 4 | Storage slot holding `secret` | `2` |
| 5 | The flag | `HackFury{pr1v4t3_1s_n0t_s3cr3t}` |

## Key Concepts

- **Solidity `private` is not confidential** — it only restricts contract-level access; anyone can call `eth_getStorageAt(address, slot)` to read any storage slot
- **Solidity storage layout** — state variables are assigned sequential 32-byte slots; small types (address, bool, uint8) are packed right-to-left within a slot
- **Short-string encoding** — strings ≤31 bytes are stored inline: data in the high bytes, `length * 2` in the lowest byte of the slot
- **Constructor arguments** — also visible in the contract-creation transaction's `input` data, providing a second way to recover the secret
