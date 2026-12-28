# Functional contract and migration

## Verification

CR-01 adds verify_mac and MacState.finish_verify. Both accept full-length
tags only. The one-shot function selects a single algorithm-specific state.
The selected MAC finish methods use the native provider's ct_eq helper.
The fixture tests exercise matching, changed and short tags. Verification
consumes the streaming state on every path.

## Key ownership and reservations

CR-02 adds ManagedKey128, ManagedKey256 and NonceReservation. Bind the
identity once during provisioning, then pass a committed reservation to
seal_reserved128 or seal_reserved256. The reservation is consumed even if
sealing fails. KeyIdentity.id and KeyIdentity.generation expose public
record fields for the caller's reservation service.

The caller must serialize and persist allocations before use, retain
history across application-data rollback and never relabel old key
material. Discard abandoned allocations. Stop when history is uncertain,
the sequence is exhausted or persistence fails. Provision fresh key
material if uniqueness cannot be established. The package cannot verify
that a caller's claimed committed reservation was actually persisted.
The existing raw nonce APIs remain available for protocol-defined nonces.

## Selected state and cleanup

For a fixed algorithm use a `std.crypto` state directly. The dynamic
`DigestState` and `MacState` owners retain the chosen algorithm and require
one consuming finish or destroy. `MacState` initializes the selected
algorithm with the key and uses blank storage for inactive slots.
`finish_verify` consumes its owner on every path.

Key and signing owners use `std.crypto.Secret`. The random service must
deliver exactly the requested count before the extension copies bytes into
caller storage. Staging buffers receive a wipe request on exit. Provider
states receive a wipe request on finish, invalid length and cancellation.
Borrowed inputs remain owned by the caller. Array arguments, provider
internals and compiler temporaries may create copies beyond these
cleanup requests. No complete erasure or timing guarantee is established
by functional tests.

## Qualification evidence

CR-04 uses native tests and public fixture peers in debug and optimized
builds. The fixture matrix includes SHA-2, HMAC, HKDF, AES-GCM,
ChaCha20-Poly1305, Ed25519, RFC 8439 and empty or multi-block messages.
The Go peer covers standard-library operations. The Python peer covers
ChaCha20-Poly1305 and consumes actual public Blood exports. Native tests
exercise selected-state cancellation, invalid finish lengths, entropy
failure and reservation identity mismatch. Record build and provider
identities with qualification results.

CR-05 adds derive_key over the existing extract and expand operations.
Fixtures compare it with the separate calls and Go HKDF. Ordinary Ed25519
signatures remain unchanged. Context and prehash variants require a
named protocol and native provider support.

Independent assessment remains a separate record in [review.md](review.md).
Functional agreement does not establish timing behavior or complete
memory erasure.
