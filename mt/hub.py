# Copyright (c) 2026 Athena Decision Systems SAS. MIT License (see LICENSE).
"""A NetHub for the tests, with an XNS echo server of its own on the virtual Ethernet.

Maiko's NetHub protocol: one TCP connection per machine; each frame is a 2-byte big-endian
length followed by a raw Ethernet frame.  The hub repeats every frame to every other
connection.  It also answers, from its own MAC address, the XNS Echo requests (IDP packet
type 2, operation 1) addressed to that address, so a single Medley can check that it sends
and receives.  It can be stopped and started again on the same port, as a real hub is when
the machine serving it restarts.
"""
import socket
import struct
import threading

ECHO_MAC = bytes.fromhex("1000aa0000e0")
XNS = 0x0600


def mac_text(mac):
    return "-".join(f"{b:02X}" for b in mac)


def ns_host(mac):
    """MAC as the host part of a Medley NS address constant: three 16-bit words in octal."""
    return ".".join(f"{w:o}" for w in struct.unpack(">3H", mac))


class Hub:
    def __init__(self):
        self.port = None
        self.frames = []            # (source MAC, Ethernet type) of every frame received
        self.echo_replies = 0
        self._lock = threading.Lock()
        self._server = None
        self._conns = set()
        self._orphans = set()       # connections left half-open by stop(behind_proxy=True)

    # --- life ------------------------------------------------------------------------------
    def start(self):
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        s.bind(("127.0.0.1", self.port or 0))
        s.listen()
        self.port = s.getsockname()[1]
        self._server = s
        threading.Thread(target=self._accept, args=(s,), daemon=True).start()
        return self

    def stop(self, behind_proxy=False):
        """Stop listening and drop every connection.  A hub that goes away closes its
        connections; a hub reached through a proxy (Docker's port forwarding, an ssh tunnel)
        that goes away leaves the proxy's side open: the machine reads end of file but its
        writes still succeed.  behind_proxy=True does the latter."""
        if self._server:
            try:
                self._server.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass
            self._server.close()
            self._server = None
        with self._lock:
            conns, self._conns = list(self._conns), set()
            if behind_proxy:
                self._orphans.update(conns)
        for c in conns:
            try:
                c.shutdown(socket.SHUT_WR if behind_proxy else socket.SHUT_RDWR)
            except OSError:
                pass
            if not behind_proxy:
                c.close()

    def close(self):
        """Stop, and close the half-open connections too."""
        self.stop()
        with self._lock:
            orphans, self._orphans = list(self._orphans), set()
        for c in orphans:
            c.close()

    def connected(self):
        with self._lock:
            return len(self._conns)

    def frames_from(self, mac):
        with self._lock:
            return [t for src, t in self.frames if src == mac]

    # --- traffic ---------------------------------------------------------------------------
    def _accept(self, server):
        while True:
            try:
                conn, _ = server.accept()
            except OSError:
                return
            with self._lock:
                self._conns.add(conn)
            threading.Thread(target=self._serve, args=(conn,), daemon=True).start()

    @staticmethod
    def _read(conn, n):
        buf = b""
        while len(buf) < n:
            chunk = conn.recv(n - len(buf))
            if not chunk:
                raise ConnectionError
            buf += chunk
        return buf

    def _send(self, conn, frame):
        if len(frame) % 2:
            frame += b"\0"
        conn.sendall(struct.pack(">H", len(frame)) + frame)

    def _serve(self, conn):
        try:
            while True:
                (n,) = struct.unpack(">H", self._read(conn, 2))
                frame = self._read(conn, n)
                if len(frame) < 14:
                    continue
                dst, src, etype = frame[0:6], frame[6:12], struct.unpack(">H", frame[12:14])[0]
                with self._lock:
                    if conn in self._orphans:       # the proxy swallows what it is sent
                        continue
                    self.frames.append((src, etype))
                    others = [c for c in self._conns if c is not conn]
                for other in others:
                    try:
                        self._send(other, frame)
                    except OSError:
                        pass
                if dst == ECHO_MAC and etype == XNS:
                    reply = self._echo(frame)
                    if reply:
                        self._send(conn, reply)
                        with self._lock:
                            self.echo_replies += 1
        except (ConnectionError, OSError, struct.error):
            pass
        finally:
            with self._lock:
                self._conns.discard(conn)
                self._orphans.discard(conn)
            conn.close()

    @staticmethod
    def _echo(frame):
        """The reply to an XNS Echo request, or None if FRAME is not one."""
        idp = frame[14:]
        if len(idp) < 32:
            return None
        length, ptype = struct.unpack(">H", idp[2:4])[0], idp[5]
        dnet, dhost, dsock = idp[6:10], idp[10:16], idp[16:18]
        snet, shost, ssock = idp[18:22], idp[22:28], idp[28:30]
        if ptype != 2 or struct.unpack(">H", idp[30:32])[0] != 1:
            return None
        data = struct.pack(">H", 2) + idp[32:length]
        out = (struct.pack(">HHBB", 0xFFFF, 30 + len(data), 0, 2)
               + snet + shost + ssock + dnet + dhost + dsock + data)
        frame = frame[6:12] + ECHO_MAC + struct.pack(">H", XNS) + out
        return frame + b"\0" * max(0, 60 - len(frame))
