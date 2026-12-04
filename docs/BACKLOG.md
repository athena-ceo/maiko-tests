<!-- Copyright (c) 2026 Athena Decision Systems SAS. MIT License (see LICENSE). -->

# Backlog

What is planned, what is known to be missing, and what the suite has turned up that nobody has
looked into yet. Roughly in order of usefulness. As of 2026-12-04.

## Where it runs

- **Linux.** Nothing in the suite is specific to the Mac, but it has only been run on macOS
  arm64. Run it on Debian or Ubuntu x86_64 (Xvfb from `xvfb`, `xwd` from `x11-apps`), fix what
  differs, and say in the README that it is tested there.
- **The SDL display.** Every test uses the X11 emulator (`ldex`). Run the suite against
  `ldesdl` too, with SDL's dummy or offscreen video driver instead of Xvfb.
- **GitHub Actions** in this repository: macOS arm64 and Linux x86_64, each building Maiko from a
  given ref (default: the latest release tag; `master` nightly) and downloading the matching
  Medley release. A failing known bug must not turn the build red on its own, or the build is
  red for ever: the job compares the failures with the known list.
- **A JUnit report** (`--junit FILE`), so a CI system shows each test. Planned from the start,
  not built.
- **Windows (WSL), FreeBSD**: only if someone asks.

## Tests to add

- **Stack overflow.** Found while writing the corpus: an interpreted recursion about 150 deep
  overflows the stack, and the overflow does not come back as an error. With the default
  settings it opens a break window, and the emulator then used about 85% of a CPU while waiting
  at it; with `HELPFLAG` off it returns to the top level and abandons what was running. A test
  should pin down what is expected (an error a program can catch, a break that waits without
  using the CPU) and say which build does what.
- **Long file names.** A test writing a file under a 200-character name through `{DSK}` got an
  error. Find the actual limit and whether it is Medley's or the emulator's, then test it.
- **More of the file system:** versions (`;1`, `;2`), directories, renaming and deleting,
  non-ASCII names, a file larger than 16 MB, two Medleys writing the same directory.
- **Timers and time:** `IL:CLOCK`, `IL:DISMISS`, the date across a time-zone change.
- **Keyboard and mouse:** keys and clicks sent to the virtual display (`xdotool` or XTEST), and
  what arrives in Lisp.
- **TCP and the Unix socket interface** used by the clipboard and by some applications.
- **Saving the image repeatedly** (`SAVEVM` several times, then resuming), and a sysout made
  with `SYSOUT` and restarted.
- **Memory pressure:** fill the virtual memory near its limit and check the emulator stops
  cleanly with a message rather than crashing.
- **More programs for the comparison:** streams and `READ`/`PRINT` round trips of whole files,
  `FORMAT` corner cases, the Interlisp record package, `SORT` on large lists, a run long enough
  for many collections of every type.

## Known failures to look into

- **`opcodes.bitblt-diagonals` and `opcodes.bitblt-sloped-lines`.** They fail on Medley 260810
  as they did in 2022: BITBLT's result differs from the PrincOps simulation in the test file,
  already at a width of 1. Either Maiko's BITBLT or the simulation is wrong; nobody has looked.
- **`opcodes.error/0`.** Probably the test, not the emulator: compiled, the division whose value
  nobody uses is dropped, so nothing divides by zero. If so, the fix belongs in Interlisp/test
  (use the value), not in Maiko.
- **Medley's `ROUND` on large integers** is wrong once the quotient passes about 2^24:
  `(round 2147483648 3)` gives 715827904 and -64. Not Maiko's, and not reported yet.
  `compare.integers` prints it.
- **The two filed issues**, Interlisp/medley#2826 (URaid spins after SIGTERM with no terminal)
  and #2821 (NetHub does not notice the hub has gone when reached through a proxy): their tests
  turn green when the fixes land.

## The C layer

Small tests compiled against Maiko's own sources, with a test `main`, for the parts that stand
alone: byte swapping, the NetHub frame reader, URaid's command reader. Most of Maiko needs a
running image, so this stays small.

## Offering it to the Medley project

The suite is meant to be useful to Maiko's maintainers. Whether it should move under the
Interlisp organisation, be linked from Maiko's README, or stay here and be run by Maiko's CI is
for them to say. It was written by an AI, directed by a person, and its tests are not
individually reviewed by a person; the README says so, which bears on the project's discussion
of AI contributions (Interlisp/medley#2612).
