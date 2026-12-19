# Improve Omokage

Use `/improve-omokage` when the owner asks, after five Kurama runs with memory or after a stale fact reached a plan, a packet reached the wrong reader or a check was skipped.

1. **Reconcile.** Read the [ledger](LEDGER.md), [ideas](IDEAS.md), the [contract](../docs/integration.md) and the matching Kurama decisions. Finish an open cycle first. Start from a clean current main and run `make test-family`.
2. **Measure.** Never open a real store and never ask for a passphrase. Use only counts the owner gives you: packets per run, failed checks, refused requests, stale facts found in review and unknowns. Keep private details in ignored `improve/private/`. Publish only counts and causes.
3. **Choose one cause.** Reproduce it with synthetic data. Name a control and predict a measurable improvement. Prefer deletion. Plan with Shogun and get independent review and the owner’s go. Record no change when evidence is weak.
4. **Compare.** Use Niten in a separate worktree on `improve/cycle-N-NAME`. Replay the failure and a clean control on both revisions. Check refusal of denied readers, the digest, revocation and old records. Run `make test-family`. Compare code and test lines. Use at most two or three review rounds. Block only on plausible failures.
5. **Record.** Update one idea and append a ledger entry, including failed attempts. Cycle 0 has no `research/cycle-0/` folder as the siblings have: its ledger entry is the whole record. Check for private details. Open a pull request only with permission. The owner merges. Coordinate Kurama changes separately.
