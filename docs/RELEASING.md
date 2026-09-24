# Releasing Piano Player

The release version is `project.version` in `pyproject.toml`. The macOS app
reads that value for its bundle version. Release notes live at
`docs/releases/vX.Y.Z.md`, and the Git tag is `vX.Y.Z`.

1. Review `git status` and the changes since the previous release. Keep plugin
   state, sample libraries, generated audio, and local app settings out of Git.
2. Set the new version in `pyproject.toml` and write its release notes. Describe
   user-visible changes, verification, and known limitations accurately.
3. Run `uv run python -m unittest discover -s tests -q` and
   `git diff --check`. For composition changes, validate complete audio through
   a user-owned instrument plugin and retain the report under `docs/audit/`;
   do not commit the rendered audio. Build the portable archive locally with
   `scripts/package_macos_app.sh` when a Mac is available. The script builds a
   clean staged app, extracts the zip to a new location, and verifies that the
   embedded Python runs, imports playback modules without build-machine paths,
   and retains a valid app signature. Check its
   bundle version and that the zip contains no plugin state or sample library.
4. Commit the release changes, then push the commit to `main`. Create an
   annotated tag at that commit and push it:

   ```sh
   git push origin main
   git tag -a vX.Y.Z -m "Piano Player vX.Y.Z"
   git push origin vX.Y.Z
   ```

5. For a release without GitHub Actions usage, build the verified archive
   locally and upload it directly with `gh release create vX.Y.Z
   dist/Piano-Player-macos.zip --verify-tag --title "Piano Player X.Y.Z"
   --notes-file docs/releases/vX.Y.Z.md`. Verify the published tag, notes,
   and download. Tag pushes do not trigger the macOS runner because this
   repository is private; the workflow remains available for an intentional
   manual build, which may consume billed minutes.

The archive is ad-hoc signed, not notarized. Public distribution with a normal
Gatekeeper first-launch experience requires a Developer ID signing identity,
proper signing of all nested executable code, and Apple notarization; the
current maintainer machine has no signing identity. It bundles the Python engine but
never the user's instrument, license, saved patch, or samples. Recipients need
macOS 13 or later and a compatible processor architecture; MIDI-only output
does not require an instrument plugin.
