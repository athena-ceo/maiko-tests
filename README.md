# maiko-tests

Tests for [Maiko](https://github.com/Interlisp/maiko), the virtual machine that runs
[Medley Interlisp](https://interlisp.org/). They run any Maiko build headless and say, test by
test, whether the emulator behaves: how it starts, idles, saves its image, reads and writes
files, runs subprocesses, uses its NetHub network, and how it stops.

Maiko has no automated tests of its own: its GitHub build checks that it compiles. The Medley
project's test cases ([Interlisp/test](https://github.com/Interlisp/test)) are mostly about the
Lisp language and are run by hand inside Medley. This suite tests the emulator from the outside,
as a program.

> **How this was written.** The code here was written with AI assistance (Anthropic's Claude),
> and every test is read and accepted by a person before it is added. It changes no Maiko code:
> when a test finds a bug, the bug is reported to the Medley project in words and left to its
> maintainers.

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

The NetHub tests run their own hub (`mt/hub.py`), which repeats frames between machines like
Maiko's NetHub and also answers XNS Echo requests addressed to its own MAC address.

### Known bugs, as of Medley 260810 / Maiko 260319 on macOS arm64

| Test | Issue |
|---|---|
| `signal.term.no-terminal` | [Interlisp/medley#2826](https://github.com/Interlisp/medley/issues/2826): URaid reads end of file for ever, at 100% of a CPU |
| `nethub.rejoin.behind-proxy` | [Interlisp/medley#2821](https://github.com/Interlisp/medley/issues/2821): reading end of file from the hub does not close the connection, so `(RESTART.ETHER)` never reconnects |

Each was checked against an emulator built with the fix described in its issue: the test passes.
`nethub.rejoin` passes on the stock emulator because, when the hub closes the connection
outright, the Medley's own traffic soon fails to send and that closes it; through a proxy,
sending keeps succeeding and only end of file could tell.

## Layout

    run              the runner
    mt/harness.py    displays, Medley runs, results, clean-up
    mt/hub.py        the NetHub with its echo server
    mt/xwd.py        screenshots of a virtual display, as PNG
    tests/           the tests, one module per area

A test is a Python function registered with `@test`. It starts Medleys through its context
(`ctx.medley(script)`), each on its own virtual display, with its own id and its own
`LOGINDIR`, and raises `Fail` when the emulator misbehaves. A script is Interlisp forms, loaded
at start-up after a short prelude: `(MT.EMIT KEY VALUE)` writes a result the test reads, and
`(MT.TRY KEY FORM)` writes FORM's value, or `ERROR`. Every emulator a test started is killed
with SIGKILL when it ends.

## Status

Tested on macOS (Apple silicon) with Medley release 260810. Linux and the SDL display, the
instruction-set tests and a GitHub build come next.
