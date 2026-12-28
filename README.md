# Blood-crypto 1.3.0

Add full-length MAC verification, selected digest and MAC states,
single-call HKDF and linear reservations bound to managed keys.
Provide an optional Blood-storage adapter for durably reserving ranges.

Existing raw APIs remain available. See the [functional contract](docs/functional-contract.md)
for cleanup scope. The [reservation adapter](adapters/nonce_store/README.md)
requires an independently durable high-water mark to detect rollback.
A restored log alone cannot establish nonce uniqueness.

See the [functional contract and migration guide](docs/functional-contract.md)
for selected streaming states, verification, managed reservations and
qualification evidence.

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

## Verification, derivation and selected states

verify_mac and MacState.finish_verify accept full-length tags only. A
wrong-length tag returns false. The streaming operation consumes the state
on every path. Equal-length comparison uses std.crypto.ct_eq.
derive_key combines extract and expand with the existing HKDF provider and
enforces the 255-block output limit. The temporary PRK is cleared on exit.

For a single algorithm, use Sha256Digest, Sha384Digest or Sha512Digest,
and Sha256Mac, Sha384Mac or Sha512Mac. Each owns one provider state.
Call update, then finish or destroy. MAC owners also provide finish_verify.
The generic DigestState and MacState remain available for existing callers.

## Managed nonce reservations

Provision a fresh key with a KeyIdentity containing a public ID and
generation. Move it into ManagedKey128 or ManagedKey256. These owners bind
the identity used for sealing to the key at provisioning. Never assign a new
identity to previously used key material.

The application reservation service must serialize writers and durably commit
each allocation before returning it. Construct a NonceReservation with
from_committed using the identity, a four-byte prefix and a sequence number.
The prefix and big-endian sequence form the 12-byte nonce. The caller must
ensure that this pair never repeats for the actual key, including after
restart, backup restore and rotation. The final sequence value is rejected.
Discard abandoned reservations and stop sealing when durable state is
unavailable, exhausted or untrustworthy. Provision a fresh key when history
cannot be established. The wrapper cannot establish durability itself.

seal_reserved128 and seal_reserved256 consume the reservation even on
failure. KeyIdentity.id and KeyIdentity.generation provide the public fields
for storage records. The raw nonce interfaces remain available for protocols
that specify their own nonce format.

## Functional qualification

The interop target uses Python cryptography and Go standard-library peers
as test tools. It compares public fixtures in both native build modes,
including RFC 8439, SHA-2, HMAC, HKDF, AES-GCM and Ed25519. The exporter
emits public fixtures for independent consumption. Record the compiler and
provider identity with results. These checks do not measure timing or prove
complete removal of compiler-generated copies.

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

The 1.3.0 version covers the wrapper API. Read the
[functional review](docs/review.md) for the independent fixture coverage
and the outstanding external audit.

## Release checks

Run `make qualify` to build and check the 1.3.0 artifacts. See the
[compatibility and validation notes](docs/validation.md) for migration,
optional test dependencies and known limits. The
[API snapshot](docs/api-1.3.txt) records the package grants and declarations.
