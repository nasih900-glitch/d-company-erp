# Build 90 / 3.1.84

This direct-channel candidate retains Build 90's [product changes](V3_1_83_RELEASE_CANDIDATE.md) and corrects how deployment verifies the normal close of a Build 86 shift. Room remains at 58 and Alembic at 0105.

Build 86 can create a new local closing action ID when a cashier adopts a shift on the same tablet. The backend checks the opening installation ID before accepting the normal close. For a close with a different action suffix, the installer requires exactly one Start Work receipt that matches the opening action, shift, cashier, installation, company, branch and terminal. It checks the completed Android close audit for that same shift, the absence of recovery or later shifts, the tablet's known-zero report and the shop's business state. The installer repeats its checks around writer shutdown. This proves the recorded shift closure. The report's sync timestamp continues to describe when the tablet last reported its queue.

### Release procedure

1. Before using Android code 90 for this correction, confirm that no direct code-90 release has been registered on the target, even if withdrawn, and that no production tablet has reported code 90 or higher. The updater compares integer version codes. A device already on the earlier code 90 cannot receive this replacement through the normal offer.
2. Preserve the original `v3.1.83` tag, draft and artifacts. Use the new `v3.1.84` tag, the matching protected signing run, and its own APK and manifest. Run the [offer preflight](ANDROID_OFFER_PREFLIGHT.md) on the clean candidate. Rehearse the signed upgrade from the deployed predecessor with queued work on an isolated tablet.
3. Apply the guarded Build 86 to Build 90 transition described in the [prior candidate record](V3_1_83_RELEASE_CANDIDATE.md). Bind the private manifest to the new candidate revision and archive digest and to the accepted predecessor receipt. Use fresh Owner acceptance and verify the backup, restoration path and retained Redis configuration.
4. Verify the matching live runtime before staging the exact APK. Have the bound release controller activate the optional offer. Verify compatibility for Build 86, the offered APK checksum, and the existing minimum version. Confirm installation separately from the next tablet report.
