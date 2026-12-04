# Android offer preflight

Before tagging or signing, run the source checks from the candidate checkout
with the same Python environment used for the repository tests.

```sh
python scripts/run_offer_preflight.py --tag v3.1.84
```

The command checks version agreement, local tag reuse, the release workflow,
the installer archive and the reviewed source delta. It reports each result
even if a previous check failed. The protected release workflow still verifies
GitHub tag availability and the signed package.

To rehearse the populated Build 71 upgrade, set `DATABASE_URL` to a disposable
loopback PostgreSQL 16 database with an `erp_` prefix, using the local `erp`
role with CREATEDB. Install the backend test dependencies and put PostgreSQL
16's `psql`, `pg_dump` and `pg_restore` on PATH. Run the same command with
`--rehearse-build71`. The test restores retained receipts and queued work into
temporary databases. A skipped rehearsal fails the requested check.

Run the preflight against the exact candidate you intend to offer. Verify the
installed predecessor, signed in-place upgrade, and current shop readiness in
the release workflow and installer before activating the offer.
Reuse successful evidence across retries only while the source revision
and applicable artifact digest match.
