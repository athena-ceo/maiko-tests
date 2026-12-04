<!-- Copyright (c) 2026 Athena Decision Systems SAS. MIT License (see LICENSE). -->

# Using maiko-tests on your own Maiko work

This is for a Medley or Maiko developer who wants to know whether a change to Maiko broke
anything. It assumes you have a Maiko source tree you build yourself and a Medley you run.

## What you need

- **Python 3.8 or later.** Standard library only; nothing to install with pip.
- **Xvfb and xwd.** Every test runs Medley on a virtual X display, so nothing appears on your
  screen and your own Medley is untouched.
  - macOS: XQuartz provides both (`/opt/X11/bin/Xvfb`, `/opt/X11/bin/xwd`).
  - Debian or Ubuntu: `sudo apt install xvfb x11-apps`.
- **A Medley with its sysouts:** a directory holding the `medley` launcher script and
  `loadups/` with `lisp.sysout`, `full.sysout` and `apps.sysout`. A release unpacked under your
  home directory (`~/medley-260810/medley`) is found by itself; a checkout of the medley
  repository works too once its loadups are built, if you name it with `--medley`.
- **Network access the first time the opcode tests run.** They download three files from
  Interlisp/test into `~/.cache/maiko-tests/`; later runs use the cache.

So far the suite has been run on macOS on Apple silicon. Linux should work, since nothing in it
is specific to the Mac, but nobody has run it there yet: please say if it does not.

## Running it

    git clone https://github.com/athena-ceo/maiko-tests
    cd maiko-tests
    ./run --medley ~/medley-260810/medley --maiko ~/src/maiko

`--maiko` names a Maiko directory holding your build, as `makeright` and the CMake build leave
it: `darwin.aarch64/ldex`, `linux.x86_64/ldex` and so on. It is passed to Medley as
`--maikodir`. Leave it out to test the release's own emulator (the `maiko/` beside
`--medley`).

A full run takes about four minutes. To run part of it, give name prefixes:

    ./run --maiko ~/src/maiko --only signal          # the signal tests
    ./run --maiko ~/src/maiko --only compare opcodes # instruction set and comparisons
    ./run --list                                     # every test's name

The exit status is 0 when every test passed and 1 when one failed, so the command can stand in
a script or a CI step as it is.

### Before and after a change

The comparison tests (`compare.*`) hold your build to a reference build. By default the
reference is the release's emulator. To see exactly what a change of yours does, build Maiko
before the change and after it, and compare the two:

    ./run --reference ~/src/maiko-before --maiko ~/src/maiko-after --only compare

Any program whose output differs is reported with its first differing lines; both outputs are
kept in full under `results/`.

### The NetHub tests

The three `nethub.*` tests need an emulator built with NetHub support
(`-DMAIKO_ENABLE_NETHUB`, or `make … NETHUB=…` as your build has it). Name it with
`--nethub-maiko DIR`, or put it beside the release as `maiko-nethub/`. Without one, those three
tests fail and say why.

## Reading the results

Each test prints one line, `PASS` or `FAIL`, with its time; a failure adds its reason. For
example:

    FAIL  signal.term.no-terminal  (14 s)
          still running 10 s after SIGTERM with no terminal, at 98% of a CPU
          known bug: Interlisp/medley#2826

- **known bug** means the failure was there before you: an issue already filed, or (for three
  opcode tests) a failure that dates from 2022. The README lists them. The summary line counts
  them apart, so a red line that is *not* marked known is the one to look at.
- A failing test keeps its files under `results/<date-time>/<test>/`: the script Medley ran,
  Medley's own console output, the results it wrote, and a PNG of its screen at the moment of
  failure (a break window usually explains a lot).
- Nothing is skipped. A test that cannot run (no NetHub build, no network for the opcode files)
  fails and says so.

On Medley 260810 with its own Maiko (260319) on macOS arm64, 103 of 108 pass and the 5 failures
are the known ones.

## What each part checks

| Tests | What they show about a build |
|---|---|
| `boot.*`, `idle.cpu` | it starts each sysout, runs a script and exits cleanly; idle, it sleeps |
| `signal.*`, `display.lost` | how it stops: SIGTERM with and without a terminal, SIGHUP, the X server going away |
| `vmem.resume`, `file.round-trip`, `process.stream` | saving and resuming the image, `{DSK}` files byte for byte, subprocesses |
| `nethub.*` | joining a NetHub, exchanging packets, rejoining after the hub restarts |
| `opcodes.*` | the Medley project's own instruction-set tests (Interlisp/test, `maiko/auto/OPCODES.TEST`), each on its own line |
| `compare.*` | ten programs print the same on your build as on the reference |

## Adding a test

A test is a Python function in `tests/`, registered with `@test`. It starts Medley through its
context and raises `Fail` when the emulator misbehaves:

    from mt.harness import Fail, test

    @test("files.empty")
    def empty_file(ctx):
        """An empty file written through {DSK} has length 0, in Medley and on the host."""
        m = ctx.medley('(SETQ F (CONCAT (UNIX-GETENV (QUOTE MTDIR)) "empty.txt"))\n'
                       '(CLOSEF (OPENSTREAM F (QUOTE OUTPUT) (QUOTE NEW)))\n'
                       '(MT.TRY LENGTH (GETFILEINFO F (QUOTE LENGTH)))\n'
                       '(LOGOUT T)')
        if not m.wait_exit(120):
            raise Fail("did not finish within 120 s")
        if m.results().get("LENGTH") != "0":
            raise Fail(f"Medley gives its length as {m.results().get('LENGTH')!r}")
        if (m.dir / "empty.txt").stat().st_size != 0:
            raise Fail("the file on the host is not empty")

The script is Interlisp forms, loaded at start-up after a short prelude:

- `(MT.EMIT KEY VALUE)` writes a result; `m.results()` reads them back as a dictionary.
- `(MT.TRY KEY FORM)` writes FORM's value, or `ERROR` if it signalled one.
- `MTDIR` (an environment variable) is the run's own scratch directory, as a `{DSK}` path.
- End with `(LOGOUT T)` when the test waits for Medley to exit.

On the Python side, `ctx.medley(script, sysout=…, stdin="pty", maiko=…, extra=[…])` starts a
Medley; the returned object has `wait_result`, `wait_exit`, `cpu_percent`, `signal`, `type`
(into a pty) and `kill`. Everything a test starts is killed with SIGKILL when it ends, whatever
happens. Give a test of a known bug its issue: `@test("…", issue="Interlisp/medley#NNNN")`.

## Adding a program to the comparison

Drop a file into `corpus/`; the next run picks it up as `compare.<file name>`. A program prints
to standard output (`format t`, `print`), and everything it prints is compared. Start from an
existing one. Things to know:

- The first line is `(DEFINE-FILE-INFO :PACKAGE "XCL-USER" :READTABLE "XCL" :BASE 10)` and the
  last is `IL:STOP`.
- Print nothing that changes from run to run: an array or a stream prints with its address
  (`#<ARRAY … @ 770,270>`), so print arrays as lists; no times, dates or hash-table order.
- Keep interpreted recursion under about 100 calls deep, compiled under about 2,000. A stack
  overflow does not come back as an error: the run stops, and after three minutes the suite
  reports the program as stuck.
- Wrap operations that may signal (float overflow, division by zero) in `handler-case` and
  print what happened; an error that escapes stops the program, and a program that does not
  finish on the reference build is reported as a corpus problem, not a Maiko one.
- Run it against the release twice (`./run --only compare.yours`, which then compares two runs
  of the same build) to be sure its output is the same every time.

## Where it is going

`docs/BACKLOG.md` lists what is planned and what is known to be missing.
