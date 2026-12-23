# Ideas

One O number per cause. Done means implemented on a candidate branch until the owner merges it. Keep the next check with each open item.

| ID | Owner and source | Status | Decision |
| --- | --- | --- | --- |
| O1 | Omokage | Done | 1.0.0 derives keys with scrypt from `cryptography`. Python 3.9 with LibreSSL works. Old records stay readable. |
| O2 | Omokage | Done | The owner removed the earlier project names in 1.0.0. `OMOKAGE_HOME` can still point at an old folder. |
| O3 | Omokage and Kurama R22 | Done | Kurama takes packets as files, checks the digest without the key and binds them to approval. The operator runs `check`, and Kurama reads the saved result. Next check: the first real run with memory. |
| O4 | Omokage and Kurama | Open | Each packet needs its own `check` command and passphrase entry. Count packets per run in five real runs before adding one check for a whole run. |
| O5 | Omokage, design section 8 | Open | Run the three paired examples with and without memory. Report time, calls and wrong approvals before any claim of benefit. |
| O6 | Kagami | Open | Only the Shogun planner gets Shogun's packet. A plan or brief can still repeat a fact, and Kagami's second turn reads the plan. Repeat one defect with and without a misleading fact before changing anything. |
| O7 | Omokage | Rejected | No guards for planted links, hostile files or a competing operator. Same decision as Kurama R12. Revisit only if the threat model changes. |
| O8 | Omokage, issue #3 | Done | `impact` lists the personal cases that pin a fact, and no action of the CLI writes a case. In a store that only this CLI wrote the list is always empty, and the skill asks for `impact` before a correction, so an operator could read the empty list as proof that nothing depends on the fact. The README and the skill now say what the list can show. A store that already holds case records is read as before. The skill denies `Edit`, `Write` and `NotebookEdit`, because every private write belongs to the operator. Shell and read access stay, so the ban alone does not enforce that boundary. |
