# Omokage 1.0.0 · 2026-12-19

Omokage is now a member of the family. Kurama 1.2.0 can take its context packets.

- Omokage runs on Python 3.9 or later, including the macOS system Python. The key derivation now comes from the `cryptography` package with the same scrypt parameters. Existing records stay readable. The record formats did not change.
- `kurama run --memory FILE` accepts the output of `context`. Kurama checks the packet, sends it only to its reader and covers it with the approval key. You run the `check` lines that Kurama prints yourself before implementation. `check` takes an optional `nonce` and prints the verified `sha256`, the `nonce` and the `checked` time, so Kurama can tie the answer to one run step. See [integration](integration.md).
- Only the Omokage names remain: `OMOKAGE_HOME`, `OMOKAGE_KEY_FD` and the folder `~/.local/state/omokage`. Omokage no longer looks for a vault under an earlier project name. If your vault lives in such a folder, set `OMOKAGE_HOME` to it or move it.
- `omokage.py --version` prints the release.
- Omokage no longer refuses a store directory or database file that is a symbolic link. The family guards against mistakes of one honest operator, not against planted links.
- The repository has the family layout: field guide, Makefile, CI, integration notes and an improvement cycle.

Run `make test` after you update and before you use a real store.
