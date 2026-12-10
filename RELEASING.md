# Releasing

Releases are published to PyPI by GitHub Actions ([`release.yml`](.github/workflows/release.yml))
using [trusted publishing](https://docs.pypi.org/trusted-publishers/), so no API token needs to
be stored. PyPI also receives digital attestations of the published files.

## One-time setup

1. On PyPI, an owner of the `CwnGraph` project opens
   <https://pypi.org/manage/project/CwnGraph/settings/publishing/> and adds a GitHub
   publisher with these values:
   - Owner: `lopentu`
   - Repository: `CwnGraph`
   - Workflow: `release.yml`
   - Environment: `pypi`
2. On GitHub, a repository administrator creates an environment named `pypi` under
   *Settings > Environments*. We recommend adding a maintainer under *Required reviewers*, so
   that each publication requires approval, and restricting *Deployment branches and tags* to
   tags matching `v*`.

## Each release

1. Update `version` in `setup.py` and open a pull request. Merge it after CI passes.
2. Tag the merge commit with `v` followed by the version, and push the tag:

   ```bash
   git switch main && git pull
   git tag -a v0.5.0 -m "CwnGraph 0.5.0"
   git push origin v0.5.0
   ```

3. The release workflow builds the sdist and wheel, checks that the tag matches the package
   version, checks the files with `twine check`, and tests the wheel on Python 3.8 and 3.14.
   If the `pypi` environment requires approval, it waits for a reviewer. It then publishes to
   PyPI.
4. After publishing, the workflow creates a GitHub release for the tag with the built files,
   a link to the PyPI release and notes generated from the merged pull requests.

If a release is defective, publish a corrected release and yank the defective version on PyPI.
Do not delete it.

If a release changes `etc/manifest.json`, make the same change on the `develop` branch; see
*Image manifest* in the README.
