# 143: Require release notes written for collectors

**Issue:** [#143](https://github.com/mags-ob/dexSTASH/issues/143). The issue decides; this file explains.
Shown in the app by [#142](https://github.com/mags-ob/dexSTASH/issues/142).

## The layout of each version in CHANGELOG.md

```
## 1.1.0

One line in plain words: what collectors get in this release.

### New
- **Trade by link.** Send a friend a link and they add their cards from their own phone (#62).

### Fixed
- ...

### Changed
- ...

### Technical
**Before updating / After updating:** what the person running dexSTASH does, if anything.
- Database step 24. Code, setup and process changes (#143).
```

Collector lines: what people see or can now do, in plain words, no code names, file names or jargon. Easy to
skim: a bold start, one or two short sentences. Everything else goes under Technical.

## Changes

- `agents/releaser.md`: step 2 becomes "Write the release notes" in this layout, collector part first. Stop and
  ask when a version has no collector part. The release pull request carries the notes, and the maintainer
  reviews them as part of Approved. The GitHub Release text is the same section.
- `docs/lifecycle.md`: release steps checklist gains "Release notes have a plain-words collector part and a
  Technical part, reviewed in the release pull request". The Validate checklist's "changelog added" says the
  line is in collector words or under Technical.
- `.github/pull_request_template.md`: same wording as the Validate checklist (it mirrors it).
- `AGENTS.md` (Commits and pull requests): the changelog line goes under New, Fixed or Changed in plain words,
  or under Technical.
- `agents/builder.md`: the same, where it mentions the changelog.
- `CHANGELOG.md`: the intro explains the layout; `## Unreleased` is sorted into it. Released versions stay as
  written.

## Check

Grep for "changelog" across process files so every copy of the rule matches; `tools/scan.sh --branch`.
