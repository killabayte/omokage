# Omokage 1.0.1 · 2026-12-24

The CLI, the stores and the record formats did not change. A store of 1.0.0 needs no step, and the packet that Kurama takes is the same.

- `/omokage` denies `Edit`, `Write` and `NotebookEdit` from its invocation to the end of that turn: every private write belongs to you. Shell and read access stay, so the denial alone does not enforce that boundary.
- The README and the skill say what `impact` can show: only the references that a store already holds. This CLI writes none, so in a store that only it wrote the list is empty. An empty list is no proof that nothing depends on a fact.
- `omokage.py --version` prints 1.0.1.
- This release goes with Kurama 1.7.0. To move an existing set, or to go back, follow [Kurama's upgrade guide](https://github.com/killabayte/kurama/blob/v1.7.0/docs/upgrade.md).

# Omokage 1.0.0 · 2026-12-19

Omokage is now a member of the family. Kurama 1.2.0 can take its context packets.

- Omokage runs on Python 3.9 or later, including the macOS system Python. The key derivation now comes from the `cryptography` package with the same scrypt parameters. Existing records stay readable. The record formats did not change.
- `kurama run --memory FILE` accepts the output of `context`. Kurama checks the packet, sends it only to its reader and covers it with the approval key. You run the `check` lines that Kurama prints yourself before implementation. `check` takes an optional `nonce` and prints the verified `sha256`, the `nonce` and the `checked` time, so Kurama can tie the answer to one run step. See [integration](integration.md).
- Only the Omokage names remain: `OMOKAGE_HOME`, `OMOKAGE_KEY_FD` and the folder `~/.local/state/omokage`. Omokage no longer looks for a vault under an earlier project name. If your vault lives in such a folder, set `OMOKAGE_HOME` to it or move it.
- `omokage.py --version` prints the release.
- Omokage no longer refuses a store directory or database file that is a symbolic link. The family guards against mistakes of one honest operator, not against planted links.
- The repository has the family layout: field guide, Makefile, CI, integration notes and an improvement cycle.

Run `make test` after you update and before you use a real store.
