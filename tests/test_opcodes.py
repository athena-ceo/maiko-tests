# Copyright (c) 2026 Athena Decision Systems SAS. MIT License (see LICENSE).
"""The instruction set: the Medley project's own opcode tests, run headless.

Interlisp/test's maiko/auto/OPCODES.TEST checks BITBLT against a simulation of the Mesa
PrincOps, the stack opcodes and their fallbacks (UFNs), unwinding, closures, free-variable
lookup, array reads and writes for every element type, boxed and unboxed arithmetic and the
transcendentals.  Its harness is tools/DO-TEST.  Interlisp/test has no licence, so neither
file is copied here: they are fetched from the Medley project's repository, at a pinned
commit, into ~/.cache/maiko-tests/, and each run loads them from a copy in its own results.

The compiled file (OPCODES.DFASL, 2022) is what runs.  Its "verified" tests carry the values
they gave when it was compiled, so each compares this emulator with that one; its DEFTESTs
check themselves.  One Medley runs the whole file; each of its tests is reported here as a
test of its own, named opcodes.<name>.
"""
import re
import shutil
import urllib.request
from pathlib import Path

from mt.harness import Fail, test

PIN = "9f6d26f7194d8648b39d98d44fb21565120fd7d4"
SOURCE = f"https://raw.githubusercontent.com/Interlisp/test/{PIN}/"
FILES = ("tools/DO-TEST.DFASL", "maiko/auto/OPCODES.DFASL", "maiko/auto/OPCODES.TEST")
CACHE = Path.home() / ".cache" / "maiko-tests" / f"interlisp-test-{PIN[:12]}"

# The tests in OPCODES.TEST at PIN, in file order (a group's tests as GROUP.TEST).  Checked
# against the fetched file on every run, so a different file cannot be misreported.
TESTS = (
    "BITBLT-DIAGONALS", "BITBLT-SLOPED-LINES", "COPY.N", "COPY.N-UFN", "STORE.N", "STORE.N-UFN",
    "POP.N", "POP.N-UFN", "UNWIND-OFF-BY-1-A", "UNWIND-OFF-BY-1-B", "UNWIND", "UNWIND-2", "FINDKEY",
    "RESTLIST", "CLOSURES", "FREE-VAR-LOOKUP", "ERROR+.T-FIRST", "ERROR+.T-SECOND",
    "ERROR/T.T-DIVISOR", "ERROR/T.T-NUMERATOR", "ERROR/0", "NO-ERROR-0/0",
)
VERIFIED = (
    "AREF1-BIT", "AREF1-BYTE", "AREF1-WORD", "AREF1-SIGNED-WORD", "AREF1-FIXP", "AREF1-FLOATP",
    "AREF1-STRING-CHAR", "AREF1-POINTER", "AREF1-XPOINTER", "AREF1-PUNT", "ARRAY-READ-BIT",
    "ARRAY-READ-BYTE", "ARRAY-READ-WORD", "ARRAY-READ-SIGNED-WORD", "ARRAY-READ-FIXP",
    "ARRAY-READ-FLOATP", "ARRAY-READ-THIN-CHAR", "ARRAY-READ-FAT-CHAR", "ARRAY-READ-POINTER",
    "ARRAY-READ-XPOINTER", "ARRAY-WRITE-BIT", "ARRAY-WRITE-BYTE", "ARRAY-WRITE-WORD",
    "ARRAY-WRITE-SIGNED-WORD", "ARRAY-WRITE-FIXP", "ARRAY-WRITE-FLOATP", "ARRAY-WRITE-THIN-CHAR",
    "ARRAY-WRITE-FAT-CHAR", "ARRAY-WRITE-POINTER", "ARRAY-WRITE-XPOINTER", "INT+", "FLOAT+",
    "MIXED+", "INT-", "FLOAT-", "MIXED-", "INT*", "FLOAT*", "MIXED*", "INT/", "FLOAT/", "MIXED/",
    "INT>", "FLOAT>", "MIXED>", "BOX", "UNBOX", "UBABS", "UBNEGATE", "UBFIX", "UB+", "UB-", "UB*",
    "UB/", "UB>", "UBMAX", "UBMIN", "POLY", "SIN-TEST", "COS-TEST", "EXP-TEST", "LOG-TEST",
)

# Failures known before this suite existed.  Not Maiko issues filed by us: what is known.
KNOWN = {
    "BITBLT-DIAGONALS": "fails since at least 2022 (Interlisp/test's saved results); BITBLT differs "
                        "from the PrincOps simulation from width 1; cause not yet investigated",
    "BITBLT-SLOPED-LINES": "fails since at least 2022 (Interlisp/test's saved results); cause not "
                           "yet investigated",
    "ERROR/0": "fails since at least 2022; likely the test, not Maiko: compiled, the division's "
               "unused value is dropped, so nothing divides by zero (the same division, its value "
               "used, does signal the error)",
}


# --- the files -----------------------------------------------------------------------------

def fetch():
    """The three files, from the cache or fetched at PIN."""
    for f in FILES:
        p = CACHE / f
        if p.exists():
            continue
        p.parent.mkdir(parents=True, exist_ok=True)
        try:
            with urllib.request.urlopen(SOURCE + f, timeout=60) as r:
                data = r.read()
        except OSError as e:
            raise Fail(f"could not fetch {SOURCE + f}: {e}")
        tmp = p.with_suffix(p.suffix + ".part")
        tmp.write_bytes(data)
        tmp.replace(p)
    return CACHE


def entries(text):
    """(kind, name, printed) in file order.  kind: 'test' for a DEFTEST or a group's DO-TEST
    (named GROUP.TEST), 'verified'; printed: the name a failure message gives."""
    text = re.sub(r"\x06.", "", text.replace("\r", "\n"))     # font changes
    out, group = [], None
    for line in text.split("\n"):
        m = re.match(r"\((?:IL:)?DEFTESTGROUP\s+\(?([^\s()]+)", line)
        if m:
            group = m.group(1)
            continue
        m = re.match(r"\((?:IL:)?DEFTEST\s+\(?([^\s()]+)", line)
        if m:
            group = None
            out.append(("test", m.group(1), m.group(1)))
            continue
        m = re.match(r"\s+\(DO-TEST\s+\(?([^\s()]+)", line)
        if m and group:
            out.append(("test", f"{group}.{m.group(1)}", m.group(1)))
            continue
        m = re.match(r"\(XCL-USER::DEFINE-VERIFIED-TEST\s+XCL-USER::(\S+)", line)
        if m:
            group = None
            out.append(("verified", m.group(1), None))
            continue
        if line.startswith("("):
            group = None
    return out


# --- the run -------------------------------------------------------------------------------

SCRIPT = """(SETQ MT.LIB "{DSK}%s/")
(MT.TRY HARNESS (PROGN (LOAD (CONCAT MT.LIB "DO-TEST.DFASL")) T))
(MT.TRY OPCODES (PROG ((S (OPENSTREAM (CONCAT (UNIX-GETENV (QUOTE MTDIR)) "opcodes.log")
                                      (QUOTE OUTPUT) (QUOTE NEW))))
  (CL:LET ((CL:*ERROR-OUTPUT* S) (CL:*STANDARD-OUTPUT* S))
    (LOAD (CONCAT MT.LIB "OPCODES.DFASL")))
  (CLOSEF S)
  (RETURN T)))
(LOGOUT T)"""

_run = {}       # the one run's verdicts, shared by every opcodes.* test of this process


def verdicts(ctx):
    """{name: None if it passed, else why it failed}, from one Medley running the whole file."""
    if "verdicts" in _run:
        return _run["verdicts"]
    if "error" in _run:
        raise Fail(_run["error"])
    try:
        _run["verdicts"] = _verdicts(ctx)
    except Fail as e:
        _run["error"] = f"the opcode run failed: {e}"
        raise
    _run["where"] = ctx.work
    return _run["verdicts"]


def _verdicts(ctx):
    src = fetch()
    order = entries((src / "maiko/auto/OPCODES.TEST").read_text(encoding="latin-1"))
    if [n for k, n, _ in order if k == "test"] != list(TESTS) or \
            [n for k, n, _ in order if k == "verified"] != list(VERIFIED):
        raise Fail(f"{src / 'maiko/auto/OPCODES.TEST'} does not hold the tests this suite lists")
    lib = ctx.work / "lib"
    lib.mkdir(exist_ok=True)
    for f in ("tools/DO-TEST.DFASL", "maiko/auto/OPCODES.DFASL"):
        shutil.copy(src / f, lib)
    m = ctx.medley(SCRIPT % lib)
    if not m.wait_exit(600):
        raise Fail("the opcode tests did not finish within 600 s")
    r = m.results()
    if r.get("HARNESS") != "T":
        raise Fail("loading DO-TEST failed")
    log = m.dir / "opcodes.log"
    lines = log.read_text(errors="replace").replace("\r", "\n").split("\n") if log.exists() else []
    finished = r.get("OPCODES") == "T"

    failed = {}
    reported = []           # verified results, in order
    for line in lines:
        t = re.match(r'Test "(.+)" failed', line) or re.match(r':(?:BEFORE|AFTER) forms for test "(.+)"', line)
        if t:
            failed[t.group(1)] = line.strip()
        v = re.match(r"Test: (.*), (succeeded|failed)", line)
        if v:
            reported.append((v.group(1), v.group(2) == "succeeded"))
    if len(reported) > len(VERIFIED):
        raise Fail(f"opcodes.log reports {len(reported)} verified tests; the file has {len(VERIFIED)}")

    # A DEFTEST says nothing when it passes: it passed if the run went past it, which a later
    # verified test's line shows, or finished.
    reached = -1
    seen = 0
    for i, (kind, _, _) in enumerate(order):
        if kind == "verified":
            seen += 1
            if seen <= len(reported):
                reached = i
    out, seen, stopped = {}, 0, "the run stopped before this test (see opcodes.log)"
    for i, (kind, name, printed) in enumerate(order):
        if kind == "verified":
            if seen < len(reported):
                message, ok = reported[seen]
                out[name] = None if ok else f"gave a different value from the 2022 emulator ({message})"
            else:
                out[name] = stopped
            seen += 1
        elif printed in failed:
            out[name] = failed[printed]
        else:
            out[name] = None if finished or i < reached else stopped
    return out


def register(name):
    @test("opcodes." + name.lower(), issue=KNOWN.get(name))
    def run(ctx):
        why = verdicts(ctx)[name]
        if why:
            if _run.get("where") and _run["where"] != ctx.work:
                ctx.note(f"the run's files: {_run['where']}")
            raise Fail(why)
    run.__doc__ = f"OPCODES.TEST's {name}."
    return run


for _name in TESTS + VERIFIED:
    register(_name)
