# Build 91 / 3.1.89

This coordinated Android, web and backend candidate retains Android version
code 91, Room 58 and Alembic 0105. Version 3.1.89 gives the final original GTA
workspace and header-layout corrections a new immutable tag. The existing
`v3.1.88` tag and its historical candidate record retain their original source.

The release and CI package-install steps use the runner's Ubuntu sources for
their Ubuntu prerequisites. An unrelated Microsoft repository outage cannot
interrupt that step. Package signatures, security-minor checks and all other
release gates remain active.

Android instrumentation assembly retries the pinned Kotlin 2.0.21 marker
resolution at most twice after the first attempt. A retry refreshes cached
dependency metadata. Compilation failures and failing tests retain their
original failure result. Kotlin markers continue to resolve exclusively from
Maven Central.

## Release procedure

1. Run the [offer preflight](ANDROID_OFFER_PREFLIGHT.md) against the exact clean
   source using `v3.1.89`. Verify package `cloud.dcompany.erp`, code 91,
   version `3.1.89`, signing certificate and release manifest digest.
2. Rehearse the signed in-place tablet upgrade with retained offline work,
   Gaming to POS, held bills, checkout and handover.
3. Use the guarded installer with reviewed Build 91 upgrade evidence bound to
   the candidate commit and source archive SHA-256.
4. Verify the matching backend and web deployment before staging the exact
   signed APK. The designated release controller activates the offer after
   checking that the shop tablet is idle and synced.

Earlier unpublished Build 91 version pairs, including 3.1.88, are explicitly
refused by the current installer and staging path. This record describes the
candidate and does not establish signing, deployment, installation or an offer.
