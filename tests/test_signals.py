# Copyright (c) 2026 Athena Decision Systems SAS. MIT License (see LICENSE).
"""How the emulator ends: quit signals, a hang-up, and its display going away."""
import signal
import time

from mt.harness import Fail, test

READY = "(MT.EMIT (QUOTE READY) T)"


def stops_within(ctx, m, seconds, what):
    if not m.wait_exit(seconds):
        pct = m.cpu_percent(3) if m.running() else 0
        raise Fail(f"still running {seconds} s after {what}, at {pct:.0f}% of a CPU")


@test("signal.term.no-terminal", issue="Interlisp/medley#2826")
def term_no_terminal(ctx):
    """SIGTERM, the usual request to stop (kill, pkill, Activity Monitor's Quit), with stdin at
    end of file, as when Medley is started by a script, an app or a service."""
    m = ctx.medley(READY)
    m.wait_result("READY")
    m.signal(signal.SIGTERM)
    stops_within(ctx, m, 10, "SIGTERM with no terminal")


@test("signal.term.terminal")
def term_terminal(ctx):
    """SIGTERM with a terminal: URaid waits for a command without using the CPU, and its
    'e' command (confirmed with 'y') exits."""
    m = ctx.medley(READY, stdin="pty")
    m.wait_result("READY")
    m.signal(signal.SIGTERM)
    time.sleep(3)
    if not m.running():
        ctx.note("exited on SIGTERM without entering URaid")
        return
    pct = m.cpu_percent(5)
    if pct > 2:
        raise Fail(f"waiting in URaid at a terminal, it used {pct:.0f}% of a CPU")
    m.type("e\n")
    time.sleep(1)
    m.type("y\n")
    if not m.wait_exit(10):
        raise Fail("URaid's 'e', 'y' did not exit")


@test("signal.hup")
def hup(ctx):
    """SIGHUP, what a closing terminal sends."""
    m = ctx.medley(READY)
    m.wait_result("READY")
    m.signal(signal.SIGHUP)
    stops_within(ctx, m, 10, "SIGHUP")


@test("display.lost")
def display_lost(ctx):
    """The X server goes away (XQuartz quits, an ssh connection drops): the emulator exits
    rather than lingering."""
    d = ctx.display()
    m = ctx.medley(READY, display=d)
    m.wait_result("READY")
    d.stop()
    stops_within(ctx, m, 10, "its X display went away")
