# Blood-crypto 1.0.0 review status

The version covers the wrapper API and package layout. All operations remain
experimental. No independent security audit of this package, Blood 0.0.25,
its standard library or generated machine code has been completed.

## Functional review

* The hash and MAC functions check the output size before invoking
  `std.crypto`. Incremental finish consumes and destroys the state, including
  on a length error. The MAC wrapper holds three standard-library states
  initialized with the supplied key. All three receive a wipe request.
* HKDF extract fixes output to one digest. Expand checks the minimum key
  length and the 255-block bound before calling the provider.
* The AEAD wrappers check key lengths, carry the nonce as 12 bytes, and
  reject a ciphertext shorter than the tag. The typed 256-bit interface
  rejects AES-128. The provider handles authentication. Tests compare
  prefilled destinations before and after rejection for all three ciphers.
* Ed25519 uses the provider's public key, signing and verification functions.
  Fixtures compare exact signatures with a second implementation.
* The Linux entropy path retries an interrupted read. It fills temporary
  storage before copying to the caller. A simulated unavailable source
  exercises the error contract. This simulation does not reproduce every
  possible kernel or allocator failure.

See [known-answer and failure tests](../packages/blood_crypto/crypto_tests.blood)
and [independent fixtures](../tests/interop.py). The fixture keys and seeds
are deterministic public data. Python cryptography is used only in tests.

## Remaining review

Explicit cleanup is best effort. Source inspection cannot guarantee removal
of every compiler copy, caller buffer or allocation. Nonce allocation,
rotation and secret storage belong to the caller. An independent review of
the exact upstream provider, generated code, timing, key handling and
application integration is still needed before relying on the package for
sensitive workloads. These checks establish functional compatibility only.
TLS and certificate handling belong to the existing separate Blood-TLS project.
