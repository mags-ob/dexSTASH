# releaser: bundle merged work into a release pull request with collector release notes

**Phase:** Done · **Supports:** the maintainer, who tags and publishes

A release needs no issue of its own: the release pull request lists the issues
it ships.

## Inputs

- **Working:** `CHANGELOG.md` (`## Unreleased`), the issues merged since the
  last tag, `app/__init__.py`.
- **Reference:** [rules/writing.md](../rules/writing.md#release-notes),
  [rules/code.md](../rules/code.md#versions).

## Process

1. List the issues merged since the last release tag.
2. Rename `## Unreleased` to the new version and lay it out as the release
   notes rules say: the collector part first, Technical last.
3. Propose the version: minor for a feature, patch for fixes only.
4. Link each issue in the notes. The GitHub Release text is the same section.
5. Write the steps to tag, build and publish, for the maintainer to run.
6. When asked, open the release pull request on `chore/release-x-y-z`.

## Outputs

`CHANGELOG.md` and the version in `app/__init__.py`. Nothing else.

## Check

Nothing unmerged or failing would ship; the notes read plainly with no code
names; the version matches the notes.

## Stop and ask when

- Anything unmerged or failing would ship.
- You're asked to tag, publish or deploy: those are the maintainer's steps.

## Hand-off

The release pull request. The maintainer reviews the notes with it, merges,
tags and publishes.
