# Blood-crypto 1.2.0

[Release changes](CHANGELOG.md) · [Verification and rollback](docs/release.md) · [Reporting issues](SECURITY.md)

Native Blood wrappers for the pinned compiler's `std.crypto` SHA-256/384/512,
HMAC, HKDF, AES-128/256-GCM, ChaCha20-Poly1305 and Ed25519 operations.
Linux x86-64 `getrandom` supplies entropy for explicit key generation.
The cryptographic implementation remains in the Blood standard library.

**Experimental and unaudited.** The wrapper's tests and published known
answers do not establish constant-time behavior, a security certification
or independent review of the underlying standard library. Review the pinned
compiler and standard library before deploying with sensitive data.

## API

Import `blood_crypto`. The one-shot `digest` and `hmac` functions require an
output slice exactly the hash size. `extract` requires a hash-sized output.
`expand` requires a pseudorandom key at least the hash size and limits output
to 255 hash blocks. `DigestState` and `MacState` accept successive updates
and consume the state on finish. Call `destroy` to discard an unfinished
state. A finish with the wrong output length consumes the state.

`seal` appends ciphertext and a 16-byte tag. `open` appends plaintext
only after successful authentication. Both accept a 12-byte nonce. The caller
must ensure nonce uniqueness for each key. `Key256` and `Nonce` provide
typed inputs to `seal_key256` and `open_key256` for 256-bit ciphers.
Destroy owned keys explicitly. `Key256.generate` uses Linux getrandom.
`random_bytes` preserves the destination on failure. Entropy failures are
reported as `EntropyUnavailable`. The low-level one-shot APIs remain
available for callers with their own key management.

`ed25519_public` and `ed25519_sign` accept a 32-byte seed.
`ed25519_verify` rejects invalid signatures. Signing appends the signature.
Keep seeds, keys and intermediate values out of logs. Explicit wiping is
best effort. Compiler copies, runtime allocations, caller-owned buffers and
memory snapshots may retain material. The caller owns persistent key storage,
rotation and nonce policy.

## Typed owners and streaming

Key128 owns a 16-byte AES-GCM key. Use Key128.from_bytes or
Key128.generate with the Entropy and std.Unsafe grants. seal_key128 and
open_key128 select AES-128-GCM directly. SigningSeed owns a 32-byte
Ed25519 seed. Use SigningSeed.from_bytes or SigningSeed.generate,
signing_public and signing_sign. Destroy each owner after its final use.
Use defer with the move into destroy on every exit, including cancellation.
Nonce uniqueness per encryption key remains the caller's responsibility.

DigestState and MacState accept successive chunks. Finish consumes the
state and validates the output size. Destroy an unfinished state on
cancellation. Stage consumer output until the operation succeeds. The
crypto demo exercises a public fixture stream and typed AES-128 round trip.
The independent test harness compares typed and streaming operations
against public peer fixtures.

These interfaces wrap the selected standard-library provider. Functional
checks and fixture agreement establish compatibility for the tested cases.
Independent assessment of the provider, compiler, wrapper and application
is tracked separately in docs/review.md.

## Build and verify

Use Blood 0.0.25 and its matching standard library, Clang 21, GNU Make
and coreutils on Linux x86-64. Set `BLOOD` and `BLOOD_CC` if needed.

```sh
make verify
```

The tests use public known-answer fixtures for SHA, HMAC, HKDF, AES-GCM
and Ed25519, plus authenticated rejection and incremental comparisons.
For optional static demo linkage, set `RUNTIME` to a local
blood-runtime 1.15.0 checkout and run `make static`.
See LICENSE and UPSTREAM-NOTICES.md for upstream attribution.

Independent review of key handling, standard-library primitives and compiler
behavior remains outstanding. Document review scope and unresolved findings
before any production support claim.

The 1.2.0 version covers the wrapper API. Read the
[functional review](docs/review.md) for the independent fixture coverage
and the outstanding external audit.

## Release checks

Run `make qualify` to build and check the 1.2.0 artifacts. See the
[compatibility and validation notes](docs/validation.md) for migration,
optional test dependencies and known limits. The
[API snapshot](docs/api-1.2.txt) records the package grants and declarations.
