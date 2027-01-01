# Releases and versioning

## Version numbers

From 2.0.0, beacon-server and beacon-web share the same major and minor version. Patch numbers
move on their own: server 2.3.3 shipped with web 2.3.2. Keep both on the same `X.Y`. BEACON
Mobile follows the same rule; see [BEACON Mobile](#beacon-mobile).

Server 2.3.5 keeps the minimum Beacon Web and BEACON Mobile versions at 2.3.4. Check
`minWebVersion` and `minAppVersion` at `GET /api/v1/info` for the minimums on your server.
When a release raises either minimum, follow its instructions in [Update Beacon](../admin/maintain/update.md).

The `/api/v1` in request paths is the API contract version. It does not change with releases;
see the [API contract](api-contract.md#versioning).

## Image tags

Both images live on GitHub Container Registry and are public, so no `docker login` is needed:
`ghcr.io/meshcore-beacon/beacon-server` and `ghcr.io/meshcore-beacon/beacon-web`.
From 2.3.5, both images support `linux/amd64` and `linux/arm64`. Docker selects the build
for the host from the same image tag.

| Event | Tags published |
|---|---|
| push to `main` | `latest`, `sha-<short>` |
| push to `dev` | `dev`, `sha-<short>` |
| tag `vX.Y.Z` | `X.Y.Z`, `X.Y`, `sha-<short>` |

`latest` is the newest release on `main`. To decide for yourself when to upgrade, pin both
images to the same release line (`:2.3`) or an exact release (`:2.3.5`). `dev` follows the
development branch and can break between pushes. Prerelease tags (`v2.1.0-rc1`) get `2.1.0-rc1`
but not `2.1`.

If a pull fails with `403 Forbidden`, the package has been switched back to private on GHCR;
see [Troubleshooting](../admin/maintain/troubleshooting.md#docker-compose-up-fails-with-403-forbidden-pulling-an-image).

## Maintainers: publishing images

The server and web images are published automatically by each repo's `docker-publish.yml` workflow on
pushes to `main` and `dev` and on `v*` tags. GHCR packages are private by default, which makes
anonymous `docker pull` fail with `403 Forbidden`. To make a package publicly pullable, once per
package:

1. GitHub, the **MeshCore-Beacon** org, **Packages**, select `beacon-server`.
2. **Package settings**, **Danger Zone**, **Change visibility**, **Public**.
3. Repeat for `beacon-web`.

Once a package is public, every future push keeps it public. `GITHUB_TOKEN` cannot change
package visibility, so this step cannot be automated in the workflow.

## Cutting a release

Maintainers only. Releases are cut by hand, not from the GitHub UI, and release commits are
signed. The flow is the same in beacon-server and beacon-web; only the version bump differs.

1. Make sure `dev` is green in CI.
2. Bump the version on `dev`:
    - beacon-server: the `@version` annotation in `cmd/beacon/main.go`, then regenerate Swagger
        with `swag init -g cmd/beacon/main.go -o docs --parseInternal --parseDependency`.
    - beacon-web: `version` in `package.json`.

    Commit as `chore: bump version to X.Y.Z`.

3. Open a PR from `dev` into `main` titled `Release vX.Y.Z` and merge it with **Create a merge
   commit**. `main` only accepts merge commits, so `dev`'s own commits land on `main` and the next
   release PR lists only what is new.
4. Tag the merge commit and push it: `git tag -a vX.Y.Z origin/main -m "vX.Y.Z" && git push origin vX.Y.Z`.
5. The tag builds and publishes the container image in both repos. In beacon-server it also
   builds binaries for every supported platform and attaches them to a draft GitHub release.
   Open the draft (or create the release in beacon-web), paste the release notes and publish it.
6. Fast-forward `dev` to `main` so the branches match: `git push origin origin/main:dev`.

beacon-docs follows the same branches without a version: open a PR from `dev` into `main` titled
`docs: sync dev to main` and merge it as a merge commit. There is no bump and no tag.
The documentation site is built from `dev` and published on every push to it.

In every repo a check rejects a PR into `main` that does not come from that repo's `dev` branch.

## BEACON Mobile

The app lives in [beacon-flutter-app](https://github.com/MeshCore-Beacon/beacon-flutter-app).
Its branches and release PR are the same as above: work lands on `dev`, a release is a PR from
`dev` into `main` merged as a merge commit, and the merge commit is tagged `vX.Y.Z`. What
differs is that nothing is built from the tag. A maintainer builds the app locally and sends it
to the stores.

**Version.** `version` in `pubspec.yaml` is `X.Y.Z+N`. `X.Y` is the server and web release line,
and the patch number moves on its own. The `+N` in the file is not used: every build takes the
Unix time it was built at as its build number, the same one for the Android APK, the Android
App Bundle and the iOS build, so a later build always has a higher number.

**Dev and production builds.** `./Build.sh` makes all three files in one run, as a dev build or
a production build:

| | Dev | Production |
|---|---|---|
| Goes to | testers (TestFlight, Google Play testing tracks) | the App Store, Google Play and the GitHub release |
| Version the app reports to itself | the build number | `X.Y.Z` |
| File names | the build number | `X.Y.Z` |

Both carry `X.Y.Z` as the version the stores show. A dev build is never held back by a server's
minimum app version, because it does not report an `X.Y.Z` to compare. Each store reviews a
production build before it reaches users.

**Store text.** The listing text is in the repo under `store/`: `store/apple/` for the App
Store (name, subtitle, description, keywords, What's New, review notes) and `store/google/` for
Google Play (title, descriptions, release notes). Change it there with the release, and the
maintainer pushes it to the stores with the build.

**Cutting an app release.**

1. Bump `version` in `pubspec.yaml` on `dev` and update the What's New text under `store/`.
2. Open the `Release vX.Y.Z` PR from `dev` into `main`, merge it as a merge commit, tag the
   merge commit and fast-forward `dev`, as in [Cutting a release](#cutting-a-release).
3. Build the production build, upload it to both stores and submit it for review.
4. Publish the GitHub release for the tag with the release notes and the APK attached. An app
   installed from that APK sends its user back to the GitHub releases page for updates.

**The server's minimum app version.** A server refuses apps older than `minAppVersion` and shows
them an update screen. A server release that raises it should not go out until that app version
is live in both stores, or users are locked out with no update to install. Raise it only for a
change that breaks older apps.

## Where to find release notes

Each repo's GitHub Releases page:
[beacon-server](https://github.com/MeshCore-Beacon/beacon-server/releases),
[beacon-web](https://github.com/MeshCore-Beacon/beacon-web/releases) and
[beacon-flutter-app](https://github.com/MeshCore-Beacon/beacon-flutter-app/releases).
