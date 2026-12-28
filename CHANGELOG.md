# Blood-crypto

## 2.0.0

Breaking: use `blood_crypto_ext` from `packages/crypto_ext` and the renamed optional adapters. The project directory is `blood-crypto-ext`.

Replace fixed digest and MAC wrappers with the corresponding `std.crypto` state. Use `SigningSeed` for a managed signer and `std.crypto.ed25519_verify_bytes` for verification. Provide `std.sys.Random` for generation. Keep a separate durable high-water mark across restores.

See [feature contracts and migration](docs/features.md) for the new boundaries.

## 1.3.0

Add full-length MAC verification, selected digest and MAC states,
single-call HKDF and linear reservations bound to managed keys.
Provide an optional Blood-storage adapter for durably reserving ranges.

Existing raw APIs remain available. See the [functional contract](docs/functional-contract.md)
for cleanup scope. The [reservation adapter](adapters/nonce_store/README.md)
requires an independently durable high-water mark to detect rollback.
A restored log alone cannot establish nonce uniqueness.

## 1.2.0

Adds typed AES-128 and signing seed owners, failed generation checks, incremental lifecycle coverage and two-way peer fixtures. Use unique nonces for each key. The native provider and compiler have no independent assessment in this release.

The source kit includes the 1.0 API baseline and the current core and adapter snapshot. Rebuild consumers with the selected compiler. Existing source entry points remain available.
