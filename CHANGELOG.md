<!-- Copyright (c) 2026 Athena Decision Systems SAS. MIT License (see LICENSE). -->

# Changelog

## [Unreleased]

### 2026-12-05

- **README: how this was written, corrected.** It said every test is read and accepted by a person; it
  now says the code and tests were written by an AI, directed by a person, not reviewed test by test,
  and checked by running them against good, fixed and deliberately broken builds.
- **`docs/USING.md`**, for a Maiko developer: what to install, running against one's own build,
  comparing a build before and after a change, reading the results, adding a test or a program
  (the example test in it was run). **`docs/BACKLOG.md`**: Linux, SDL, GitHub Actions, JUnit,
  tests to add (stack overflow, long file names, …), the known failures to look into, the C
  layer, and offering the suite to the Medley project.
- **Comparison between builds** (`tests/test_compare.py`, `corpus/`). Ten small programs (integers,
  bignums, floats, recursion, garbage collection, strings, sequences, control, bitmaps, Interlisp
  functions) run on the build under test and on a reference build (`--reference`, default the
  release's emulator), two Medleys side by side; each output must match byte for byte, reported as
  `compare.<program>`. A run stuck for three minutes is stopped and its screen kept. All ten print
  the same on two runs of the release emulator; a build with a slightly wrong float addition fails
  three of them.
- **Harness:** a killed Xvfb's lock file and socket are removed (they had used up display numbers up
  to :185).

### 2026-12-04

- **The instruction set: Medley's own opcode tests, run headless** (`tests/test_opcodes.py`).
  Interlisp/test's `OPCODES.DFASL` and its harness `DO-TEST.DFASL` are fetched at a pinned
  commit into `~/.cache/maiko-tests/` (that repository has no licence, so nothing is copied
  here), one Medley loads them, and each of the file's 84 tests is reported as `opcodes.<name>`.
  On Medley 260810 / Maiko 260319: 81 pass; BITBLT-DIAGONALS, BITBLT-SLOPED-LINES and ERROR/0 fail,
  as in Interlisp/test's saved results of 2022. An emulator built with one unboxed float addition
  made deliberately wrong fails exactly `opcodes.ub+`.
- **Two harness fixes.** Every script starts with `(PAGEHEIGHT 0)`: once output filled the Exec
  window, Medley held it there until a click and the run stopped. A display counts as up only once
  Xvfb accepts a connection, not when its socket file appears (one Medley failed to open its display).
- Each test's results directory has a name safe for any test (`opcodes.error/0` → `opcodes.error_0`).

- **The runner and the first tests.** `./run` starts Medley headless (Xvfb), one display, id and
  `LOGINDIR` per test, loads an Interlisp script at start-up, reads the results it writes, keeps a
  screenshot of a failing test's screen, and kills every emulator it started with SIGKILL.
  Fourteen tests of the emulator as a program: start-up from each sysout, idle CPU, SIGTERM with
  and without a terminal, SIGHUP, losing the display, saving and resuming the image, a file round
  trip, a subprocess, and the NetHub (echo, rejoin, rejoin through a proxy) against a hub of our
  own that answers XNS Echo. On Medley 260810 / Maiko 260319 (macOS arm64) twelve pass; the two
  that fail are Interlisp/medley#2826 and #2821, and each passes on an emulator built with its fix.
