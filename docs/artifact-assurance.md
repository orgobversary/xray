# Release and artifact transfer assurance

This is a non-publishing rehearsal. It does not create tags, drafts, releases, or release assets. It checks transfer integrity, not independent provenance or the trustworthiness of the producer. The manifest is passed as a job output, separately from the uploaded files; both originate from the same workflow run.

## Reviewed release baseline

- Reviewed main: `a411556833123bab968b9de9c6ae9558e3b2802b`; version `0.2.0`.
- Published, non-draft releases: `v0.1.0` at `374f16b765faf43d34330500af1383a5a1c27b96` and `v0.2.0` at `b8265f17576336363e9359de36ccc33720e21550`. GitHub's release API reported wheel and source assets for each. Release-asset bytes were not independently downloaded and rehashed in this audit.
- CI and security run on push and pull requests; security also runs on a schedule. The release workflow runs only on `v*` tag pushes. Its `package` job has `contents: read`; its dependent `draft` job has `contents: write` to create a draft release.
- The rehearsal uses `contents: read` throughout, and no release or repository write operation. `scripts/check-release.sh` retains its existing package checks. Job output records the expected names, sizes and SHA-256 digests before upload; the isolated consumer checks an exact two-file inventory and runs rejection tests.

## Dependency review

The PR pins were verified against their upstream version tags on 2026-12-08. Recheck each PR head, merge base, checks, and upstream tag before deciding to merge.

| PR | Action pin | Workflow use and recommendation |
| --- | --- | --- |
| [#9](https://github.com/orgobversary/xray/pull/9) | download-artifact v8.0.2 `9000827ccba6bdab643e8b6fd33ac0654aef8333` | Release `draft` consumes the artifact before `gh release create`. PR CI does not run this tag-only job. Hold pending successful candidate transfer rehearsal and current-base checks. |
| [#10](https://github.com/orgobversary/xray/pull/10) | upload-artifact v7.0.2 `cf430e030ddbb5b0abf93d22962f4752f3646cd9` | Release `package` uploads `dist/*` for `draft`. PR CI does not run this tag-only step. Hold pending successful candidate transfer rehearsal and current-base checks. |
| [#11](https://github.com/orgobversary/xray/pull/11) | setup-python v7.1.0 `6d4fd22b20465ccc0f7354476588e8df7c9ca0e0` | CI `tests`, `quality`, `packages`; security `scan`; release `package`. Its PR CI and security passed, though its tag-only release job did not run. Favor after confirming current base and checks. |

Node 24 action versions require Actions Runner 2.327.1 or newer, relevant to self-hosted runners. XRAY uses GitHub-hosted `ubuntu-latest`. Download v8 fails digest mismatches by default and changes handling of non-zip transfers; upload v7 introduces optional single-file direct upload, which this workflow does not use. The actions' ESM migration should be transparent to callers. Setup Python v7 removes the `pip-install` input, which XRAY does not use.

Sources: [download v8](https://github.com/actions/download-artifact/releases/tag/v8.0.0), [download v7](https://github.com/actions/download-artifact/releases/tag/v7.0.0), [upload v7](https://github.com/actions/upload-artifact/releases/tag/v7.0.0), [upload v6](https://github.com/actions/upload-artifact/releases/tag/v6.0.0), [setup-python v7](https://github.com/actions/setup-python/releases/tag/v7.0.0), [setup-python v6](https://github.com/actions/setup-python/releases/tag/v6.0.0).

## Reproduction

Run `python -m unittest discover -s checks -v` for the inventory verifier's positive and negative cases. Run `bash scripts/check-release.sh` with the pinned build and twine tools installed for package verification; it writes `dist/`. The rehearsal workflow runs on a push, pull request, or manual dispatch, builds in one job and verifies in another. Check the producer manifest and the consumer log for the exact filenames, sizes and hashes. Review run evidence for the actual commit before relying on a result.
