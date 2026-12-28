# Key ownership and nonce reservations

Status: normative

Use `std.crypto` directly for a fixed algorithm. This extension adds typed key roles, dynamic algorithm selection, consuming stream completion and reservations tied to a key identity and generation. An optional storage adapter records the next usable range.

## Feature contracts

| Feature | Required behavior | Implementation | Verification |
|---|---|---|---|
| Digest and MAC selection | Require exact digest and tag sizes. Finishing or discarding consumes a stream on every path. | [hash](../packages/crypto_ext/hash.blood), [digest_state](../packages/crypto_ext/digest_state.blood), [mac](../packages/crypto_ext/mac.blood), [mac_state](../packages/crypto_ext/mac_state.blood) | [hash](../packages/crypto_ext/hash_tests.blood), [digest_state](../packages/crypto_ext/digest_state_tests.blood), [mac_state](../packages/crypto_ext/mac_state_tests.blood) |
| Key derivation | Enforce the provider’s output bound before touching the destination. | [derivation](../packages/crypto_ext/derivation.blood) | [derivation](../packages/crypto_ext/derivation_tests.blood) |
| Authenticated messages | Enforce the key role. Preserve the caller’s output prefix on rejection. | [encryption](../packages/crypto_ext/encryption.blood), [key128](../packages/crypto_ext/key128.blood), [key256](../packages/crypto_ext/key256.blood) | [encryption](../packages/crypto_ext/encryption_tests.blood) |
| Signing and generation | Use the provider’s linear secret and reject an incomplete entropy response before copying. | [signing_seed](../packages/crypto_ext/signing_seed.blood), [random](../packages/crypto_ext/random.blood) | [signatures](../packages/crypto_ext/signatures_tests.blood), [random](../packages/crypto_ext/random_tests.blood) |
| Reservation protocol | Bind generation and key identity and consume each reservation once, including on failure. | [nonce](../packages/crypto_ext/nonce.blood), [reservations](../packages/crypto_ext/reservations.blood) | [reservations](../packages/crypto_ext/reservations_tests.blood) |
| Durable ledger | Persist a range before releasing it to the caller. Refuse an uncertain history. | [nonce_store/nonce_store](../adapters/nonce_store/nonce_store.blood) | [nonce_store/nonce_store](../adapters/nonce_store/nonce_store_tests.blood) |

The [shared fixture helper](../packages/crypto_ext/hex_tests.blood) compares public hexadecimal test vectors using Blood’s encoding table.

## Migration from 1.x

Use `blood_crypto_ext` from `packages/crypto_ext`. The project directory is `blood-crypto-ext`. Update every dependency name, source path and qualified reference, including optional adapters. The [example manifest](../examples/crypto/package.blood) shows the current grants.

Replace fixed digest and MAC wrappers with the corresponding `std.crypto` state. Use `SigningSeed` for a managed signer and `std.crypto.ed25519_verify_bytes` for verification. Provide `std.sys.Random` for generation. Keep a separate durable high-water mark across restores.

For current declarations use `blood map --sig --in packages` and `blood show`. See [validation](validation.md) for the qualification steps.
