# Copyright (c) 2026 Athena Decision Systems SAS. MIT License (see LICENSE).
"""Starting, running a script, idling, and logging out."""
from mt.harness import Fail, test

SUM = "(MT.EMIT (QUOTE SUM) (PLUS 2 3))\n(LOGOUT T)"


def boots(ctx, sysout):
    m = ctx.medley(SUM, sysout=sysout)
    if not m.wait_exit(300):
        r = m.results()
        raise Fail("still running 300 s after start" + ("" if r else "; it never ran the script"))
    r = m.results()
    if r.get("BOOTED") != "T":
        raise Fail(f"exited without running the script (see {m.log.name})")
    if r.get("SUM") != "5":
        raise Fail(f"(PLUS 2 3) gave {r.get('SUM')!r}")
    if m.proc.returncode != 0:
        raise Fail(f"LOGOUT exited with status {m.proc.returncode}, not 0")


@test("boot.lisp")
def boot_lisp(ctx):
    boots(ctx, "lisp")


@test("boot.full")
def boot_full(ctx):
    boots(ctx, "full")


@test("boot.apps")
def boot_apps(ctx):
    boots(ctx, "apps")


@test("idle.cpu")
def idle_cpu(ctx):
    """Waiting at the Exec, the emulator sleeps rather than spins."""
    m = ctx.medley("(MT.EMIT (QUOTE READY) T)")
    m.wait_result("READY")
    m.cpu_percent(5)                    # let the start-up settle
    pct = m.cpu_percent(30)
    ctx.note(f"idle CPU: {pct:.1f}% of one CPU over 30 s")
    if pct > 5:
        raise Fail(f"idle at the Exec, it used {pct:.1f}% of a CPU over 30 s (limit 5%)")
