# Build 91 / 3.1.86

This coordinated Android, web and backend candidate follows the [corrected Build 90](V3_1_84_RELEASE_CANDIDATE.md). Room is 58 and Alembic is 0105. The original layout release supersedes the private 3.1.85 draft.

Staff can arrange Gaming stations per login, use the Gaming dial, and switch between the GTA-style dock and sidebar. The tablet shows who is running the till and explains when a handover is blocked. Gaming-to-POS delivery and the held-bill queue use server order identities and checkout revisions so staff can recover an interrupted transfer and see the bill on POS. Web POS also loads the held queue across pages.

## Release procedure

1. Run the [offer preflight](ANDROID_OFFER_PREFLIGHT.md) for the exact clean source. Use the new tag `v3.1.86` for the protected signing workflow. Verify the direct APK has package `cloud.dcompany.erp`, version code 91, version name `3.1.86`, and the established signing certificate. Match its byte length and SHA-256 to the release manifest.
2. Rehearse the signed in-place tablet upgrade from the installed version with saved offline work. Test Gaming to POS, held bills, checkout and handover. The deployment verifier recognizes Builds 86 and 90 as tablet predecessors on the corrected Build 90 server.
3. Use the guarded installer with `--maintenance-confirmed --build91-upgrade-evidence /absolute/private/manifest.json`. Bind the manifest to the candidate commit and archive SHA-256, the accepted corrected Build 90 deployment receipt, the reviewed prior fleet and the private Owner credential input. The installer verifies the previous running images and schema, shop closure and queued work, backup and restoration, and the retained Redis configuration.
4. Verify the matching running backend and web deployment, stage the exact signed APK, and have the authorized release controller activate the optional offer. Check the server response for the installed predecessor, download digest and minimum-version policy. Record installation from the tablet's subsequent check-in.
