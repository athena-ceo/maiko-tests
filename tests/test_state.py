# Copyright (c) 2026 Athena Decision Systems SAS. MIT License (see LICENSE).
"""What the emulator keeps: the saved image, files, and what a subprocess says."""
from mt.harness import Fail, test


@test("vmem.resume")
def vmem_resume(ctx):
    """A value set before (LOGOUT), which saves the image, is there when Medley continues
    from the saved image."""
    m = ctx.medley("(SETQ MT.VALUE 4242)\n(MT.EMIT (QUOTE SET) MT.VALUE)\n(LOGOUT)")
    if not m.wait_exit(300):
        raise Fail("(LOGOUT) did not exit within 300 s")
    if m.results().get("SET") != "4242":
        raise Fail("the first run did not get as far as setting the value")
    vmems = list((m.logindir / "vmem").glob("*.virtualmem"))
    if not vmems:
        raise Fail("(LOGOUT) wrote no virtual-memory file")
    m2 = ctx.medley("(MT.EMIT (QUOTE VALUE) (AND (BOUNDP (QUOTE MT.VALUE)) MT.VALUE))\n(LOGOUT T)",
                    sysout="resume", run_id=m.id, display=m.display)
    if not m2.wait_exit(300):
        raise Fail("the resumed Medley did not exit within 300 s")
    got = m2.results().get("VALUE")
    if got != "4242":
        raise Fail(f"after resuming, MT.VALUE is {got!r}, not 4242")


ROUND_TRIP = """(SETQ MT.FILE (CONCAT (UNIX-GETENV (QUOTE MTDIR)) "round trip.bin"))
(MT.TRY WRITE (PROG ((S (OPENSTREAM MT.FILE (QUOTE OUTPUT) (QUOTE NEW))))
  (for I from 0 to 255 do (BOUT S I)) (CLOSEF S) (RETURN T)))
(MT.TRY READ (PROG ((S (OPENSTREAM MT.FILE (QUOTE INPUT))) (OK T))
  (for I from 0 to 255 do (OR (EQ (BIN S) I) (SETQ OK NIL)))
  (SETQ OK (AND OK (EOFP S))) (CLOSEF S) (RETURN OK)))
(LOGOUT T)"""


@test("file.round-trip")
def file_round_trip(ctx):
    """Every byte value, written through {DSK} to a file whose name has a space, reads back
    the same in Medley and on the host."""
    m = ctx.medley(ROUND_TRIP)
    if not m.wait_exit(120):
        raise Fail("did not finish within 120 s")
    r = m.results()
    if r.get("WRITE") != "T":
        raise Fail(f"writing the file gave {r.get('WRITE')!r}")
    if r.get("READ") != "T":
        raise Fail(f"reading it back in Medley gave {r.get('READ')!r}")
    files = [p for p in m.dir.iterdir() if p.name.startswith("round trip.bin")]
    if not files:
        raise Fail("no file named 'round trip.bin…' on the host")
    data = files[0].read_bytes()
    if data != bytes(range(256)):
        raise Fail(f"the host file holds {len(data)} bytes, not the 256 written")


@test("process.stream")
def process_stream(ctx):
    """A Unix command run from Lisp (CREATE-PROCESS-STREAM) and its output read back: the
    path the clipboard and every subprocess take."""
    m = ctx.medley('(MT.TRY LINE (PROG ((S (CREATE-PROCESS-STREAM "echo maiko-tests")))'
                   ' (RETURN (PROG1 (CL:READ-LINE S) (CLOSEF S)))))\n(LOGOUT T)')
    if not m.wait_exit(120):
        raise Fail("did not finish within 120 s (reading the subprocess may have hung)")
    got = m.results().get("LINE")
    if got != '"maiko-tests"':
        raise Fail(f"the subprocess's line read back as {got!r}")
