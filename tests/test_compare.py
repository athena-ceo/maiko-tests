# Copyright (c) 2026 Athena Decision Systems SAS. MIT License (see LICENSE).
"""Comparison between builds: small programs whose printed output must be the same, byte for
byte, on the build under test and on a reference build.

The programs are in corpus/, one file each, in Common Lisp (with IL: for Interlisp's own
functions).  Nobody wrote the expected answers: the reference emulator gives them, by default
the release's own (--reference DIR names another).  A difference is the finding.  When the
build under test is the reference, it is run twice and held to itself: a check that the
programs print the same thing every time, which a comparison needs.

All the programs run in one Medley per build, the two Medleys side by side; each program is
reported as compare.<program>.
"""
import difflib
import time

from mt import xwd
from mt.harness import ROOT, Fail, test

CORPUS = ROOT / "corpus"
QUIET = 180        # a run that finishes no program for this long is stuck: it is stopped

# A program's output is what it prints to *STANDARD-OUTPUT*, which is bound to its own file.
# LOAD's SYSLOAD mode prints nothing of its own.  A program stopped by an error leaves what it
# printed so far, then a last line saying so.
SCRIPT = """(SETQ MT.CORPUS "{DSK}%s/")
(SETQ MT.OUTDIR (CONCAT (UNIX-GETENV (QUOTE MTDIR)) "out/"))
(DEFINEQ (MT.PROGRAM (LAMBDA (NAME)
  (PROG ((S (OPENSTREAM (CONCAT MT.OUTDIR NAME ".txt") (QUOTE OUTPUT) (QUOTE NEW))) (HELPFLAG NIL) R)
    (SETQ R (CL:LET ((CL:*STANDARD-OUTPUT* S))
              (XCL:HANDLER-CASE (PROGN (CL:LOAD (CONCAT MT.CORPUS NAME ".lisp") :VERBOSE NIL :PRINT NIL) T)
                (CL:ERROR (C) (CL:PRINC-TO-STRING C)))))
    (OR (EQ R T) (PROGN (PRIN1 "*** stopped by an error: " S) (PRIN1 R S) (PRIN1 (CHARACTER 10) S)))
    (CLOSEF S)
    (MT.EMIT NAME (COND ((EQ R T) (QUOTE OK)) (T (QUOTE ERROR))))))))
%s
(LOGOUT T)"""


def programs():
    return sorted(p.stem for p in CORPUS.glob("*.lisp"))


_run = {}


def outcome(ctx):
    """{program: (reference output, output under test, reference status, status under test)}."""
    if "result" in _run:
        return _run["result"]
    if "error" in _run:
        raise Fail(_run["error"])
    try:
        _run["result"] = _outcome(ctx)
    except Fail as e:
        _run["error"] = f"the comparison run failed: {e}"
        raise
    return _run["result"]


def _outcome(ctx):
    names = programs()
    script = SCRIPT % (CORPUS, "\n".join(f'(MT.PROGRAM "{n}")' for n in names))
    same = ctx.cfg.reference.resolve() == ctx.cfg.maiko.resolve()
    _run["same"] = same
    runs = []
    for maiko in (ctx.cfg.reference, ctx.cfg.maiko):
        m = ctx.medley(script, maiko=maiko)
        (m.dir / "out").mkdir(exist_ok=True)
        runs.append(m)
    stuck = {}
    progress = [(0, time.time())] * len(runs)
    def alive(m):
        return m.proc.poll() is None or m.running()

    while any(alive(m) for m in runs):
        for i, m in enumerate(runs):
            done = len([k for k in m.results() if k in names])
            if done != progress[i][0]:
                progress[i] = (done, time.time())
            elif alive(m) and time.time() - progress[i][1] > QUIET:
                left = [n for n in names if n not in m.results()]
                stuck[i] = left[0] if left else None
                xwd.snapshot(m.display.name, ctx.work / f"stuck{i}.png", ctx.cfg.xwd)
                m.kill()
        time.sleep(1)
    _run["stuck"] = stuck
    out = {}
    for n in names:
        texts, status = [], []
        for m in runs:
            f = m.dir / "out" / f"{n}.txt"
            texts.append(f.read_text(errors="replace") if f.exists() else None)
            status.append(m.results().get(n))
        out[n] = (texts[0], texts[1], status[0], status[1])
    _run["dirs"] = [m.dir for m in runs]
    _run["work"] = ctx.work.name
    return out


def first_difference(a, b):
    a, b = a.splitlines(), b.splitlines()
    for line in difflib.unified_diff(a, b, "reference", "under test", n=0, lineterm=""):
        if line.startswith("@@"):
            continue
        yield line


def register(name):
    @test("compare." + name)
    def run(ctx):
        ref, got, ref_status, got_status = outcome(ctx)[name]
        where = " and ".join(str(d / "out" / f"{name}.txt") for d in _run["dirs"])
        stuck = _run.get("stuck", {})
        for i, who in ((0, "the reference build"), (1, "the build under test")):
            if stuck.get(i) == name:
                raise Fail(f"{who} was stuck in this program for {QUIET} s and was stopped "
                           f"(its screen: {ctx.work.parent / _run['work'] / f'stuck{i}.png'})")
        for i, who in ((0, "the reference build"), (1, "the build under test")):
            if i in stuck and (ref_status, got_status)[i] is None:
                raise Fail(f"not reached: {who} was stopped while stuck in compare.{stuck[i]}")
        if ref_status != "OK":
            raise Fail("the program did not run cleanly on the reference build "
                       f"({ref_status or 'did not finish'}): the corpus needs fixing ({where})")
        if got is None or got_status is None:
            raise Fail("the build under test did not finish the program")
        if got != ref:
            diff = list(first_difference(ref, got))
            shown = "\n      ".join(diff[:12]) + ("\n      …" if len(diff) > 12 else "")
            raise Fail(f"the output differs ({len(diff)} lines; files: {where}):\n      {shown}")
        if _run.get("same") and not _run.get("said"):
            _run["said"] = True
            ctx.note("the build under test is the reference: each compare.* test holds it to a second run of itself")
    run.__doc__ = f"corpus/{name}.lisp prints the same on the build under test as on the reference."
    return run


for _name in programs():
    register(_name)
