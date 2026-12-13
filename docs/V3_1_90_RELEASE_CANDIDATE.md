# Build 91 / 3.1.90

This coordinated Android, web and backend candidate retains Android version
code 91, Room 58, Alembic 0105 and the reviewed original GTA feature code.
The existing `v3.1.89` tag and its candidate record retain their original source.

The 3.1.89 hosted release passed the Ubuntu package and Kotlin setup steps.
Its full repository contract suite found two stale expectations for the scoped
Ubuntu APT commands. This candidate updates the exact reviewed workflow
transformation and the scanner-installation ordering assertion. Caddy binary
hash coordination, signed package verification, the required real scanner and
all existing release gates remain enforced.

## Release procedure

1. Run the complete repository contract suite and the
   [offer preflight](ANDROID_OFFER_PREFLIGHT.md) against the clean candidate
   using `v3.1.90`. Verify package `cloud.dcompany.erp`, code 91,
   version `3.1.90`, signing certificate and release manifest digest.
2. Rehearse the signed in-place upgrade with retained offline work, Gaming to
   POS, held bills, checkout and handover.
3. Use the guarded installer with reviewed Build 91 upgrade evidence bound to
   the candidate commit and source archive SHA-256.
4. Verify the matching backend and web deployment before staging the exact
   signed APK. The designated release controller activates the offer after
   checking that the shop tablet is idle and synced.

The current installer and staging path explicitly refuse earlier unpublished
Build 91 version pairs, including 3.1.89. This record describes a candidate and
does not establish signing, deployment, installation or an offer.
