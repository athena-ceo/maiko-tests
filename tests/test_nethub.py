# Copyright (c) 2026 Athena Decision Systems SAS. MIT License (see LICENSE).
"""The NetHub: Maiko's virtual Ethernet over TCP.  Needs an emulator built with NetHub
support (MAIKO_ENABLE_NETHUB); ./run --nethub-maiko names one."""
import time

from mt.harness import Fail, test
from mt.hub import ECHO_MAC, Hub, mac_text, ns_host

MAC = bytes.fromhex("1000aa000002")

# NS.ECHOUSER prints ! for each request sent and + for each good reply, to a file the test reads.
ECHO = """(DEFINEQ (MT.ECHO (LAMBDA (NAME)
  (PROG ((S (OPENSTREAM (CONCAT (UNIX-GETENV (QUOTE MTDIR)) NAME) (QUOTE OUTPUT) (QUOTE NEW))))
    (NLSETQ (NS.ECHOUSER "0#%s#2" S 1000 3))
    (CLOSEF S)
    (RETURN T)))))
(DEFINEQ (MT.AWAIT (LAMBDA (NAME SECS)
  (for I from 1 to (TIMES 2 SECS) until (INFILEP (CONCAT (UNIX-GETENV (QUOTE MTDIR)) NAME))
     do (DISMISS 500))
  (INFILEP (CONCAT (UNIX-GETENV (QUOTE MTDIR)) NAME)))))
""" % ns_host(ECHO_MAC)


def nethub_medley(ctx, hub, script):
    if not ctx.cfg.nethub_maiko:
        raise Fail("no emulator with NetHub support was given (--nethub-maiko DIR)")
    return ctx.medley(ECHO + script, maiko=ctx.cfg.nethub_maiko,
                      extra=["--nethub", f"127.0.0.1:{hub.port}:{mac_text(MAC)}"])


def replies(m, name):
    p = m.dir / name
    return p.read_text(errors="replace").count("+") if p.exists() else 0


@test("nethub.echo")
def echo(ctx):
    """A Medley joins the hub, sends XNS Echo requests and receives the replies."""
    hub = Hub().start()
    try:
        m = nethub_medley(ctx, hub, "(DISMISS 2000)\n(MT.ECHO \"echo1.txt\")\n(MT.EMIT (QUOTE DONE) T)")
        m.wait_result("DONE", timeout=120)
        sent = len(hub.frames_from(MAC))
        got = replies(m, "echo1.txt")
        ctx.note(f"frames from the Medley: {sent}; echo replies sent: {hub.echo_replies}; received: {got}")
        if sent == 0:
            raise Fail("the hub received nothing from the Medley")
        if got == 0:
            raise Fail("the Medley received none of the echo replies")
    finally:
        hub.close()


REJOIN = """(DISMISS 2000)
(MT.ECHO "echo1.txt")
(MT.EMIT (QUOTE PHASE1) T)
(MT.EMIT (QUOTE RESTARTED) (MT.AWAIT "go" 60))
(RESTART.ETHER)
(DISMISS 2000)
(MT.ECHO "echo2.txt")
(MT.EMIT (QUOTE DONE) T)"""


def rejoins(ctx, behind_proxy):
    hub = Hub().start()
    try:
        m = nethub_medley(ctx, hub, REJOIN)
        m.wait_result("PHASE1", timeout=120)
        if replies(m, "echo1.txt") == 0:
            raise Fail("before the hub restarted, no echo replies came back")
        hub.stop(behind_proxy=behind_proxy)
        time.sleep(3)
        hub.start()
        (m.dir / "go").write_text("")
        m.wait_result("DONE", timeout=120)
        got = replies(m, "echo2.txt")
        ctx.note(f"connections to the restarted hub: {hub.connected()}; echo replies received: {got}")
        if got == 0:
            raise Fail("after the hub restarted and (RESTART.ETHER), no echo replies came back"
                       + ("" if hub.connected() else "; the Medley never reconnected"))
    finally:
        hub.close()


@test("nethub.rejoin")
def rejoin(ctx):
    """The hub stops and starts again (its server restarts); after (RESTART.ETHER) the Medley
    is back on it, without restarting Medley."""
    rejoins(ctx, behind_proxy=False)


@test("nethub.rejoin.behind-proxy", issue="Interlisp/medley#2821")
def rejoin_behind_proxy(ctx):
    """The same, with the hub reached through a proxy that keeps the Medley's side of the
    connection open (Docker's port forwarding, an ssh tunnel).  The Medley reads end of file
    but can still write, so only reading end of file can tell it the hub has gone."""
    rejoins(ctx, behind_proxy=True)
