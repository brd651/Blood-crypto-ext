# Blood-crypto compatibility and validation

## 1.3.0

The peer suite requires Python cryptography and Go 1.27.5 for public
known answers. Run `make nonce-store STORAGE=../blood-storage` separately
with Blood-storage 1.3.0. The native adapter exercise uses a disposable
log and simulates a separate registry. Production registry durability,
independent assessment and guarantees about compiler temporaries remain
outside these functional checks.

See the [1.3 API snapshot](api-1.3.txt), [migration notes](../CHANGELOG.md)
and [release checks](release.md).

## 1.2.0

The current suite covers typed AES-128 keys and Ed25519 signing seeds,
cancelled streams and failed entropy reads before and after partial progress.
The test peer checks native exports and the compiler rejects a key passed
in place of a signing seed. The test harness needs Python cryptography.
See [review scope](review.md) for caller responsibilities.

See [release checks](release.md) and the [1.2 API snapshot](api-1.2.txt).

## Historical 1.0.0 baseline

The core API adds typed 256-bit keys, nonces, Linux entropy and
incremental SHA-2 and HMAC. Consumers upgrading from 0.1.0 must grant the
package FFI access in the dependency manifest. See the
[demo manifest](../examples/crypto/package.blood). Only randomness requires
the Entropy and Unsafe services. Update exhaustive error matches for
EntropyUnavailable. Conserve nonce uniqueness across restarts.

The 14 native tests exercise published answers, incorrect lengths, failed
authentication, state disposal and simulated entropy failure. The separate
peer uses Python's hashlib, hmac and cryptography to generate seven groups
of fixtures. These cover all three SHA-2 sizes with HMAC and HKDF, both
AES-GCM key sizes, ChaCha20-Poly1305 and Ed25519.

**The implementation remains experimental and unaudited.** See the
[functional review and outstanding work](review.md) before using this package.

### Historical release checks

Linux x86-64, Blood 0.0.25 and its bundled standard library, Clang 21,
GNU Make, binutils, coreutils and Python 3 were used. Set `BLOOD` and
`BLOOD_CC` to absolute paths if required. For static linking and optional
runtime integration set `RUNTIME` to Blood-runtime 1.15.0. By default it
is the adjacent `../blood-runtime` directory.

* `make verify` passed all 14 core tests at one scheduler thread
  and all 14 again at four threads with release optimization and underflow
  guards. The ordinary release demo ran successfully.
* `make api` checks the [core package snapshot](api-1.0.txt) with 40
  declarations and the package capability manifest. It excludes optional adapters.
* `make static` ran the demo with the native Blood host. ELF inspection
  found no dynamic interpreter or shared-library dependencies.
* Install Python's cryptography package for the optional fixture generator. Run `make interop`.
* `make qualify` runs these checks and builds source and Linux x86-64
  archives with SHA-256 checksums in `.work/dist`. To verify an extracted
  archive, run `sha256sum -c SHA256SUMS` inside its root.

Python is used for test peers and release tooling only. Applications use
the Blood package directly. Use the [example manifest](../examples/crypto/package.blood)
as the starting point for a path dependency.
