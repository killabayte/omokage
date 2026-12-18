# Integration

What Kurama relies on. Change any of it only together with Kurama, and keep the tests in `tests/test_project.py` that name it.

## Commands

Run `python3 omokage.py SCOPE ACTION --project` with the checkout's Python environment. Kurama prints the path as `FAMILY/omokage/omokage.py`. Each action reads one JSON object on stdin and prints one JSON object on stdout. A refusal exits with code 2, prints a one-line `omokage.py: error: ...` message on stderr and prints nothing on stdout. `--version` prints `Omokage 1.0.0`.

| Action | Input | Output |
| --- | --- | --- |
| `context` | `{"reader", "versions"}`. `versions` maps one to five fact keys to exact versions. | `{"payload", "sha256"}` |
| `check` | `{"reader", "versions", "sha256"}` | `{"current": true}`, or exit 2 when the store no longer gives that packet |

The other actions are in the [README](../README.md#project-interface). Kurama does not use them.

## The context packet

`payload` holds four fields. Fields are only added under a new schema name.

| Field | Content |
| --- | --- |
| `schema` | `omokage.context.v1` |
| `scope` | The scope name from the command line |
| `reader` | `shinobi`, `shogun` or `niten` |
| `facts` | One to five objects, sorted by `key`. Each has `key`, `version`, `value`, `source` and `expires`. |

`sha256` is the SHA-256 of the canonical payload: JSON with sorted object keys, no whitespace between tokens and unescaped Unicode, encoded as UTF-8. The canonical payload holds at most 4,096 bytes. A caller can verify the digest without the passphrase. A match shows that the file is an unchanged packet. It does not show who made it.

`check` builds the packet again for the same `reader` and `versions` and compares its digest with `sha256`. It fails when a fact was corrected, revoked or expired, or when the reader lost access.

## Settings

| Variable | Meaning |
| --- | --- |
| `OMOKAGE_HOME` | Store directory. Defaults to `~/.local/state/omokage`. |
| `OMOKAGE_KEY_FD` | A descriptor, 3 or higher, with the passphrase on one line. Each command reads it once. Without it, Omokage prompts on the terminal. |

## What each sibling uses

| Sibling | Uses |
| --- | --- |
| Kurama | `run`, `plan` and `research` take the unchanged output of `context` as `--memory FILE`. Kurama requires the schema, one of the three readers, facts sorted by key and a matching digest. It writes the `check` input to its run folder and prints one `check` command per packet. The operator runs that command, and `tee` saves the output as a receipt. Kurama requires the exact output `{"current": true}`, at most 15 minutes old, and relies on empty stdout after a refusal. Kurama never runs Omokage, never reads the store and never holds the passphrase. |
| Shinobi, Shogun, Niten | Nothing directly. Each reads only its own packet, which Kurama passes on. |
| Kagami, Tengu | Nothing. Neither is a reader. |

[CI](../.github/workflows/ci.yml) is the pin list. To move a pin, run `make test-family` against the new sibling commit, then update the workflow in the same pull request.
