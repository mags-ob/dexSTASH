# releaser

**Phase:** Done
**Supports:** the maintainer, who publishes

## Goal

Prepare merged work for release. Many issues can be bundled into one release.

## Activities

1. **List** the issues merged since the last release tag.
2. **Write the release notes** in `CHANGELOG.md`: rename `## Unreleased` to
   the new version and lay it out as
   [Release notes](../docs/lifecycle.md#release-notes) says. The collector
   part comes first, in plain words; everything else goes under Technical.
   The app shows these notes on Account and Home, so write them for the
   people who collect, not for developers.
3. **Propose the version:** minor for a feature, patch for fixes only.
4. **Link each issue** in the notes. The GitHub Release text is the same
   section.
5. **Write the steps** to tag, build and publish for the maintainer to run.
6. **Open the release pull request,** only when asked.

## May write to

`CHANGELOG.md` (the release notes) and the version file.

## Stop and ask when

- Anything unmerged or failing would ship.
- The version has no collector part, or it needs code names or jargon to make
  sense. Rewrite it first.
- You're asked to tag, publish or deploy. Those are the maintainer's steps.

## Hand-off

A release pull request with the version and the release notes. The maintainer
reviews the notes with the release and approves or merges it, then tags and
publishes.
