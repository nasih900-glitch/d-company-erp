# Build 91 / 3.1.88

This coordinated Android, web and backend successor keeps Android version
code 91, Room 58 and Alembic 0105. It supersedes the unreleased 3.1.87
candidate after the hosted UI gate exposed final POS and workspace-glass
geometry assertions that required reviewed test corrections. The historical
`v3.1.87` candidate record remains immutable.

The original GTA workspace layout, real billing/POS/shift/handover flows,
offline recovery, permission callbacks, movable Gaming stations and Gaming
dial remain in scope. The dependency audit and security corrections from the
previous candidate are retained.

## Release procedure

1. Run the [offer preflight](ANDROID_OFFER_PREFLIGHT.md) for the exact clean
   source and use tag `v3.1.88` for protected signing. Verify package
   `cloud.dcompany.erp`, version code 91, version name `3.1.88`, the signing
   certificate, and the release manifest digest.
2. Rehearse the signed in-place tablet upgrade with saved offline work,
   including Gaming to POS, held bills, checkout and handover.
3. Use the guarded installer with the reviewed Build 91 upgrade evidence. Bind
   the evidence to the candidate commit and source archive SHA-256.
4. Verify the matching backend/web deployment and stage the exact signed APK;
   activation remains an authorized release-controller action.
