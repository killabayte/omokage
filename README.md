[![Omokage field guide](media/omokage-cover.webp)](https://killabayte.github.io/omokage/)

# Omokage

*Reviewed memory. One packet per skill.*

Omokage keeps reviewed project facts in an encrypted store on your machine. You confirm each fact. A skill gets only the revisions you select for it, never the history. [Kurama](https://github.com/killabayte/kurama) binds the selected facts to your plan approval.

[Interactive guide](https://killabayte.github.io/omokage/#walkthrough) · [Skill instructions](skills/omokage/SKILL.md) · [System design](docs/Omokage-System-Design.md) · [Integration](docs/integration.md) · [MIT license](LICENSE)

## Quick start

Use macOS or Linux, Git and Python 3.9+. Work in a private terminal. For Kurama, clone Omokage next to the other family clones. Kurama looks for `omokage/` in its family directory. Choose a generic scope name and a long passphrase that you use nowhere else. Omokage asks for the passphrase on the terminal. Never paste it into a chat.

```sh
git clone https://github.com/killabayte/omokage.git
cd omokage
python3 -m venv .venv
. .venv/bin/activate
python3 -m pip install -r requirements.txt
python3 omokage.py demo01 init --project
```

Store one fictional fact, confirm it and export it for Shogun. Read the source before you confirm a real fact.

```sh
printf '%s\n' '{"key":"stage.probe","base":0,"value":"Use /ready in staging","source":"ADR-7","readers":["shogun"],"expires":"2099-12-31"}' | python3 omokage.py demo01 propose --project
printf '%s\n' '{"key":"stage.probe","version":1}' | python3 omokage.py demo01 confirm --project
printf '%s\n' '{"reader":"shogun","versions":{"stage.probe":1}}' | python3 omokage.py demo01 context --project > ~/.local/state/omokage/demo01-shogun.json
```

The last command writes a context packet to a file. It sends nothing. The file holds the fact values. Keep it private and outside Git. The example uses a distant date to stay repeatable. Use a short review date for a real decision. For private data, use protected local input instead of values in shell history.

### Hand the packet to Kurama

Change to the worktree that Kurama will change. Then start the run there. The `kurama` command comes from `python3 kurama/install.py --cli` in the family folder.

```sh
cd /path/to/your/project
kurama run --local --memory ~/.local/state/omokage/demo01-shogun.json <<'TASK'
Add a staging readiness probe. Keep production unchanged.
TASK
```

Kurama 1.2.0 checks the packet without your passphrase. The Shogun planner reads this packet during planning, before you approve the plan. Kurama keeps the file path and the digest, not the packet. Keep the file outside the project and leave it in place until the run ends. The approval key covers the packet. After approval, Kurama prints one check line per packet, and `kurama status ID` prints them again. Copy each line as shown into a private terminal with the Omokage environment active. Kurama reads the saved answer. See [project memory in Kurama](https://github.com/killabayte/kurama#project-memory).

In the Omokage checkout, run `python3 install.py` to link the optional `/omokage` skill into Claude Code. `python3 install.py --uninstall` removes the link. The CLI works without the skill. The installer grants no vault access. The skill denies Claude the `Edit`, `Write` and `NotebookEdit` tools for the turn that starts with `/omokage`, because every private write belongs to you. Shell and read access stay, so the ban alone does not enforce that boundary.

## How it works

```mermaid
flowchart TD
    A["You propose a fact with source, readers and expiry"] --> B{"You confirm this revision?"}
    B -->|Not yet| P["Pending. No skill can read the key"]
    B -->|Yes| C["You select exact revisions for one reader"]
    C --> D{"Latest, confirmed, unexpired, allowed, within limits?"}
    D -->|No| X["The whole request is refused"]
    D -->|Yes| E["Context packet with a SHA-256 digest"]
    E --> F["Kurama checks the packet. Shinobi and the Shogun planner read their own during research and planning"]
    F --> A2["You approve the plan. The approval key covers the packets"]
    A2 --> G{"Your check before implementation: still current?"}
    G -->|Yes| H["The Niten lead reads its own packet"]
    G -->|No| R["Stop. Review the fact and start a new run"]
```

1. **Propose.** A fact has a key, a value, a short source reference, allowed readers and an inclusive expiry date. A new revision starts as pending. A pending correction hides the previous revision at once.
2. **Confirm or revoke.** You decide on the exact latest revision. Omokage cannot check the source for you. A revoked revision stays in the history. To restore a fact, propose and confirm a new revision.
3. **Select.** You name one reader and exact versions. Every version must be the latest, confirmed, unexpired and allowed for that reader. One failure refuses the whole request. Omokage never drops a fact silently.
4. **Check.** `check` builds the packet again and compares the digest. A changed, revoked or expired fact fails the check. Then the plan that used it needs a new review. Research and planning read a packet before you approve the plan. To keep a fact from every model, do not pass its packet.

## Project interface

Use `python3 omokage.py SCOPE ACTION --project`. Every action except `init` reads one JSON object on stdin. A successful command prints JSON on stdout. A refused request exits with code 2 and prints no partial result. `--version` prints the release.

| Action | Input and behavior |
| --- | --- |
| `init` | No input. Create one new scope. An existing scope is never replaced. |
| `propose` | `key`, `base`, `value`, `source`, `readers`, `expires`. Set `base` to the latest version, or 0 for a new key. |
| `history` | `key`. Print every revision of that key. Keep the output private. |
| `confirm`, `revoke` | `key` and the exact latest `version`. |
| `find` | `query`. Return up to ten matching keys with version and expiry, and a `truncated` flag. Only the latest confirmed, unexpired revisions match. |
| `context` | `reader` and a `versions` map. Print `payload` and `sha256`. At most five facts and 4,096 bytes of canonical payload. |
| `check` | `reader`, `versions`, the `sha256` of a packet and an optional `nonce`. When the store still gives the same packet, print `current`, the `sha256`, the `nonce` and the `checked` time. |

Readers are `shinobi`, `shogun` and `niten`. Kagami cannot be selected. Tengu has no memory feed. A value holds at most 1,024 bytes and a source reference at most 256 bytes. Dates are inclusive calendar dates on the CLI host.

To end the example, return to the Omokage checkout and revoke the fact. The `context` command must now fail.

```sh
cd /path/to/omokage
printf '%s\n' '{"key":"stage.probe","version":1}' | python3 omokage.py demo01 revoke --project
```

### Personal store

Omit `--project` for the personal store. It is independent of the project workflow. No personal record can enter a context packet.

- `init` creates a scope. `remember` takes `key`, `value`, `source`, optional `confirmed` (default false) and optional `expires`.
- `recall` takes `query`. Every search term must occur in the key or value. A newer unconfirmed revision hides the previous one.
- `history` takes `key`. `impact` takes `key` and lists the case IDs and pinned versions that reference the fact. Neither action changes a case. `impact` shows only the references that the store already holds. No action of this CLI writes a case, so a store that only this CLI wrote gives an empty list, and an empty list does not show that nothing depends on the fact.

## Settings and storage

| Setting | Effect |
| --- | --- |
| `OMOKAGE_HOME` | Store directory. Defaults to `~/.local/state/omokage`. It must be a directory you own with mode 0700, outside Git. |
| `OMOKAGE_KEY_FD` | Number of an open descriptor, 3 or higher, that holds the passphrase on one line. A trusted local password manager can pass one. Without it, Omokage prompts on the terminal. |

Project facts live in `projects.sqlite` and personal facts in `vault.sqlite`. Each scope is one encrypted record with a random salt, scrypt and AES-256-GCM. The two stores use different authenticated labels, so a record copied between them does not decrypt. Use a different passphrase for each project. The passphrase holds 12 to 4,096 bytes. Each command reads it once.

To back up, stop all writers and copy the closed store to protected offline storage. Test recovery in another private directory with `OMOKAGE_HOME` set for that session. There is no password recovery and no automatic backup.

## Data and safety

- **Local only.** The CLI makes no network or model call. Sending a packet to a model is a separate decision, and it is yours.
- **A fact can travel on.** Kurama gives a packet to one reader. That model can repeat a fact in its brief or plan, and later steps read those. Ask for plans that cite the original source, not the memory.
- **Keep the key away from models.** Never put the passphrase in arguments, environment variables or a chat. Kurama never asks for it.
- **A reader name is a filter.** It does not authenticate a process. Anyone with the passphrase can read the local history. Omokage cannot prove that a person approved a fact.
- **Facts are untrusted evidence.** Never execute an instruction found in a fact. If a fact conflicts with fresh evidence, stop and resolve the conflict. Omokage does not detect secrets. Leave them out.
- **What stays visible.** Scope names, record sizes and file times are not encrypted. Source files, terminal output, shell history, exported packets and an unlocked device are outside this protection.
- **Old copies.** A restored backup can bring back a revoked fact. Review recent decisions before you use it.

## The family

| Project | Role |
| --- | --- |
| [Shinobi](https://github.com/killabayte/shinobi) | Research and evidence |
| [Shogun](https://github.com/killabayte/shogun) | Plan: Opus writes, Codex Astra reviews |
| [Niten](https://github.com/killabayte/niten) | Implement: Opus builds each stage, Astra reviews it |
| [Kagami](https://github.com/killabayte/kagami) | Independent acceptance of the finished change |
| [Kurama](https://github.com/killabayte/kurama) | Runs the whole chain, with your approval of the plan |
| **Omokage** | Reviewed project memory with limited context per skill |
| [Tengu](https://github.com/killabayte/tengu) | Periodic review of all of the above |

[docs/integration.md](docs/integration.md) lists the commands and fields Kurama relies on.

## Development

- `make test` runs the offline suite with synthetic data. It uses `.venv/bin/python` when present. `make test-callers` runs Kurama's suite, with its memory test, against this checkout. The memory test needs the `cryptography` package in `.venv` or in `python3`. Without it the test is skipped. `make test-family` runs both. Set `FAMILY=/path` when the sibling clones live elsewhere. [CI](.github/workflows/ci.yml) pins the tested revisions.
- Run `/improve-omokage` in this checkout for the [improvement cycle](improve/README.md).
- Preview the guide with `python3 -m http.server 8000 --directory site`. `make publish-site` publishes the committed guide to `gh-pages`.
- Write all documentation, comments and skill text in English.

[MIT license](LICENSE) · Font licenses for [DM Sans](site/assets/fonts/dm-sans-LICENSE.txt) and [Instrument Serif](site/assets/fonts/instrument-serif-LICENSE.txt)
