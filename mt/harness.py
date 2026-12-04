# Copyright (c) 2026 Athena Decision Systems SAS. MIT License (see LICENSE).
"""The harness: headless displays, Medley runs, results, clean-up.

A test is a function decorated with @test.  It receives a Context, starts one or more
Medleys through it, acts on them, and raises Fail when the emulator does not behave.
Everything a test starts is killed (SIGKILL) and its display stopped when the test ends,
whatever the outcome.
"""
import os
import pty
import re
import shutil
import signal
import socket
import subprocess
import threading
import time
from pathlib import Path

from mt import xwd

ROOT = Path(__file__).resolve().parent.parent
TESTS = []          # (name, function, issue)
VM_NAMES = ("ldex", "ldesdl")


class Fail(Exception):
    """The emulator did not behave as the test expects."""


def test(name, issue=None):
    """Register a test.  issue: the upstream issue a failure of this test is known to be."""
    def register(fn):
        TESTS.append((name, fn, issue))
        return fn
    return register


# --- configuration -------------------------------------------------------------------------

class Config:
    def __init__(self, medley, maiko, nethub_maiko, results, reference=None):
        self.medley = Path(medley)              # a Medley release's medley/ directory
        self.maiko = Path(maiko)                # the emulator build under test
        self.reference = Path(reference) if reference else self.medley.parent / "maiko"   # for compare.*
        self.nethub_maiko = Path(nethub_maiko) if nethub_maiko else None
        self.results = Path(results)
        self.xvfb = shutil.which("Xvfb") or "/opt/X11/bin/Xvfb"
        self.xwd = shutil.which("xwd") or "/opt/X11/bin/xwd"


def default_medley():
    found = sorted(Path.home().glob("medley-*/medley"))
    return found[-1] if found else None


# --- processes -------------------------------------------------------------------------------

def _ps():
    out = subprocess.run(["ps", "-axww", "-o", "pid=,command="], capture_output=True, text=True).stdout
    for line in out.splitlines():
        pid, _, cmd = line.strip().partition(" ")
        yield int(pid), cmd.strip()


def emulator_pids(run_id, vm_only=False):
    """Pids of the emulator processes (ldex/ldesdl and their lde helpers) started with -id RUN_ID."""
    names = VM_NAMES if vm_only else VM_NAMES + ("lde", "ldeinit")
    pat = re.compile(r"(^|/)(%s)\s.*\s-id\s+%s(\s|$)" % ("|".join(names), re.escape(run_id)))
    return [pid for pid, cmd in _ps() if pat.search(cmd)]


def cpu_seconds(pid):
    """CPU time used so far by PID, in seconds, or None if it is gone."""
    out = subprocess.run(["ps", "-o", "time=", "-p", str(pid)], capture_output=True, text=True).stdout.strip()
    if not out:
        return None
    days, _, clock = out.rpartition("-")
    secs = 0.0
    for part in clock.split(":"):
        secs = secs * 60 + float(part)
    return secs + (int(days) * 86400 if days else 0)


def alive(pid):
    try:
        os.kill(pid, 0)
        return True
    except ProcessLookupError:
        return False
    except PermissionError:
        return True


# --- a virtual display -----------------------------------------------------------------------

class Display:
    def __init__(self, cfg, log):
        for n in range(90, 200):
            if not Path(f"/tmp/.X{n}-lock").exists() and not Path(f"/tmp/.X11-unix/X{n}").exists():
                break
        else:
            raise Fail("no free X display number between :90 and :199")
        self.name = f":{n}"
        self.proc = subprocess.Popen([cfg.xvfb, self.name, "-screen", "0", "1280x1024x24", "-nolisten", "tcp"],
                                     stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT,
                                     start_new_session=True)
        # The socket file appears before Xvfb accepts on it: a Medley started in between could not
        # open its display.  Wait until a connection is accepted.
        sock = f"/tmp/.X11-unix/X{n}"
        for _ in range(100):
            if Path(sock).exists():
                try:
                    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as c:
                        c.connect(sock)
                    return
                except OSError:
                    pass
            if self.proc.poll() is not None:
                raise Fail(f"Xvfb {self.name} did not start (see xvfb.log)")
            time.sleep(0.1)
        raise Fail(f"Xvfb {self.name} did not open its socket")

    def running(self):
        return self.proc.poll() is None

    def stop(self):
        if self.proc.poll() is None:
            self.proc.kill()
            self.proc.wait()
        # Killed, Xvfb leaves its lock file and socket: remove them, or every run takes up one
        # more display number until none is left.
        n = self.name[1:]
        for p in (f"/tmp/.X{n}-lock", f"/tmp/.X11-unix/X{n}"):
            Path(p).unlink(missing_ok=True)


# --- a Medley run ----------------------------------------------------------------------------

# (PAGEHEIGHT 0): otherwise, once a script's output fills the Exec window, Medley holds it there
# until someone clicks, and the run stops for ever without using the CPU.
PRELUDE = """(DEFINE-FILE-INFO :PACKAGE "INTERLISP" :READTABLE "INTERLISP" :BASE 10)
(PAGEHEIGHT 0)
(DEFINEQ
(MT.EMIT (LAMBDA (KEY VAL)
  (PROG ((S (OPENSTREAM (UNIX-GETENV (QUOTE MTOUT)) (QUOTE APPEND))))
    (PRIN1 KEY S) (PRIN1 " " S) (PRIN2 VAL S) (PRIN1 (CHARACTER 10) S) (CLOSEF S))))
(MT.TRY (NLAMBDA (MT.KEY MT.FORM)
  (* "Unusual names: dynamic binding would let ERRORSET's own FORM shadow ours.")
  (PROG ((MT.R (NLSETQ (EVAL MT.FORM))))
    (MT.EMIT MT.KEY (COND (MT.R (CAR MT.R)) (T (QUOTE ERROR))))))))
(MT.EMIT (QUOTE BOOTED) T)
"""

# REM.CM: Medley stuffs it into the first Exec's type-ahead; it must begin with a double quote
# and hold no other.  The script's path comes through the environment.
REMCM = '"(IL:LOAD (IL:UNIX-GETENV (QUOTE IL:MTSCRIPT)))"\n'


class Medley:
    """One Medley: the launcher script, the emulator it starts, and the results it writes."""

    def __init__(self, ctx, run_id, sysout, script, stdin, maiko, display, extra):
        self.ctx, self.id = ctx, run_id
        d = ctx.work / run_id
        d.mkdir(parents=True, exist_ok=True)
        (d / "il").mkdir(exist_ok=True)
        self.dir, self.logindir = d, d / "il"
        self.outfile = d / "results.txt"
        self.outfile.unlink(missing_ok=True)
        tag = sum(1 for _ in d.glob("script*.lisp"))
        script_path = d / f"script{tag}.lisp"
        script_path.write_text(PRELUDE + script + "\n")
        cm = d / f"rem{tag}.cm"
        cm.write_text(REMCM)
        self.display = display
        env = dict(os.environ, DISPLAY=display.name, OSTYPE="darwin" if os.uname().sysname == "Darwin" else "linux",
                   MTSCRIPT="{DSK}" + str(script_path), MTOUT="{DSK}" + str(self.outfile),
                   MTDIR="{DSK}" + str(d) + "/")
        args = [str(ctx.cfg.medley / "medley"), "--config", "-", "-n", "-i", run_id,
                "-g", "1024x768", "-s", "1024x768", "-x", str(self.logindir), "-cm", str(cm),
                "-d", display.name, "--maikodir", str(maiko)]
        args += ["-u"] if sysout == "resume" else ["--" + sysout]
        args += extra
        self.log = open(d / f"medley{tag}.log", "wb")
        self.master = None
        if stdin == "pty":
            self.master, slave = pty.openpty()
            self.proc = subprocess.Popen(args, cwd=ctx.cfg.medley, env=env, stdin=slave, stdout=slave, stderr=slave,
                                         start_new_session=True)
            os.close(slave)
            threading.Thread(target=self._drain, daemon=True).start()
        else:
            self.proc = subprocess.Popen(args, cwd=ctx.cfg.medley, env=env, stdin=subprocess.DEVNULL,
                                         stdout=self.log, stderr=subprocess.STDOUT, start_new_session=True)

    def _drain(self):
        while True:
            try:
                data = os.read(self.master, 4096)
            except OSError:
                return
            if not data:
                return
            self.log.write(data)
            self.log.flush()

    # what Medley wrote
    def results(self):
        out = {}
        if self.outfile.exists():
            for line in self.outfile.read_text(errors="replace").splitlines():
                key, _, val = line.partition(" ")
                out[key] = val
        return out

    def wait_result(self, key, timeout=240):
        end = time.time() + timeout
        while time.time() < end:
            r = self.results()
            if key in r:
                return r[key]
            if self.proc.poll() is not None and not emulator_pids(self.id):
                raise Fail(f"Medley exited before it wrote {key} (see {self.log.name})")
            time.sleep(0.5)
        raise Fail(f"Medley did not write {key} within {timeout} s")

    # the emulator process
    def vm(self):
        pids = emulator_pids(self.id, vm_only=True)
        if not pids:
            raise Fail("the emulator is not running")
        return pids[0]

    def running(self):
        return bool(emulator_pids(self.id, vm_only=True))

    def wait_exit(self, timeout):
        """True if every emulator process of this run is gone within TIMEOUT seconds."""
        end = time.time() + timeout
        while time.time() < end:
            if not emulator_pids(self.id):
                try:
                    self.proc.wait(timeout=max(0.1, end - time.time()))
                except subprocess.TimeoutExpired:
                    pass
                return True
            time.sleep(0.25)
        return False

    def cpu_percent(self, seconds):
        """The emulator's average CPU use over the next SECONDS, as a percentage of one CPU."""
        pid = self.vm()
        c0, t0 = cpu_seconds(pid), time.time()
        time.sleep(seconds)
        c1, t1 = cpu_seconds(pid), time.time()
        if c0 is None or c1 is None:
            raise Fail("the emulator went away while its CPU use was measured")
        return 100.0 * (c1 - c0) / (t1 - t0)

    def signal(self, sig):
        os.kill(self.vm(), sig)

    def type(self, text):
        os.write(self.master, text.encode())

    def kill(self):
        for pid in emulator_pids(self.id):
            try:
                os.kill(pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
        if self.proc.poll() is None:
            try:
                os.killpg(self.proc.pid, signal.SIGKILL)
            except (ProcessLookupError, PermissionError):
                pass
        try:
            self.proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            pass
        if self.master is not None:
            try:
                os.close(self.master)
            except OSError:
                pass
            self.master = None
        self.log.close()


_counter = [0]


def run_counter():
    _counter[0] += 1
    return _counter[0]


# --- one test's context ----------------------------------------------------------------------

class Context:
    def __init__(self, cfg, name, run_tag):
        self.cfg, self.name = cfg, name
        self.work = cfg.results / run_tag / re.sub(r"[^A-Za-z0-9._+-]", "_", name)  # opcodes.error/0
        self.work.mkdir(parents=True, exist_ok=True)
        self.prefix = f"mt{os.getpid()}x{run_counter()}"  # letters and digits only: medley drops other characters from an id
        self._medleys, self._displays = [], []
        self.notes = []

    def note(self, text):
        self.notes.append(text)

    def display(self):
        d = Display(self.cfg, open(self.work / f"xvfb{len(self._displays)}.log", "wb"))
        self._displays.append(d)
        return d

    def medley(self, script="", sysout="apps", stdin="null", maiko=None, display=None, run_id=None, extra=()):
        """Start a Medley headless.  SCRIPT is Interlisp forms, run after the prelude.
        sysout: lisp, full, apps, or resume (the run's saved vmem).  stdin: null or pty."""
        run_id = run_id or f"{self.prefix}m{len(self._medleys)}"
        m = Medley(self, run_id, sysout, script, stdin, maiko or self.cfg.maiko,
                   display or self.display(), list(extra))
        self._medleys.append(m)
        return m

    def snapshots(self):
        """Save a PNG of every display still up; return the paths saved."""
        saved = []
        for i, d in enumerate(self._displays):
            if d.running():
                p = xwd.snapshot(d.name, self.work / f"screen{i}.png", self.cfg.xwd)
                if p:
                    saved.append(p)
        return saved

    def close(self):
        for m in self._medleys:
            m.kill()
        for d in self._displays:
            d.stop()
