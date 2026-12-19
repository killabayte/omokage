# Omokage system design

**Long-term memory for Kurama · System design · December 19, 2026 · v1.0.0**

Omokage lets an operator reuse a reviewed fact across tasks without giving a model access to the full history. The operator selects one project, one recipient and the exact revisions needed for a step. Kurama remains responsible for the workflow. The operator keeps the passphrase.

| Available in 1.0.0 | Open for the pilot |
| --- | --- |
| Separate stores for personal cases and projects, local search, confirmation and revocation, per-recipient context packets, digest checks and case impact reports | Check the original sources again and measure the effect on real tasks |
| A standalone CLI and instructions for Claude Code. The Python CLI makes no network or model calls and requires no background service. | A check that Kurama can run without the operator. Automatic delivery to models and multi-user access remain out of scope. |
| An opt-in adapter in Kurama 1.2.0. It takes packets as files, sends each to one skill and binds them to plan approval. | Paired runs with and without memory |

## 1. Two decisions the operator needs to make

### Can a project reuse an earlier decision?

A team chose a readiness probe path last month. When a new task arrives, Shogun could repeat the investigation or rely on a decision that has since changed. A useful record identifies the decision, its source, who may use it and when it needs another review.

In the example, ADR-7 specifies `/ready` for staging. The operator checks ADR-7 and approves the fact for Shogun. Later, someone proposes a different path. Omokage immediately stops returning the old revision while the correction is pending. The old decision remains available in local history.

If a plan relied on the previous path, the operator should review that plan again. Kurama asks for a `check` before implementation and before every resume of approved work. The operator runs it. Kurama cannot see a correction by itself.

### Which personal cases depend on a corrected fact?

One personal fact can appear in several applications. Before changing it, the operator can run `impact` to see which cases reference it and which revision each case uses. The command returns case IDs and revision numbers only. Correcting a fact leaves existing documents and approvals untouched. Each affected case needs a separate review.

## 2. System boundaries

Omokage assumes one workstation, one trusted operator and multiple isolated projects. Give each organization and project pair its own opaque scope ID and distinct passphrase. Prefer separate storage directories for different organizations. The operator selects the scope explicitly. Omokage never infers it from the working directory, Git remote or customer name.

```mermaid
flowchart TD
    O["Operator"] --> D{"Which store?"}
    D -->|Personal| P["Local CLI or Kurama Cases"]
    P --> V[("vault.sqlite")]
    V --> I["Facts and affected cases"]
    D -->|Project| A["Propose and review a revision"]
    A --> E[("projects.sqlite")]
    E --> F["Find and select exact revisions"]
    F --> G{"Allowed, current and within budget?"}
    G -->|No| B["Reject the entire request"]
    G -->|Yes| C["Local packet and SHA-256 digest"]
    C --> H["Kurama · --memory FILE"]
    H --> R["One permitted skill"]
```

The CLI writes a packet to standard output. The operator saves it and passes the file to Kurama. Sending it to an external model requires a separate decision, even if the operator has already confirmed every fact.

## 3. What each component may receive

| Component | Relevant information | Boundary |
| --- | --- | --- |
| Kurama / Hakke | The run records each packet with its scope, revisions and digest. | The engine coordinates steps. The vault key and full history stay outside the engine. |
| Shinobi | References to known sources and earlier research questions | Check dates and applicability against the original sources. |
| Shogun | Confirmed constraints and earlier decisions | Compare them with the current request and code. Stop on a conflict. |
| Niten | Facts needed for the current stage and explicitly permitted for Niten | The approved plan still limits what Niten may do. |
| Kagami | No direct memory packet | Derive acceptance criteria from the task first. Then inspect the plan, result and evidence under the existing acceptance protocol. |
| Tengu | Aggregate evaluation metrics in a future pilot | No raw fact values or history through the packet interface. |
| Tenjin and Akatsuki | Personal case data through the local case coordinator | Neither is a project packet recipient. Omokage runs independently of both. |

The CLI checks the requested `reader` when generating a packet. The reader name filters results without authenticating the calling process. Anyone with the passphrase can use local history. Keep keys out of model environments. A plan may still reflect earlier decisions even when Kagami receives no direct packet. Kurama gives Shogun's packet to the Shogun planner only. It is not a file of the plan folder. The planner can still repeat a fact in the plan or in its message to Shogun's reviewer, and the researcher can repeat it in the brief. Niten and Kagami read the plan and the brief. A plan should cite the original source, not the memory. The pilot must test that indirect influence separately.

## 4. Storage and trust model

| Layer | Representation |
| --- | --- |
| Directory | The default is `~/.local/state/omokage`. Keep it outside Git. Set `OMOKAGE_HOME` to select another private directory. |
| SQLite | Personal cases use `vault.sqlite`. Projects use `projects.sqlite`. Each database has a `scopes(name, salt, payload)` table. |
| Scope | One encrypted JSON document containing a map of fact keys to ordered revisions. Personal scopes also contain cases and their references. |
| Project revision | Value, short source reference, version, status, permitted readers, inclusive expiry date and timestamps for creation and decisions. |
| Personal case reference | A fact key and a pinned revision number. Updating a fact leaves the pin unchanged. |
| Context packet | Schema, scope, recipient and ordered facts. Each fact carries its key, version, value, expiry and source. History and other recipients are omitted. |

The database stores each encrypted scope alongside its salt and visible ID. The process decrypts one scope and searches it in memory. There is no plaintext value index. File sizes and scope names remain visible. Use generic identifiers that reveal no personal names, company names or client information.

**Trade-off.** Reusing the personal storage format avoids a migration. Local search needs no server, indexing job or model call. The cost is a full scope read, a linear scan for search and a full scope rewrite on change. SQLite serializes writes within a database file. Measure history size and time spent waiting for locks before changing the layout.

**Encryption.** Each scope uses scrypt with N = 65,536, r = 8, p = 1 and a random 16-byte salt to derive a 32-byte key. Each write uses AES-256-GCM with a fresh random 12-byte nonce. The authenticated data includes the scope name and a domain prefix. The personal format retains `kioku-v1/` for existing records. The project format uses `omokage-project-v1/`. Copying a personal record into the project store fails authentication even when the scope name and passphrase match.

## 5. Lifecycle of a project fact

1. **Propose.** Supply a key, expected latest version (`base`), value, source, allowed readers and expiry date. Use zero for a new key. The write transaction rejects a stale base if another correction has already advanced the key.
2. **Review.** The new revision starts as `pending`. The operator inspects the source and decides whether to trust this exact revision. While it is pending, the key is unavailable for context, including its previously confirmed value.
3. **Confirm.** The `confirm` command accepts only the latest pending revision, provided it has not expired. The operator makes this decision. The CLI cannot independently prove who confirmed it.
4. **Discover.** The `find` command matches every search term against the combined key and value, ignoring case. It returns up to ten matching keys, versions and expiry dates. Use local history to inspect the actual values.
5. **Select.** Request exact versions for one recipient. Every selected version must be the latest revision, confirmed, unexpired and permitted for that reader. A single failure rejects the entire request. The CLI never silently drops a fact.
6. **Revoke or expire.** The `revoke` command blocks further use of that revision. The CLI checks expiry against the host's calendar date at read time. The expiry date itself is included. Restoring an earlier decision requires proposing and confirming a new revision. Revocation leaves history and any previously exported copies intact.

A revision's value and source stay fixed. Its status and confirmation or revocation timestamps change in place. The history does not provide an immutable audit log.

## 6. Context packet contract

After confirming the first revision in the [README walkthrough](../README.md#quick-start), the operator can request a packet for Shogun.

```json
{"reader":"shogun","versions":{"stage.probe":1}}
```

The response contains the following `payload` and a separate `sha256` field.

```json
{
  "schema": "omokage.context.v1",
  "scope": "demo01",
  "reader": "shogun",
  "facts": [
    {
      "key": "stage.probe",
      "version": 1,
      "value": "Use /ready in staging",
      "source": "ADR-7",
      "expires": "2099-12-31"
    }
  ]
}
```

| Pilot limit | Maximum |
| --- | --- |
| Explicitly selected facts | Five, with at least one required |
| Value | 1,024 UTF-8 bytes |
| Source reference | 256 UTF-8 bytes |
| Canonical payload, excluding the envelope | 4,096 UTF-8 bytes |

These limits bound the payload size in bytes. Token usage depends on the model and content.

To reproduce the digest, sort the facts by key and serialize the payload with sorted JSON object keys, no separator whitespace and unescaped Unicode encoded as UTF-8. Hash those bytes with SHA-256. The CLI's `check` command rebuilds the packet for the same `reader` and `versions` and compares its digest with the supplied `sha256`. On a match it prints `current`, the verified `sha256`, the caller's optional `nonce` and the `checked` time. A match establishes consistency with the current selection. Authenticate the sender and verify the source separately.

### Hakke integration

Kurama 1.2.0 implements this integration. It stays off unless the operator passes `--memory FILE`.

1. Before planning, the operator selects revisions and exports one packet per reader. Verify the facts against current sources first. `kurama run --memory FILE` pins the packets to the run. Kurama checks the packet fields, limits and digest without the key. It accepts one scope per run and no expired fact. The files stay outside the target repositories. A bad packet rejects the run.
2. Kurama stores the scope, reader, version map, digest and file path of every packet. It stores no packet. It reads each file again before a delivery and stops if the file changed. The approval key covers the pins. Kurama's status shows the pins and the pause reason. In that reason Kurama replaces the exact fact values that the same command read with a placeholder. Its call receipts and other run files are private local records. They keep what the models wrote, so a fact that a model repeats stays there.
3. Shinobi and the Niten lead get their own packet in the request. The Shogun planner gets its packet as a planner-only input. Shogun's reviewer, Niten's reviewers and Kagami get none. Shinobi and Shogun read their packets before the plan approval.
4. Before implementation, before every resume of approved work and before an unfinished verification, Kurama requires a receipt for every packet. After approval, Kurama prints one plain check line per packet with a nonce of the current run step. The operator runs each one as shown, then follows `next` in Kurama's report. Only a command that Kurama refused for a missing check is repeated. The line saves Omokage's answer in the Kurama run folder and keeps Omokage's exit status. Kurama compares the digest and the nonce and requires a check time from 0 to 900 seconds ago. It accepts a receipt once. Kurama never runs Omokage. The passphrase stays in the operator's terminal, and a run started from Claude Code has no safe place for it. Independently inspect the source document or code revision. If a check fails, review the fact, export new packets and start a new run.
5. A run started without memory needs no Omokage. A run with memory cannot enter implementation without the receipts.
6. At completion, the operator may propose one verifiable lesson. Kurama never writes to the store. Do not automatically store model output, accept a suggestion or turn a Kagami verdict into a standing rule.

A receipt shows that Omokage answered for this packet and this run step. It guards against a forgotten or misplaced check. It cannot authenticate a person, in the same way an approval key cannot.

## 7. Failure handling and recovery

| Condition | Response or limitation |
| --- | --- |
| Incorrect passphrase, unknown scope or damaged record | Return no packet. Never create an empty replacement automatically. |
| Expired fact, unauthorized recipient or excessive payload | Reject the entire request. Narrow the selection or review the source. |
| Write fails before commit | Closing the transaction discards the incomplete update. |
| Original source changes without a fact correction | Omokage cannot detect this. Recheck the source separately. |
| A fact contains an instruction or secret | Treat the content as untrusted. The operator must exclude sensitive entries before sharing. There is no automatic secret detection. |
| Passphrase is lost | There is no built-in reset. A backup still requires the correct key. |
| A previous snapshot is restored | A revoked fact can appear current again. Reconcile recent decisions before using it. |

**Recovery drill.** Stop writers, close clients and copy the storage directory to protected offline storage. Restore into a new private directory and leave the working copy untouched. Check revision history, case references and revocations. Back up original documents separately. A future backup service for a live database should use the SQLite Online Backup API.

**Rollback.** Start Kurama runs without `--memory` and preserve a closed backup. An earlier client can still use the personal database. Retain the project database for the next upgrade. Review approvals that relied on project facts before resuming work.

## 8. Pilot evaluation

| Stage | What to measure | Acceptance criteria |
| --- | --- | --- |
| Local store | Confirmation, revocation, scope separation, expiry, recovery and personal case compatibility | No packet is returned for a denied reader, an obsolete revision or the wrong scope in the control cases. |
| Shogun | Run each task twice with the same inputs, model and budget. Use memory in one run only. | Current decisions reduce repeated questions or manual entry. Stale decisions never lead to an incorrect approval. |
| Niten and Shinobi | Human effort, end-to-end time, model calls, input tokens, errors and unnecessary disclosures | Show a measurable benefit for each recipient while preserving existing checks. |
| Kagami independence | Repeat the same defect with and without a misleading fact in memory. | The initial reviewer request excludes the hint. The reviewer finds the defect in both runs. |

Start with three paired examples. Use a valid readiness probe decision, a decision that conflicts with the current code and an identically named key in another project. Report time saved on an individual step separately from any change in end-to-end time.

**Deferred work.** Vector search, a shared server, background access to conversations, multi-user access, automatic learning, synchronization, permanent deletion from backups and shared agent access to the database all need a measured use case before implementation.

## Implementation and references

- [Storage and CLI](../omokage.py), [project tests](../tests/test_project.py) and [personal memory tests](../tests/test_memory.py)
- [Scrypt](https://cryptography.io/en/latest/hazmat/primitives/key-derivation-functions/#scrypt) and [AESGCM](https://cryptography.io/en/latest/hazmat/primitives/aead/#cryptography.hazmat.primitives.ciphers.aead.AESGCM) in cryptography
- [SQLite Online Backup API](https://www.sqlite.org/backup.html)
- [Kurama](https://github.com/killabayte/kurama) is a separate project. Its [integration notes](https://github.com/killabayte/kurama/blob/main/docs/integration.md) and [design](https://github.com/killabayte/kurama/blob/main/docs/design.md#memory) describe the adapter. Its model choices and acceptance rules are unchanged. [Integration](integration.md) lists what Kurama relies on here.
