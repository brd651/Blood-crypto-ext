# Durable reservations for managed keys

This optional Blood 1.3.0 adapter depends on the sibling Blood-storage package. The core crypto package is independent. Run `make nonce-store` with `STORAGE` pointing to a matching v1.3.0 checkout.

Use a new, dedicated BST1 log per fresh key. Protect the log and directory against replacement. The single writer serializes requests. Only the 16-byte public key identifier, generation, four-byte prefix and next unissued sequence are written. No key material goes into this log.

1. Durably create the store with `create_at` and a simple file name. For a newly generated key, call `provision_new` once. Persist its initial Anchor in a separate monotonic registry. Never re-enroll old key material.
2. On restart require an existing complete log and the registry's current Anchor. Call `reserve` with this independent value and a positive count. A successful commit moves the high-water mark forward before returning Pending.
3. Atomically compare and advance the registry from the earlier Anchor to `pending.target()`. Supply the acknowledged value to `pending.activate`. Activation relies on the caller making that update durable. Passing the target directly bypasses this protection. The tests simulate the registry in memory.
4. Move the linear allocation to its writer. Record the prefix and `next_sequence()` in big-endian order with the sealed message. Call `issue` once for each `seal_reserved128` or `seal_reserved256`. Discarding a reservation or the rest of a range burns those numbers.
5. On an uncertain commit, missing registry, failed acknowledgement, stale log, sequence exhaustion or ambiguous restore, stop sealing. Close the store and require a fresh key unless the registry and log can be independently reconciled. Follow the per-key usage limits of the selected protocol and algorithm.

The registry has to remain outside the rollback domain of this log. Restoring both to the same old state cannot be detected locally. The adapter does not supply a registry, coordinate hosts that use unrelated logs, authenticate the file or establish deployment durability.
