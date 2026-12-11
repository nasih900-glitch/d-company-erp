# Build 91 / 3.1.87

This coordinated Android, web and backend successor preserves the Build 91
version code, Room 58 and Alembic 0105 while superseding the unreleased
3.1.86 candidate after its dependency audit found an unused vulnerable
`orjson` package. The historical `v3.1.86` tag and candidate record remain
immutable.

The original GTA workspace layout, real billing/POS/shift/handover flows,
offline recovery, permission callbacks, movable Gaming stations and Gaming
dial remain in scope.

## Release procedure

1. Run the [offer preflight](ANDROID_OFFER_PREFLIGHT.md) for the exact clean
   source and use tag `v3.1.87` for protected signing. Verify package
   `cloud.dcompany.erp`, version code 91, version name `3.1.87`, the signing
   certificate, and the release manifest digest.
2. Rehearse the signed in-place tablet upgrade with saved offline work,
   including Gaming to POS, held bills, checkout and handover.
3. Use the guarded installer with the reviewed Build 91 upgrade evidence. Bind
   the evidence to the candidate commit and source archive SHA-256.
4. Verify the matching backend/web deployment and stage the exact signed APK;
   activation remains an authorized release-controller action.
