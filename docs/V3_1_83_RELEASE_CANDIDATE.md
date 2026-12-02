# Build 90 / 3.1.83 release candidate

Build 90 carries the Gaming opening-float and dial fix from Build 89.
It corrects eight historical release-freeze assertions to verify rejection
of unreviewed source using the current release diagnostic. Build 88 and
Build 89 remain immutable and ineligible for deployment.

The candidate adds station-hours reporting and equipment service records
backed by the ERP server. The station-hours report excludes paused time and
assigns played time to each station when a session transfers. Android adds
tablet layout, navigation and shift-readiness improvements. Room stays at
58 and Alembic at 0105.

Build 86 / 3.1.79 is the immutable production predecessor. Its tag, signed
APK and guarded Build 71 transition evidence stay separate from Build 90.
The existing offer process requires the APK, backend and web to share a
verified release identity, so this candidate uses a coordinated release.

## Before signing

Review the final production Android, API and release changes. Record the
exact successor source against the immutable Build 86 baseline and run
`python scripts/run_offer_preflight.py --tag v3.1.83` on that clean checkout.
Protected CI builds and signs the direct APK from the reviewed tag. Use the
APK and manifest from the same run and check them against the independently
trusted signing certificate.

## Before the optional offer

Rehearse the exact signed in-place upgrade from the tablet's installed
predecessor on isolated test data with saved offline work. Verify upgrade,
launch and replay without clearing local data. Confirm Build 86 clients can
still run normal workflows against the candidate runtime before installing
Build 90.

The Build 86 deployment retained the live Redis service under a recreation
hold. Build 90 uses the guarded existing-install path with
`--maintenance-confirmed --build90-upgrade-evidence /absolute/private/manifest.json`.
It keeps Redis running and uses Alembic 0105 on both sides of the cutover.
Rehearse the guarded transition and backup restore in isolation before using it
in production.

Use a private, root-owned manifest containing `schema_version` (1),
`candidate_revision`, `candidate_source_archive_sha256`,
`predecessor_receipt_sha256`, `tablet_installation_id`,
`reviewed_prior_fleet`, `reviewed_prior_fleet_sha256`, and
`owner_credential_file`. The predecessor hash binds the existing accepted
Build 86 deployment receipt. The reviewed fleet snapshot binds the known
historical pending rows and their database write guard. The selected Build 86
tablet needs a known-empty report with either a fresh sync or evidence of
normal shift closure. Use the existing short-lived Owner acceptance input.

Use the reviewed transition in a quiet shop window. After verifying the
matching live runtime, stage the exact signed APK and manifest inactive
through `ops/stage_android_release.py`. A bound release controller can then
activate the optional offer without raising the minimum version. Confirm
availability through the public compatibility response and installation
through the tablet's next check-in. Physical responsiveness is a separate
device check.
