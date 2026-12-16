# Build 91 · 3.1.94

The replacement candidate keeps installation code 91, Room 58 and Alembic 0105.
It adds one optional release path for the shop Redmi on Build 90 (3.1.84).
The earlier 3.1.93 tag, signed bytes and release evidence retain their original identities.

## When the tablet reports two pending items

Only the root-reviewed, unchanged installation row can use this path. Its
tenant, terminal, count of two, timestamps and row fingerprint must match. The
installer reads the tablet before and after the fleet and business queries. It
verifies the normal close from that same installation, the latest shift, the
absence of an active shift or game, the complete reviewed fleet and its write
guards. A different installation or changed count needs fresh review. The
previous known-zero admission still takes schema version 1. The retained-work
candidate also accepts a later real zero report after a successful sync from
that exact Build 90 installation, with the reviewed close and historical fleet
still verified. Staging may refresh its observed state under the same sealed
evidence and APK without rebuilding.

Use the normal Build 91 installer with a root-owned, mode 0600
`BUILD91_UPGRADE_EVIDENCE`. Schema version 2 adds `retained_work_evidence` and
its SHA-256. Its referenced document has schema version 1, candidate revision,
source archive SHA-256, the exact selected nonzero fleet row, shift ID and
normal-close audit ID. Supply absolute paths and SHA-256 digests for
`reviewed_fleet`, `ci_manifest`, `offline_upgrade`, `before_offline`,
`after_offline` and `replay_receipt`. All files use the same private evidence
permissions and secure ownership of parent directories. Keep shop identifiers
and captures on the release host.

The replay receipt comes from the protected release job's
`build91-replay-<attempt>` artifact. Reproduce it from the accompanying JUnit
report using `scripts/build91_replay_receipt.py` and the exact commit, run and
attempt. The signed in-place offline exercise uses the previously offered
Build 90 APK and the exact replacement CI artifact. It compares actual
the typed row counts and hashes of all 90 Room database tables as well as
before/after saved sale, line, held bill and payment
fixtures after two cold launches. The two real pending items contain private
device data unavailable to the server. A count alone cannot identify them.

Stage the signed optional APK through the normal production staging tool.
Staging binds the artifact, reviewed admission, shop and observed state to an
append-only audit receipt. The existing authorized Owner activation checks
public APK bytes and runtime parity and rechecks shop state under database
locks in the transaction that switches the offer. If a writer is active or
evidence changes, the previous offer stays active. Hosting the new offer does
not acknowledge, delete or synchronize the tablet's work.

Verify the public compatibility response as Build 90, stream and hash the full
APK, then look for a real installation heartbeat or update event. A compatible
offer establishes what the server would return on the tablet's next check.
