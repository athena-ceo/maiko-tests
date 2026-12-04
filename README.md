# maiko-tests

Tests for [Maiko](https://github.com/Interlisp/maiko), the virtual machine that runs
[Medley Interlisp](https://interlisp.org/). They run any Maiko build headless and say, test by
test, whether the emulator behaves: how it starts, idles, saves its image, reads and writes
files, runs subprocesses, uses its NetHub network, how it stops, and whether its instructions
compute what they did in 2022 (the Medley project's own opcode tests), and whether two builds
print the same results for a corpus of small programs.

Maiko has no automated tests of its own: its GitHub build checks that it compiles. The Medley
project's test cases ([Interlisp/test](https://github.com/Interlisp/test)) are mostly about the
Lisp language and are run by hand inside Medley. This suite tests the emulator from the outside,
as a program.

> **How this was written.** The code and the tests here were written by an AI (Anthropic's
> Claude), directed by a person; do not assume each test has been reviewed by a person. Tests
> are checked by running them: against the release, against builds carrying a known fix, and,
> for the instruction-set and comparison tests, against builds broken on purpose. It changes no Maiko code:
> when a test finds a bug, the bug is reported to the Medley project in words and left to its
> maintainers.

**Working on Maiko?** [docs/USING.md](docs/USING.md) explains how to run the suite against your
own build, compare a build before and after a change, read the results, and add a test or a
program. [docs/BACKLOG.md](docs/BACKLOG.md) lists what is planned and what is still open.

## Running it

Needs Python 3 (standard library only), a Medley release, and Xvfb: on a Mac, XQuartz provides
it (`/opt/X11/bin/Xvfb`); on Debian or Ubuntu, `apt install xvfb x11-apps`. Nothing appears on
the screen and nothing is written to `~/il`.

    ./run                                  # every test, against the newest ~/medley-*/ release
    ./run --maiko ~/src/maiko              # against your own build (holds darwin.aarch64/ldex etc.)
    ./run --only signal nethub             # tests whose names start with these
    ./run --list

`--medley DIR` names a release's `medley/` directory if it is not under `~/medley-*`.
The NetHub tests need an emulator built with NetHub support (`-DMAIKO_ENABLE_NETHUB`); give its
directory with `--nethub-maiko`, or put it beside the release as `maiko-nethub/`.

Each test prints PASS or FAIL with its reason. A failing test's files (Medley's output, the
script it ran, a screenshot of its screen) are kept under `results/<time>/<test>/`. The exit
status is 0 when every test passed.

Nothing is skipped: a test of a known bug fails until the bug is fixed, and the summary names
its issue.

## The tests

| Test | Checks that |
|---|---|
| `boot.lisp`, `boot.full`, `boot.apps` | each sysout starts, runs a script given as REM.CM, and `(LOGOUT T)` exits with status 0 |
| `idle.cpu` | waiting at the Exec, the emulator uses under 5% of a CPU |
| `signal.term.no-terminal` | SIGTERM with stdin at end of file (started by a script or an app) ends it within 10 s |
| `signal.term.terminal` | SIGTERM with a terminal opens URaid, which waits without using the CPU and exits on `e`, `y` |
| `signal.hup` | SIGHUP ends it |
| `display.lost` | it exits when its X server goes away |
| `vmem.resume` | a value set before `(LOGOUT)` is there after continuing from the saved image |
| `file.round-trip` | all 256 byte values written to `{DSK}`, under a name with a space, read back the same in Medley and on the host |
| `process.stream` | `CREATE-PROCESS-STREAM` runs a Unix command and its output reads back |
| `nethub.echo` | a Medley joins a NetHub and gets replies to XNS Echo requests |
| `nethub.rejoin` | after the hub restarts, `(RESTART.ETHER)` puts the Medley back on it |
| `nethub.rejoin.behind-proxy` | the same when the hub is reached through a proxy that keeps the connection half open |
| `opcodes.*` (84 tests) | the Medley project's opcode tests pass: see below |
| `compare.*` (10 tests) | each program in `corpus/` prints the same on the build under test as on a reference build: see below |

### The opcode tests

The Medley project's [Interlisp/test](https://github.com/Interlisp/test) holds a self-checking
file of instruction-set tests, `maiko/auto/OPCODES.TEST`: BITBLT against a simulation of the
Mesa PrincOps, the stack opcodes and their fallbacks, unwinding, closures, free-variable lookup,
array reads and writes for every element type, boxed and unboxed arithmetic, and the
transcendental functions. Its compiled form (2022) carries the values each "verified" test gave
when it was compiled, so those compare the emulator under test with the one of 2022.

That repository has no licence, so its files are not copied here: the runner fetches
`OPCODES.DFASL`, `OPCODES.TEST` and the harness `tools/DO-TEST.DFASL` at a pinned commit into
`~/.cache/maiko-tests/`. One Medley loads them; each test in the file is reported on its own line
as `opcodes.<name>`, from that one run.

### Comparing two builds

`corpus/` holds small programs in Common Lisp (with `IL:` for Interlisp's own functions), one
file each: integers across Medley's three representations, bignums and ratios, floats and the
transcendental functions, recursion and non-local exits, the garbage collector (a structure kept
while much more is allocated and dropped), strings thin and fat with FORMAT and the reader,
sequences and arrays of every element type with hash tables, closures and conditions, bitmaps
drawn with BITBLT, lines and text (printed as a hash of every row), and Interlisp's list,
property and atom functions. Most run interpreted, then compiled.

Nobody wrote their expected output. Each program runs on the build under test and on a
reference build (`--reference DIR`, by default the release's own emulator), the two Medleys side
by side, and the outputs must be the same byte for byte; a difference is reported with its first
lines. When the build under test is the reference, it is held to a second run of itself, which
checks that the programs print the same thing every time. A run that finishes no program for
three minutes is stopped and its screen kept.

As a check, an emulator built with its floating-point addition made wrong by 2 parts in ten
million above 1,000 fails `compare.floats`, `compare.integers` and `compare.bignums` (and the
opcode tests `int+`, `float+` and `mixed+`); one with an error in an unboxed float instruction no
program uses fails only `opcodes.ub+`.

Writing the programs taught a few things about Medley worth knowing when adding one: an
interpreted recursion overflows the stack between 100 and 150 calls deep, a compiled one between
2,000 and 3,000, and a stack overflow does not return as an error; a float operation that
overflows signals an error; arrays print with their address, so a program prints them as lists;
the compiler does not compile a function with nested HANDLER-CASE and UNWIND-PROTECT
(`control.lisp` prints the message); and a file must end with `IL:STOP`.

The NetHub tests run their own hub (`mt/hub.py`), which repeats frames between machines like
Maiko's NetHub and also answers XNS Echo requests addressed to its own MAC address.

### Known bugs, as of Medley 260810 / Maiko 260319 on macOS arm64

| Test | Issue |
|---|---|
| `signal.term.no-terminal` | [Interlisp/medley#2826](https://github.com/Interlisp/medley/issues/2826): URaid reads end of file for ever, at 100% of a CPU |
| `nethub.rejoin.behind-proxy` | [Interlisp/medley#2821](https://github.com/Interlisp/medley/issues/2821): reading end of file from the hub does not close the connection, so `(RESTART.ETHER)` never reconnects |

Each was checked against an emulator built with the fix described in its issue: the test passes.

Three opcode tests failed already in Interlisp/test's saved results of 2022 and still do; none is
reported upstream yet:

| Test | What is known |
|---|---|
| `opcodes.bitblt-diagonals` | BITBLT's result differs from the PrincOps simulation from a width of 1; not yet investigated |
| `opcodes.bitblt-sloped-lines` | the same family; not yet investigated |
| `opcodes.error/0` | probably the test, not the emulator: compiled, the division's value is unused and dropped, so nothing divides by zero; the same division with its value used signals the error |

The summary counts these as known.

Noticed while writing the corpus, not a Maiko matter and not reported yet: Medley's `ROUND` of
two integers is wrong once the quotient passes about 2^24 — `(round 2147483648 3)` gives 715827904
and -64, where 715827883 and -1 are right; `FLOOR`, `CEILING` and `TRUNCATE` are right.
`compare.integers` prints it, so a build that fixes it will show as a difference. As a check that the opcode tests see what they claim, an
emulator built with its unboxed float addition made deliberately wrong (by 1.0) fails
`opcodes.ub+` and nothing else.
`nethub.rejoin` passes on the stock emulator because, when the hub closes the connection
outright, the Medley's own traffic soon fails to send and that closes it; through a proxy,
sending keeps succeeding and only end of file could tell.

## Layout

    run              the runner
    mt/harness.py    displays, Medley runs, results, clean-up
    mt/hub.py        the NetHub with its echo server
    mt/xwd.py        screenshots of a virtual display, as PNG
    tests/           the tests, one module per area (test_opcodes.py fetches Interlisp/test's files)
    corpus/          the programs compare.* runs on two builds

A test is a Python function registered with `@test`. It starts Medleys through its context
(`ctx.medley(script)`), each on its own virtual display, with its own id and its own
`LOGINDIR`, and raises `Fail` when the emulator misbehaves. A script is Interlisp forms, loaded
at start-up after a short prelude: `(MT.EMIT KEY VALUE)` writes a result the test reads, and
`(MT.TRY KEY FORM)` writes FORM's value, or `ERROR`. Every emulator a test started is killed
with SIGKILL when it ends.

## Status

Tested on macOS (Apple silicon) with Medley release 260810: 103 pass, and the 5 that fail are the
known ones above. Next: Linux and the SDL display, and a GitHub build.
