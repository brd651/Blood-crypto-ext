# Validating Blood-crypto-ext

Use Linux x86-64, Blood 0.0.25 with the matching standard library, Clang, GNU Make, Python 3, binutils and coreutils. Set `BLOOD` and `BLOOD_CC` if the tools are outside `PATH`. The [feature contracts](features.md) link each behavior to its tests.

## Checks

1. Run `make verify` to check types, lint, run the native tests with one thread, repeat with four threads in release mode with underflow guards and execute the demo.
2. Run `make api` to compare the compiler’s declarations and adapter permissions to the [2.0 snapshot](api-2.0.txt). Compare older interfaces at their Git tags.
3. Place Blood-runtime 1.15.0 beside the checkout as `blood-runtime` or set `RUNTIME`. Run `make qualify` for packaging, static linking and the library’s independent checks. Verify the [distribution](release.md) before use.

## Additional coverage

Run `make interop` with Python cryptography and Go as independent test peers. Run `make nonce-store` beside `blood-storage-ext` for the durable reservation adapter. These checks establish functional behavior for the tested inputs.

The application code is native Blood. External peers and release tools run separately from the application.
