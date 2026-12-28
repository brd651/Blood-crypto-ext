# blood-crypto

Native Blood 0.0.25 cryptographic convenience package. Early pre-alpha and
unaudited. Do not use in production without independent review.

The package exposes SHA-256/384/512, HMAC, HKDF extract and expand,
AES-128/256-GCM, ChaCha20-Poly1305 and Ed25519 signing and verification.
Operations delegate to Blood's `std.crypto`. Digest and HMAC outputs must
match the selected hash size. AEAD uses 12-byte nonces and appends a 16-byte
tag. Never reuse a nonce with the same key. The caller is responsible for
secure key generation, storage and erasure. Signing accepts a 32-byte seed.

The `blood_crypto` package is under `packages/blood_crypto`. The silent
`crypto_demo.main` checks a digest. Native package tests include SHA and
HMAC known answers, RFC 5869 HKDF, authenticated encryption rejection and
Ed25519 verification. The test keys are public fixtures.

The API follows the existing native TLS implementation's use of Blood
standard cryptography. See LICENSE and UPSTREAM-NOTICES.md for attribution.

## Build on Linux x86-64

Use Blood 0.0.25 with its bundled standard library, Clang 21, GNU Make
and coreutils. Set `BLOOD` and `BLOOD_CC` if they are outside PATH.
`make verify` checks the workspace, runs the native tests at one thread,
repeats them optimized at four threads with underflow guards and runs
the release example. The example exits silently on success.

```sh
make verify
.work/crypto_demo
```

For a separate static build, set `RUNTIME` to a local blood-runtime 1.15.0
checkout and run `make static` with GNU binutils installed. The default
path is `../blood-runtime`. The target links the example with the native
Blood Linux host and checks the executable for dynamic dependencies.
