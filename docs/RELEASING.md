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
   `scripts/package_macos_app.sh` when a Mac is available, and check its bundle
   version and that the zip contains no plugin state or sample library.
4. Commit the release changes, then push the commit to `main`. Create an
   annotated tag at that commit and push it:

   ```sh
   git push origin main
   git tag -a vX.Y.Z -m "Piano Player vX.Y.Z"
   git push origin vX.Y.Z
   ```

5. The tag starts `.github/workflows/release-macos.yml` on GitHub's macOS
   runner. It builds `dist/Piano-Player-macos.zip`, creates a GitHub Release
   using the checked-in notes, and uploads the zip. Watch the workflow until
   it succeeds, then verify the published release's tag, notes, and download.
   A manual workflow run builds an artifact but does not publish a release.

The archive is ad-hoc signed, not notarized. It bundles the Python engine but
never the user's instrument, license, saved patch, or samples. Recipients need
macOS 13 or later and a compatible processor architecture; MIDI-only output
does not require an instrument plugin.
