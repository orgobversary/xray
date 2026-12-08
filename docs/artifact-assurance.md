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

## Recorded hosted evidence

On 2026-12-08, [rehearsal run 48185752362](https://github.com/orgobversary/xray/actions/runs/48185752362) passed both jobs for commit `f96dee383b4de354b422acd502e598d9823acf49`, using the PR #10 upload pin together with the PR #9 download pin. GitHub-hosted runner version was `2.338.2`. The producer ran the existing release verification script, then recorded:

| Distribution | Bytes | SHA-256 |
| --- | ---: | --- |
| `obversary_xray-0.2.0-py3-none-any.whl` | 16089 | `ddde05cdd21e9cdcbfc488cf81df9011b21088aa0d357d51fcc8341fa3ab5d53` |
| `obversary_xray-0.2.0.tar.gz` | 21861 | `939ef449809124b6b531b462cba551a7e284da49afa618f509b1359b3cea7f83` |

The consumer verified those names, sizes and digests. Six verifier tests passed, including missing, renamed, extra, size-changed, and same-size corrupted files. These tests use synthetic files; the actual downloaded files passed the positive comparison. The [CI run](https://github.com/orgobversary/xray/actions/runs/48185751970) and [security run](https://github.com/orgobversary/xray/actions/runs/48185752249) for the same commit also passed. The rehearsal warned that the existing setup-python pin targets Node 20 and was forced to Node 24 by the hosted runner.

This result supports the candidate upload/download **pair**. It does not exercise either candidate with the currently pinned counterpart, and the Dependabot PRs do not contain this rehearsal. For #9 and #10 individually, keep the hold recommendation until each intended intermediate pairing has its own passing rehearsal and checks at the actual PR merge base. For #11, the separate PR checks exercise setup-python in CI and security; verify current-head checks and merge base before merging. No recommendation authorizes a merge.

## Upload-first compatibility rehearsal

A second consumer in the rehearsal downloads the proposed upload-artifact v7 output with the release workflow's current download-artifact v4.3.0 pin. It verifies the same producer manifest and runs the verifier's negative tests. This checks the intermediate pairing if PR #10 is merged before PR #9; the original consumer continues to check the proposed v7/v8 pair. Both consumers have `contents: read`, and the rehearsal does not create a release.

On 2026-12-08, [run 48189999898](https://github.com/orgobversary/xray/actions/runs/48189999898) passed for review commit `3192922d1740b32f54d20853618e21d882379aa1`: the proposed upload v7.0.2 pin `cf430e030ddbb5b0abf93d22962f4752f3646cd9` transferred both distributions to the current download v4.3.0 pin `d3f86a106a0bac45b974a628896c90dbdf5c8093`. The current-download consumer verified filenames, sizes and hashes against the producer output and passed all six verifier tests. The proposed v8.0.2 downloader also passed in the other consumer. The accompanying [CI](https://github.com/orgobversary/xray/actions/runs/48189999721) and [security](https://github.com/orgobversary/xray/actions/runs/48189999757) runs passed. The hosted runner forced the current download v4 and the rehearsal's setup-python v5 from Node 20 to Node 24, producing deprecation warnings.

The earlier hold for #10 is superseded: its upload-first pairing is now supported by hosted transfer evidence. Review the actual PR head, current base, and required checks before merging. Once #10 is merged, #9's target v7/v8 pairing has been rehearsed, but its own updated PR head and checks still need review. This does not test a real tag-triggered draft release or prove artifact provenance.
