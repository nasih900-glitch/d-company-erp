# Build 87 / 3.1.80 release candidate

The candidate adds station-hours reporting and equipment service records
backed by the ERP server. The station-hours report excludes paused time and
assigns played time to each station when a session transfers. Android adds
tablet layout, navigation and shift-readiness improvements. Room stays at
58 and Alembic at 0105.

Build 86 / 3.1.79 is the immutable production predecessor. Its tag, signed
APK and guarded Build 71 transition evidence stay separate from Build 87.
The existing offer process requires the APK, backend and web to share a
verified release identity, so this candidate uses a coordinated release.

## Before signing

Review the final production Android, API and release changes. Record the
exact successor source against the immutable Build 86 baseline and run
`python scripts/run_offer_preflight.py --tag v3.1.80` on that clean checkout.
Protected CI builds and signs the direct APK from the reviewed tag. Use the
APK and manifest from the same run and check them against the independently
trusted signing certificate.

## Before the optional offer

Rehearse the exact signed in-place upgrade from the tablet's installed
predecessor on isolated test data with saved offline work. Verify upgrade,
launch and replay without clearing local data. Confirm Build 86 clients can
still run normal workflows against the candidate runtime before installing
Build 87.

The Build 86 deployment retained the specific live Redis service under an
existing recreation hold. Build 87 cannot use the generic installer path
while that hold applies. Review the current deployment receipt, the Redis
container/image/volume/ACL identity, the database at Alembic 0105, and the
fleet evidence, including unresolved historical queues. Rehearse the
guarded Build 86-to-87 transition on an isolated copy with the same storage
and queue rules. The transition must retain Redis while the hold applies
and verify backup, restore, retained business data, and current runtime and
rollback identities without repurposing Build 71 transition evidence.

Use the reviewed transition in a quiet shop window. After verifying the
matching live runtime, stage the exact signed APK and manifest inactive
through `ops/stage_android_release.py`. A bound release controller can then
activate the optional offer without raising the minimum version. Confirm
availability through the public compatibility response and installation
through the tablet's next check-in. Physical responsiveness is a separate
device check.
