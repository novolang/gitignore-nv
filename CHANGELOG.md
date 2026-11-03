# Changelog

All notable changes to gitignore-nv are recorded here. The format is
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this
package follows [Semantic Versioning](https://semver.org/spec/v2.0.0.html)
with the pre-1.0 rule that a breaking change bumps the MINOR number.

## 0.1.1 — 2026-11-02

The dependency on glob-nv is raised to ^0.1.5, whose newest release builds without warnings; 0.1.0 resolved an older release that warned.  No signature and no behaviour changed.

This release requires novo 0.23.0 or later.

## 0.1.0 — 2026-09-27

The first implementation of the interface published as 0.0.1 and
0.0.2.  `tests/differential_tests.nv` holds what `git check-ignore -v`
answered for 525 paths in 35 working trees, gitignore(5)'s examples
among them, and every one agrees.

### Changed

- `gimatcher.should_descend` answers false for every ignored directory.
  The interface documented true for an ignored directory with a
  re-inclusion under it, but gitignore(5) says a file under an excluded
  directory cannot be re-included, and `decide` already answers so.
- A trailing `/**` matches everything inside a directory and not the
  directory itself, as gitignore(5) says.  glob-nv's `**` also matches
  zero segments, so `gipattern.matches` excludes the directory itself.
- A base directory of `.` is the root, and slashes around a base are
  dropped.
- The manifest asks for glob-nv `^0.1.4`, the release the lock already
  named.

## 0.0.2 — 2026-09-25

The package builds with novo 0.11.  Every body is still `todo()`.

- The lock file moves glob-nv 0.1.1 to 0.1.4.  glob-nv 0.1.1 writes into
  lists through names that are not declared `var`, which novo 0.11
  refuses (E2038), so this package did not build with novo 0.11 against
  it.  No requirement in the manifest changed.

## [0.0.1] — 2026-09-17

**The interface, published before anyone implements it.** Every public
type and function carries its full signature, its effect row and its
doc comment; every body is `todo()`; the release is recorded
`implemented = false`.

### Added

- `gipattern` — one line of a gitignore file, with the three flags
  gitignore(5) reads off it: `!` negation, a trailing slash for
  directory-only, and a slash anywhere else for anchoring. `parse`
  answers a value for every line and never a `Result`, because git
  refuses no line; the one line gitignore(5) calls undefined is
  `GiMalformed` and says so. `glob_pattern` and `options` show exactly
  what is handed to glob-nv, so the translation is inspectable.
- `gilist` — one file with the directory it was found in, because a
  rule without its base is a rule nobody can apply. The last matching
  line decides, so the scan runs to the end, and the decision carries
  the line number `git check-ignore -v` prints. Blanks and comments are
  kept so that a pattern's index is its line number less one.
- `gimatcher` — the four sources in gitignore(5)'s order, with `add`
  appending a source of lower precedence so a caller never reasons
  about the direction. `decide` checks the path's ancestors first,
  which is gitignore(5)'s rule that a file under an excluded directory
  cannot be re-included; `decide_alone` is the other question, kept
  separate because the answers differ.
- No directory is ever opened. Whether a path is a directory is an
  argument, and `should_descend` and `may_contain_match` answer a
  walker's questions from the patterns and the path alone.

### Known

- `novo test` is red, and that is the release's expected state: every
  assertion in the API suite reaches `not implemented:
  gitignore-nv.<module>.<fn>`.
- glob-nv supplies the wildcard half and nothing else. Everything
  gitignore adds — negation, anchoring, directory-only, several bases,
  precedence — is carried here, because glob has no notion of any of
  it.
