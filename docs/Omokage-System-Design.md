# Omokage system design

**Long-term memory for Kurama · Design preview · December 18, 2026 · v0.1.0-preview.1**

Omokage lets an operator reuse a reviewed fact across tasks without giving a model access to the full history. The operator selects one project, one recipient and the exact revisions needed for a step. Kurama remains responsible for the workflow. The operator keeps the passphrase.

| Available in the preview | Proposed for the Hakke pilot |
| --- | --- |
| Separate stores for personal cases and projects, local search, confirmation and revocation, per-recipient context packets, digest checks and case impact reports | Bind selected facts to plan approval, check the original sources again and measure the effect on real tasks |
| A standalone CLI and instructions for Claude Code. The Python CLI makes no network or model calls and requires no background service. | An opt-in adapter for the Kurama orchestration engine. Automatic delivery to models and multi-user access remain out of scope. |

## 1. Two decisions the operator needs to make

### Can a project reuse an earlier decision?

A team chose a readiness probe path last month. When a new task arrives, Shogun could repeat the investigation or rely on a decision that has since changed. A useful record identifies the decision, its source, who may use it and when it needs another review.

In the example, ADR-7 specifies `/ready` for staging. The operator checks ADR-7 and approves the fact for Shogun. Later, someone proposes a different path. Omokage immediately stops returning the old revision while the correction is pending. The old decision remains available in local history.

If a plan relied on the previous path, the operator should review that plan again. Pausing an active run automatically requires the proposed Hakke adapter.

### Which personal cases depend on a corrected fact?

One personal fact can appear in several applications. Before changing it, the operator can run `impact` to see which cases reference it and which revision each case uses. The command returns case IDs and revision numbers only. Correcting a fact leaves existing documents and approvals untouched. Each affected case needs a separate review.

## 2. System boundaries

The preview assumes one workstation, one trusted operator and multiple isolated projects. Give each organization and project pair its own opaque scope ID and distinct passphrase. Prefer separate storage directories for different organizations. The operator selects the scope explicitly. Omokage never infers it from the working directory, Git remote or customer name.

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
    C -.-> H["Hakke · proposed adapter"]
    H -.-> R["One permitted skill"]
```

Solid arrows show local operations available today. Dotted arrows show the proposed handoff. The CLI writes a packet to standard output. Sending it to an external model requires a separate decision, even if the operator has already confirmed every fact.

## 3. What each component may receive

| Component | Relevant information | Boundary |
| --- | --- | --- |
| Kurama / Hakke | Proposed run metadata includes the selected scope, revisions and digest. | The engine coordinates steps. Keep the vault key and full history outside the engine. |
| Shinobi | References to known sources and earlier research questions | Check dates and applicability against the original sources. |
| Shogun | Confirmed constraints and earlier decisions | Compare them with the current request and code. Stop on a conflict. |
| Niten | Facts needed for the current stage and explicitly permitted for Niten | The approved plan still limits what Niten may do. |
| Kagami | No direct memory packet | Derive acceptance criteria from the task first. Then inspect the plan, result and evidence under the existing acceptance protocol. |
| Tengu | Aggregate evaluation metrics in a future pilot | No raw fact values or history through the packet interface. |
| Tenjin and Akatsuki | Personal case data through the local case coordinator | Neither is a project packet recipient. Omokage runs independently of both. |

The CLI checks the requested `reader` when generating a packet. The reader name filters results without authenticating the calling process. Anyone with the passphrase can use local history. Keep keys out of model environments. A plan may still reflect earlier decisions even when Kagami receives no direct packet. The pilot must test that indirect influence separately.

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

After confirming the first revision in the [README walkthrough](../README.md#try-it-locally), the operator can request a packet for Shogun.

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

To reproduce the digest, sort the facts by key and serialize the payload with sorted JSON object keys, no separator whitespace and unescaped Unicode encoded as UTF-8. Hash those bytes with SHA-256. The CLI's `check` command rebuilds the packet for the same `reader` and `versions` and compares its digest with the supplied `sha256`. A match establishes consistency with the current selection. Authenticate the sender and verify the source separately.

### Proposed Hakke integration

Leave this integration disabled by default.

1. Before planning, the operator binds the run to a project and selects relevant revisions. Show what each recipient would receive. Verify the facts against current sources before authorizing any disclosure.
2. Include each packet's scope, recipient, version map and digest in the material covered by plan approval. Keep raw fact values and source documents out of routine logs.
3. Before implementation and after resuming a run, call `check` with the pinned digest. Independently inspect the source document or code revision. Use only the reviewed snapshot. If it changed, pause the dependent stage and request another review.
4. A run started without memory can continue when Omokage is unavailable. If the approval depended on memory, continuing without that input requires replanning and fresh approval.
5. At completion, the operator may propose one verifiable lesson. Do not automatically store model output, accept a suggestion or turn a Kagami verdict into a standing rule.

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

**Recovery drill.** Stop writers, close clients and copy the storage directories to protected offline storage. Include any personal vault discovered in a legacy location. Restore into a new private directory and leave the working copy untouched. Check revision history, case references and revocations. Back up original documents separately. A future backup service for a live database should use the SQLite Online Backup API.

**Rollback.** Disable any adapter and preserve a closed backup. The previous client can still use the personal database. It cannot read project memory. Retain the project database for the next upgrade. Review approvals that relied on project facts before resuming work.

## 8. Pilot evaluation

| Stage | What to measure | Acceptance criteria |
| --- | --- | --- |
| Local preview | Confirmation, revocation, scope separation, expiry, recovery and personal case compatibility | No packet is returned for a denied reader, an obsolete revision or the wrong scope in the control cases. |
| Shogun | Run each task twice with the same inputs, model and budget. Use memory in one run only. | Current decisions reduce repeated questions or manual entry. Stale decisions never lead to an incorrect approval. |
| Niten and Shinobi | Human effort, end-to-end time, model calls, input tokens, errors and unnecessary disclosures | Show a measurable benefit for each recipient while preserving existing checks. |
| Kagami independence | Repeat the same defect with and without a misleading fact in memory. | The initial reviewer request excludes the hint. The reviewer finds the defect in both runs. |

Start with three paired examples. Use a valid readiness probe decision, a decision that conflicts with the current code and an identically named key in another project. Report time saved on an individual step separately from any change in end-to-end time.

**Deferred work.** Vector search, a shared server, background access to conversations, multi-user access, automatic learning, synchronization, permanent deletion from backups and shared agent access to the database all need a measured use case before implementation.

## Implementation and references

- [Storage and CLI](../omokage.py), [project tests](../tests/test_project.py) and [personal memory tests](../tests/test_memory.py)
- [Python scrypt](https://docs.python.org/3/library/hashlib.html#hashlib.scrypt) and [AESGCM in cryptography](https://cryptography.io/en/latest/hazmat/primitives/aead/#cryptography.hazmat.primitives.ciphers.aead.AESGCM)
- [SQLite Online Backup API](https://www.sqlite.org/backup.html)
- [Kurama](https://github.com/killabayte/kurama) is a separate project. The preview leaves its code, model choices and acceptance rules unchanged.
