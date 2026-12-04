<!-- Copyright (c) 2026 Athena Decision Systems SAS. MIT License (see LICENSE). -->

# Changelog

## [Unreleased]

### 2026-12-04

- **The runner and the first tests.** `./run` starts Medley headless (Xvfb), one display, id and
  `LOGINDIR` per test, loads an Interlisp script at start-up, reads the results it writes, keeps a
  screenshot of a failing test's screen, and kills every emulator it started with SIGKILL.
  Fourteen tests of the emulator as a program: start-up from each sysout, idle CPU, SIGTERM with
  and without a terminal, SIGHUP, losing the display, saving and resuming the image, a file round
  trip, a subprocess, and the NetHub (echo, rejoin, rejoin through a proxy) against a hub of our
  own that answers XNS Echo. On Medley 260810 / Maiko 260319 (macOS arm64) twelve pass; the two
  that fail are Interlisp/medley#2826 and #2821, and each passes on an emulator built with its fix.
