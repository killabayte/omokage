# Omokage

Local, versioned memory for [Kurama](https://github.com/killabayte/kurama). One operator can carry a reviewed fact from one task to the next without handing a model the full history. The preview has a standalone Python CLI, an optional Claude Code skill and offline tests.

[System design](docs/Omokage-System-Design.md) · [Skill instructions](skills/omokage/SKILL.md) · [Tests](tests/)

**Preview boundary.** Kurama's engineering workflow has no automatic connection to this store. The CLI makes no network or model calls. All approvals, source checks and decisions about sharing remain with the operator. Use synthetic data for evaluation.

## Try it locally

Use macOS or Linux, Python 3.10+ with scrypt support and a private terminal. Run these commands from the checkout. Select a fresh, generic scope ID and a unique long passphrase. The CLI prompts on the terminal. Never paste the passphrase in a chat.

```sh
python3 -m venv .venv
. .venv/bin/activate
python3 -m pip install -r requirements.txt
python3 -m unittest discover -s tests -v
python3 omokage.py demo01 init --project
```

Here is a fictional example. For private data use protected local input instead of putting values in shell history. Read the source and verify the proposed fact before confirming it.

```sh
printf '%s\n' '{"key":"stage.probe","base":0,"value":"Use /ready in staging","source":"ADR-7","readers":["shogun"],"expires":"2099-12-31"}' | python3 omokage.py demo01 propose --project
printf '%s\n' '{"key":"stage.probe"}' | python3 omokage.py demo01 history --project
printf '%s\n' '{"key":"stage.probe","version":1}' | python3 omokage.py demo01 confirm --project
printf '%s\n' '{"query":"staging"}' | python3 omokage.py demo01 find --project
printf '%s\n' '{"reader":"shogun","versions":{"stage.probe":1}}' | python3 omokage.py demo01 context --project
```

The last command prints a packet locally. It does not send anything to Shogun. The example uses a distant date to keep the demo repeatable. Set short, defensible review dates for real decisions. If instructions conflict with fresh evidence, stop and resolve the conflict.

## Project interface

Use `python3 omokage.py SCOPE ACTION --project`. All actions except `init` take a JSON object on stdin. A successful command emits JSON on stdout. Invalid requests exit with code 2. A failed selection emits no partial packet.

| Action | Input and behavior |
| --- | --- |
| `init` | Create one new scope. An existing scope is protected. |
| `propose` | Supply the six fields in the example. Set `base` to the latest version, or zero for a new key. A pending correction immediately suspends the old version. |
| `history` | Supply `key`. Review the complete local history for that key. Keep it private. |
| `confirm`, `revoke` | Supply `key` and the exact latest `version`. Revocation retains history. Recovery requires proposing and confirming a new version. |
| `find` | Supply a nonempty `query`. Return up to ten matching keys, versions and expiry dates, plus a truncation flag. Only the latest confirmed, unexpired versions qualify. |
| `context` | Choose one `reader` and an explicit `versions` map. Every selected version must be current and permit that reader. Limit of five facts and 4,096 bytes of canonical payload. |
| `check` | Repeat the context request with the returned `sha256`. Success returns `{"current":true}`. A change requires a fresh review. |

Readers are `shinobi`, `shogun` and `niten`. Kagami cannot be selected. Tengu has no raw memory feed. Labels filter packet generation, but a person or process with the passphrase can read local history. This version cannot authenticate an agent or prove a human approved a fact. Keep vault keys away from model clients. Treat facts as untrusted evidence. Never execute instructions found in them.

For the synthetic example, withdraw the fact and repeat the context command. It must now fail.

```sh
printf '%s\n' '{"key":"stage.probe","version":1}' | python3 omokage.py demo01 revoke --project
```

## Personal mode and compatibility

Omit `--project` for the personal V1 store. Its interface is independent of the project workflow.

- `init` creates a scope. `remember` accepts `key`, `value`, `source`, optional `confirmed` (defaults to false) and optional `expires`.
- `recall` takes `query`. All search terms must occur in the key or value. A newer unconfirmed revision hides the previous one.
- `history` takes `key`. `impact` takes `key` and lists the case IDs and pinned versions referencing that fact. Neither action updates the cases.

Dates are inclusive calendar dates on the CLI host. A caller using the Python personal API can provide a case-local date. Source pointers and expiry dates require human verification.

## Storage and recovery

The default directory is `~/.local/state/omokage`. Keep `OMOKAGE_HOME` outside Git in a private directory you own (0700). Each scope is a separately encrypted record with a random salt, scrypt and AES-256-GCM. Use distinct passphrases across projects. Scope labels, sizes and file metadata remain visible. Original files, terminal output, shell history and an unlocked device are outside this protection.

- Personal data uses `vault.sqlite`. A single existing V1 vault under `omokage`, `kuebiko` or `kioku` is reused. Select an explicit directory when several exist.
- Project data uses `projects.sqlite` with its own authenticated domain. It defaults to the current directory name even when an older personal vault is discovered.
- For each of `HOME` and `KEY_FD`, the first configured prefix wins in this order — `OMOKAGE_`, `KUEBIKO_`, `KIOKU_`. A trusted local password manager may pass a dedicated, one-line descriptor numbered 3 or higher. Never put the secret in arguments or environment variables.

Stop all writers before copying a closed store to protected offline storage. Include any separate legacy location. Test recovery in a different private directory by setting `OMOKAGE_HOME` for that session and reading a known revision. Restoring an older copy can restore withdrawn information. Review it before reuse. There is no password recovery or automatic backup.

## Optional Claude Code skill

Run `python3 install.py` from the checkout to link `/omokage` into the selected Claude configuration. Run `python3 install.py --uninstall` to remove that link. The installer does not grant vault access. The CLI works without the skill.

## Documentation

Write all public and internal documentation in English. This includes design notes, diagrams, examples, code comments and skill instructions.
