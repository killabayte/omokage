# Integration

What Kurama relies on. Change any of it only together with Kurama, and keep the tests in `tests/test_project.py` that name it.

## Commands

Run `python3 omokage.py SCOPE ACTION --project` with the checkout's Python environment. Kurama prints the path as `FAMILY/omokage/omokage.py`. Each action reads one JSON object on stdin and prints one JSON object on stdout. A refusal exits with code 2 and prints nothing on stdout. `--version` prints `Omokage 1.0.0`.

| Action | Input | Output |
| --- | --- | --- |
| `context` | `{"reader", "versions"}`. `versions` maps one to five fact keys to exact versions. | `{"payload", "sha256"}` |
| `check` | `{"reader", "versions", "sha256"}` and an optional `"nonce"`, an identifier of 1 to 80 characters | `{"current": true, "sha256", "nonce", "checked"}`, or exit 2 when the store no longer gives that packet |

The other actions are in the [README](../README.md#project-interface). Kurama does not use them.

## The context packet

`payload` holds four fields. Fields are only added under a new schema name.

| Field | Content |
| --- | --- |
| `schema` | `omokage.context.v1` |
| `scope` | The scope name from the command line |
| `reader` | `shinobi`, `shogun` or `niten` |
| `facts` | One to five objects, sorted by `key`. Each has exactly `key`, `version`, `value`, `source` and `expires`. `version` is a positive integer. The other four are nonempty strings. |

`scope` and `key` are identifiers: a letter or digit, then up to 79 letters, digits, dots, underscores or hyphens.

`sha256` is the SHA-256 of the canonical payload: JSON with sorted object keys, no whitespace between tokens and unescaped Unicode, encoded as UTF-8. The canonical payload holds at most 4,096 bytes. A caller can verify the digest without the passphrase. A match shows that the file is an unchanged packet. It does not show who made it.

`check` builds the packet again for the same `reader` and `versions` and compares its digest with `sha256`. It fails when a fact was corrected, revoked or expired, or when the reader lost access. On success it repeats the verified `sha256` and the caller's `nonce` (`null` without one) and adds `checked`, the UTC time in ISO 8601 form with seconds. A caller can tie the answer to one packet, one request and one moment.

## Settings

| Variable | Meaning |
| --- | --- |
| `OMOKAGE_HOME` | Store directory. Defaults to `~/.local/state/omokage`. |
| `OMOKAGE_KEY_FD` | A descriptor, 3 or higher, with the passphrase on one line. Each command reads it once. Without it, Omokage prompts on the terminal. |

## What each sibling uses

| Sibling | Uses |
| --- | --- |
| Kurama | `run`, `plan` and `research` take the unchanged output of `context` as `--memory FILE`. Kurama enforces the packet contract above and the digest, and accepts one scope per run. It rejects a packet with an expired fact and a packet file inside a target repository. It stores the pins and the file path, not the packet, and reads the file again before each delivery. Its private run files keep what the models wrote. After approval it prints one plain shell line per packet. The line pipes `reader`, `versions`, `sha256` and a `nonce` to `check` and saves stdout in its run folder. The operator runs it. Kurama requires `current`, the pinned `sha256`, its own `nonce` and a `checked` time from 0 to 900 seconds ago. It relies on exit 2 and empty stdout after a refusal. Kurama never runs Omokage, never reads the store and never holds the passphrase. |
| Shinobi, Niten | Nothing directly. Kurama puts the reader's own packet into the request of the Shinobi researcher or the Niten lead. |
| Shogun | Nothing directly. Kurama passes the planner's packet file with `shogun.py draft --memory FILE`. Shogun's reviewer does not get it. |
| Kagami, Tengu | Nothing. Neither is a reader. |

[CI](../.github/workflows/ci.yml) is the pin list. To move a pin, run `make test-family` against the new sibling commit, then update the workflow in the same pull request.
