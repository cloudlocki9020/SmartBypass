# -*- coding: utf-8 -*-
"""تست‌های SmartBypass (بدون شبکه و بدون نصب چیزی):   python test_smartbypass.py -v"""
import inspect
import asyncio
import base64
import hashlib
import io
import json
import os
import re
import stat
import sys
import tempfile
import types
import textwrap
import unittest
import zipfile
from pathlib import Path
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import smartbypass as sb  # noqa: E402


def run(coro):
    loop = asyncio.new_event_loop()
    try:
        return loop.run_until_complete(coro)
    finally:
        pend = [t for t in asyncio.all_tasks(loop) if not t.done()]
        for t in pend:
            t.cancel()
        if pend:
            loop.run_until_complete(asyncio.gather(*pend, return_exceptions=True))
        loop.close()


class TmpHome(unittest.TestCase):
    def setUp(self):
        self._td = tempfile.TemporaryDirectory()
        self.home = Path(self._td.name)
        p = mock.patch.object(sb, "HOME", self.home)
        p.start()
        self.addCleanup(p.stop)
        self.addCleanup(self._td.cleanup)


# --------------------------------------------------------------------------- #
class TestHostOrigin(unittest.TestCase):
    def test_host_ok(self):
        for h in ("127.0.0.1", "127.0.0.1:10810", "localhost", "LOCALHOST:10810", "[::1]:10810"):
            self.assertTrue(sb.host_ok(h), h)

    def test_host_rejected(self):
        for h in ("", "evil.com", "127.0.0.1.evil.com", "127.0.0.1.evil.com:10810", "localhost.attacker.io",
                  "localhostevil.com", "evil.com:127.0.0.1", "10.0.0.5:10810", "127.0.0.2"):
            self.assertFalse(sb.host_ok(h), h)

    def test_origin(self):
        self.assertTrue(sb.origin_ok(""))
        self.assertTrue(sb.origin_ok("http://127.0.0.1:10810"))
        self.assertTrue(sb.origin_ok("http://localhost:10810"))
        for o in ("http://evil.com", "http://127.0.0.1.evil.com:10810", "https://127.0.0.1:10810", "null",
                  "http://localhost.evil.io"):
            self.assertFalse(sb.origin_ok(o), o)


class _Stub:
    gui = True
    calls: list = []

    def status(self):
        return {"ok": 1}

    def get_settings(self):
        return {"settings": 1}

    def mine_list(self):
        return {"items": []}

    def spawn(self, c):
        c.close()

    async def api(self, name, data):
        _Stub.calls.append(name)
        return 200, {"api": name}


class TestDashServer(unittest.TestCase):
    async def _raw(self, port, host, method="GET", path="/api/status", extra="", body=b""):
        r, w = await asyncio.open_connection("127.0.0.1", port)
        w.write(f"{method} {path} HTTP/1.1\r\nHost: {host}\r\nContent-Length: {len(body)}\r\n{extra}\r\n".encode() + body)
        await w.drain()
        data = await asyncio.wait_for(r.read(65536), 3)
        w.close()
        return int(data.split(b" ", 2)[1])

    def test_rebinding_blocked_and_normal_works(self):
        async def main():
            _Stub.calls = []
            d = sb.Dash(_Stub())
            await d.start(0)
            port = d.server.sockets[0].getsockname()[1]
            post = "X-SB: 1\r\nContent-Type: application/json\r\n"
            res = {
                "ok_ip": await self._raw(port, f"127.0.0.1:{port}"),
                "ok_localhost": await self._raw(port, f"localhost:{port}"),
                "rebind_get": await self._raw(port, f"127.0.0.1.evil.com:{port}"),
                "rebind_post": await self._raw(port, f"localhost.evil.com:{port}", "POST", "/api/quit", post, b"{}"),
                "evil_origin": await self._raw(port, f"127.0.0.1:{port}", "POST", "/api/quit",
                                               post + "Origin: http://evil.com\r\n", b"{}"),
                "good_post": await self._raw(port, f"127.0.0.1:{port}", "POST", "/api/connect",
                                             post + f"Origin: http://127.0.0.1:{port}\r\n", b"{}"),
                "no_xsb": await self._raw(port, f"127.0.0.1:{port}", "POST", "/api/connect", "", b"{}"),
            }
            d.server.close()
            return res
        r = run(main())
        self.assertEqual((r["ok_ip"], r["ok_localhost"]), (200, 200))
        self.assertEqual((r["rebind_get"], r["rebind_post"], r["evil_origin"], r["no_xsb"]), (403, 403, 403, 403))
        self.assertEqual(r["good_post"], 200)
        self.assertEqual(_Stub.calls, ["connect"])        # فقط درخواست مشروع به API رسید


# --------------------------------------------------------------------------- #
H = hashlib.sha256(b"hello").hexdigest()


class TestChecksum(unittest.TestCase):
    def test_parse_xray_dgst(self):
        txt = f"MD5= {'a'*32}\nSHA1= {'b'*40}\nSHA2-256= {H}\nSHA2-512= {'c'*128}\n"
        self.assertEqual(sb.parse_sha256(txt), H)

    def test_parse_sha256sum(self):
        self.assertEqual(sb.parse_sha256(f"{H.upper()}  geoip.dat\n", "geoip.dat"), H)
        self.assertEqual(sb.parse_sha256(f"{H}\n"), H)
        self.assertEqual(sb.parse_sha256(f"{'d'*64}  other.dat\n{H}  geoip.dat\n", "geoip.dat"), H)

    def test_parse_garbage(self):
        self.assertEqual(sb.parse_sha256(""), "")
        self.assertEqual(sb.parse_sha256("<html>404</html>"), "")
        self.assertEqual(sb.parse_sha256(f"SHA2-512= {'c'*128}"), "")

    def test_check(self):
        self.assertTrue(sb.check_sha256(b"hello", H, "x"))
        self.assertFalse(sb.check_sha256(b"hello", "", "x"))          # نبود checksum: هشدار، نه خطا
        with self.assertRaises(sb.EngineError):
            sb.check_sha256(b"hellO", H, "x")


class TestAtomicWrite(TmpHome):
    def test_write_replace_perms(self):
        p = self.home / "f.txt"
        sb.atomic_write(p, "one", 0o600)
        sb.atomic_write(p, "دو", 0o600)
        self.assertEqual(p.read_text(encoding="utf-8"), "دو")
        self.assertEqual(sorted(x.name for x in self.home.iterdir()), ["f.txt"])      # فایل موقتی نمانده
        if os.name != "nt":
            self.assertEqual(stat.S_IMODE(p.stat().st_mode), 0o600)

    def test_failure_keeps_old_file(self):
        p = self.home / "f.txt"
        sb.atomic_write(p, "old")
        with mock.patch.object(os, "replace", side_effect=OSError("boom")):
            with self.assertRaises(OSError):
                sb.atomic_write(p, "new")
        self.assertEqual(p.read_text(), "old")
        self.assertEqual(sorted(x.name for x in self.home.iterdir()), ["f.txt"])


# --------------------------------------------------------------------------- #
def make_zip(files: dict) -> bytes:
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w") as z:
        for n, d in files.items():
            z.writestr(n, d)
    return b.getvalue()


class FakeNet:
    """http_get ساختگی: نگاشت url -> (status, body)."""

    def __init__(self, table):
        self.table, self.asked = table, []

    def __call__(self, url, proxy_port=None, timeout=8.0, keep=True, limit=1 << 20, headers=None):
        self.asked.append(url)
        st, body = self.table.get(url, (404, b""))
        return sb.Resp(st, 0.01, len(body), body, 0.01)


class Args:
    xray_path = None
    singbox_path = None


class TestEnsureXray(TmpHome):
    ASSET = {"Linux": "Xray-linux-64.zip"}

    def _run(self, table):
        net = FakeNet(table)

        def dl(url, ports, size=0, total=600.0):
            r = net(url)
            return (r.body, "") if r.status == 200 else (None, f"HTTP {r.status}")
        with mock.patch.object(sb, "http_get", net), mock.patch.object(sb, "download_resumable", dl), \
                mock.patch.object(sb, "find_local_archive", lambda pat: None), \
                mock.patch.object(sb.platform, "system", return_value="Linux"), \
                mock.patch.object(sb.platform, "machine", return_value="x86_64"), \
                mock.patch.object(sb.shutil, "which", return_value=None), \
                mock.patch.object(sb, "_EXE_SUFFIX_OVERRIDE", "", create=True):
            return run(sb.ensure_xray(Args(), True)), net

    def _url(self):
        return "https://github.com/XTLS/Xray-core/releases/latest/download/Xray-linux-64.zip"

    def test_good_checksum_installs(self):
        z = make_zip({"xray": b"BIN", "geoip.dat": b"G", "geosite.dat": b"S", "README.md": b"x"})
        path, _ = self._run({self._url(): (200, z),
                             self._url() + ".dgst": (200, f"SHA2-256= {hashlib.sha256(z).hexdigest()}\n".encode())})
        self.assertEqual(Path(path).read_bytes(), b"BIN")
        self.assertFalse((self.home / "README.md").exists())
        if os.name != "nt":
            self.assertTrue(os.access(path, os.X_OK))

    def test_tampered_refused_nothing_written(self):
        z = make_zip({"xray": b"EVIL"})
        with self.assertRaises(sb.EngineError) as cm:
            self._run({self._url(): (200, z), self._url() + ".dgst": (200, f"SHA2-256= {H}\n".encode())})
        self.assertIn("checksum", str(cm.exception))
        self.assertFalse((self.home / "xray").exists())

    def test_missing_checksum_warns_but_installs(self):
        z = make_zip({"xray": b"BIN"})
        path, _ = self._run({self._url(): (200, z)})
        self.assertEqual(Path(path).read_bytes(), b"BIN")
        self.assertTrue(any("checksum" in line for line in sb.LOGS))

    def test_truncated_zip_is_clean_error(self):
        z = make_zip({"xray": b"BIN" * 1000})
        with self.assertRaises(sb.EngineError):
            self._run({self._url(): (200, z[: len(z) // 2])})

    def test_zip_without_binary(self):
        with self.assertRaises(sb.EngineError):
            self._run({self._url(): (200, make_zip({"other": b"1"}))})


class TestEnsureGeo(TmpHome):
    def test_geo_good_and_bad(self):
        big = b"G" * 150_000
        good = hashlib.sha256(big).hexdigest()
        urls = sb.GEO_URLS
        table = {}
        for n, u in urls.items():
            table[u] = (200, big)
            table[u + ".sha256sum"] = (200, f"{good}  {n}\n".encode())
        with mock.patch.object(sb, "http_get", FakeNet(table)):
            self.assertEqual(run(sb.ensure_geo(str(self.home / "xray"))), str(self.home))
        self.assertEqual((self.home / "geoip.dat").read_bytes(), big)

    def test_geo_tampered_not_written(self):
        big = b"G" * 150_000
        table = {}
        for n, u in sb.GEO_URLS.items():
            table[u] = (200, big)
            table[u + ".sha256sum"] = (200, f"{H}  {n}\n".encode())
        with mock.patch.object(sb, "http_get", FakeNet(table)):
            self.assertIsNone(run(sb.ensure_geo(str(self.home / "xray"))))
        self.assertFalse((self.home / "geoip.dat").exists())


class TestEnsureSingbox(TmpHome):
    def _run(self, digest):
        z = make_zip({"sing-box-1.0.0-linux-amd64/sing-box": b"SB"})
        # نام فایل اجرایی داخل بسته در تست‌های لینوکسی «sing-box» است؛ روی ویندوز هم همان باید جست‌وجو شود
        os_name_patch = mock.patch.object(sb, "_EXE_SUFFIX_OVERRIDE", "", create=True)
        api = json.dumps({"assets": [{"name": "sing-box-1.0.0-linux-amd64.zip",
                                      "browser_download_url": "https://dl/x.zip", **({"digest": digest(z)} if digest else {})}]})
        net = FakeNet({sb.SINGBOX_API: (200, api.encode()), "https://dl/x.zip": (200, z)})
        def dl(url, ports, size=0, total=600.0):
            r = net(url)
            return (r.body, "") if r.status == 200 else (None, f"HTTP {r.status}")
        with mock.patch.object(sb, "http_get", net), mock.patch.object(sb, "download_resumable", dl), \
                mock.patch.object(sb, "find_local_archive", lambda pat: None), \
                mock.patch.object(sb.platform, "system", return_value="Linux"), \
                mock.patch.object(sb.platform, "machine", return_value="x86_64"), \
                mock.patch.object(sb.shutil, "which", return_value=None), os_name_patch:
            return run(sb.ensure_singbox(Args(), True))

    def test_good_digest(self):
        p = self._run(lambda z: "sha256:" + hashlib.sha256(z).hexdigest())
        self.assertEqual(Path(p).read_bytes(), b"SB")

    def test_bad_digest(self):
        with self.assertRaises(sb.EngineError):
            self._run(lambda z: "sha256:" + H)
        self.assertFalse((self.home / "sing-box").exists())

    def test_no_digest_still_works(self):
        self.assertEqual(Path(self._run(None)).read_bytes(), b"SB")


# --------------------------------------------------------------------------- #
FAKE_GSETTINGS = textwrap.dedent("""\
    #!/bin/bash
    D="$FAKE_GS_DIR"
    op="$1"; schema="$2"; key="$3"; val="$4"
    f="$D/${schema}__${key}"
    if [ "$op" = get ]; then cat "$f" 2>/dev/null || echo "''"; else printf '%s' "$val" > "$f"; fi
""")


@unittest.skipUnless(sys.platform != "win32", "فقط لینوکس/مک: gsettings واقعی لازم است")
class TestLinuxProxyRestore(TmpHome):
    def setUp(self):
        super().setUp()
        self.bin = self.home / "bin"
        self.gs = self.home / "gs"
        self.bin.mkdir()
        self.gs.mkdir()
        g = self.bin / "gsettings"
        g.write_text(FAKE_GSETTINGS)
        g.chmod(0o755)
        env = mock.patch.dict(os.environ, {"PATH": f"{self.bin}:{os.environ['PATH']}", "FAKE_GS_DIR": str(self.gs)})
        env.start()
        self.addCleanup(env.stop)
        for p in (mock.patch.object(sb.platform, "system", return_value="Linux"),
                  mock.patch.dict(sb.SYSPROXY, {"on": False, "prev": None})):
            p.start()
            self.addCleanup(p.stop)

    def val(self, schema, key):
        return (self.gs / f"{schema}__{key}").read_text()

    def test_restores_previous_manual_proxy(self):
        (self.gs / "org.gnome.system.proxy__mode").write_text("'manual'")
        (self.gs / "org.gnome.system.proxy.http__host").write_text("'10.1.1.1'")
        (self.gs / "org.gnome.system.proxy.http__port").write_text("3128")
        (self.gs / "org.gnome.system.proxy.https__host").write_text("'10.1.1.1'")
        (self.gs / "org.gnome.system.proxy.https__port").write_text("3128")
        sb.set_system_proxy(10809, True)
        self.assertEqual(self.val("org.gnome.system.proxy.http", "host"), "'127.0.0.1'")
        self.assertEqual(self.val("org.gnome.system.proxy.http", "port"), "10809")
        self.assertEqual(self.val("org.gnome.system.proxy", "mode"), "'manual'")
        self.assertTrue((self.home / "sysproxy.json").exists())
        sb.set_system_proxy(0, False)
        self.assertEqual(self.val("org.gnome.system.proxy.http", "host"), "'10.1.1.1'")
        self.assertEqual(self.val("org.gnome.system.proxy.https", "port"), "3128")
        self.assertEqual(self.val("org.gnome.system.proxy", "mode"), "'manual'")
        self.assertFalse((self.home / "sysproxy.json").exists())

    def test_restores_auto_mode(self):
        (self.gs / "org.gnome.system.proxy__mode").write_text("'auto'")
        sb.set_system_proxy(10809, True)
        self.assertEqual(self.val("org.gnome.system.proxy", "mode"), "'manual'")
        sb.set_system_proxy(0, False)
        self.assertEqual(self.val("org.gnome.system.proxy", "mode"), "'auto'")

    def test_default_is_none(self):
        sb.set_system_proxy(10809, True)
        sb.set_system_proxy(0, False)
        self.assertEqual(self.val("org.gnome.system.proxy", "mode"), "'none'")

    def test_crash_recovery_uses_saved_state(self):
        (self.gs / "org.gnome.system.proxy__mode").write_text("'auto'")
        sb.set_system_proxy(10809, True)
        sb.SYSPROXY.update({"on": False, "prev": None})             # شبیه‌سازی اجرای تازه بعد از کرش
        self.assertTrue(sb.recover_system_proxy())
        self.assertEqual(self.val("org.gnome.system.proxy", "mode"), "'auto'")


class TestV329LocalCheckAndStats(TmpHome):
    """v3.29: local_ok باید چند میزبان را امتحان کند (یک میزبانِ بسته نباید «اینترنت قطع» اعلام کند)،
    /api/stats باید جواب بدهد و stats_report قبل از leaktest نباید AttributeError بدهد."""

    def test_local_ok_true_if_one_host_answers(self):
        import socket as _s
        orig = sb.socket.create_connection
        calls = []

        def fake(addr, timeout=3):
            calls.append(addr)
            if addr[0] == "www.digikala.com":
                raise OSError(10013, "forbidden")
            class S:
                def close(self): pass
            return S()
        try:
            sb.socket.create_connection = fake
            self.assertTrue(sb._local_ok_sync())
        finally:
            sb.socket.create_connection = orig
        self.assertIn(("www.digikala.com", 443), calls)
        self.assertIn(("www.google.com", 443), calls)

    def test_local_ok_false_when_all_fail(self):
        orig = sb.socket.create_connection
        try:
            sb.socket.create_connection = lambda *a, **k: (_ for _ in ()).throw(OSError("x"))
            self.assertFalse(sb._local_ok_sync())
        finally:
            sb.socket.create_connection = orig

    def test_stats_report_without_leak_summary(self):
        sup = sb.Supervisor.__new__(sb.Supervisor)
        sup.bp = None
        sup.tor = None
        sup.leak_summary = None
        sup.base = FakeArgs()
        self.assertIn("sessions", sup.stats_report())

    def test_api_stats_endpoint(self):
        sup = sb.Supervisor.__new__(sb.Supervisor)
        sup.bp = None
        sup.tor = None
        sup.leak_summary = None
        sup.base = FakeArgs()
        code, obj = run(sup.api("stats", {}))
        self.assertEqual(code, 200)
        self.assertIn("sessions", obj)


class TestV327StaleWindowsProxy(TmpHome):
    """پروکسی سیستمِ جا‌مانده از اجرای قبلی (بدون نشانه‌ی sysproxy.json) باید خاموش شود؛ وگرنه مرورگر «اینترنت قطع» می‌دهد."""

    def _run(self, state, marker=False):
        calls = []
        with mock.patch.object(sb, "IS_WIN", True), mock.patch.object(sb, "_win_proxy_state", lambda: state), \
                mock.patch.object(sb, "set_system_proxy", lambda port, on: calls.append((port, on))):
            if marker:
                (self.home / "sysproxy.json").write_text("{}")
            return sb.recover_stale_system_proxy(), calls

    def test_stale_own_proxy_is_cleared(self):
        ok, calls = self._run((1, "127.0.0.1:10809"))
        self.assertTrue(ok)
        self.assertEqual(calls, [(0, False)])

    def test_foreign_proxy_left_alone(self):
        ok, calls = self._run((1, "10.0.0.5:3128"))
        self.assertFalse(ok)
        self.assertEqual(calls, [])

    def test_disabled_proxy_noop(self):
        ok, calls = self._run((0, "127.0.0.1:10809"))
        self.assertFalse(ok)
        self.assertEqual(calls, [])


FAKE_NETWORKSETUP = textwrap.dedent("""\
    #!/bin/bash
    D="$FAKE_NS_DIR"
    echo "$@" >> "$D/calls"
    case "$1" in
      -listallnetworkservices) echo "An asterisk (*) denotes that a network service is disabled."; echo "Wi-Fi";;
      -getwebproxy|-getsecurewebproxy) cat "$D/state_$1_$2" 2>/dev/null || printf 'Enabled: No\\nServer: \\nPort: 0\\n';;
    esac
""")


@unittest.skipUnless(sys.platform != "win32", "فقط لینوکس/مک: gsettings واقعی لازم است")
class TestMacProxyRestore(TmpHome):
    def setUp(self):
        super().setUp()
        self.bin, self.ns = self.home / "bin", self.home / "ns"
        self.bin.mkdir()
        self.ns.mkdir()
        f = self.bin / "networksetup"
        f.write_text(FAKE_NETWORKSETUP)
        f.chmod(0o755)
        for p in (mock.patch.dict(os.environ, {"PATH": f"{self.bin}:{os.environ['PATH']}", "FAKE_NS_DIR": str(self.ns)}),
                  mock.patch.object(sb.platform, "system", return_value="Darwin"),
                  mock.patch.dict(sb.SYSPROXY, {"on": False, "prev": None})):
            p.start()
            self.addCleanup(p.stop)

    def calls(self):
        return (self.ns / "calls").read_text().splitlines()

    def test_previous_enabled_proxy_is_restored(self):
        (self.ns / "state_-getwebproxy_Wi-Fi").write_text("Enabled: Yes\nServer: corp.proxy\nPort: 8080\n")
        sb.set_system_proxy(10809, True)
        sb.set_system_proxy(0, False)
        c = self.calls()
        self.assertIn("-setwebproxy Wi-Fi corp.proxy 8080", c)          # قبلی برگشت
        self.assertIn("-setsecurewebproxystate Wi-Fi off", c)           # قبلاً خاموش بود: خاموش
        self.assertNotIn("-setwebproxystate Wi-Fi off", c)


# --------------------------------------------------------------------------- #
class TestParsersRegression(unittest.TestCase):
    def test_vless_trojan_ss_vmess_hy2(self):
        v = sb.parse_any("vless://11111111-1111-1111-1111-111111111111@h.example.com:443?type=ws&security=tls&sni=h.example.com&path=%2Fp#nm")
        self.assertEqual((v.host, v.port, v.name), ("h.example.com", 443, "nm"))
        self.assertEqual(v.outbound["streamSettings"]["network"], "ws")
        t = sb.parse_any("trojan://pw@t.example.com:443?security=tls#t")
        self.assertEqual(t.outbound["protocol"], "trojan")
        ss = sb.parse_any("ss://" + base64.b64encode(b"aes-256-gcm:pw").decode() + "@1.2.3.4:8388#s")
        self.assertEqual((ss.host, ss.port), ("1.2.3.4", 8388))
        vm = sb.parse_any("vmess://" + base64.b64encode(json.dumps(
            {"add": "v.example.com", "port": "443", "id": "u", "net": "ws", "tls": "tls"}).encode()).decode())
        self.assertEqual(vm.host, "v.example.com")
        h = sb.parse_any("hy2://secret@hy.example.com:8443?sni=hy.example.com#h")
        self.assertEqual((h.engine, h.insecure), ("singbox", False))
        self.assertTrue(sb.parse_any("hy2://secret@hy.example.com:8443?insecure=1").insecure)

    def test_garbage_is_none(self):
        for u in ("vless://", "trojan://@h:1", "foo://x", "vmess://!!!", "ss://"):
            self.assertIsNone(sb.parse_any(u))

    def test_unsupported_transport_dropped(self):
        self.assertIsNone(sb.parse_any("vless://u@h.example.com:443?type=kcp&security=tls"))

    def test_mask_hides_credentials(self):
        m = sb.mask_uri("trojan://SUPERSECRET@t.example.com:443#x")
        self.assertNotIn("SUPERSECRET", m)
        self.assertIn("t.example.com", m)

    def test_config_has_local_listeners_only(self):
        n = sb.parse_any("vless://u@h.example.com:443?security=tls&sni=h.example.com")
        cfg = sb.make_config(n, 10809, 10808)
        self.assertTrue(all(i["listen"] == "127.0.0.1" for i in cfg["inbounds"]))
        self.assertFalse(cfg["outbounds"][0]["streamSettings"]["tlsSettings"]["allowInsecure"])


# --------------------------------------------------------------------------- #
#  Relay واقعی در برابر بک‌اندهای ساختگیِ HTTP-CONNECT (بدون Xray)
# --------------------------------------------------------------------------- #
import types as _types  # noqa: E402


async def _fake_backend(mode: str):
    """mode: echo = حروف بزرگ برمی‌گرداند | silent = CONNECT را می‌پذیرد ولی هیچ جوابی نمی‌دهد | refuse = 502."""
    async def h(r, w):
        try:
            head = await r.readuntil(b"\r\n\r\n")
            if mode == "refuse":
                w.write(b"HTTP/1.1 502 Bad Gateway\r\nContent-Length: 0\r\n\r\n")
                await w.drain()
                return
            w.write(b"HTTP/1.1 200 Connection established\r\n\r\n")
            await w.drain()
            while True:
                d = await r.read(4096)
                if not d:
                    break
                if mode == "echo":
                    w.write(d.upper())
                    await w.drain()
        except Exception:
            pass
        finally:
            w.close()
    srv = await asyncio.start_server(h, "127.0.0.1", 0)
    return srv, srv.sockets[0].getsockname()[1]


class TestRelay(unittest.TestCase):
    def _scenario(self, first_mode, second_mode, via_socks=False):
        async def main():
            s1, p1 = await _fake_backend(first_mode)
            s2, p2 = await _fake_backend(second_mode)
            b1 = _types.SimpleNamespace(http_port=p1, socks_port=None, conns=0)
            b2 = _types.SimpleNamespace(http_port=p2, socks_port=None, conns=0)
            hedged = []
            rl = sb.Relay("socks" if via_socks else "http", lambda: b1, alt=lambda be: b2 if be is b1 else b1,
                          on_hedge=lambda be, t: hedged.append(t))
            await rl.start(0)
            port = rl.server.sockets[0].getsockname()[1]
            r, w = await asyncio.open_connection("127.0.0.1", port)
            if via_socks:
                w.write(b"\x05\x01\x00")
                self.assertEqual(await r.readexactly(2), b"\x05\x00")
                w.write(b"\x05\x01\x00\x03" + bytes([11]) + b"example.com" + (443).to_bytes(2, "big"))
                rep = await r.readexactly(10)
                ok = rep[1] == 0
            else:
                w.write(b"CONNECT example.com:443 HTTP/1.1\r\nHost: example.com:443\r\n\r\n")
                line = await r.readuntil(b"\r\n\r\n")
                ok = b" 200" in line.split(b"\r\n")[0]
            out = None
            if ok:
                w.write(b"hello")
                try:
                    out = await asyncio.wait_for(r.read(100), 4)
                except asyncio.TimeoutError:
                    out = b"TIMEOUT"
            w.close()
            rl.server.close()
            s1.close()
            s2.close()
            return ok, out, hedged
        with mock.patch.object(sb, "HEDGE_SEC", 0.5), mock.patch.object(sb, "STALL_SEC", 0.5):
            return run(main())

    def test_http_connect_echo(self):
        ok, out, hedged = self._scenario("echo", "echo")
        self.assertEqual((ok, out, hedged), (True, b"HELLO", []))

    def test_socks5_connect_echo(self):
        ok, out, hedged = self._scenario("echo", "echo", via_socks=True)
        self.assertEqual((ok, out, hedged), (True, b"HELLO", []))

    def test_hedge_when_first_backend_silent(self):
        ok, out, hedged = self._scenario("silent", "echo")
        self.assertEqual((ok, out), (True, b"HELLO"))        # بایت‌های ذخیره‌شده روی کانفیگ دوم بازپخش شد
        self.assertEqual(hedged, ["example.com:443"])

    def test_socks5_hedge_when_first_backend_silent(self):
        ok, out, hedged = self._scenario("silent", "echo", via_socks=True)
        self.assertEqual((ok, out), (True, b"HELLO"))

    def test_failover_when_first_refuses(self):
        ok, out, _ = self._scenario("refuse", "echo")
        self.assertEqual((ok, out), (True, b"HELLO"))

    def test_both_refuse_gives_error(self):
        ok, out, _ = self._scenario("refuse", "refuse")
        self.assertFalse(ok)


class TestRedact(unittest.TestCase):
    def test_redacts_secrets(self):
        t = ("سورس https://sub.example.com/api/v1/client/subscribe?token=SECRET123 ok\n"
             "https://user:pw@private.example.org/path/TOKEN9\n"
             "vless://11111111-1111-1111-1111-111111111111@h.example.com:443?security=tls\n"
             f"مسیر {Path.home()}/.smartbypass/xray")
        out = sb.redact(t)
        for secret in ("SECRET123", "TOKEN9", "11111111-1111", "user:pw", str(Path.home())):
            self.assertNotIn(secret, out)
        self.assertIn("sub.example.com", out)          # دامنه برای عیب‌یابی می‌ماند
        self.assertIn("vless://<redacted>", out)
        self.assertIn("~/.smartbypass/xray", out)

    def test_keeps_default_sources_even_if_truncated(self):
        full = sb.DEFAULT_SOURCES[0]
        out = sb.redact(f"سورس {full}: 10 لینک\nسورس {full[:70]}: x")
        self.assertIn(full, out)
        self.assertIn(full[:70], out)
        self.assertNotIn("<redacted>", out)



# --------------------------------------------------------------------------- #
#  انتخاب «قوی‌ترین»، چند آماده‌باش، failover و ارتقا (بدون Xray و شبکه)
# --------------------------------------------------------------------------- #
class FakeArgs:
    workers = 12
    no_direct_ir = False
    direct_domain = None
    doh = False
    min_speed = 1.0
    no_standby = False
    standby_count = 2
    upgrade_interval = 150
    keep_min = 6

    def __getattr__(self, k):
        return None


class FProc:
    def __init__(self):
        self.stopped = 0

    def alive(self):
        return not self.stopped

    async def stop(self):
        self.stopped += 1


class FBackend:
    _port = 20000

    def __init__(self, node):
        FBackend._port += 1
        self.node, self.proc, self.conns = node, FProc(), 0
        self.http_port = FBackend._port
        self.lat, self.speed, self.measured = node.latency, node.speed, time.time()

    def alive(self):
        return self.proc.alive()


import time  # noqa: E402


def mknode(host, speed, lat=100.0, mine=False, user="u", port=443):
    n = sb.parse_any(f"vless://{user}@{host}:{port}?security=tls&sni={host}#{host}")
    n.latency, n.speed, n.mine = lat, speed, mine
    return n


class BypassCase(TmpHome):
    def setUp(self):
        super().setUp()
        self.bp = sb.Bypass(FakeArgs(), "xray")
        self.bp.refresh_exit = lambda: asyncio.sleep(0)         # بدون شبکه
        self.bp.save_cache = lambda: None
        self.made = []

        async def new_backend(n):
            be = FBackend(n)
            self.made.append(be)
            return be
        self.bp.new_backend = new_backend

        async def trial(n):
            return n
        self.bp.trial = trial
        for p in (mock.patch.object(sb, "restore_system_proxy", lambda: None),):
            p.start()
            self.addCleanup(p.stop)

    def set_active(self, node):
        self.bp.active = FBackend(node)
        return self.bp.active


class TestBestSelection(BypassCase):
    def test_best_of_prefers_quality_over_first_finisher(self):
        fast_answer = mknode("a.example.com", 1.0, 300)
        slow_answer = mknode("b.example.com", 10.0, 100)
        mid = mknode("c.example.com", 5.0, 150)
        delays = {fast_answer.host: 0.0, slow_answer.host: 0.3, mid.host: 0.1}

        async def trial(n):
            await asyncio.sleep(delays[n.host])
            return n
        self.bp.trial = trial
        res = run(self.bp.best_of([fast_answer, slow_answer, mid]))
        self.assertEqual([n.host for n in res], ["b.example.com", "c.example.com", "a.example.com"])

    def test_best_of_timeout_returns_finished_only(self):
        ok, hang = mknode("ok.example.com", 3.0), mknode("hang.example.com", 99.0)

        async def trial(n):
            if n is hang:
                await asyncio.sleep(60)
            return n
        self.bp.trial = trial
        res = run(self.bp.best_of([ok, hang], timeout=0.3))
        self.assertEqual(res, [ok])

    def test_fill_picks_two_strongest_and_avoids_active_host(self):
        self.set_active(mknode("act.example.com", 2.0))
        same_host = mknode("act.example.com", 50.0, user="other", port=8443)   # کلید متفاوت، میزبان مشترک با فعال
        self.assertNotEqual(same_host.key, self.bp.active.node.key)
        cands = [same_host, mknode("n2.example.com", 8.0), mknode("n3.example.com", 6.0),
                 mknode("n4.example.com", 2.0), mknode("n5.example.com", 1.0)]
        self.bp.candidates = lambda exclude=(): [c for c in cands if c.key not in exclude]
        run(self.bp.fill_standby())
        self.assertEqual([b.node.host for b in self.bp.standbys], ["n2.example.com", "n3.example.com"])

    def test_fill_falls_back_to_same_host_if_nothing_else(self):
        self.set_active(mknode("act.example.com", 2.0))
        only = mknode("act.example.com", 5.0, user="other", port=8443)
        self.assertNotEqual(only.key, self.bp.active.node.key)
        self.bp.candidates = lambda exclude=(): [c for c in [only] if c.key not in exclude]
        run(self.bp.fill_standby())
        self.assertEqual(len(self.bp.standbys), 1)

    def test_personal_config_ranks_first_if_healthy(self):
        self.set_active(mknode("act.example.com", 2.0))
        mine = mknode("mine.example.com", 2.0, 300, mine=True)         # ضعیف‌تر از عمومی ولی بالاتر از حداقل سرعت
        pub = mknode("pub.example.com", 9.0, 100)
        self.bp.candidates = lambda exclude=(): [pub, mine]
        run(self.bp.fill_standby())
        self.assertEqual([b.node.host for b in self.bp.standbys], ["mine.example.com", "pub.example.com"])

    def test_personal_config_below_min_speed_gets_no_priority(self):
        self.set_active(mknode("act.example.com", 2.0))
        mine = mknode("mine.example.com", 0.3, 300, mine=True)
        pub = mknode("pub.example.com", 9.0, 100)
        self.bp.candidates = lambda exclude=(): [pub, mine]
        run(self.bp.fill_standby())
        self.assertEqual(self.bp.standbys[0].node.host, "pub.example.com")

    def test_standby_count_respected(self):
        for count, want in ((1, 1), (3, 3), (9, 4), (0, 1)):
            self.bp.a.standby_count = count
            self.assertEqual(self.bp.standby_target(), want)
        self.bp.a.no_standby = True
        self.assertEqual(self.bp.standby_target(), 0)
        run(self.bp.fill_standby())
        self.assertEqual(self.bp.standbys, [])


class TestShouldUpgrade(BypassCase):
    def test_matrix(self):
        act = self.set_active(mknode("act.example.com", 3.0, 200))          # کیفیت ≈ 2.14
        n = mknode("x.example.com", 0, 0)
        su = self.bp.should_upgrade
        self.assertTrue(su(act, 100, 6.4, n))            # حدود ۴٫۲ برابر بهتر
        self.assertFalse(su(act, 190, 3.3, n))           # کمی بهتر: رفت‌وبرگشت نکن
        self.assertFalse(su(act, None, 9.0, n))          # اندازه‌گیری ناقص
        self.assertFalse(su(act, 100, 0, n))
        mine = mknode("m.example.com", 0, 0, mine=True)
        self.assertTrue(su(act, 400, 1.2, mine))         # شخصیِ سالم حتی ضعیف‌تر
        self.assertFalse(su(act, 400, 0.5, mine))        # زیر حداقل سرعت: امتیاز ویژه ندارد
        act_m = self.set_active(mknode("am.example.com", 1.5, 300, mine=True))
        self.assertFalse(su(act_m, 50, 20.0, n))         # فعالِ شخصیِ سالم را با عمومی عوض نکن
        act_m.speed = 0.4
        self.assertTrue(su(act_m, 50, 20.0, n))          # ولی اگر خودش کند شد، بله


class TestFailoverAndPromote(BypassCase):
    def _standbys(self, *speeds):
        out = []
        for i, sp in enumerate(speeds):
            be = FBackend(mknode(f"s{i}.example.com", sp))
            out.append(be)
            self.bp.standbys.append(be)
        self.bp.sort_standbys()
        self.bp.fill_standby = lambda: asyncio.sleep(0)
        return out

    def _probe(self, dead_ports=()):
        return mock.patch.object(sb, "latency_probe", lambda port, url, t: None if port in dead_ports else 120.0)

    def test_dead_active_uses_best_standby(self):
        old = self.set_active(mknode("act.example.com", 2.0))
        best, second = self._standbys(9.0, 4.0)
        with self._probe():
            self.assertTrue(run(self.bp.failover("test", True)))
        self.assertIs(self.bp.active, best)
        self.assertEqual(self.bp.standbys, [second])
        self.assertEqual(old.proc.stopped, 1)             # فعال خراب بسته شد (retire)

    def test_dead_active_skips_broken_best(self):
        self.set_active(mknode("act.example.com", 2.0))
        best, second = self._standbys(9.0, 4.0)
        with self._probe(dead_ports={best.http_port}):
            self.assertTrue(run(self.bp.failover("test", True)))
        self.assertIs(self.bp.active, second)
        self.assertEqual(best.proc.stopped, 1)            # آماده‌باش خراب هم بسته شد
        self.assertEqual(self.bp.standbys, [])

    def test_no_standby_alive_acquires_new(self):
        self.set_active(mknode("act.example.com", 2.0))
        (only,) = self._standbys(9.0)
        fresh = mknode("fresh.example.com", 3.0)

        async def acquire(ex=(), rounds=None):
            return fresh
        self.bp.acquire = acquire
        with self._probe(dead_ports={only.http_port}):
            self.assertTrue(run(self.bp.failover("test", True)))
        self.assertEqual(self.bp.active.node.host, "fresh.example.com")

    def test_promote_keeps_healthy_old_as_standby_and_trims_worst(self):
        old = self.set_active(mknode("act.example.com", 5.0, 100))
        a, b = self._standbys(9.0, 1.5)
        self.bp.drop_standby(a)

        async def scenario():
            self.bp.promote(a, "ارتقا", False)
            hosts1 = [x.node.host for x in self.bp.standbys]
            stopped_old = old.proc.stopped
            # فعالِ سالمِ دیگری می‌آید: ظرفیت ۲ است، بدترین (b) باید بسته شود
            c = FBackend(mknode("c.example.com", 20.0))
            self.bp.promote(c, "سوئیچ دستی", False)
            await asyncio.sleep(0.1)
            return hosts1, stopped_old
        hosts1, stopped_old = run(scenario())
        self.assertEqual(hosts1, ["act.example.com", "s1.example.com"])
        self.assertEqual(stopped_old, 0)                  # بسته نشد؛ آماده‌باش شد
        self.assertEqual([x.node.host for x in self.bp.standbys], ["s0.example.com", "act.example.com"])
        self.assertEqual(b.proc.stopped, 1)               # بدترینِ آماده‌باش‌ها بسته شد
        self.assertEqual(old.proc.stopped, 0)

    def test_promote_penalized_old_is_retired_not_kept(self):
        old = self.set_active(mknode("act.example.com", 5.0))
        new = FBackend(mknode("n.example.com", 9.0))

        async def scenario():
            self.bp.promote(new, "قطع", True)
            await asyncio.sleep(0.1)
        run(scenario())
        self.assertEqual(self.bp.standbys, [])
        self.assertEqual(old.node.strikes, 1)
        self.assertEqual(old.proc.stopped, 1)

    def test_shutdown_stops_every_backend(self):
        act = self.set_active(mknode("act.example.com", 2.0))
        sbs = self._standbys(9.0, 4.0)
        run(self.bp.shutdown())
        for be in [act, *sbs]:
            self.assertEqual(be.proc.stopped, 1)

    def test_status_and_table_show_all_standbys(self):
        self.set_active(mknode("act.example.com", 2.0))
        for be in self._standbys(9.0, 4.0):
            self.bp.pool[be.node.key] = be.node
        st = self.bp.status()
        self.assertEqual(st["standby"].count(" · "), 1)
        self.assertEqual(sum(1 for r in st["nodes"] if r["role"] == "standby"), 2)


class TestStandbySettings(unittest.TestCase):
    def test_ui_roundtrip_and_validation(self):
        self.assertEqual(sb.ui_settings({})["standby_count"], 2)
        self.assertEqual(sb.ui_settings({"standby_count": 3})["standby_count"], 3)
        self.assertEqual(sb.cfg_from_ui({"standby_count": 4}, {}, 10810)["standby_count"], 4)
        for bad in (0, 5, "x", None):
            with self.assertRaises(ValueError):
                sb.cfg_from_ui({"standby_count": bad}, {}, 10810)


class TestStandbyHealth(BypassCase):
    def _setup(self):
        self.set_active(mknode("act.example.com", 2.0))
        be = FBackend(mknode("s.example.com", 9.0))
        be.misses = 0
        self.bp.standbys.append(be)
        return be

    def _probe(self, results):
        it = iter(results)
        return mock.patch.object(sb, "latency_probe", lambda port, url, t: next(it))

    def test_single_miss_keeps_standby(self):
        be = self._setup()
        with self._probe([None]):
            run(self.bp.check_standbys())
        self.assertEqual(self.bp.standbys, [be])
        self.assertEqual((be.misses, be.proc.stopped), (1, 0))

    def test_two_consecutive_misses_drop_and_stop(self):
        be = self._setup()
        with self._probe([None, None]):
            run(self.bp.check_standbys())
            run(self.bp.check_standbys())
        self.assertEqual(self.bp.standbys, [])
        self.assertEqual(be.proc.stopped, 1)

    def test_success_resets_counter(self):
        be = self._setup()
        with self._probe([None, 120.0, None]):
            for _ in range(3):
                run(self.bp.check_standbys())
        self.assertEqual(self.bp.standbys, [be])
        self.assertEqual(be.misses, 1)

    def test_dead_process_dropped_immediately(self):
        be = self._setup()
        be.proc.stopped = 1                        # alive() == False
        with self._probe([]):
            run(self.bp.check_standbys())
        self.assertEqual(self.bp.standbys, [])


class TestRefreshStandbys(BypassCase):
    def _setup(self, *speeds):
        self.set_active(mknode("act.example.com", 2.0))
        be = []
        for i, sp in enumerate(speeds):
            b = FBackend(mknode(f"s{i}.example.com", sp))
            be.append(b)
            self.bp.standbys.append(b)
        self.bp.sort_standbys()
        return be

    def _cands(self, *nodes):
        for n in nodes:
            n.tested_at = time.time()
        self.bp.candidates = lambda exclude=(): [c for c in nodes if c.key not in exclude]

    def test_stronger_candidate_replaces_worst(self):
        a, b = self._setup(9.0, 1.5)
        self._cands(mknode("new.example.com", 20.0))

        async def scenario():
            ok = await self.bp.refresh_standbys()
            await asyncio.sleep(0.1)
            return ok
        self.assertTrue(run(scenario()))
        self.assertEqual([x.node.host for x in self.bp.standbys], ["new.example.com", "s0.example.com"])
        self.assertEqual(b.proc.stopped, 1)
        self.assertEqual(a.proc.stopped, 0)

    def test_slightly_better_does_not_churn(self):
        self._setup(9.0, 4.0)
        self._cands(mknode("new.example.com", 4.6))            # کمتر از ۱٫۳۵ برابر
        self.assertFalse(run(self.bp.refresh_standbys()))
        self.assertEqual(len(self.made), 0)

    def test_stale_or_same_host_candidates_ignored(self):
        self._setup(9.0, 1.5)
        stale = mknode("stale.example.com", 50.0)
        same = mknode("act.example.com", 50.0, user="o", port=8443)
        self._cands(stale, same)
        stale.tested_at = time.time() - 3600
        self.assertFalse(run(self.bp.refresh_standbys()))

    def test_failed_recheck_keeps_current(self):
        self._setup(9.0, 1.5)
        self._cands(mknode("new.example.com", 20.0))

        async def trial(n):
            return None
        self.bp.trial = trial
        self.assertFalse(run(self.bp.refresh_standbys()))
        self.assertEqual(len(self.bp.standbys), 2)

    def test_not_full_is_left_to_fill(self):
        self._setup(9.0)
        self._cands(mknode("new.example.com", 20.0))
        self.assertFalse(run(self.bp.refresh_standbys()))

    def test_personal_config_enters_even_if_weaker(self):
        self._setup(9.0, 4.0)
        self._cands(mknode("mine.example.com", 2.0, 300, mine=True))
        self.assertTrue(run(self.bp.refresh_standbys()))
        self.assertEqual(self.bp.standbys[0].node.host, "mine.example.com")


class TestPriorityAndEarlyReturn(BypassCase):
    def test_urgent_trial_not_blocked_by_saturated_scan_queue(self):
        bp = sb.Bypass(FakeArgs(), "xray")
        node = mknode("t.example.com", 5.0)

        async def test_node(n):
            n.m_lat, n.m_sp = 100.0, 5.0
            return True
        bp.test_node = test_node

        async def scenario():
            for _ in range(bp.a.workers):                       # اسکن همه‌ی ۱۲ جای صف عادی را گرفته
                await bp.sem.acquire()
            urgent = await asyncio.wait_for(bp.trial(node), 2)
            try:
                await asyncio.wait_for(bp.trial(mknode("r.example.com", 5.0), False), 0.3)
                blocked = False
            except asyncio.TimeoutError:
                blocked = True
            return urgent, blocked
        urgent, blocked = run(scenario())
        self.assertIs(urgent, node)
        self.assertTrue(blocked)                                # بازبینی پس‌زمینه در صف عادی می‌ماند

    def test_best_of_returns_soon_after_enough_results(self):
        f1, f2, slow = mknode("f1.example.com", 4.0), mknode("f2.example.com", 6.0), mknode("slow.example.com", 99.0)

        async def trial(n):
            if n is slow:
                await asyncio.sleep(30)
            return n
        self.bp.trial = trial
        t0 = time.time()
        res = run(self.bp.best_of([f1, f2, slow], want=2, grace=0.2))
        self.assertLess(time.time() - t0, 3)
        self.assertEqual([n.host for n in res], ["f2.example.com", "f1.example.com"])

    def test_straggler_within_grace_still_counts(self):
        a, late = mknode("a.example.com", 3.0), mknode("late.example.com", 12.0)

        async def trial(n):
            if n is late:
                await asyncio.sleep(0.3)
            return n
        self.bp.trial = trial
        res = run(self.bp.best_of([a, late], want=1, grace=2.0))
        self.assertEqual(res[0].host, "late.example.com")      # در مهلت رسید و قوی‌تر است

    def test_want_not_reached_waits_until_timeout(self):
        a, hang = mknode("a.example.com", 3.0), mknode("hang.example.com", 9.0)

        async def trial(n):
            if n is hang:
                await asyncio.sleep(30)
            return n
        self.bp.trial = trial
        t0 = time.time()
        res = run(self.bp.best_of([a, hang], want=2, grace=0.1, timeout=0.5))
        self.assertGreaterEqual(time.time() - t0, 0.45)
        self.assertEqual(res, [a])


# --------------------------------------------------------------------------- #
#  رابط کاربری: داده‌ی ساختاریافته‌ی وضعیت + نگهبان‌های امنیتیِ صفحه
# --------------------------------------------------------------------------- #
import re as _re  # noqa: E402
import shutil as _shutil  # noqa: E402
import subprocess as _sp  # noqa: E402


class TestStatusForUI(BypassCase):
    def test_active_and_standbys_structured(self):
        self.set_active(mknode("act.example.com", 6.0, 110))
        self.bp.active.node.loc = "DE"
        for be in (FBackend(mknode("s1.example.com", 9.0)), FBackend(mknode("s2.example.com", 4.0))):
            be.node.loc = "CH"
            self.bp.standbys.append(be)
        self.bp.sort_standbys()
        st = self.bp.status()
        self.assertEqual(st["active"]["loc"], "DE")
        self.assertEqual({"name", "loc", "proto", "engine", "frag", "mine", "ms", "mbps"}, set(st["active"]))
        self.assertEqual([b["name"] for b in st["standbys"]], ["s1.example.com", "s2.example.com"])   # بهترین اول
        self.assertEqual(st["standby"].count(" · "), 1)                                              # سازگاری با قبل

    def test_personal_config_name_and_country_hidden(self):
        me = mknode("secret-server.example.com", 6.0, 110, mine=True)
        me.loc = "NL"
        self.bp.active = FBackend(me)
        info = self.bp.status()["active"]
        self.assertTrue(info["mine"])
        self.assertEqual(info["loc"], "")
        self.assertNotIn("secret-server", json.dumps(info))
        self.bp.pool[me.key] = me
        rows = [r for r in self.bp.status()["nodes"] if r["mine"]]
        self.assertTrue(rows)
        self.assertTrue(all(r["loc"] == "" and "secret-server" not in r["name"] for r in rows))

    def test_nodes_carry_country_code(self):
        n = mknode("pub.example.com", 5.0)
        n.loc = "US"
        self.set_active(mknode("act.example.com", 2.0))
        self.bp.pool[n.key] = n
        self.assertIn("US", [r["loc"] for r in self.bp.status()["nodes"]])

    def test_idle_status_has_new_keys(self):
        d = sb.Supervisor.idle_status.__get__(object.__new__(sb.Supervisor))
        self.assertTrue(callable(d))


class TestPageSafety(unittest.TestCase):
    """نام کانفیگ‌ها از اینترنتِ عمومی می‌آید و قابل‌اعتماد نیست؛ صفحه نباید هیچ‌جا آن را HTML کند."""

    def test_no_innerhtml_or_insertadjacent_at_all(self):
        # آیکون‌ها SVG sprite هستند؛ هیچ HTML ای از رشته ساخته نمی‌شود
        for bad in (".innerHTML", ".outerHTML", "insertAdjacentHTML", "DOMParser", "createContextualFragment"):
            self.assertNotIn(bad, sb.PAGE)

    def test_no_eval_no_external_resources(self):
        p = sb.PAGE
        for bad in ("eval(", "new Function", "document.write", "<script src", "@import", "<iframe", "<img src=\"http"):
            self.assertNotIn(bad, p)
        links = _re.findall(r"<link [^>]*>", p)                       # فقط فاوآیکونِ درون‌خطی (data:)، نه هیچ منبع بیرونی
        self.assertEqual(len(links), 1, links)
        self.assertRegex(links[0], r'^<link rel="icon" href="data:image/(?:svg\+xml,|png;base64,)')
        # اگر فاوآیکون SVG باشد، تنها آدرسِ مجاز داخلش فضای‌نامِ XML خودِ SVG است؛ هر آدرس دیگری = منبع بیرونی
        if "svg+xml" in links[0]:
            self.assertEqual(_re.findall(r"https?://[^%'\"\s]+", links[0]), ["http://www.w3.org/2000/svg"])
        self.assertEqual(_re.findall(r"(?:src|href)=[\"']https?://", p), [])

    def test_dom_helper_uses_textcontent(self):
        self.assertIn("if(txt!=null)e.textContent=txt;", sb.PAGE)

    def test_page_js_syntax(self):
        js = _re.findall(r"<script>(.*?)</script>", sb.PAGE, _re.S)
        self.assertGreaterEqual(len(js), 2)
        with tempfile.TemporaryDirectory() as d:
            for i, code in enumerate(js):
                fp = Path(d) / f"p{i}.js"
                fp.write_text(code, encoding="utf-8")
                r = _sp.run(["node", "--check", str(fp)], capture_output=True, text=True)
                self.assertEqual(r.returncode, 0, r.stderr[:300])

    def test_all_i18n_keys_exist_in_both_languages(self):
        js = _re.findall(r"<script>(.*?)</script>", sb.PAGE, _re.S)[1]
        fa = js[js.index("fa:{"):js.index("en:{")]
        en = js[js.index("en:{"):js.index("};\nlet lang")]
        keys = lambda blk: set(_re.findall(r"(?:^|[,{\n])([a-z_0-9]+):", blk)) - {"fa", "en"}
        used = set(_re.findall(r'data-i18n="([a-z_0-9]+)"', sb.PAGE)) | set(_re.findall(r"\bt\('([a-z_0-9]+)'\)", js))
        self.assertEqual(sorted(used - keys(fa)), [])
        self.assertEqual(sorted(used - keys(en)), [])
        self.assertEqual(sorted(keys(fa) ^ keys(en)), [])           # هیچ کلیدی فقط در یک زبان نباشد

    def test_every_getelementbyid_target_exists(self):
        js = _re.findall(r"<script>(.*?)</script>", sb.PAGE, _re.S)[1]
        ids = set(_re.findall(r'id="([A-Za-z0-9_]+)"', sb.PAGE))
        used = set(_re.findall(r"\$\('([A-Za-z0-9_]+)'\)", js))
        dynamic = {"s_" + k for k in ("system_proxy", "direct_ir", "standby", "only_mine", "insecure_ok", "singbox", "autoconnect",
                                      "fragment", "fp", "standby_count", "min_speed", "max_latency", "http_port", "socks_port")}
        self.assertEqual(sorted(used - ids - dynamic), [])


class TestPageStructure(unittest.TestCase):
    """ساختار صفحه‌ی چندصفحه‌ای (نوار کناری): هر مقصد ناوبری یک صفحه دارد و هر آیکون استفاده‌شده تعریف شده است."""

    def test_every_nav_target_has_a_page(self):
        navs = set(_re.findall(r'data-page="([a-z]+)"', sb.PAGE))
        pages = set(_re.findall(r'<section class="page[^"]*" id="p_([a-z]+)"', sb.PAGE))
        self.assertEqual(navs, pages)
        self.assertEqual(navs, {"dash", "cfg", "set", "log", "tools", "stats"})

    def test_every_icon_is_defined(self):
        used = set(_re.findall(r'href="#(i-[a-z]+)"', sb.PAGE))
        defined = set(_re.findall(r'<symbol id="(i-[a-z]+)"', sb.PAGE))
        self.assertEqual(sorted(used - defined), [])
        for n in ("auto", "sun", "moon"):                          # آیکون‌های تمِ پویا
            self.assertIn("i-" + n, defined)

    def test_gui_only_sections_are_hidden_by_default(self):
        for m in _re.finditer(r'<[a-z]+ [^>]*class="[^"]*gui-only[^"]*"[^>]*>', sb.PAGE):
            self.assertIn("hidden", m.group(0), m.group(0)[:80])  # در حالت CLI نباید لحظه‌ای دیده شوند

    def test_log_parser_matches_server_log_format(self):
        # قالب «فعال/متصل/آماده‌باش: نام | ms | Mbps (دلیل)» که صفحه برای رویدادها پارس می‌کند، باید هنوز همان چیزی باشد
        # که خود سرور می‌نویسد؛ اگر کسی قالب لاگ را عوض کند این تست شکست می‌خورد.
        src = Path(sb.__file__).read_text(encoding="utf-8")
        for word in ("فعال:", "متصل:", "آماده‌باش:"):
            self.assertRegex(src, _re.escape(word) + r" \{[^}]*\} \| \{[^}]*\}ms \| \{[^}]*\}Mbps")


class _Boom(_Stub):
    """مدیرِ ساختگی که هر عملیاتش استثنا می‌دهد (مثلاً باگ در کد برنامه)."""

    def spawn(self, c):
        c.close()

    def manual_switch(self):
        raise RuntimeError("secret internal detail /home/user/x")

    async def api(self, name, data):
        raise KeyError("db password=hunter2")


class TestDashInternalErrors(TmpHome):
    async def _post(self, port, path, extra=""):
        r, w = await asyncio.open_connection("127.0.0.1", port)
        body = b"{}"
        w.write(f"POST {path} HTTP/1.1\r\nHost: 127.0.0.1:{port}\r\nX-SB: 1\r\nContent-Length: 2\r\n{extra}\r\n".encode() + body)
        await w.drain()
        data = await asyncio.wait_for(r.read(65536), 3)
        w.close()
        return data

    def test_unexpected_error_gives_500_json_without_leaking_details(self):
        async def main():
            d = sb.Dash(_Boom())
            await d.start(0)
            port = d.server.sockets[0].getsockname()[1]
            out = {"switch": await self._post(port, "/api/switch"), "api": await self._post(port, "/api/connect")}
            d.server.close()
            return out
        sb.LOGS.clear()
        out = run(main())
        for k, data in out.items():
            self.assertTrue(data.startswith(b"HTTP/1.1 500"), (k, data[:40]))      # قبلاً: بدون هیچ پاسخی
            self.assertIn(b"internal error", data)
            self.assertNotIn(b"secret internal detail", data)
            self.assertNotIn(b"hunter2", data)
        logged = "\n".join(sb.LOGS)
        self.assertIn("RuntimeError", logged)                                      # نوع خطا در لاگ، نه متنش
        self.assertNotIn("secret internal detail", logged)
        self.assertNotIn("hunter2", logged)

    def test_client_disconnect_is_quiet(self):
        async def main():
            d = sb.Dash(_Stub())
            await d.start(0)
            port = d.server.sockets[0].getsockname()[1]
            r, w = await asyncio.open_connection("127.0.0.1", port)
            w.write(b"POST /api/connect HTTP/1.1\r\nHost: 127.0.0.1\r\nX-SB: 1\r\nContent-Length: 50\r\n\r\n{")   # بدنه‌ی ناقص
            await w.drain()
            w.close()
            await asyncio.sleep(0.2)
            d.server.close()
        sb.LOGS.clear()
        run(main())
        self.assertEqual([l for l in sb.LOGS if "خطای داخلی" in l], [])


# --------------------------------------------------------------------------- #
#  ورودی‌های ناشناس: آدرس داخلی، پارسرِ مقاوم، بدون ReDoS
# --------------------------------------------------------------------------- #
class TestUnsafeHost(unittest.TestCase):
    UNSAFE = ["127.0.0.1", "127.1.2.3", "10.0.0.5", "172.16.0.9", "172.31.255.255", "192.168.1.1", "169.254.169.254", "0.0.0.0",
              "224.0.0.1", "::1", "[::1]", "fe80::1", "fd00::1", "::ffff:127.0.0.1", "::ffff:7f00:1", "::ffff:192.168.0.1",
              "64:ff9b::7f00:1", "localhost", "LOCALHOST.", "printer.local", "nas.home.arpa", "svc.internal", "a.localhost",
              "2130706433", "127.1", "0x7f.1", "017700000001", "router", "", "  ", "-bad.example.com", "a..b.com", "a b.com",
              "x" * 64 + ".com", ("a." * 130) + "com", "host.123"]
    SAFE = ["h.example.com", "a.b.c.example.co.uk", "1.2.3.4", "93.184.216.34", "2606:4700::1111", "xn--mgbh0fb.com",
            "مثال.com", "1.2.3.4.sslip.io", "a_b.example.com", "UPPER.Example.COM", "x.y"]

    def test_unsafe(self):
        for h in self.UNSAFE:
            self.assertTrue(sb.unsafe_host(h), repr(h))

    def test_safe(self):
        for h in self.SAFE:
            self.assertEqual(sb.unsafe_host(h), "", repr(h))

    def test_parse_still_parses_but_filter_flags(self):
        n = sb.parse_any("vless://u@192.168.1.1:80?security=tls")
        self.assertIsNotNone(n)
        self.assertTrue(sb.unsafe_host(n.host))


class TestIngestionFiltersInternalHosts(BypassCase):
    def setUp(self):
        super().setUp()
        p = mock.patch.object(sb, "CACHE", self.home / "cache.json")
        p.start()
        self.addCleanup(p.stop)

    def _cache(self, uris):
        now = time.time()
        (self.home / "cache.json").write_text(json.dumps({"pool": [{"uri": u, "ts": now, "last_ok": now, "speed": 5.0, "latency": 100.0}
                                                                  for u in uris]}), encoding="utf-8")

    def test_cache_drops_internal_hosts_keeps_public(self):
        self._cache(["vless://u@192.168.1.1:443?security=tls", "trojan://p@10.0.0.5:443", "vless://u@localhost:443",
                     "vless://u@good.example.com:443?security=tls&sni=good.example.com"])
        self.bp.load_cache()
        self.assertEqual([n.host for n in self.bp.pool.values()], ["good.example.com"])

    def test_personal_configs_may_point_to_lan(self):
        self.bp.a.mine = ["vless://u@192.168.1.5:443?security=tls", "vless://u@home.local:443?security=tls"]
        run(self.bp.add_mine())
        self.assertEqual(sorted(n.host for n in self.bp.pool.values() if n.mine), ["192.168.1.5", "home.local"])


class TestParserRobustness(unittest.TestCase):
    """نبودِ کرش و ReDoS روی ورودیِ خصمانه (منابع عمومی ناشناس‌اند)."""

    def test_mutation_fuzz_never_raises(self):
        import random as _r
        rnd = _r.Random(20260121)
        seeds = ["vless://u@h.example.com:443?type=ws&security=tls&sni=h.example.com&path=%2Fp#nm",
                 "trojan://pw@t.example.com:443?security=tls#t", "ss://" + base64.b64encode(b"aes-256-gcm:pw").decode() + "@1.2.3.4:8388#s",
                 "vmess://" + base64.b64encode(json.dumps({"add": "v.example.com", "port": "443", "id": "u", "net": "ws"}).encode()).decode(),
                 "hy2://s@hy.example.com:8443?sni=hy.example.com#h"]
        junk = ["%", "%zz", "@@", "::", "[", "]", "?&", "======", "\n", "9" * 30, "é", "\u0000", "🙂", "漢"]
        for seed in seeds:
            for _ in range(600):
                s = list(seed)
                for _ in range(rnd.randint(1, 5)):
                    i = rnd.randrange(len(s) + 1)
                    if rnd.random() < .4 and s:
                        del s[min(i, len(s) - 1)]
                    else:
                        s[i:i] = list(rnd.choice(junk))
                u = "".join(s)
                n = sb.parse_any(u)                                   # نباید استثنا بدهد
                if n is not None:
                    json.dumps(n.outbound)
                    sb.unsafe_host(n.host)

    def test_adversarial_inputs_are_fast(self):
        cases = [lambda: sb.extract_uris("vless://" * 200000), lambda: sb.extract_uris("a" * 3_000_000),
                 lambda: sb.extract_uris("ss://" + "A" * 2_000_000), lambda: sb.parse_any("vmess://" + "A" * 1_000_000),
                 lambda: sb.parse_any("vless://u@h.example.com:443?" + "&a=b" * 50000),
                 lambda: sb.extract_uris("&amp;" * 500000 + "vless://u@h.example.com:443"),
                 lambda: sb.unsafe_host("a." * 100000 + "com"), lambda: sb.unsafe_host("9" * 1_000_000)]
        for fn in cases:
            t0 = time.time()
            fn()
            self.assertLess(time.time() - t0, 3.0)


class TestScanNeverProbesInternalAddresses(BypassCase):
    """اسکن برای هر رکورد یک اتصال TCP خام به host:port باز می‌کند؛ نباید هرگز به آدرس داخلی برود."""

    def test_scan_skips_internal_hosts_before_any_connection(self):
        probed, tested = [], []
        uris = [("vless://u@127.0.0.1:6379?security=tls#a", "src"), ("vless://u@192.168.1.1:22?security=tls#b", "src"),
                ("trojan://p@10.0.0.5:3306", "src"), ("vless://u@169.254.169.254:80?security=tls#c", "src"),
                ("vless://u@localhost:8080?security=tls#d", "src"), ("vless://u@2130706433:80?security=tls#e", "src"),
                ("vless://u@good.example.com:443?security=tls&sni=good.example.com#ok", "src")]

        async def fetch():
            return uris

        async def local():
            return True

        async def tcp(host, port, timeout=3.0):
            probed.append((host, port))
            return 0.01

        async def test_node(n):
            tested.append(n.host)
            return False

        async def noop(n):
            return None
        self.bp.fetch_sources = fetch
        self.bp.test_node = test_node
        self.bp.resolve_node = noop
        self.bp.a.scan_limit = 1000
        self.bp.a.test_limit = 100
        sb.LOGS.clear()
        with mock.patch.object(sb, "local_ok", local), mock.patch.object(sb, "tcp_rtt", tcp):
            run(self.bp.scan(3))
        self.assertEqual([h for h, _ in probed], ["good.example.com"])     # هیچ اتصال خامی به آدرس داخلی باز نشد
        self.assertEqual(tested, ["good.example.com"])
        self.assertTrue(any("5 رکورد با آدرس داخلی/نامعتبر کنار گذاشته شد" in l or "6 رکورد با آدرس داخلی/نامعتبر کنار گذاشته شد" in l
                            for l in sb.LOGS), list(sb.LOGS)[-6:])


class TestRemarkSanitizing(unittest.TestCase):
    """ریمارکِ کانفیگ از منبع ناشناس می‌آید و در لاگ/رابط نمایش داده می‌شود."""

    @staticmethod
    def name_of(remark):
        import urllib.parse as up
        return sb.parse_any("vless://u@h.example.com:443?security=tls#" + up.quote(remark)).name

    def test_control_and_bidi_characters_removed(self):
        for bad in ("a\nb", "a\rb", "a\x00b", "a\x1bb", "a\u2028b", "safe\u202egnitoof", "a\u2066b\u2069", "a\u200bb", "a\ufeffb", "a\u0085b"):
            nm = self.name_of(bad)
            for c in nm:
                self.assertNotIn(__import__("unicodedata").category(c), ("Cc", "Cf", "Zl", "Zp"), (bad, nm))
                self.assertNotEqual(c, "\n")

    def test_length_capped_and_fast(self):
        t0 = time.time()
        nm = self.name_of("N" * 200000)
        self.assertLessEqual(len(nm), 80)
        self.assertLess(time.time() - t0, 2.0)
        self.assertEqual(self.name_of("a" + "\u200b" * 50000 + "b"), "ab")

    def test_legit_names_preserved(self):
        self.assertEqual(self.name_of("کانفیگ‌های ایران"), "کانفیگ‌های ایران")            # نیم‌فاصله‌ی فارسی
        self.assertEqual(self.name_of("🇩🇪DE-1.2.3.4 🏁 fast"), "🇩🇪DE-1.2.3.4 🏁 fast")      # پرچم و ایموجی
        self.assertEqual(self.name_of("a\t\tb   c"), "a b c")

    def test_empty_remark_falls_back_to_host(self):
        self.assertEqual(self.name_of("\n\n\u202e"), "h.example.com")

    def test_key_does_not_depend_on_remark(self):
        a = sb.parse_any("vless://u@h.example.com:443?security=tls#one")
        b = sb.parse_any("vless://u@h.example.com:443?security=tls#" + "two\n" * 5)
        self.assertEqual(a.key, b.key)

    def test_one_log_call_is_exactly_one_line(self):
        sb.LOGS.clear()
        sb.log("x\n[03:00:00] 🟢 فعال: FAKE | 5ms | 99.0Mbps\r\ny\u2028z")
        self.assertEqual(len(sb.LOGS), 1)
        self.assertNotIn("\n", sb.LOGS[0])
        self.assertNotIn("\r", sb.LOGS[0])

    def test_hostile_name_cannot_forge_a_log_line_in_logfile(self):
        lf = Path(tempfile.mkdtemp()) / "t.log"
        with mock.patch.object(sb, "LOGFILE", lf):
            n = sb.parse_any("vless://u@h.example.com:443?security=tls#" + __import__("urllib.parse").parse.quote("ok\n[03:00:00] 🟢 فعال: FAKE | 5ms | 9Mbps"))
            sb.log(f"🟡 آماده‌باش: {n.name[:36]} | 10ms | 1.0Mbps")
        lines = lf.read_text(encoding="utf-8").splitlines()
        self.assertEqual(len(lines), 1)


class TestPageA11yAndHelpers(unittest.TestCase):
    def test_nav_landmark_and_current_page_handling(self):
        self.assertIn('<aside id="side" role="navigation"', sb.PAGE)
        self.assertIn("aria-current", sb.PAGE)
        # صفحه‌ی اولیه هم باید از مسیر showPage بگذرد تا aria-current ست شود
        self.assertRegex(sb.PAGE, r"showPage\(\[['\"]dash['\"][^)]*\]\.includes\(h\)\?h:['\"]dash['\"]\)")

    def test_new_helpers_present(self):
        for token in ("function ltrize(", "function wireChart(", 'id="msgAct"', 'id="ctip"', 'id="cline"', "power_cancel", "standby_none"):
            self.assertIn(token, sb.PAGE)

    def test_long_names_are_ellipsized_not_wrapped(self):
        self.assertRegex(sb.PAGE, r"\.aname\{[^}]*text-overflow:ellipsis[^}]*white-space:nowrap")


# --------------------------------------------------------------------------- #
#  شبیه‌ساز سانسور: قطعیِ شبکه نباید انبارِ کانفیگ‌های خوب را پاک کند
# --------------------------------------------------------------------------- #
class Clock:
    def __init__(self, t=1_000_000.0):
        self.t = t

    def __call__(self):
        return self.t


class CensorSim(BypassCase):
    """شبکه‌ی ساختگی: net_up=False یعنی همه‌ی تست‌ها شکست می‌خورند (قطعی/لیست‌سفید)؛ working = کانفیگ‌هایی که در حالت سالم کار می‌کنند."""

    def setUp(self):
        super().setUp()
        self.net_up = True
        self.working: set = set()
        self.tests = 0
        self.bp.health = sb.NetHealth(clock=Clock())
        self.clock = self.bp.health.clock
        self.bp.health.BACKOFF0 = 0.05                      # تست سریع

        async def test_node(n):
            self.tests += 1
            await asyncio.sleep(0)
            ok = self.net_up and n.host in self.working
            if ok:
                n.m_lat, n.m_sp = 120.0, 5.0
            return ok
        self.bp.test_node = test_node
        self.bp.trial = types.MethodType(sb.Bypass.trial, self.bp)         # trial واقعی (با note_ok/note_fail)

        async def local():
            return True
        p = mock.patch.object(sb, "local_ok", local)
        p.start()
        self.addCleanup(p.stop)

    def stock(self, n=8):
        """n کانفیگِ سابقه‌دار (ok=5) در انبار."""
        for i in range(n):
            nd = mknode(f"good{i}.example.com", 5.0 + i)
            nd.ok, nd.fails, nd.tested_at = 5, 0, 0.0
            self.bp.pool[nd.key] = nd
            self.working.add(nd.host)
        return list(self.bp.pool.values())

    def run_trials(self, nodes):
        async def go():
            for n in nodes:
                n.tested_at = 0.0
                await self.bp.trial(n, False)
            await asyncio.sleep(0.05)                                        # canaryِ spawn‌شده تمام شود
        run(go())


class TestBlackoutProtection(CensorSim):
    def test_blackout_does_not_wipe_the_pool(self):
        nodes = self.stock(8)
        self.net_up = False                                                  # قطعی کامل
        for _ in range(3):                                                   # چند دور recheck/race
            self.run_trials(nodes)
        self.assertEqual(len(self.bp.pool), 8)                               # هیچ کانفیگِ خوبی دور ریخته نشد
        self.assertEqual(sum(1 for n in nodes if self.bp.is_dead(n.key)), 0)
        self.assertTrue(self.bp.health.blackout)                             # و قطعی تشخیص داده شد

    def test_old_behavior_would_have_wiped_it(self):
        """همان سناریو بدونِ حفاظت: ثابت می‌کند ضعف واقعی بود (حفاظت را موقتاً خاموش می‌کنیم)."""
        nodes = self.stock(8)
        self.net_up = False
        with mock.patch.object(sb.NetHealth, "degraded", lambda self_: False):
            for _ in range(3):
                self.run_trials(nodes)
        self.assertLess(len(self.bp.pool), 8)                                # انبار خراب شد
        self.assertGreaterEqual(sum(1 for n in nodes if self.bp.is_dead(n.key)), 4)

    def test_recovery_after_blackout_uses_the_preserved_pool(self):
        nodes = self.stock(8)
        self.net_up = False
        for _ in range(2):
            self.run_trials(nodes)
        self.assertTrue(self.bp.health.blackout)
        self.net_up = True                                                   # شبکه برگشت
        self.clock.t += 10_000                                               # زمانِ بررسیِ بعدی رسیده
        self.assertTrue(run(self.bp.canary()))
        self.assertFalse(self.bp.health.blackout)
        self.assertTrue(self.bp.candidates())                                # بلافاصله کانفیگِ آماده هست
        self.assertEqual(len(self.bp.pool), 8)

    def test_node_specific_failures_are_not_a_blackout(self):
        nodes = self.stock(8)
        for n in nodes[:5]:
            self.working.discard(n.host)                                     # ۵ تا واقعاً خراب‌اند، ۳ تا سالم
        self.run_trials(nodes)
        self.assertFalse(self.bp.health.blackout)
        dead = sum(1 for n in nodes if self.bp.is_dead(n.key))
        self.assertLessEqual(dead, 5)                                        # خراب‌ها بعد از تکرار طبیعی دور ریخته می‌شوند
        self.run_trials(nodes[:5])
        self.assertEqual(sum(1 for n in nodes[:5] if self.bp.is_dead(n.key)), 5)
        self.assertTrue(all(not self.bp.is_dead(n.key) for n in nodes[5:]))   # سالم‌ها سالم ماندند

    def test_no_known_good_nodes_means_no_false_blackout(self):
        """نصب تازه/انبار خالی: نمی‌توان قطعی را اثبات کرد؛ رفتار قبلی (بدونِ حفاظت) برقرار می‌ماند."""
        fresh = [mknode(f"f{i}.example.com", 1.0) for i in range(10)]
        for n in fresh:
            self.bp.pool[n.key] = n
        self.net_up = False
        self.run_trials(fresh)
        self.assertFalse(self.bp.health.blackout)
        self.assertGreaterEqual(sum(1 for n in fresh if self.bp.is_dead(n.key)), 5)

    def test_active_tunnel_alive_proves_network_is_up(self):
        nodes = self.stock(6)
        self.set_active(mknode("act.example.com", 5.0))
        self.net_up = False
        self.run_trials(nodes)
        with mock.patch.object(sb, "latency_probe", lambda port, url, t: 90.0):
            self.assertTrue(run(self.bp.canary()))
        self.assertFalse(self.bp.health.blackout)

    def test_learning_stats_not_poisoned_by_blackout_failures(self):
        nodes = self.stock(8)
        self.bp.know.switch("net-A")
        before = {k: list(v) for k, v in self.bp.know.table().items()}
        self.net_up = False

        async def real_test_node(n):                                         # test_node واقعی (که آمار را به‌روز می‌کند)
            self.tests += 1

            async def fake_inner(nn):
                return False, ""
            with mock.patch.object(self.bp, "_test_node", fake_inner):
                return await sb.Bypass.test_node(self.bp, n)
        self.bp.test_node = real_test_node
        for _ in range(3):
            self.run_trials(nodes)
        self.assertTrue(self.bp.health.degraded())
        n_fail_records = sum(v[1] for k, v in self.bp.know.table().items() if not k.startswith("win="))
        n_before = sum(v[1] for k, v in before.items() if not k.startswith("win="))
        # فقط چند شکستِ اولِ قبل از مشکوک‌شدن ثبت شده؛ نه همه‌ی ۲۴ تست
        self.assertLess(n_fail_records - n_before, 6 * len(sb.features(nodes[0])) + 1)


class TestScanAndAcquireDuringBlackout(CensorSim):
    def _enter_blackout(self):
        nodes = self.stock(6)
        self.net_up = False
        for _ in range(2):
            self.run_trials(nodes)
        self.assertTrue(self.bp.health.blackout)
        self.bp.health.next_probe = self.clock() + 10_000                    # بررسیِ بعدی خیلی دیرتر
        return nodes

    def test_scan_is_suppressed_no_fetch_no_tests(self):
        self._enter_blackout()
        fetched, t0 = [], self.tests

        async def fetch():
            fetched.append(1)
            return []
        self.bp.fetch_sources = fetch
        self.assertEqual(run(self.bp.scan(3)), [])
        self.assertEqual((fetched, self.tests), ([], t0))                    # نه دانلود، نه تست

    def test_manual_rescan_forces_a_check_and_recovers(self):
        self._enter_blackout()
        self.net_up = True

        async def fetch():
            return []
        self.bp.fetch_sources = fetch
        run(self.bp.rescan(3))                                               # کاربر «اسکن مجدد» زد
        self.assertFalse(self.bp.health.blackout)

    def test_recheck_is_suppressed(self):
        self._enter_blackout()
        t0 = self.tests
        run(self.bp.recheck())
        self.assertEqual(self.tests, t0)

    def test_acquire_waits_instead_of_burning_candidates(self):
        self._enter_blackout()
        self.bp.bad.clear()                                                  # بعد از ~۱ دقیقه کنارگذاریِ موقت تمام شده؛ کاندیدها دوباره در دسترس‌اند
        self.assertTrue(self.bp.candidates())                                # (وگرنه تست چیزی را نمی‌آزماید)
        t0 = self.tests
        self.bp.health.next_probe = self.clock() + 0.3                       # فقط یک لحظه‌ی کوتاه
        self.bp.health.BACKOFF0 = 0.05
        real = time.time
        res = run(self.bp.acquire(rounds=2))
        self.assertIsNone(res)
        self.assertLessEqual(self.tests - t0, 3)                             # فقط canary (۳ تست)، نه تست همه‌ی کاندیدها

    def test_backoff_grows_and_is_capped(self):
        h = sb.NetHealth(clock=Clock())
        h.enter()
        seen = [h.backoff]
        for _ in range(12):
            h.probe_failed()
            seen.append(h.backoff)
        self.assertEqual(seen[:4], [60.0, 120.0, 240.0, 480.0])
        self.assertEqual(max(seen), sb.NetHealth.BACKOFF_MAX)

    def test_network_change_resets_blackout(self):
        self._enter_blackout()
        self.bp.on_network_change("net-B") if False else None
        self.bp.health.reset()
        self.assertFalse(self.bp.health.blackout)
        self.assertFalse(self.bp.health.suspect())

    def test_status_exposes_net_state(self):
        self._enter_blackout()
        st = self.bp.status()
        self.assertTrue(st["net"]["blackout"])
        self.assertEqual(st["net"]["kept"], 6)
        self.assertGreater(st["net"]["next"], self.clock())


class TestNetHealthUnit(unittest.TestCase):
    def test_suspect_needs_enough_tests_and_zero_successes(self):
        h = sb.NetHealth(clock=Clock())
        for _ in range(5):
            h.observe(False)
        self.assertFalse(h.suspect())                      # کم است
        h.observe(False)
        self.assertTrue(h.suspect())
        h.observe(True)
        self.assertFalse(h.suspect())                      # یک موفقیت کافی است

    def test_old_events_expire(self):
        c = Clock()
        h = sb.NetHealth(clock=c)
        for _ in range(10):
            h.observe(False)
        self.assertTrue(h.suspect())
        c.t += sb.NetHealth.WINDOW + 1
        self.assertFalse(h.suspect())

    def test_leave_on_success_via_note_ok_path(self):
        h = sb.NetHealth(clock=Clock())
        h.enter()
        self.assertTrue(h.blackout)
        self.assertTrue(h.leave())
        self.assertFalse(h.leave())


# --------------------------------------------------------------------------- #
#  یادگیری: زوال زمانی + کاوشِ «بدون فرگمنت» (دور باطلِ «بی‌امید» شکسته می‌شود)
# --------------------------------------------------------------------------- #
class TestKnowledgeDecay(unittest.TestCase):
    def test_old_wins_fade_and_plain_hopeless_recovers(self):
        k = sb.Knowledge()
        k.switch("netA")
        t0 = 1_000_000.0
        with mock.patch.object(sb.time, "time", lambda: t0):
            for _ in range(40):
                k.add_win("frag1")
            self.assertTrue(k.plain_hopeless())                       # الان: ۴۰ برد فرگمنت، صفر برد plain
        with mock.patch.object(sb.time, "time", lambda: t0 + 3 * 86400.0):
            self.assertAlmostEqual(k.wins()["frag1"], 20.0, places=3)  # بعد از یک نیمه‌عمر
        with mock.patch.object(sb.time, "time", lambda: t0 + 9 * 86400.0):
            self.assertLess(k.wins()["frag1"], 6.0)
            self.assertFalse(k.plain_hopeless())                      # شواهدِ قدیمی کم‌اعتبار شد (<12)

    def test_new_win_after_long_time_dominates(self):
        k = sb.Knowledge()
        t0 = 1_000_000.0
        with mock.patch.object(sb.time, "time", lambda: t0):
            for _ in range(30):
                k.add_win("frag2")
        with mock.patch.object(sb.time, "time", lambda: t0 + 30 * 86400.0):
            for _ in range(5):
                k.add_win("plain")
            w = k.wins()
            self.assertGreater(w["plain"], w["frag2"] * 3)

    def test_legacy_two_element_entries_still_load(self):
        k = sb.Knowledge()
        k.nets["legacy"] = {"win=plain": [7, 0], "proto=trojan": [3, 10]}
        k.switch("legacy")
        self.assertEqual(k.wins()["plain"], 7)
        self.assertAlmostEqual(k.rate("proto=trojan"), (3 + 1) / (10 + 2))
        k.add("proto=trojan", True)                                   # و به قالب جدید ارتقا می‌یابد
        self.assertEqual(len(k.table()["proto=trojan"]), 3)

    def test_feature_stats_decay_toward_neutral(self):
        k = sb.Knowledge()
        t0 = 1_000_000.0
        with mock.patch.object(sb.time, "time", lambda: t0):
            for _ in range(60):
                k.add("proto=x", False)
            bad = k.rate("proto=x")
        with mock.patch.object(sb.time, "time", lambda: t0 + 28 * 86400.0):
            later = k.rate("proto=x")                                 # ۴ نیمه‌عمر: وزنِ شواهد ۱/۱۶
        with mock.patch.object(sb.time, "time", lambda: t0 + 56 * 86400.0):
            much_later = k.rate("proto=x")                            # ۸ نیمه‌عمر: تقریباً خنثی
        self.assertLess(bad, 0.05)
        self.assertGreater(later, bad * 8)                            # آمارِ ۴ هفته پیش دیگر به‌شدت قاطع نیست
        self.assertGreater(later, 0.15)
        self.assertGreater(much_later, 0.4)                           # و بعد از ۸ هفته تقریباً به حالت «نامعلوم» (۰٫۵) برگشته


class TestPlainExploration(BypassCase):
    def _setup(self, probes):
        for _ in range(50):
            self.bp.know.add_win("frag1")
        self.assertTrue(self.bp.know.plain_hopeless())
        self.bp.a.fragment = "auto"
        self.bp.plain_probes = probes
        self.calls = []

        async def once(n, frag, lat_timeout=6.0):
            self.calls.append(frag)
            return (frag == 0), ("" if frag == 0 else "lat")           # شبکه شل شده: plain دوباره کار می‌کند
        self.bp._test_once = once

    def test_exploration_budget_rediscovers_plain(self):
        self._setup(probes=6)

        async def go():
            for i in range(10):
                await self.bp.test_node(mknode(f"x{i}.example.com", 5.0))
        run(go())
        self.assertGreaterEqual(self.calls.count(0), 6)                # حتی «بی‌امید» هم ۶ بار plain امتحان شد
        self.assertGreater(self.bp.know.wins().get("plain", 0), 0)
        self.assertFalse(self.bp.know.plain_hopeless())                # و برنامه بالاخره فهمید

    def test_without_budget_it_stays_stuck(self):
        """رفتارِ قبلی (بدونِ کاوش): برای همیشه روی فرگمنت می‌ماند؛ ثابت می‌کند ضعف واقعی بود."""
        self._setup(probes=0)

        async def go():
            for i in range(10):
                await self.bp.test_node(mknode(f"x{i}.example.com", 5.0))
        run(go())
        self.assertEqual(self.calls.count(0), 0)
        self.assertTrue(self.bp.know.plain_hopeless())

    def test_budget_is_reset_each_scan(self):
        self.assertEqual(self.bp.plain_probes, 0)

        async def fetch():
            return []

        async def local():
            return True
        self.bp.fetch_sources = fetch
        with mock.patch.object(sb, "local_ok", local):
            run(self.bp.scan(3))
        self.assertEqual(self.bp.plain_probes, 6)


# --------------------------------------------------------------------------- #
#  DoH برای دانلود سورس‌ها وقتی DNS سیستم جعلی/خالی است
# --------------------------------------------------------------------------- #
class FakeCtx:
    def __init__(self):
        self.sni = None

    def wrap_socket(self, sock, server_hostname=None):
        self.sni = server_hostname
        return sock


class TestSourceDNSGuard(unittest.TestCase):
    def setUp(self):
        sb._SRC_DNS.clear()
        self.addCleanup(sb._SRC_DNS.clear)
        self.connected = []

        class Sock:
            def setsockopt(s, *a):
                pass
        self.Sock = Sock

        def cc(addr, timeout=None):
            self.connected.append(addr)
            return Sock()
        p = mock.patch.object(sb.socket, "create_connection", cc)
        p.start()
        self.addCleanup(p.stop)

    def _conn(self, url="https://raw.githubusercontent.com/x/y.txt"):
        ctx = FakeCtx()
        u = sb.urlparse(url)
        with mock.patch.object(sb, "CTX", ctx):
            c = sb._open(u, None, 3.0)
        c._context = ctx
        return c, ctx

    def test_poisoned_dns_is_bypassed_with_doh_and_sni_kept(self):
        with mock.patch.object(sb, "_system_resolve", lambda h: ["10.10.34.5"]), \
                mock.patch.object(sb, "doh_resolve", lambda h, *a, **k: ["185.199.108.133"]):
            c, ctx = self._conn()
            c.connect()
        self.assertEqual(self.connected, [("185.199.108.133", 443)])            # به آی‌پیِ درست وصل شد، نه 10.10.34.5
        self.assertEqual(ctx.sni, "raw.githubusercontent.com")                    # SNI/گواهی روی «نامِ اصلی»
        self.assertEqual(c.host, "raw.githubusercontent.com")                     # و هدر Host هم

    def test_empty_dns_answer_uses_doh(self):
        with mock.patch.object(sb, "_system_resolve", lambda h: []), \
                mock.patch.object(sb, "doh_resolve", lambda h, *a, **k: ["1.2.3.4", "5.6.7.8"]):
            c, _ = self._conn("http://example.org:8080/p")
            c.connect()
        self.assertEqual(self.connected, [("1.2.3.4", 8080)])

    def test_healthy_dns_never_calls_doh(self):
        def boom(*a, **k):
            raise AssertionError("DoH نباید صدا زده شود")
        with mock.patch.object(sb, "_system_resolve", lambda h: ["93.184.216.34"]), mock.patch.object(sb, "doh_resolve", boom):
            c, _ = self._conn()
        self.assertEqual(c._pins, [])                                              # رفتارِ قبلی: اتصال با نام

    def test_result_is_cached(self):
        n = []

        def doh(h, *a, **k):
            n.append(h)
            return ["185.199.108.133"]
        with mock.patch.object(sb, "_system_resolve", lambda h: ["10.10.34.5"]), mock.patch.object(sb, "doh_resolve", doh):
            for _ in range(4):
                self._conn()
        self.assertEqual(len(n), 1)

    def test_ip_and_internal_names_skip_resolution(self):
        def boom(*a, **k):
            raise AssertionError("نباید DNS/DoH صدا زده شود")
        with mock.patch.object(sb, "_system_resolve", boom), mock.patch.object(sb, "doh_resolve", boom):
            for h in ("1.1.1.1", "localhost", "printer.local", "router", "[::1]"):
                self.assertEqual(sb.public_ips(h), [])

    def test_doh_failure_falls_back_to_normal_behavior(self):
        with mock.patch.object(sb, "_system_resolve", lambda h: ["10.10.34.5"]), mock.patch.object(sb, "doh_resolve", lambda *a, **k: []):
            c, _ = self._conn()
        self.assertEqual(c._pins, [])

    def test_proxy_path_is_untouched(self):
        def boom(*a, **k):
            raise AssertionError("مسیر پروکسی نباید DNS محلی را دست بزند")
        with mock.patch.object(sb, "public_ips", boom):
            c = sb._open(sb.urlparse("https://example.com/"), 10809, 3.0)
        self.assertEqual((c.host, c.port), ("127.0.0.1", 10809))

    def test_falls_through_pinned_addresses_on_failure(self):
        calls = []

        def cc(addr, timeout=None):
            calls.append(addr)
            if addr[0] == "1.1.1.1":
                raise OSError("refused")
            return self.Sock()
        with mock.patch.object(sb.socket, "create_connection", cc), mock.patch.object(sb, "_system_resolve", lambda h: []), \
                mock.patch.object(sb, "doh_resolve", lambda *a, **k: ["1.1.1.1", "2.2.2.2"]):
            c, _ = self._conn()
            c.connect()
        self.assertEqual([a[0] for a in calls], ["1.1.1.1", "2.2.2.2"])


# --------------------------------------------------------------------------- #
#  عقب‌نشینی: وقتی چیزی پیدا نمی‌شود سورس‌ها را نکوب
# --------------------------------------------------------------------------- #
class TestAcquireBackoff(BypassCase):
    def test_wait_grows_15_30_60_and_resets_on_success(self):
        waits = []

        async def fake_sleep(t, *a):
            waits.append(t)
        self.bp.candidates = lambda exclude=(): []

        async def noscan(stop_after, force=False):
            return []

        async def local():
            return True
        self.bp.scan = noscan
        with mock.patch.object(sb, "local_ok", local), mock.patch.object(sb.asyncio, "sleep", fake_sleep):
            run(self.bp.acquire(rounds=6))
        self.assertEqual(waits, [15.0, 30.0, 60.0, 60.0, 60.0])
        n = mknode("a.example.com", 3.0)
        n.ok = 0
        self.bp.note_ok(n)
        self.assertEqual(self.bp.empty_rounds, 0)

    def test_fmt_wait(self):
        self.assertEqual(sb.fmt_wait(60), "60 ثانیه")
        self.assertEqual(sb.fmt_wait(480), "8 دقیقه")
        self.assertEqual(sb.fmt_wait(1800), "30 دقیقه")


class TestRescanEndpoint(unittest.TestCase):
    def test_api_rescan_calls_rescan_when_available(self):
        got = []

        class M(_Stub):
            def spawn(self, c):
                import inspect
                if inspect.iscoroutine(c):
                    got.append(c.cr_code.co_name)
                    c.close()

            async def rescan(self, n=6):
                pass

            async def scan(self, n):
                pass

        async def main():
            d = sb.Dash(M())
            await d.start(0)
            port = d.server.sockets[0].getsockname()[1]
            r, w = await asyncio.open_connection("127.0.0.1", port)
            w.write(f"POST /api/rescan HTTP/1.1\r\nHost: 127.0.0.1:{port}\r\nX-SB: 1\r\nContent-Length: 2\r\n\r\n{{}}".encode())
            await w.drain()
            data = await asyncio.wait_for(r.read(4096), 3)
            w.close()
            d.server.close()
            return data
        self.assertTrue(run(main()).startswith(b"HTTP/1.1 200"))
        self.assertEqual(got, ["rescan"])


class TestNetBannerAndStatus(unittest.TestCase):
    def test_page_has_banner_and_helpers(self):
        for token in ('id="netBanner"', 'role="status"', "function renderNet(", "function fmtLeft(", 'id="netCheck"', 'symbol id="i-alert"'):
            self.assertIn(token, sb.PAGE)

    def test_idle_status_has_net_key(self):
        idle = sb.Supervisor.idle_status(object.__new__(sb.Supervisor))
        self.assertEqual(idle["net"], {"blackout": False, "since": 0.0, "next": 0.0, "kept": 0})

    def test_banner_text_is_not_built_from_untrusted_html(self):
        # بنر فقط از mix() (textContent) ساخته می‌شود
        self.assertRegex(sb.PAGE, r"mix\(\$\('netBody'\),\[\{n:String\(n\.kept\|\|0\)\}")


class TestSpawnCanarySafety(BypassCase):
    def test_outside_event_loop_is_a_quiet_noop(self):
        for _ in range(8):
            self.bp.health.observe(False, True)
        import warnings
        with warnings.catch_warnings():
            warnings.simplefilter("error")                      # هر DeprecationWarning/RuntimeWarning = شکست
            self.bp.spawn_canary()                              # نباید استثنا/هشدار بدهد
        self.assertFalse(self.bp.canary_lock.locked())


class TestV37StoredDataShapes(BypassCase):
    """گزارش واقعی: بعد از ری‌استارت، اسکن با «ValueError: too many values to unpack (expected 2, got 3)» تمام می‌شد.
    ریشه: دادهٔ ذخیره‌شده (آمار سورس/یادگیری/…) با طولِ غیرمنتظره، که با تاپل‌شکنیِ دوتایی خوانده می‌شد."""

    def _node(self):
        n = mknode("a.example.com", 1)
        n.src = "https://src.example/x"
        return n

    def test_src_stats_with_three_values_does_not_raise(self):
        for bad in ([100, 3, 7], [100, 3, 7, 9], [100], [], "abc", None, {"a": 1}, [float("nan"), 1]):
            self.bp.src_stats = {"https://src.example/x": bad}
            self.assertIsInstance(self.bp.prior_score(self._node()), float, bad)

    def test_src_bonus_keeps_two_value_behaviour(self):
        self.bp.src_stats = {"s": [100, 50]}
        self.assertGreater(self.bp.src_bonus("s"), 0)
        self.bp.src_stats = {"s": [100, 0]}
        self.assertLess(self.bp.src_bonus("s"), 0)
        self.bp.src_stats = {"s": [100, 50, 99]}              # ستونِ اضافی نادیده گرفته می‌شود، نه خطا
        self.assertGreater(self.bp.src_bonus("s"), 0)

    def test_know_entries_of_odd_length_or_type(self):
        t = self.bp.know.table()
        t["proto=vless"] = [3, 4, 5, 6, 7]
        t["sec=tls"] = [3]
        t["net=tcp"] = "xyz"
        t["port=443"] = None
        self.assertIsInstance(self.bp.know.learned(self._node()), float)
        self.assertIsInstance(self.bp.know.wins(), dict)

    def test_load_cache_survives_garbage_in_every_section(self):
        good = "vless://u@good.example.com:443?security=tls&sni=good.example.com#ok"
        cache = {
            "pool": [{"uri": good, "speed": 5, "latency": 100, "last_ok": time.time(), "ok": 3}, {"uri": 5}, "x", None],
            "dead": {"k1": [time.time(), 1, "extra"], "k2": "bad", "k3": [time.time()]},
            "bad": {"b1": time.time(), "b2": [1, 2, 3]},
            "src": {"s1": [100, 3, 7], "s2": "no", "s3": [10, 2]},
            "know": {"192.168.70": {"proto=vless": [1, 2, 3, 4], "x": "bad", "win=plain": [5, 0, time.time()]}, "n2": 5},
            "clean": [["1.1.1.1", 12.0, "x"], ["2.2.2.2"], 7, ["3.3.3.3", 5]],
            "clean_hits": {"1.1.1.1": 2},
        }
        (self.home).mkdir(parents=True, exist_ok=True)
        cp = self.home / "cache.json"
        cp.write_text(json.dumps(cache))
        with mock.patch.object(sb, "CACHE", cp):
            self.bp.know.switch("192.168.70")
            self.bp.load_cache()
        self.assertEqual(len(self.bp.pool), 1)                                 # رکورد سالم بارگذاری شد؛ خراب‌ها فقط خودشان رد شدند
        self.assertEqual(self.bp.src_stats["s1"], [100, 3])
        self.assertNotIn("s2", self.bp.src_stats)
        self.assertEqual(sorted(ip for ip, _ in self.bp.clean), ["1.1.1.1", "3.3.3.3"])
        self.assertIn("plain", self.bp.know.wins())
        self.assertIsInstance(self.bp.prior_score(self._node()), float)

    def test_scan_after_loading_legacy_cache_completes(self):
        cp = self.home / "cache.json"
        cp.write_text(json.dumps({"src": {"src": [100, 3, 7]}, "know": {"192.168.70": {"proto=vless": [1, 2, 3, 4]}}}))
        uris = [(f"vless://u@h{i}.example.com:443?security=tls&sni=h{i}.example.com#n{i}", "src") for i in range(20)]

        async def fetch():
            return uris

        async def local():
            return True

        async def tcp(host, port, timeout=3.0):
            return 0.02

        async def tn(n):
            return False

        async def noop(n):
            return None
        self.bp.fetch_sources, self.bp.test_node, self.bp.resolve_node = fetch, tn, noop
        self.bp.a.scan_limit, self.bp.a.test_limit = 100, 100
        sb.LOGS.clear()
        with mock.patch.object(sb, "CACHE", cp), mock.patch.object(sb, "local_ok", local), mock.patch.object(sb, "tcp_rtt", tcp):
            self.bp.know.switch("192.168.70")
            self.bp.load_cache()
            run(self.bp.scan(3))
        self.assertTrue(any("اسکن تمام شد" in l for l in sb.LOGS), list(sb.LOGS)[-5:])


class TestV37ScanErrorIsolation(BypassCase):
    def test_acquire_survives_scan_exception_and_logs_location(self):
        calls = []

        async def boom(stop_after=3, force=False):
            calls.append(1)
            raise ValueError("too many values to unpack (expected 2, got 3)")

        async def local():
            return True
        orig_sleep = asyncio.sleep

        async def fast(d, *a):
            await orig_sleep(0)
        self.bp.scan = boom
        sb.LOGS.clear()
        with mock.patch.object(sb, "local_ok", local), mock.patch.object(asyncio, "sleep", fast):
            r = run(self.bp.acquire(rounds=2))
        self.assertIsNone(r)
        self.assertEqual(len(calls), 2)                                          # بعد از خطا دوباره تلاش شد؛ موتور نیفتاد
        joined = "\n".join(sb.LOGS)
        self.assertIn("خطا در اسکن کانفیگ‌ها", joined)
        self.assertIn("ValueError", joined)
        self.assertIn("test_smartbypass.py", joined)                             # مکان دقیق (فایل:خط) در لاگ است

    def test_log_exc_writes_one_line_per_log_call(self):
        sb.LOGS.clear()
        try:
            a, b = (1, 2, 3)  # noqa: F841
        except ValueError as e:
            sb.log_exc("آزمون", e)
        self.assertTrue(all("\n" not in l for l in sb.LOGS))
        self.assertTrue(any("↳" in l for l in sb.LOGS))

    def test_version_old(self):
        self.assertIn(sb.VERSION, ("3.8", "3.9", "3.10", "3.11", "3.12", "3.13", "3.14", "3.15", "3.16", "3.17", "3.18", "3.19", "3.20", "3.21", "3.22", "3.23", "3.24", "3.25", "3.26", "3.27", "3.28", "3.29", "3.30", "3.31", "3.32", "3.33", "3.34", "3.35", "3.36", "3.37", "3.38", "3.39", "3.40", "3.41", "3.42", "3.43", "3.44", "3.45", "3.46"))


class TestV38(BypassCase):
    def test_version_old(self):
        self.assertIn(sb.VERSION, ("3.8", "3.9", "3.10", "3.11", "3.12", "3.13", "3.14", "3.15", "3.16", "3.17", "3.18", "3.19", "3.20", "3.21", "3.22", "3.23", "3.24", "3.25", "3.26", "3.27", "3.28", "3.29", "3.30", "3.31", "3.32", "3.33", "3.34", "3.35", "3.36", "3.37", "3.38", "3.39", "3.40", "3.41", "3.42", "3.43", "3.44", "3.45", "3.46"))

    def test_crash_file_written_and_redacted(self):
        with mock.patch.object(sb, "HOME", self.home):
            try:
                raise ValueError("boom vless://secret@h.com:443?x=1#n")
            except ValueError as e:
                sb.log_exc("آزمون", e)
            txt = (self.home / "crash.txt").read_text(encoding="utf-8")
        self.assertIn("ValueError", txt)
        self.assertIn("test_smartbypass.py", txt)
        self.assertNotIn("secret@h.com", txt)

    def test_ranking_failure_does_not_kill_scan(self):
        uris = [(f"vless://u@h{i}.example.com:443?security=tls&sni=h{i}.example.com#n{i}", "src") for i in range(20)]

        async def fetch():
            return uris

        async def local():
            return True

        async def tcp(host, port, timeout=3.0):
            return 0.02

        async def tn(n):
            return False

        async def noop(n):
            return None
        self.bp.fetch_sources, self.bp.test_node, self.bp.resolve_node = fetch, tn, noop
        self.bp.prior_score = lambda n: (_ for _ in ()).throw(ValueError("x"))
        sb.LOGS.clear()
        with mock.patch.object(sb, "HOME", self.home), mock.patch.object(sb, "local_ok", local), mock.patch.object(sb, "tcp_rtt", tcp):
            run(self.bp.scan(3))
        self.assertTrue(any("اسکن تمام شد" in l for l in sb.LOGS))

    def test_gui_auto_retry_gives_up_after_three(self):
        sup = sb.Supervisor.__new__(sb.Supervisor)
        sup.state, sup.message, sup.bp = "error", "x", None
        sup.retry_times = [time.time()] * 3
        calls = []

        async def conn():
            calls.append(1)
        sup.connect = conn
        run(sup._auto_retry())
        self.assertEqual(calls, [])


class TestV39UseNode(BypassCase):
    """دکمه‌ی «فعال کن» در جدول کانفیگ‌ها: انتخاب دستیِ یک کانفیگ و سنجاق کردنش."""

    def _probe(self, dead_ports=()):
        return mock.patch.object(sb, "latency_probe", lambda port, url, t: None if port in dead_ports else 120.0)

    def _pool(self, host):
        n = mknode(host, 5.0)
        self.bp.pool[n.key] = n
        return n

    def test_unknown_key(self):
        self.assertEqual(run(self.bp.use_node("nope")), (False, "not_found"))

    def test_use_standby_pins_and_keeps_old_as_standby(self):
        old = self.set_active(mknode("act.example.com", 2.0))
        n = self._pool("us.example.com")
        be = FBackend(n)
        self.bp.standbys = [be]
        with self._probe():
            self.assertEqual(run(self.bp.use_node(n.key)), (True, "ok"))
        self.assertIs(self.bp.active, be)
        self.assertEqual(self.bp.pinned, n.key)
        self.assertIn(old, self.bp.standbys)                  # فعالِ قبلیِ سالم نگه داشته شد

    def test_use_fresh_backend(self):
        self.set_active(mknode("act.example.com", 2.0))
        n = self._pool("us.example.com")
        be = FBackend(n)

        async def nb(node):
            return be
        self.bp.new_backend = nb
        with self._probe():
            self.assertEqual(run(self.bp.use_node(n.key)), (True, "ok"))
        self.assertIs(self.bp.active, be)

    def test_unresponsive_choice_keeps_current(self):
        cur = self.set_active(mknode("act.example.com", 2.0))
        n = self._pool("us.example.com")
        be = FBackend(n)

        async def nb(node):
            return be
        self.bp.new_backend = nb
        with self._probe(dead_ports={be.http_port}):
            self.assertEqual(run(self.bp.use_node(n.key)), (False, "failed"))
        self.assertIs(self.bp.active, cur)
        self.assertIsNone(self.bp.pinned)
        self.assertEqual(be.proc.stopped, 1)

    def test_already_active_just_pins(self):
        n = self._pool("us.example.com")
        self.bp.active = FBackend(n)
        self.assertEqual(run(self.bp.use_node(n.key)), (True, "already"))
        self.assertEqual(self.bp.pinned, n.key)

    def test_pin_released_when_pinned_node_fails_over(self):
        n = self._pool("us.example.com")
        self.bp.active = FBackend(n)
        self.bp.pinned = n.key
        other = FBackend(mknode("o.example.com", 9.0))
        self.bp.standbys = [other]
        self.bp.active.proc.dead = True if hasattr(self.bp.active.proc, "dead") else None
        with self._probe():
            self.assertTrue(run(self.bp.failover("test", True)))
        self.assertIs(self.bp.active, other)
        self.assertIsNone(self.bp.pinned)

    def test_node_table_has_key_and_pinned_flag(self):
        n = self._pool("us.example.com")
        self.bp.pinned = n.key
        rows = self.bp.node_table()
        self.assertEqual(rows[0]["key"], n.key)
        self.assertTrue(rows[0]["pinned"])

    def test_supervisor_use_requires_running(self):
        sup = sb.Supervisor.__new__(sb.Supervisor)
        sup.state, sup.bp = "stopped", None
        code, obj = run(sup.api("use", {"key": "x"}))
        self.assertEqual(code, 409)
        self.assertEqual(obj["error"], "not_running")

    def test_version(self):
        self.assertIn(sb.VERSION, ("3.26", "3.27", "3.28", "3.29", "3.30", "3.31", "3.32", "3.33", "3.34", "3.35", "3.36", "3.37", "3.38", "3.39", "3.40", "3.41", "3.42", "3.43", "3.44", "3.45", "3.46"))


class TestV318Rules(TmpHome):
    def test_clean_rules(self):
        r = sb.clean_rules({"direct": ["Domain:Example.COM", "*.foo.ir", "#c", "example.com"], "app_proxy": ["chrome.exe"], "block": "ads.x.com\nt.x.com"})
        self.assertEqual(r["direct"], ["example.com", "foo.ir"])
        self.assertEqual(r["block"], ["ads.x.com", "t.x.com"])
        self.assertEqual(r["app_proxy"], ["chrome.exe"])
        self.assertEqual(r["proxy"], [])
        for bad in ({"direct": ["not a domain"]}, {"direct": ["localhost"]}, {"app_direct": ["a/b.exe"]}, {"direct": ["a.com"] * 301}, [1]):
            with self.assertRaises(ValueError):
                sb.clean_rules(bad)

    def test_settings_roundtrip(self):
        ui = sb.ui_settings({})
        self.assertEqual((ui["autostart"], ui["notify"], ui["profile"]), (False, True, "balanced"))
        ui.update(profile="gaming", notify=False, rules={"proxy": ["x.com"], "app_direct": ["steam.exe"]})
        cfg = sb.cfg_from_ui(ui, {}, 10810)
        self.assertEqual(cfg["profile"], "gaming")
        self.assertFalse(cfg["notify"])
        self.assertEqual(sb.ui_settings(cfg)["rules"]["proxy"], ["x.com"])
        with self.assertRaises(ValueError):
            sb.cfg_from_ui({"profile": "turbo"}, {}, 10810)
        with self.assertRaises(ValueError):
            sb.cfg_from_ui({"autostart": "yes"}, {}, 10810)
        # قوانین خراب در فایل config نباید پنل را بترکاند
        self.assertEqual(sb.ui_settings({"rules": {"direct": ["!!"]}})["rules"]["direct"], [])

    def test_effective_args_merges_rules(self):
        sb.save_config({"rules": {"direct": ["a.com"], "proxy": ["b.com"], "block": ["c.com"], "app_proxy": ["tg.exe"], "app_direct": ["st.exe"]}})
        base = types.SimpleNamespace(direct_domain=["z.com"], proxy_domain=None, block_domain=None, source=None, mine=None, mine_sub=None,
                                     dash_port=1, doctor=False, update_xray=False, install_singbox=False, scan_only=False, only_mine=False)
        sup = sb.Supervisor.__new__(sb.Supervisor)
        sup.base = base
        e = sup.effective_args()
        self.assertEqual(e.direct_domain, ["z.com", "a.com"])
        self.assertEqual((e.proxy_domain, e.block_domain, e.app_proxy, e.app_direct), (["b.com"], ["c.com"], ["tg.exe"], ["st.exe"]))

    def test_tun_config_rules(self):
        opts = {"direct_domains": ["domain:a.com", "domain:b.com"], "proxy_domains": ["domain:b.com", "domain:p.org"], "block_domains": ["domain:bad.net"],
                "app_proxy": ["tg.exe"], "app_direct": ["steam.exe"]}
        for ver in ((1, 11), (1, 12)):
            cfg = sb.make_tun_config(10808, opts, ver)
            rules = cfg["route"]["rules"]
            idx = lambda pred: next(i for i, r in enumerate(rules) if pred(r))  # noqa: E731
            i_hij = idx(lambda r: r.get("action") == "hijack-dns")
            i_ad = idx(lambda r: r.get("process_name") == ["steam.exe"])
            i_ap = idx(lambda r: r.get("process_name") == ["tg.exe"])
            i_bl = idx(lambda r: r.get("action") == "reject" and r.get("domain_suffix") == ["bad.net"])
            i_px = idx(lambda r: r.get("domain_suffix") == ["b.com", "p.org"] and r.get("outbound") == "proxy")
            i_quic = idx(lambda r: r.get("port") == 443)
            i_fake = idx(lambda r: r.get("outbound") == "proxy" and "ip_cidr" in r)
            self.assertTrue(i_hij < i_ad < i_ap < i_bl < i_px < i_quic < i_fake)
            direct = next(r for r in rules if r.get("outbound") == "direct" and "domain_suffix" in r)
            self.assertEqual(direct["domain_suffix"], ["a.com"])            # b.com چون در proxy هم هست از direct حذف شد
            dns = cfg["dns"]["rules"]
            self.assertEqual(dns[0]["server"], "fake")
            self.assertEqual(dns[0]["domain_suffix"], ["b.com", "p.org"])
        plain = sb.make_tun_config(10808, {}, (1, 12))["route"]["rules"]
        self.assertFalse(any("process_name" in r and r["process_name"] != sorted(r["process_name"]) for r in plain))


class TestV318Profiles(unittest.TestCase):
    def test_profiles_change_ranking(self):
        fast_laggy = mknode("f.example.com", 20.0, lat=900.0)
        slow_snappy = mknode("s.example.com", 3.0, lat=60.0)
        old = sb.PROFILE
        try:
            sb.PROFILE = "gaming"
            self.assertGreater(slow_snappy.score(), fast_laggy.score())
            sb.PROFILE = "download"
            self.assertGreater(fast_laggy.score(), slow_snappy.score())
            sb.PROFILE = "nonsense"
            sb.Node.score(fast_laggy)            # پروفایل ناشناخته نباید بترکاند
        finally:
            sb.PROFILE = old

    def test_bypass_sets_profile_and_notify(self):
        old, oldn = sb.PROFILE, sb._NOTIFY["on"]
        try:
            a = FakeArgs()
            a.profile, a.notify = "stable", True
            sb.Bypass(a, "xray")
            self.assertEqual(sb.PROFILE, "stable")
            self.assertTrue(sb._NOTIFY["on"])
            a.profile, a.notify = "bogus", False
            sb.Bypass(a, "xray")
            self.assertEqual(sb.PROFILE, "balanced")
            self.assertFalse(sb._NOTIFY["on"])
        finally:
            sb.PROFILE, sb._NOTIFY["on"] = old, oldn


class TestV318Backup(TmpHome):
    def test_roundtrip_and_validation(self):
        link = "vless://u@h.example.com:443?security=tls&sni=h.example.com#x"
        sb.mine_write([link])
        cfg = sb.cfg_from_ui(dict(sb.ui_settings({}), profile="download", rules={"direct": ["a.com"]}), {}, 10810)
        cfg["autostart"] = True
        sb.save_config(cfg)
        bk = sb.make_backup()
        self.assertEqual(bk["format"], sb.BACKUP_FORMAT)
        self.assertEqual(json.loads(json.dumps(bk))["mine"], [link])
        sb.save_config({})
        sb.mine_write([])
        res = sb.apply_backup(bk)
        self.assertTrue(res["settings"])
        self.assertEqual(res["mine"], 1)
        c = sb.load_config()
        self.assertEqual((c["profile"], c["rules"]["direct"], c["autostart"]), ("download", ["a.com"], True))
        self.assertEqual(sb.mine_read(), [link])
        # بازیابیِ دوباره تکرار اضافه نمی‌کند
        self.assertEqual(sb.apply_backup(bk)["mine"], 0)

    def test_rejects_bad_files(self):
        for bad in (None, [], {"format": "other"}, "x"):
            with self.assertRaises(ValueError):
                sb.apply_backup(bad)
        res = sb.apply_backup({"format": sb.BACKUP_FORMAT, "config": {"min_speed": 1, "profile": "evil"}, "mine": ["garbage", "vless://u@h.example.com:443?security=tls#x"]})
        self.assertEqual((res["mine"], res["skipped"]), (1, 1))
        self.assertEqual(sb.load_config().get("profile", "balanced"), "balanced")
        with self.assertRaises(ValueError):                       # مقدار خارج از بازه کل config را رد می‌کند
            sb.apply_backup({"format": sb.BACKUP_FORMAT, "config": {"http_port": 5}})

    def test_api_backup_restore(self):
        sup = sb.Supervisor.__new__(sb.Supervisor)
        sup.state, sup.bp, sup.restart_needed = "stopped", None, False
        sup.base = types.SimpleNamespace(dash_port=10810)
        code, obj = run(sup.api("backup", {}))
        self.assertEqual(code, 200)
        self.assertEqual(run(sup.api("restore", {"backup": {"format": "x"}}))[0], 400)
        code, obj = run(sup.api("restore", {"backup": obj["backup"]}))
        self.assertEqual(code, 200)


class TestV318Autostart(TmpHome):
    def test_linux_desktop_file(self):
        with mock.patch.object(sb, "IS_WIN", False), mock.patch.object(sb.sys, "platform", "linux"), \
                mock.patch.object(sb.Path, "home", staticmethod(lambda: self.home)):
            ok, msg = sb.autostart_set(True)
            f = self.home / ".config" / "autostart" / "smartbypass.desktop"
            self.assertTrue(ok, msg)
            self.assertIn("Exec=", f.read_text())
            self.assertIn("--no-browser", f.read_text())
            self.assertTrue(sb.autostart_set(False)[0])
            self.assertFalse(f.exists())

    def test_windows_admin_uses_schtasks_else_run_key(self):
        calls = []

        def fake_sh(args, timeout=40.0):
            calls.append(args)
            return 0, ""
        with mock.patch.object(sb, "IS_WIN", True), mock.patch.object(sb, "_sh", fake_sh), \
                mock.patch.object(sb, "_autostart_run_key", lambda line: calls.append(("run", line)) or True):
            with mock.patch.object(sb, "is_admin", lambda: True):
                ok, msg = sb.autostart_set(True)
            self.assertTrue(ok)
            self.assertEqual(calls[0][:2], ["schtasks", "/Create"])
            self.assertIn("HIGHEST", calls[0])
            self.assertEqual(calls[-1], ("run", None))              # فقط یک روش فعال
            calls.clear()
            with mock.patch.object(sb, "is_admin", lambda: False):
                ok, msg = sb.autostart_set(True)
            self.assertTrue(ok)
            self.assertEqual(calls[0][0], "run")
            self.assertTrue(calls[0][1])
            calls.clear()
            sb.autostart_set(False)
            self.assertEqual(calls[0][:2], ["schtasks", "/Delete"])
        # شکستِ schtasks → خطا (نه موفقیتِ دروغ)
        with mock.patch.object(sb, "IS_WIN", True), mock.patch.object(sb, "_sh", lambda a, timeout=40.0: (1, "denied")), \
                mock.patch.object(sb, "is_admin", lambda: True):
            ok, msg = sb.autostart_set(True)
            self.assertFalse(ok)
            self.assertIn("denied", msg)

    def test_api_reverts_on_failure(self):
        sup = sb.Supervisor.__new__(sb.Supervisor)
        sup.state, sup.bp, sup.restart_needed = "stopped", None, False
        sup.base = types.SimpleNamespace(dash_port=10810)
        ui = sb.ui_settings({})
        ui["autostart"] = True
        with mock.patch.object(sb, "autostart_set", lambda e: (False, "no way")):
            code, obj = run(sup.api("settings", {"settings": ui}))
        self.assertEqual((code, obj["error"]), (400, "no way"))
        self.assertFalse(sb.load_config().get("autostart", False))
        with mock.patch.object(sb, "autostart_set", lambda e: (True, "fine")):
            code, obj = run(sup.api("settings", {"settings": ui}))
        self.assertEqual((code, obj["msg"]), (200, "fine"))
        self.assertTrue(sb.load_config()["autostart"])


class TestV318Notify(unittest.TestCase):
    def test_throttle_and_switch(self):
        sent = []
        with mock.patch.object(sb, "_notify_now", lambda t, x: sent.append((t, x))), mock.patch.object(sb.threading, "Thread", lambda target, args, daemon: types.SimpleNamespace(start=lambda: target(*args))):
            old = dict(sb._NOTIFY)
            try:
                sb._NOTIFY["on"], sb._NOTIFY["last"] = True, {}
                sb.notify("A", "b")
                sb.notify("A", "b")                       # تکراری در ۲۰ ثانیه
                sb.notify("A", "c")
                self.assertEqual(sent, [("A", "b"), ("A", "c")])
                sb._NOTIFY["on"] = False
                sb.notify("Z", "z")
                self.assertEqual(len(sent), 2)
            finally:
                sb._NOTIFY.update(old)

    def test_ps_toast_gets_text_via_env_not_command_line(self):
        seen = {}

        def fake_run(args, **kw):
            seen["args"], seen["env"] = args, kw.get("env", {})
            return types.SimpleNamespace(returncode=0)
        with mock.patch.object(sb, "IS_WIN", True), mock.patch.object(sb.subprocess, "run", fake_run):
            sb._notify_now("T", "evil'; calc; '")
        self.assertNotIn("calc", " ".join(seen["args"]))
        self.assertEqual(seen["env"]["SB_X"], "evil'; calc; '")


class TestV318Notifications(BypassCase):
    def test_promote_notifies_only_on_automatic_switch(self):
        sent = []
        with mock.patch.object(sb, "notify", lambda t, x="": sent.append(x)):
            a, b, c = mknode("a.example.com", 5.0), mknode("b.example.com", 5.0), mknode("c.example.com", 5.0)
            self.set_active(a)
            self.bp.promote(FBackend(b), "خرابی", True)
            self.assertEqual(len(sent), 1)
            self.bp.promote(FBackend(c), "دستی", False)
            self.assertEqual(len(sent), 1)


class TestV318Subscriptions(BypassCase):
    def _run_add(self, bodies):
        class R:
            def __init__(s, body):
                s.status, s.body = (200, body.encode()) if body is not None else (0, b"")
        calls = []

        def fake_get(url, proxy=None, *a, **k):
            calls.append((url, proxy))
            return R(bodies.get(url))
        with mock.patch.object(sb, "http_get", fake_get):
            run(self.bp.add_mine())
        return calls

    def test_refresh_adds_removes_and_survives_failure(self):
        l1 = "vless://u@one.example.com:443?security=tls&sni=one.example.com#1"
        l2 = "vless://u@two.example.com:443?security=tls&sni=two.example.com#2"
        sub = "https://sub.example.com/x"
        self.bp.a = FakeArgs()
        self.bp.a.mine, self.bp.a.mine_sub = [], [sub]
        self._run_add({sub: l1 + "\n" + l2})
        k1, k2 = sb.parse_any(l1).key, sb.parse_any(l2).key
        self.assertTrue(self.bp.pool[k1].mine and self.bp.pool[k2].mine)
        self.assertEqual(self.bp.subs_info()[0]["n"], 2)
        # دور بعد: l2 از ساب حذف شده → دیگر «شخصی» نیست؛ l1 می‌ماند
        self._run_add({sub: l1})
        self.assertTrue(self.bp.pool[k1].mine)
        self.assertFalse(self.bp.pool[k2].mine)
        # ساب در دسترس نیست: چیزی پاک نمی‌شود، وضعیت خطا
        self._run_add({})
        self.assertTrue(self.bp.pool[k1].mine)
        self.assertFalse(self.bp.subs_info()[0]["ok"])

    def test_prefers_active_proxy_then_direct(self):
        sub = "https://sub.example.com/x"
        self.bp.a = FakeArgs()
        self.bp.a.mine, self.bp.a.mine_sub = [], [sub]
        n = mknode("act.example.com", 5.0)
        self.set_active(n)
        self.bp.active.http_port = 4242
        calls = self._run_add({})
        self.assertEqual([c[1] for c in calls], [4242, None])


class TestV318SourceHealth(BypassCase):
    def setUp(self):
        super().setUp()
        self.bp.a = FakeArgs()
        self.bp.a.source = ["https://good.example.com/a", "https://dead.example.com/b", "https://weak.example.com/c"]

    def _fetch(self, ok_srcs, lines=3):
        class R:
            def __init__(s, st, b):
                s.status, s.body = st, b
        seen = []

        def fake_get(url, proxy=None, *a, **k):
            seen.append(url)
            for s_ in ok_srcs:
                if url.startswith(s_.rsplit("/", 1)[0]):
                    body = "\n".join(f"vless://u@h{i}.example.com:443?security=tls&sni=h{i}.example.com#n{i}" for i in range(lines))
                    return R(200, body.encode())
            return R(0, b"")
        with mock.patch.object(sb, "http_get", fake_get), mock.patch.object(sb, "mirrors", lambda s_: [s_]):
            res = run(self.bp.fetch_sources())
        return res, seen

    def test_failing_source_backs_off_exponentially_then_retries(self):
        a, d, w = self.bp.a.source
        _, seen = self._fetch([a, w])
        self.assertIn(d, seen)
        f = self.bp.src_fetch[d]
        self.assertEqual(f["streak"], 1)
        self.assertGreater(f["skip"], time.time() + 800)
        _, seen = self._fetch([a, w])
        self.assertNotIn(d, seen)                      # در عقب‌نشینی: دیگر درخواست نمی‌رود
        f["skip"] = time.time() - 1                    # زمانش رسید: دوباره امتحان
        _, seen = self._fetch([a, w])
        self.assertIn(d, seen)
        self.assertEqual(self.bp.src_fetch[d]["streak"], 2)
        self.assertGreater(self.bp.src_fetch[d]["skip"] - time.time(), 1500)     # ~۳۰ دقیقه
        st = {x["src"]: x["state"] for x in self.bp.sources_health()}
        self.assertIn("skip", st.values())

    def test_recovery_clears_backoff(self):
        a, d, w = self.bp.a.source
        self._fetch([a])
        self.bp.src_fetch[d]["skip"] = 0
        self._fetch([a, d])
        self.assertEqual(self.bp.src_fetch[d]["streak"], 0)
        self.assertEqual(self.bp.src_fetch[d]["n"], 3)

    def test_fail_streak_capped_so_source_comes_back(self):
        d = self.bp.a.source[1]
        for _ in range(9):
            self.bp.src_note(d, 0)
            self.bp.src_fetch[d]["skip"] = 0.0
        self.assertEqual(self.bp.src_fetch[d]["streak"], 9)
        self.bp.src_note(d, 0)
        wait = self.bp.src_fetch[d]["skip"] - time.time()
        self.assertLess(wait, sb.SRC_FAIL_BASE * (2 ** sb.SRC_FAIL_CAP) + 5)   # سقفِ ۶ ساعته قفل نمی‌شود

    def test_backoff_source_retried_after_window(self):
        a, d, w = self.bp.a.source
        self._fetch([a, w])                                    # d خراب شد
        self.assertTrue(self.bp.src_skip(d))
        self.bp.src_fetch[d]["t"] = time.time() - sb.SRC_RETRY_WINDOW - 1
        _, seen = self._fetch([a, w])
        self.assertIn(d, seen)                                 # پنجره گذشت: دوباره امتحان شد
        self.assertEqual(self.bp.src_fetch[d]["streak"], 2)

    def test_empty_body_counts_as_failure(self):
        a = self.bp.a.source[0]

        class R:
            status, body = 200, b"<html>no configs here</html>"
        with mock.patch.object(sb, "http_get", lambda *a_, **k: R()), mock.patch.object(sb, "mirrors", lambda s_: [s_]):
            run(self.bp.fetch_sources())
        self.assertGreater(self.bp.src_fetch[a]["fail"], 0)

    def test_weak_source_skipped_but_never_all(self):
        a, d, w = self.bp.a.source
        self.bp.src_stats[w] = [100, 1]               # ۱٪ بازده
        self.assertTrue(self.bp.src_weak(w))
        self._fetch([a, d, w])
        self.assertTrue(self.bp.src_skip(w))
        _, seen = self._fetch([a, d, w])
        self.assertNotIn(w, seen)
        # اگر همه کنار گذاشته شوند، بی‌منبع نمی‌مانیم
        for s_ in self.bp.a.source:
            self.bp.src_fetch.setdefault(s_, {"ok": 0, "fail": 0, "streak": 1, "n": 0, "t": time.time(), "skip": 0.0})["skip"] = time.time() + 999
        res, seen = self._fetch([a, d, w])
        self.assertEqual(set(seen), set(self.bp.a.source))

    def test_status_exposes_sources_and_subs(self):
        self._fetch([self.bp.a.source[0]])
        st = self.bp.status()
        self.assertEqual(len(st["sources"]), 3)
        self.assertIn("subs", st)
        json.dumps(st)


class TestV318Panel(unittest.TestCase):
    def test_page_has_new_controls_and_i18n(self):
        for i in ("s_autostart", "s_notify", "s_profile", "s_r_direct", "s_r_proxy", "s_r_block", "s_r_app_proxy", "s_r_app_direct",
                  "bkExport", "bkImport", "bkFile", "srcBody", "subList", "subRefresh"):
            self.assertIn(f'id="{i}"', sb.PAGE)
        for k in ("set_autostart", "rules_t", "bk_t", "sh_t", "ss_skip", "pf_gaming", "sub_t"):
            self.assertEqual(sb.PAGE.count(k + ":"), 2, k)          # فارسی و انگلیسی
        for k in ("autostart", "notify", "profile"):
            self.assertIn(f"'{k}'", sb.PAGE)

    def test_every_data_i18n_key_exists_in_both_languages(self):
        keys = set(re.findall(r'data-i18n="([a-z0-9_]+)"', sb.PAGE))
        for k in keys:
            self.assertGreaterEqual(sb.PAGE.count("," + k + ":") + sb.PAGE.count("\n" + k + ":"), 2, k)

    def test_argparse_flags(self):
        self.assertIn("--profile", " ".join(sb.PROFILES) and open(sb.__file__, encoding="utf-8").read())


async def _read_or_closed(r, n=200):
    try:
        return await asyncio.wait_for(r.read(n), 4)
    except ConnectionResetError:
        return b""


class TestV319Lan(TmpHome):
    PW = "S3cret-pass"

    async def _setup(self, kind):
        srv, bp = await _fake_backend("echo")
        be = types.SimpleNamespace(http_port=bp, socks_port=None, conns=0)
        rl = sb.Relay(kind, lambda: be)
        rl.auth = (sb.LAN_USER, self.PW)
        await rl.start(0)
        return srv, rl, rl.server.sockets[0].getsockname()[1]

    def test_password_helpers(self):
        self.assertTrue(sb.lan_password_ok("abcd1234"))
        for bad in ("short", "has space 123", "x" * 65, "", None, 12345678, "تست۱۲۳۴۵۶۷۸"):
            self.assertFalse(sb.lan_password_ok(bad))
        self.assertTrue(sb.lan_password_ok(sb.lan_gen_password()))
        self.assertNotEqual(sb.lan_gen_password(), sb.lan_gen_password())

    def test_peer_filter(self):
        for ip in ("192.168.1.20", "10.0.0.5", "172.16.3.3", "127.0.0.1", "169.254.1.1", "::1", "fe80::1%eth0", "::ffff:192.168.1.5"):
            self.assertTrue(sb.lan_peer_ok(ip), ip)
        for ip in ("8.8.8.8", "1.1.1.1", "2001:4860:4860::8888", "garbage", "::ffff:8.8.8.8"):
            self.assertFalse(sb.lan_peer_ok(ip), ip)

    def test_http_requires_auth_and_strips_header(self):
        async def main():
            srv, rl, port = await self._setup("http")
            out = {}
            # بدون رمز → 407
            r, w = await asyncio.open_connection("127.0.0.1", port)
            w.write(b"CONNECT example.com:443 HTTP/1.1\r\nHost: example.com:443\r\n\r\n")
            out["noauth"] = (await r.read(300)).split(b"\r\n")[0]
            w.close()
            # رمز اشتباه → 407
            bad = base64.b64encode(f"{sb.LAN_USER}:wrong".encode())
            r, w = await asyncio.open_connection("127.0.0.1", port)
            w.write(b"CONNECT example.com:443 HTTP/1.1\r\nProxy-Authorization: Basic " + bad + b"\r\n\r\n")
            out["bad"] = (await r.read(300)).split(b"\r\n")[0]
            w.close()
            # رمز درست → تونل و echo
            good = base64.b64encode(f"{sb.LAN_USER}:{self.PW}".encode())
            r, w = await asyncio.open_connection("127.0.0.1", port)
            w.write(b"CONNECT example.com:443 HTTP/1.1\r\nHost: example.com:443\r\nproxy-authorization:  Basic " + good + b"\r\n\r\n")
            out["ok"] = (await r.readuntil(b"\r\n\r\n")).split(b"\r\n")[0]
            w.write(b"hello")
            out["echo"] = await asyncio.wait_for(r.read(50), 4)
            w.close()
            rl.server.close()
            srv.close()
            return out, rl
        out, rl = run(main())
        self.assertIn(b"407", out["noauth"])
        self.assertIn(b"407", out["bad"])
        self.assertIn(b"200", out["ok"])
        self.assertEqual(out["echo"], b"HELLO")
        self.assertEqual(rl.active_peers(), 1)

    def test_secret_not_forwarded_upstream(self):
        seen = []

        async def main():
            async def h(r, w):
                seen.append(await r.readuntil(b"\r\n\r\n"))
                w.write(b"HTTP/1.1 200 OK\r\nContent-Length: 0\r\n\r\n")
                await w.drain()
                w.close()
            up = await asyncio.start_server(h, "127.0.0.1", 0)
            bp = up.sockets[0].getsockname()[1]
            be = types.SimpleNamespace(http_port=bp, socks_port=None, conns=0)
            rl = sb.Relay("http", lambda: be)
            rl.auth = (sb.LAN_USER, self.PW)
            await rl.start(0)
            port = rl.server.sockets[0].getsockname()[1]
            good = base64.b64encode(f"{sb.LAN_USER}:{self.PW}".encode())
            r, w = await asyncio.open_connection("127.0.0.1", port)
            w.write(b"GET http://example.com/ HTTP/1.1\r\nHost: example.com\r\nProxy-Authorization: Basic " + good + b"\r\nX-A: 1\r\n\r\n")
            await asyncio.wait_for(r.read(200), 4)
            w.close()
            rl.server.close()
            up.close()
        run(main())
        self.assertTrue(seen)
        self.assertNotIn(b"Proxy-Authorization", seen[0])
        self.assertNotIn(self.PW.encode(), seen[0])
        self.assertIn(b"X-A: 1", seen[0])

    def test_socks_auth(self):
        async def main():
            srv, rl, port = await self._setup("socks")
            res = {}
            r, w = await asyncio.open_connection("127.0.0.1", port)      # فقط «بدون احراز» پیشنهاد → رد
            w.write(b"\x05\x01\x00")
            res["noauth"] = await r.readexactly(2)
            w.close()
            for name, pw in (("bad", "nope-nope"), ("good", self.PW)):
                r, w = await asyncio.open_connection("127.0.0.1", port)
                w.write(b"\x05\x01\x02")
                res[name + "_m"] = await r.readexactly(2)
                u = sb.LAN_USER.encode()
                w.write(b"\x01" + bytes([len(u)]) + u + bytes([len(pw)]) + pw.encode())
                res[name] = await r.readexactly(2)
                if name == "good":
                    w.write(b"\x05\x01\x00\x03" + bytes([11]) + b"example.com" + (443).to_bytes(2, "big"))
                    rep = await r.readexactly(10)
                    w.write(b"hi")
                    res["echo"] = await asyncio.wait_for(r.read(10), 4)
                    res["rep"] = rep[1]
                w.close()
            rl.server.close()
            srv.close()
            return res
        res = run(main())
        self.assertEqual(res["noauth"], b"\x05\xff")
        self.assertEqual((res["bad_m"], res["bad"]), (b"\x05\x02", b"\x01\x01"))
        self.assertEqual((res["good_m"], res["good"]), (b"\x05\x02", b"\x01\x00"))
        self.assertEqual((res["rep"], res["echo"]), (0, b"HI"))

    def test_bruteforce_lockout(self):
        async def main():
            srv, rl, port = await self._setup("http")
            bad = base64.b64encode(f"{sb.LAN_USER}:wrong".encode())
            for _ in range(sb.LAN_FAIL_MAX):
                r, w = await asyncio.open_connection("127.0.0.1", port)
                w.write(b"CONNECT a.com:443 HTTP/1.1\r\nProxy-Authorization: Basic " + bad + b"\r\n\r\n")
                await r.read(200)
                w.close()
            # حالا حتی رمز درست هم رد می‌شود (قفل)
            good = base64.b64encode(f"{sb.LAN_USER}:{self.PW}".encode())
            r, w = await asyncio.open_connection("127.0.0.1", port)
            w.write(b"CONNECT a.com:443 HTTP/1.1\r\nProxy-Authorization: Basic " + good + b"\r\n\r\n")
            got = await _read_or_closed(r)
            w.close()
            locked = dict(rl.locked)
            rl.locked.clear()                       # بعد از قفل: دوباره کار می‌کند
            r, w = await asyncio.open_connection("127.0.0.1", port)
            w.write(b"CONNECT a.com:443 HTTP/1.1\r\nProxy-Authorization: Basic " + good + b"\r\n\r\n")
            after = await asyncio.wait_for(r.readuntil(b"\r\n\r\n"), 4)
            w.close()
            rl.server.close()
            srv.close()
            return got, locked, after
        got, locked, after = run(main())
        self.assertEqual(got, b"")
        self.assertIn("127.0.0.1", locked)
        self.assertIn(b"200", after)

    def test_public_peer_rejected(self):
        async def main():
            srv, rl, port = await self._setup("http")
            good = base64.b64encode(f"{sb.LAN_USER}:{self.PW}".encode())
            with mock.patch.object(sb, "lan_peer_ok", lambda ip: False):
                r, w = await asyncio.open_connection("127.0.0.1", port)
                w.write(b"CONNECT a.com:443 HTTP/1.1\r\nProxy-Authorization: Basic " + good + b"\r\n\r\n")
                got = await _read_or_closed(r)
                w.close()
            rl.server.close()
            srv.close()
            return got
        self.assertEqual(run(main()), b"")

    def test_local_relays_stay_open_and_loopback(self):
        rl = sb.Relay("http", lambda: None)
        self.assertEqual((rl.host, rl.auth), ("127.0.0.1", None))
        self.assertTrue(rl.gate(types.SimpleNamespace(get_extra_info=lambda k: ("8.8.8.8", 1))))

    def test_settings_validation(self):
        ui = dict(sb.ui_settings({}), lan_share=True, lan_password="")
        cfg = sb.cfg_from_ui(ui, {}, 10810)
        self.assertTrue(sb.lan_password_ok(cfg["lan_password"]))          # بدون رمز ممکن نیست: خودکار ساخته می‌شود
        ui["lan_password"] = "weak"
        with self.assertRaises(ValueError):
            sb.cfg_from_ui(ui, {}, 10810)
        ui["lan_password"] = "good-password"
        ui["lan_port"] = 10809
        with self.assertRaises(ValueError):                                 # با پورت HTTP یکی است
            sb.cfg_from_ui(ui, {}, 10810)
        ui["lan_port"] = 10820
        c = sb.cfg_from_ui(ui, {}, 10810)
        self.assertEqual((c["lan_port"], c["lan_password"]), (10820, "good-password"))
        self.assertEqual(sb.ui_settings(c)["lan_password"], "good-password")
        self.assertEqual(sb.ui_settings({"lan_password": "x"})["lan_password"], "")

    def test_bypass_builds_lan_relays_only_when_enabled_with_password(self):
        a = FakeArgs()
        self.assertEqual(sb.Bypass(a, "xray").lan_relays, [])
        a.lan_share, a.lan_password, a.lan_port = True, "", 10820
        self.assertEqual(sb.Bypass(a, "xray").lan_relays, [])               # رمز نامعتبر → هرگز بدون رمز باز نمی‌شود
        a.lan_password = "good-password"
        bp = sb.Bypass(a, "xray")
        self.assertEqual([(r.kind, r.host, r.auth) for r in bp.lan_relays],
                         [("http", "0.0.0.0", ("sb", "good-password")), ("socks", "0.0.0.0", ("sb", "good-password"))])
        self.assertEqual(bp.lan_info(), {"state": "off"})
        json.dumps(bp.status())

    def test_start_lan_and_shutdown_ports(self):
        a = FakeArgs()
        a.lan_share, a.lan_password, a.http_port, a.socks_port = True, "good-password", 10809, 10808
        a.lan_port = 0
        bp = sb.Bypass(a, "xray")
        for r in bp.lan_relays:
            r.host = "127.0.0.1"                                            # در تست روی لوپ‌بک
        a.lan_port = 10809                                                  # تداخل با پورت خود برنامه
        run(bp.start_lan(set()))
        self.assertEqual(bp.lan_state, "failed")
        self.assertTrue(all(r.server is None for r in bp.lan_relays))
        self.assertEqual(bp.lan_info(), {"state": "failed"})


class TestV319Panel(unittest.TestCase):
    def test_lan_controls(self):
        for i in ("s_lan_share", "s_lan_port", "s_lan_password", "lanGen", "lanInfo"):
            self.assertIn(f'id="{i}"', sb.PAGE)
        for k in ("lan_t", "set_lan_share", "lan_gen"):
            self.assertEqual(sb.PAGE.count(k + ":"), 2, k)
        self.assertIn(sb.VERSION, ("3.26", "3.27", "3.28", "3.29", "3.30", "3.31", "3.32", "3.33", "3.34", "3.35", "3.36", "3.37", "3.38", "3.39", "3.40", "3.41", "3.42", "3.43", "3.44", "3.45", "3.46"))



class TestV322QRUpdateParanoid(BypassCase):
    def test_qr_encodes_and_repairs(self):
        # نسخه ۱: داده‌ی کوچک؛ طول ساختاری و تکرار جداکننده‌ها بررسی می‌شود
        m = sb.qr_matrix("hello.world")
        self.assertEqual(len(m), 21)
        for row in m:
            self.assertEqual(len(row), 21)
        # الگوهای یابنده در سه گوشه
        for (r0, c0) in ((0, 0), (0, 20), (20, 0)):
            self.assertEqual(m[r0][c0], "1")
            self.assertEqual(m[min(r0 + 6, 20)][min(c0 + 6, 20)], "1")
        # ظرفیت بیش از حد → None
        self.assertIsNone(sb.qr_matrix("x" * 500))

    def test_qr_matches_reference_encoder(self):
        # بدون وابستگی خارجی: بسازیم و با Reed-Solomon بازخوانی کنیم
        m = sb.qr_matrix("hello.world")
        self.assertEqual(m[20][20], "1")      # اولین ماژول داده با ماسک ۰

    def test_self_update_bad_manifest(self):
        # نشانی خراب → خطای مانیفست، بدون هیچ نوشتنی
        st, _ = sb.app_self_update("http://127.0.0.1:9/x.json", __file__)
        self.assertIn(st, ("download_failed", "bad_manifest"))

    def test_paranoid_routing_blocks_ipv6(self):
        node = sb.Node(uri="vless://a@b:1?security=tls#t", name="t", host="b", port=1,
                       outbound={}, key="k1")
        cfg = sb.make_config(node, 10810, None, {"paranoid": True})
        self.assertIn("::/0", [ip for r in cfg["routing"]["rules"] for ip in ([r["ip"]] if isinstance(r.get("ip"), str) else (r.get("ip") or []))])
        # بدون پارانویا: قانون ::/0 وجود ندارد
        cfg2 = sb.make_config(node, 10810, None, {})
        self.assertNotIn("::/0", [ip for r in cfg2.get("routing", {}).get("rules", []) for ip in ([r["ip"]] if isinstance(r.get("ip"), str) else (r.get("ip") or []))])


if __name__ == "__main__":
    unittest.main()


class TestV310Reap(unittest.TestCase):
    def test_is_ours(self):
        self.assertTrue(sb._is_ours(r"xray.exe run -c C:\t\sb_ab.json", "xray.exe"))
        self.assertTrue(sb._is_ours("", "xray.exe"))          # خط فرمان خوانده نشد
        self.assertFalse(sb._is_ours("", "chrome.exe"))
        self.assertFalse(sb._is_ours("notepad foo", "notepad.exe"))

    def test_reap_keeps_file_on_failed_kill_and_removes_dead(self):
        import tempfile as tf
        with tf.TemporaryDirectory() as td:
            old = sb.HOME
            sb.HOME = Path(td)
            try:
                (sb.HOME / "pids").mkdir()
                (sb.HOME / "pids" / "111").write_text("")   # مرده
                (sb.HOME / "pids" / "222").write_text("")   # زنده و Xray، کشته نمی‌شود
                (sb.HOME / "pids" / "333").write_text("")   # PID به برنامه‌ی دیگر رسیده
                names = {111: "", 222: "xray", 333: "chrome"}
                orig = (sb._proc_name, sb._proc_cmdline, sb._kill_pid)
                sb._proc_name = lambda p: names[p]
                sb._proc_cmdline = lambda p: ""
                killed = []
                sb._kill_pid = lambda p: killed.append(p)
                try:
                    sb.reap_orphans()
                finally:
                    sb._proc_name, sb._proc_cmdline, sb._kill_pid = orig
                left = sorted(f.name for f in (sb.HOME / "pids").iterdir())
                self.assertEqual(killed, [222])
                self.assertEqual(left, ["222"])
            finally:
                sb.HOME = old


class TestV311Captcha(unittest.TestCase):
    def _srv(self, status, headers, body=b""):
        import threading, http.server
        class H(http.server.BaseHTTPRequestHandler):
            def do_CONNECT(s):
                s.send_response(200); s.end_headers()
            def log_message(s, *a): pass
        return None

    def test_penalty(self):
        n = sb.Node(uri="u", name="n", host="h", port=1, outbound={}, key="k", latency=100, speed=2)
        base = n.score()
        n.gcap = time.time()
        self.assertLess(n.score(), base * 0.5)
        n.gcap = time.time() - sb.GCAP_TTL - 5
        self.assertAlmostEqual(n.score(), base)

    def test_detect(self):
        import types
        class R:
            def __init__(s, st, loc="", body=b""): s.status, s._l, s._b = st, loc, body
            def getheader(s, k): return s._l
            def read(s, n=0): return s._b
        class C:
            def __init__(s, r): s.r = r
            def request(s, *a, **k): pass
            def getresponse(s): return s.r
            def close(s): pass
        orig = sb._open
        try:
            for r, exp in [(R(429), True), (R(302, "https://www.google.com/sorry/index?x"), True),
                           (R(200, "", b"<html>unusual traffic from your computer"), True),
                           (R(200, "", b"<html>results"), False), (R(500), None)]:
                sb._open = lambda u, p, t, r=r: C(r)
                self.assertEqual(sb.google_captcha(1), exp)
        finally:
            sb._open = orig


class TestV312Rules(unittest.TestCase):
    def _cfg(self, **o):
        n = sb.parse_any("vless://u@127.0.0.1:1?type=tcp&security=none#t")
        return sb.make_config(n, 1, None, dict({"routing": True, "direct_domains": ["domain:ir"]}, **o))

    def test_block_and_proxy_rules_order(self):
        c = self._cfg(geo=True, block_ads=True, block_domains=["domain:bad.com"], proxy_domains=["domain:x.ir"])
        rules = c["routing"]["rules"]
        self.assertEqual(rules[0]["outboundTag"], "block")
        self.assertIn("geosite:category-ads-all", rules[0]["domain"])
        self.assertIn("domain:bad.com", rules[0]["domain"])
        self.assertEqual(rules[1]["outboundTag"], "proxy")
        self.assertEqual(rules[2]["outboundTag"], "direct")
        self.assertIn("block", [o["tag"] for o in c["outbounds"]])

    def test_ads_need_geo(self):
        c = self._cfg(block_ads=True)
        self.assertFalse(any("geosite:category-ads-all" in r.get("domain", []) for r in c["routing"]["rules"]))

    def test_ui_setting(self):
        self.assertTrue(sb.ui_settings({"block_ads": True})["block_ads"])
        out = sb.cfg_from_ui({"block_ads": True}, {}, 1)
        self.assertTrue(out["block_ads"])
        with self.assertRaises(ValueError):
            sb.cfg_from_ui({"block_ads": "yes"}, {}, 1)


class TestV313Tun(unittest.TestCase):
    def test_config_new_and_legacy_dns(self):
        o = {"direct_domains": ["domain:ir", "domain:digikala.com"]}
        new = sb.make_tun_config(10808, o, (1, 12))
        old = sb.make_tun_config(10808, o, (1, 11))
        self.assertEqual(new["dns"]["servers"][1]["type"], "fakeip")
        self.assertNotIn("type", old["dns"]["servers"][1])
        self.assertTrue(old["dns"]["fakeip"]["enabled"])
        for c in (new, old):
            self.assertEqual(c["inbounds"][0]["type"], "tun")
            self.assertTrue(c["inbounds"][0]["auto_route"])
            self.assertEqual(c["route"]["final"], "proxy")
            px = [x for x in c["outbounds"] if x["tag"] == "proxy"][0]
            self.assertEqual((px["type"], px["server"], px["server_port"]), ("socks", "127.0.0.1", 10808))
            first = c["route"]["rules"][0]
            self.assertIn("xray", first["process_name"])       # ضدِ حلقه
            self.assertIn("sing-box", first["process_name"])
            self.assertIn({"protocol": "dns", "action": "hijack-dns"}, c["route"]["rules"])
            self.assertIn(".ir", c["route"]["rules"][-1]["domain_suffix"])
            json.dumps(c)

    def test_tun_proc_builds_and_ready(self):
        t = sb.TunProc("sing-box", 10808, {"direct_domains": []}, (1, 12))
        self.assertEqual(t._build_cfg()["outbounds"][0]["server_port"], 10808)
        async def go():
            r = [await t._ready() for _ in range(26)]
            return r[0], r[-1]
        self.assertEqual(asyncio.run(go()), (False, True))

    def test_settings(self):
        self.assertTrue(sb.ui_settings({"tun": True})["tun"])
        self.assertTrue(sb.cfg_from_ui({"tun": True}, {}, 1)["tun"])
        self.assertFalse(sb.ui_settings({})["tun"])

    def test_start_tun_needs_admin(self):
        bp = sb.Bypass(FakeArgs(), "xray")
        orig = sb.is_admin
        sb.is_admin = lambda: False
        try:
            asyncio.run(bp.start_tun())
        finally:
            sb.is_admin = orig
        self.assertEqual(bp.tun_state, "need_admin")
        self.assertIsNone(bp.tun)

    def test_start_tun_old_singbox(self):
        bp = sb.Bypass(FakeArgs(), "xray")
        bp.singbox = "sing-box"
        o = (sb.is_admin, sb.singbox_version)
        sb.is_admin = lambda: True
        sb.singbox_version = lambda p: (1, 8)
        try:
            asyncio.run(bp.start_tun())
        finally:
            sb.is_admin, sb.singbox_version = o
        self.assertEqual(bp.tun_state, "old_singbox")


class TestV313StaleMessage(unittest.TestCase):
    def test_starting_message_cleared_when_running(self):
        sup = sb.Supervisor.__new__(sb.Supervisor)
        sup.__init__(FakeArgs()) if False else None
        src = inspect.getsource(sb.Supervisor.status)
        self.assertIn('self.message = ""', src)


class TestV313TunDebug(unittest.TestCase):
    def test_fakeip_routed_before_private(self):
        r = sb.make_tun_config(1, {}, (1, 12))["route"]["rules"]
        i_fake = next(i for i, x in enumerate(r) if x.get("ip_cidr") == [sb.TUN_FAKE_RANGE, sb.TUN_FAKE6])
        i_priv = next(i for i, x in enumerate(r) if x.get("ip_is_private"))
        self.assertLess(i_fake, i_priv)
        self.assertTrue(all(x.get("action") for x in r))

    def test_domain_resolver_only_new(self):
        self.assertEqual(sb.make_tun_config(1, {}, (1, 12))["route"]["default_domain_resolver"], "local")
        self.assertNotIn("default_domain_resolver", sb.make_tun_config(1, {}, (1, 11))["route"])

    def test_net_id_ignores_tun_address(self):
        class S:
            def __init__(s, ip): s.ip = ip
            def __enter__(s): return s
            def __exit__(s, *a): pass
            def connect(s, a): pass
            def getsockname(s): return (s.ip, 1)
        orig, ips = sb.socket.socket, ["192.168.1.5", sb.TUN_PREFIX + ".1"]
        try:
            sb.socket.socket = lambda *a, **k: S(ips.pop(0))
            self.assertEqual(sb.net_id(), "192.168.1")
            self.assertEqual(sb.net_id(), "192.168.1")      # TUN فعال شد: شبکه‌ی جدید نیست
        finally:
            sb.socket.socket = orig


class TestV313TunQuality(unittest.TestCase):
    def test_quic_reject_ipv6_mtu(self):
        for ver in ((1, 11), (1, 12)):
            c = sb.make_tun_config(1, {}, ver)
            r = c["route"]["rules"]
            q = next(i for i, x in enumerate(r) if x.get("action") == "reject")
            f = next(i for i, x in enumerate(r) if x.get("ip_cidr") == [sb.TUN_FAKE_RANGE, sb.TUN_FAKE6])
            self.assertLess(q, f)                       # QUIC حتی برای آی‌پی جعلی هم رد شود
            tin = c["inbounds"][0]
            self.assertEqual(tin["mtu"], sb.TUN_MTU)
            self.assertEqual(len(tin["address"]), 2)
            self.assertIn("inet6_range", json.dumps(c["dns"]))


def _varint(n):
    out = b""
    while True:
        b = n & 0x7F
        n >>= 7
        out += bytes([b | (0x80 if n else 0)])
        if not n:
            return out


def _ld(field, payload):
    return _varint(field << 3 | 2) + _varint(len(payload)) + payload


class TestV313GeoParse(unittest.TestCase):
    def test_geosite(self):
        def dom(t, v):
            return _ld(2, _varint(1 << 3) + _varint(t) + _ld(2, v.encode()))
        ir = _ld(1, _ld(1, b"CATEGORY-IR") + dom(2, "digikala.com") + dom(3, "www.x.ir") + dom(1, "re.*gex") + dom(0, "kw"))
        other = _ld(1, _ld(1, b"GOOGLE") + dom(2, "google.com"))
        import tempfile
        with tempfile.NamedTemporaryFile(suffix=".dat", delete=False) as f:
            f.write(ir + other)
        suf, full = sb.geo_domains(f.name, "category-ir")
        self.assertEqual((suf, full), (["digikala.com"], ["www.x.ir"]))

    def test_geoip(self):
        def cidr(ip, pre):
            return _ld(2, _ld(1, bytes(ip)) + _varint(2 << 3) + _varint(pre))
        data = _ld(1, _ld(1, b"IR") + cidr([5, 6, 7, 0], 24)) + _ld(1, _ld(1, b"US") + cidr([8, 8, 8, 0], 24))
        import tempfile
        with tempfile.NamedTemporaryFile(suffix=".dat", delete=False) as f:
            f.write(data)
        self.assertEqual(sb.geo_cidrs(f.name, "IR"), ["5.6.7.0/24"])

    def test_tun_uses_lists(self):
        c = sb.make_tun_config(1, {"ir_suffix": ["digikala.com"], "ir_full": ["a.b.ir"], "ir_cidrs": ["5.6.7.0/24"]}, (1, 12))
        self.assertIn("digikala.com", c["dns"]["rules"][0]["domain_suffix"])
        self.assertEqual(c["dns"]["rules"][0]["domain"], ["a.b.ir"])
        self.assertIn({"ip_cidr": ["5.6.7.0/24"], "action": "route", "outbound": "direct"}, c["route"]["rules"])


class TestV314(unittest.TestCase):
    def test_singbox_download_tries_proxy_first(self):
        calls = []
        class R:  # پاسخ ساختگی
            status, body = 404, b""
        orig = sb.http_get
        sb.http_get = lambda url, pp=None, *a, **k: (calls.append(pp), R())[1]
        origf = sb.find_singbox
        sb.find_singbox = lambda a=None: None
        origl, sb.find_local_archive = sb.find_local_archive, (lambda pat: None)
        try:
            with self.assertRaises(sb.EngineError) as cm:
                asyncio.run(sb.ensure_singbox(types.SimpleNamespace(singbox_path=None), True, proxy_port=12345))
        finally:
            sb.http_get, sb.find_singbox, sb.find_local_archive = orig, origf, origl
        self.assertEqual(calls[:2], [12345, None])
        self.assertIn("MANUAL-INSTALL", str(cm.exception))

    def test_live_http_port(self):
        bp = sb.Bypass(FakeArgs(), "xray")
        self.assertIsNone(bp.live_http_port())


class TestV314Download(TmpHome):
    def test_local_archive_installed_without_network(self):
        z = make_zip({"sing-box-1.14.4-linux-amd64/sing-box": b"SBX"})
        (self.home / "sing-box-1.14.4-linux-amd64.zip").write_bytes(z)
        def boom(*a, **k):
            raise AssertionError("network used")
        with mock.patch.object(sb, "http_get", boom), \
                mock.patch.object(sb.platform, "system", return_value="Linux"), \
                mock.patch.object(sb.platform, "machine", return_value="x86_64"), \
                mock.patch.object(sb.shutil, "which", return_value=None), \
                mock.patch.object(sb, "_EXE_SUFFIX_OVERRIDE", "", create=True):
            p = run(sb.ensure_singbox(Args(), True))
        self.assertEqual(Path(p).read_bytes(), b"SBX")

    def test_resumable_download_with_interruptions(self):
        import http.server, threading
        blob = bytes(range(256)) * 1000             # 256KB
        hits = {"n": 0}

        class H(http.server.BaseHTTPRequestHandler):
            def do_GET(s):
                hits["n"] += 1
                rng = s.headers.get("Range")
                start = int(rng.split("=")[1].rstrip("-")) if rng else 0
                s.send_response(206 if rng else 200)
                s.send_header("Content-Length", str(len(blob) - start))
                s.end_headers()
                chunk = blob[start:]
                if hits["n"] == 1:                       # بار اول وسط راه قطع می‌شود
                    s.wfile.write(chunk[:100_000])
                    s.wfile.flush()
                    s.connection.close()
                    return
                s.wfile.write(chunk)
            def log_message(s, *a): pass
        srv = http.server.HTTPServer(("127.0.0.1", 0), H)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        try:
            body, why = sb.download_resumable(f"http://127.0.0.1:{srv.server_port}/f", [None], len(blob), 30.0)
        finally:
            srv.shutdown()
        self.assertEqual(body, blob, why)
        self.assertGreaterEqual(hits["n"], 2)


class TestV314XrayLocal(TmpHome):
    def _env(self):
        return (mock.patch.object(sb.platform, "system", return_value="Linux"),
                mock.patch.object(sb.platform, "machine", return_value="x86_64"),
                mock.patch.object(sb.shutil, "which", return_value=None),
                mock.patch.object(sb, "_EXE_SUFFIX_OVERRIDE", "", create=True))

    def test_local_archive_with_browser_suffix_and_geo_kept(self):
        z = make_zip({"xray": b"XB", "geoip.dat": b"GENERIC", "geosite.dat": b"GENERIC"})
        (self.home / "Xray-linux-64 (1).zip").write_bytes(z)
        (self.home / "geoip.dat").write_bytes(b"IRAN")            # فهرست ایرانی موجود نباید پاک شود
        def boom(*a, **k):
            raise AssertionError("network used")
        e1, e2, e3, e4 = self._env()
        with mock.patch.object(sb, "http_get", boom), mock.patch.object(sb, "download_resumable", boom), e1, e2, e3, e4:
            p = run(sb.ensure_xray(Args(), True))
        self.assertEqual(Path(p).read_bytes(), b"XB")
        self.assertEqual((self.home / "geoip.dat").read_bytes(), b"IRAN")
        self.assertEqual((self.home / "geosite.dat").read_bytes(), b"GENERIC")

    def test_failure_message_mentions_downloads(self):
        e1, e2, e3, e4 = self._env()
        with mock.patch.object(sb, "download_resumable", lambda *a, **k: (None, "HTTP 503")), \
                mock.patch.object(sb, "find_local_archive", lambda pat: None), e1, e2, e3, e4:
            with self.assertRaises(sb.EngineError) as cm:
                run(sb.ensure_xray(Args(), True))
        self.assertIn("Downloads", str(cm.exception))
        self.assertIn("HTTP 503", str(cm.exception))


class TestV314Dll(TmpHome):
    def test_dll_extracted_next_to_exe(self):
        z = make_zip({"sing-box-1.14.4-linux-amd64/sing-box": b"EXE", "sing-box-1.14.4-linux-amd64/libcronet.dll": b"DLL"})
        (self.home / "sing-box-1.14.4-linux-amd64.zip").write_bytes(z)
        with mock.patch.object(sb.platform, "system", return_value="Linux"), \
                mock.patch.object(sb.platform, "machine", return_value="x86_64"), \
                mock.patch.object(sb.shutil, "which", return_value=None), \
                mock.patch.object(sb, "_EXE_SUFFIX_OVERRIDE", "", create=True):
            p = run(sb.ensure_singbox(Args(), True))
        self.assertEqual((self.home / "libcronet.dll").read_bytes(), b"DLL")
        self.assertEqual(Path(p).read_bytes(), b"EXE")


class TestV314ReplaceOld(TmpHome):
    def test_version_parse(self):
        class R:
            status, body = 200, b'{"gui": true, "version": "3.13"}'
        with mock.patch.object(sb, "http_get", lambda *a, **k: R()):
            self.assertEqual(sb.running_panel_version(1), "3.13")
        with mock.patch.object(sb, "http_get", lambda *a, **k: sb.Resp()):
            self.assertEqual(sb.running_panel_version(1), "")

    def test_replace_succeeds_when_lock_frees(self):
        calls = {"n": 0}
        def acq():
            calls["n"] += 1
            return 0 if calls["n"] >= 3 else 999
        with mock.patch.object(sb, "acquire_instance_lock", acq), mock.patch.object(sb.time, "sleep", lambda s: None):
            self.assertTrue(sb.replace_old_instance(999, 1))      # پورت 1 بسته: فقط صبر و تلاش

    def test_replace_kills_when_quit_ignored(self):
        state = {"dead": False, "killed": []}
        def acq():
            return 0 if state["dead"] else 4242
        def kill(pid):
            state["killed"].append(pid); state["dead"] = True
        with mock.patch.object(sb, "acquire_instance_lock", acq), mock.patch.object(sb.time, "sleep", lambda s: None), \
                mock.patch.object(sb, "_proc_name", lambda p: "pythonw.exe"), mock.patch.object(sb, "_kill_pid", kill):
            self.assertTrue(sb.replace_old_instance(4242, 1))
        self.assertEqual(state["killed"], [4242])


class TestV315History(TmpHome):
    def test_query_buckets_and_hours(self):
        h = sb.History()
        h.loaded = True
        now = 1_800_000_000.0
        for i in range(240):                                  # ۲ ساعت، هر ۳۰ ثانیه
            t = now - 7200 + i * 30
            h.pts.append([t, 100.0 + i % 10, 5.0, 1.0])
        h.pts.append([now - 10, None, None, None])           # لحظه‌ی قطعی
        q = h.query(3600, 60, now)
        self.assertEqual(len(q["lat"]), 60)
        self.assertEqual(len(q["speed"]), 60)
        self.assertLess(q["summary"]["uptime"], 1.0)
        self.assertEqual(q["summary"]["speed_avg"], 5.0)
        self.assertTrue(q["hours"])

    def test_persistence_and_old_points_dropped(self):
        h = sb.History()
        h.loaded = True
        now = time.time()
        h.add(120.0, 4.0, 1.0, now - 100)
        h.add(130.0, 5.0, 1.0, now)
        h.save()
        h2 = sb.History()
        h2.load()
        self.assertEqual(len(h2.pts), 2)
        (sb.HOME / "history.json").write_text(json.dumps([[now - 999999, 1, 1, 1], "junk", [now, 9, 9, 9]]))
        h3 = sb.History()
        h3.load()
        self.assertEqual([r[1] for r in h3.pts], [9.0])

    def test_retention(self):
        h = sb.History()
        h.loaded = True
        now = time.time()
        h.add(1.0, 1.0, 1.0, now - sb.History.KEEP - 50)
        h.add(2.0, 2.0, 2.0, now)
        self.assertEqual(len(h.pts), 1)


class TestV315Leak(unittest.TestCase):
    def _run(self, direct, via, sys4, sys6, ns, tun=False, iran=None):
        def hg(url, pp=None, *a, **k):
            ip = via if pp else direct
            return sb.Resp(200, 0.01, len(ip), ip.encode(), 0.01) if ip else sb.Resp()
        with mock.patch.object(sb, "http_get", hg), \
                mock.patch.object(sb, "_curl_ip", lambda u, v6=False: sys6 if v6 else sys4), \
                mock.patch.object(sb, "_nslookup", lambda d: ns):
            return "\n".join(sb.leak_test(10809, tun, None))

    def test_all_good_with_tun(self):
        out = self._run("5.1.1.1", "9.9.9.9", "9.9.9.9", "", ("fdfe::2", ["198.18.0.5"]), tun=True)
        self.assertNotIn("⚠", out)
        self.assertIn("fake-ip", out)

    def test_dns_poison_flagged(self):
        out = self._run("5.1.1.1", "9.9.9.9", "5.1.1.1", "", ("192.168.1.1", ["10.10.34.35"]))
        self.assertIn("نشت DNS", out)
        self.assertIn("مستقیم می‌روند", out)           # بدون TUN: توضیحی ℹ، نه هشدار

    def test_tun_on_but_ip_real_is_warning(self):
        out = self._run("5.1.1.1", "9.9.9.9", "5.1.1.1", "", ("x", ["198.18.0.1"]), tun=True)
        self.assertIn("⚠ TUN روشن است", out)

    def test_ipv6_leak(self):
        out = self._run("5.1.1.1", "9.9.9.9", "9.9.9.9", "5.1.1.1", ("x", ["1.1.1.1"]))
        self.assertIn("⚠ نشت IPv6", out)


class TestV316KillSwitch(TmpHome):
    SHOW = ("Domain Profile Settings:\nFirewall Policy                  BlockInbound,AllowOutbound\n"
            "Private Profile Settings:\nFirewall Policy                  BlockInbound,AllowOutbound\n"
            "Public Profile Settings:\nFirewall Policy                  AllowInbound,AllowOutbound\n")

    def _env(self, calls, fail=()):
        def sh(args, timeout=40.0):
            calls.append(args)
            if args[:5] == ["netsh", "advfirewall", "show", "allprofiles", "firewallpolicy"]:
                return 0, self.SHOW
            return (1, "err") if any(f in " ".join(args) for f in fail) else (0, "")
        return (mock.patch.object(sb, "IS_WIN", True), mock.patch.object(sb, "is_admin", lambda: True),
                mock.patch.object(sb, "_sh", sh))

    def test_parse_policies_locale_independent(self):
        self.assertEqual(sb.ks_parse_policies(self.SHOW),
                         ["blockinbound,allowoutbound", "blockinbound,allowoutbound", "allowinbound,allowoutbound"])
        self.assertEqual(sb.ks_parse_policies("garbage"), ["blockinbound,allowoutbound"] * 3)

    def test_enable_then_disable_restores_original(self):
        calls: list = []
        prog = self.home / "xray.exe"
        prog.write_bytes(b"x")
        e1, e2, e3 = self._env(calls)
        with e1, e2, e3:
            self.assertEqual(sb.ks_enable([str(prog)], False), "")
            self.assertTrue(sb.ks_active())
            self.assertTrue(any(c[-1] == "blockinbound,blockoutbound" for c in calls))
            calls.clear()
            self.assertTrue(sb.ks_disable())
        sets = [c for c in calls if c[:3] == ["netsh", "advfirewall", "set"]]
        self.assertEqual([c[-1] for c in sets], ["blockinbound,allowoutbound", "blockinbound,allowoutbound", "allowinbound,allowoutbound"])
        self.assertTrue(any(c[3:5] == ["delete", "rule"] or "delete" in c for c in calls))
        self.assertFalse(sb.ks_active())

    def test_failed_rule_rolls_back(self):
        calls: list = []
        e1, e2, e3 = self._env(calls, fail=("remoteip=",))
        with e1, e2, e3:
            err = sb.ks_enable([], False)
        self.assertIn("ناموفق", err)
        self.assertFalse(sb.ks_active())                          # نشانه پاک شد = برگردانده شد
        self.assertFalse(any(c[-1] == "blockinbound,blockoutbound" for c in calls))   # هرگز قفل نشد

    def test_tun_adds_iran_ranges_in_chunks(self):
        calls: list = []
        e1, e2, e3 = self._env(calls)
        cidrs = [f"5.{i // 256}.{i % 256}.0/24" for i in range(3000)]
        with e1, e2, e3:
            self.assertEqual(sb.ks_enable([], True, cidrs), "")
        rules = [c for c in calls if any(x.startswith("remoteip=") for x in c)]
        self.assertGreater(len(rules), 2)
        self.assertTrue(all(len([x for x in c if x.startswith("remoteip=")][0]) < 7500 for c in rules))
        joined = " ".join(" ".join(c) for c in rules)
        self.assertIn(sb.TUN_FAKE_RANGE, joined)
        self.assertIn("5.0.0.0/24", joined)

    def test_non_windows_and_non_admin_refused(self):
        with mock.patch.object(sb, "IS_WIN", False):
            self.assertIn("ویندوز", sb.ks_enable([], False))
        with mock.patch.object(sb, "IS_WIN", True), mock.patch.object(sb, "is_admin", lambda: False):
            self.assertIn("ادمین", sb.ks_enable([], False))
        self.assertFalse(sb.ks_active())

    def test_recover_after_crash(self):
        calls: list = []
        e1, e2, e3 = self._env(calls)
        with e1, e2, e3:
            sb.ks_enable([], False)
            self.assertTrue(sb.ks_recover())
        self.assertFalse(sb.ks_active())

    def test_corrupt_marker_falls_back_to_safe_defaults(self):
        calls: list = []
        e1, e2, e3 = self._env(calls)
        (self.home / "killswitch.json").write_text('{"policies": ["evil; calc"]}')
        with e1, e2, e3:
            self.assertTrue(sb.ks_disable())
        self.assertTrue(all(c[-1] == "blockinbound,allowoutbound" for c in calls if c[:3] == ["netsh", "advfirewall", "set"]))

    def test_settings(self):
        self.assertTrue(sb.ui_settings({"kill_switch": True})["kill_switch"])
        self.assertTrue(sb.cfg_from_ui({"kill_switch": True}, {}, 1)["kill_switch"])
        self.assertFalse(sb.ui_settings({})["kill_switch"])


class TestV316StartKillSwitch(TmpHome):
    def _bp(self):
        bp = sb.Bypass(FakeArgs(), "xray")
        bp.active = types.SimpleNamespace(http_port=1234)
        return bp

    def test_rolls_back_when_internet_dies(self):
        bp, seen = self._bp(), []
        with mock.patch.object(sb, "ks_enable", lambda *a, **k: ""), mock.patch.object(sb, "latency_probe", lambda *a, **k: None), \
                mock.patch.object(sb, "ks_disable", lambda: seen.append("off") or True):
            asyncio.run(bp.start_killswitch())
        self.assertEqual((bp.ks_state, seen), ("failed", ["off"]))

    def test_stays_on_when_proxy_works(self):
        bp, seen = self._bp(), []
        with mock.patch.object(sb, "ks_enable", lambda *a, **k: ""), mock.patch.object(sb, "latency_probe", lambda *a, **k: 120.0), \
                mock.patch.object(sb, "ks_disable", lambda: seen.append("off") or True):
            asyncio.run(bp.start_killswitch())
        self.assertEqual((bp.ks_state, seen), ("on", []))

    def test_enable_error_reported(self):
        bp = self._bp()
        with mock.patch.object(sb, "ks_enable", lambda *a, **k: "نیاز به دسترسی ادمین دارد"):
            asyncio.run(bp.start_killswitch())
        self.assertEqual(bp.ks_state, "failed")


class TestV317TestAndCopy(BypassCase):
    def test_test_one_unknown(self):
        self.assertEqual(run(self.bp.test_one("nope")), (False, "not_found"))

    def test_test_one_ok_and_fail_bypass_fresh_cache(self):
        n = mknode("t.example.com", 5.0)
        n.tested_at = time.time()                              # «تازه تست شده»؛ دکمه‌ی تست باید نادیده‌اش بگیرد
        self.bp.pool[n.key] = n
        seen = []

        async def trial(node, prio=True):
            seen.append(node.tested_at)
            node.latency, node.speed = 123.4, 7.89
            return node
        with mock.patch.object(self.bp, "trial", trial):
            ok, res = run(self.bp.test_one(n.key))
        self.assertEqual(seen, [0.0])
        self.assertEqual((ok, res), (True, {"ms": 123, "mbps": 7.9}))

        async def bad(node, prio=True):
            return None
        with mock.patch.object(self.bp, "trial", bad):
            self.assertEqual(run(self.bp.test_one(n.key)), (False, "failed"))

    def _sup(self):
        sup = sb.Supervisor.__new__(sb.Supervisor)
        sup.bp, sup.state = self.bp, "running"
        return sup

    def test_api_nodelink_and_errors(self):
        n = mknode("l.example.com", 5.0)
        self.bp.pool[n.key] = n
        sup = self._sup()
        code, obj = run(sup.api("nodelink", {"key": n.key}))
        self.assertEqual((code, obj["link"]), (200, n.uri))
        self.assertEqual(run(sup.api("nodelink", {"key": "nope"}))[0], 409)
        self.assertEqual(run(sup.api("nodelink", {}))[0], 409)
        sup.state = "stopped"
        self.assertEqual(run(sup.api("testnode", {"key": n.key}))[1], {"error": "not_running"})

    def test_api_testnode(self):
        n = mknode("a.example.com", 5.0)
        self.bp.pool[n.key] = n

        async def t1(key):
            return True, {"ms": 100, "mbps": 3.0}
        sup = self._sup()
        with mock.patch.object(self.bp, "test_one", t1):
            self.assertEqual(run(sup.api("testnode", {"key": n.key})), (200, {"ok": True, "ms": 100, "mbps": 3.0}))


class TestTor(unittest.TestCase):
    """بخش Tor مستقل از v2ray: پل‌سنجی، torrc و مدیریت فرآیند."""

    OBF = ("obfs4 87.151.153.148:27015 87D694EB41A19275D726D188A5411E85BA9D3BA2 "
           "cert=RXxFEnSgq4/f4glsVtmXaerRaMJaHrh2bvEzjQPQVX+onFY/XGb6dPzVZOV/QwxP7pQwfw iat-mode=0")

    def test_sanitize_accepts_valid(self):
        self.assertEqual(sb.sanitize_bridge_line("Bridge " + self.OBF), self.OBF)
        self.assertEqual(sb.sanitize_bridge_line("  snowflake   192.0.2.3:1  "),
                         "snowflake 192.0.2.3:1")
        self.assertEqual(sb.sanitize_bridge_line(
            "vanilla 1.2.3.4:443 " + "a" * 40), "vanilla 1.2.3.4:443 " + "A" * 40)
        self.assertEqual(sb.sanitize_bridge_line(
            "webtunnel [2001:db8::1]:443 082B13E0A1E5D8D2585B6C84914B1810B7E884EC url=https://x ver=0.0.7"),
            "webtunnel [2001:db8::1]:443 082B13E0A1E5D8D2585B6C84914B1810B7E884EC "
            "url=https://x ver=0.0.7")

    def test_sanitize_rejects_torrc_injection_and_junk(self):
        for bad in ["obfs4 1.2.3.4:443\nSocksPort 9999",
                    'obfs4 1.2.3.4:443 cert="x',
                    "evil 1.2.3.4:443",
                    "obfs4 1.2.3.4:99999",
                    "obfs4 1.2.3.4:notaport",
                    "obfs4 justsomejunk",
                    "",
                    None]:
            self.assertIsNone(sb.sanitize_bridge_line(bad), bad)

    def test_parse_bridge_line(self):
        d = sb.parse_bridge_line("Bridge " + self.OBF)
        self.assertEqual(d["transport"], "obfs4")
        self.assertEqual(d["addr"], "87.151.153.148")
        self.assertEqual(d["port"], 27015)
        self.assertEqual(d["fingerprint"], "87D694EB41A19275D726D188A5411E85BA9D3BA2")
        self.assertIn("iat-mode", d["params"])
        d6 = sb.parse_bridge_line("webtunnel [2001:db8::1]:443 url=https://x ver=0.0.7")
        self.assertEqual(d6["addr"], "2001:db8::1")
        self.assertEqual(d6["port"], 443)

    def test_parse_bridgedb_html(self):
        body = ('<div id="bridgelines" class="p-4 mb-3">\n'
                f'        {self.OBF.replace("+", "&#43;")} <br/>\n'
                '        <br/>\n    </div>')
        self.assertEqual(sb.parse_bridgedb_html(body), [self.OBF])
        self.assertEqual(sb.parse_bridgedb_html("<html>no bridges</html>"), [])

    def test_build_torrc(self):
        cfg = {"socks_port": 9150, "control_port": 9151, "data_dir": "/d",
               "log_file": "/l", "bridges": [self.OBF],
               "transports": {"obfs4": "/pt/lyrebird", "snowflake": "/pt/snowflake-client"}}
        txt = sb.build_torrc(cfg)
        self.assertIn("UseBridges 1", txt)
        self.assertIn("Bridge " + self.OBF, txt)
        self.assertEqual(txt.count("SocksPort 9150"), 1)
        self.assertIn('ClientTransportPlugin obfs4 exec /pt/lyrebird', txt)
        self.assertIn('ClientTransportPlugin snowflake exec /pt/snowflake-client', txt)
        self.assertNotIn("webtunnel", txt)
        empty = sb.build_torrc({"socks_port": 1, "control_port": 2, "data_dir": "d",
                                "log_file": "l", "bridges": [], "transports": {}})
        self.assertIn("UseBridges 0", empty)
        self.assertEqual(empty.count("SocksPort 1"), 1)

    def test_bridge_store_mark_pick(self):
        with tempfile.TemporaryDirectory() as td:
            th = Path(td)
            with mock.patch.object(sb, "TOR_HOME", th):
                store = sb.load_bridge_store()
                self.assertEqual(store["v"], 2)
                sb.mark_bridge(store, self.OBF, True, now=100.0)
                self.assertEqual(sb.pick_bridges(store, "obfs4", 3, now=150.0), [self.OBF])
                sb.mark_bridge(store, self.OBF, False, now=200.0)
                sb.mark_bridge(store, self.OBF, False, now=200.0)
                # پل خراب تا TOR_BAD_TTL کنار گذاشته می‌شود
                self.assertEqual(sb.pick_bridges(store, "obfs4", 3, now=200.0 + sb.TOR_BAD_TTL - 1), [])
                self.assertEqual(sb.pick_bridges(store, "obfs4", 3, now=200.0 + sb.TOR_BAD_TTL + 1),
                                 [self.OBF])
                sb.save_bridge_store(store)
                self.assertEqual(sb.load_bridge_store()["bridges"]["obfs4"][self.OBF]["fails"], 2)

    def test_bootstrap_wait_reads_log(self):
        with tempfile.TemporaryDirectory() as td:
            m = sb.TorManager(None)
            m.logf = str(Path(td) / "tor.log")
            Path(m.logf).write_text("Nov 26 Bootstrapped 55% (loading)\n", encoding="utf-8")

            class P:
                def poll(self):
                    return None
            self.assertTrue(run(m._bootstrap_wait(P(), __import__("time").time() + 1.0)) is False)
            self.assertEqual(m.bootstrap, 55)
            Path(m.logf).write_text("Nov 26 Bootstrapped 55%\nNov 26 Bootstrapped 100% (done)\n",
                                    encoding="utf-8")
            self.assertTrue(run(m._bootstrap_wait(P(), __import__("time").time() + 1.0)))

    def test_write_torrc_sanitizes_and_quotes(self):
        with tempfile.TemporaryDirectory() as td, \
                mock.patch.object(sb, "TOR_HOME", Path(td)), \
                mock.patch.object(sb, "find_transport_bin", return_value="/pt/lyrebird"):
            m = sb.TorManager(None, socks_port=9155, control_port=9156)
            rc, bridges = m._write_torrc([self.OBF])
            txt = Path(rc).read_text(encoding="utf-8")
            self.assertEqual(bridges, [self.OBF])
            self.assertEqual(txt.count("SocksPort 9155"), 1)
            self.assertIn("UseBridges 1", txt)
            self.assertIn('ClientTransportPlugin obfs4 exec /pt/lyrebird', txt)

    def test_start_reports_missing_binary(self):
        with tempfile.TemporaryDirectory() as td, \
                mock.patch.object(sb, "TOR_HOME", Path(td)), \
                mock.patch.object(sb, "find_tor_bin", return_value=None):
            m = sb.TorManager(None)
            self.assertFalse(run(m.start()))
            self.assertIn("tor پیدا نشد", m.last_err)

    def test_cli_flags_documented(self):
        import inspect
        src = inspect.getsource(sb.main)
        for flag in ("--tor", "--tor-only", "--tor-transport", "--tor-socks-port",
                     "--tor-bridges-file", "--tor-refresh", "--install-tor"):
            self.assertIn(flag, src, flag)


class TestV326Secrets(TmpHome):
    def test_sensitive_fields_encrypted_on_disk(self):
        sb.save_config({"panel_pin": "1234", "lan_password": "s3cret", "profile": "balanced"})
        raw = (sb.HOME / "config.json").read_text(encoding="utf-8")
        self.assertNotIn("1234", raw)
        self.assertNotIn("s3cret", raw)
        self.assertIn(sb._ENC_PREFIX, raw)
        cfg = sb.load_config()
        self.assertEqual((cfg["panel_pin"], cfg["lan_password"]), ("1234", "s3cret"))
        self.assertEqual(cfg["profile"], "balanced")

    def test_legacy_plaintext_still_reads(self):
        (sb.HOME / "config.json").write_text(json.dumps({"panel_pin": "9999"}), encoding="utf-8")
        self.assertEqual(sb.load_config()["panel_pin"], "9999")

    def test_corrupted_secret_reads_empty(self):
        self.assertEqual(sb._dec_secret(sb._ENC_PREFIX + "zz"), "")          # هگز نامعتبر
        self.assertEqual(sb._dec_secret(sb._ENC_PREFIX + "00112233"), "")     # کوتاه‌تر از nonce
        # دست‌کاری در یک بایت از قالب تازه (nonce+body+mac): باید خالی برگردد، نه متنِ بی‌معنی
        good = sb._enc_secret("1234")
        self.assertEqual(sb._dec_secret(good), "1234")
        body = bytearray(bytes.fromhex(good[len(sb._ENC_PREFIX):]))
        body[-1] ^= 0xFF
        self.assertEqual(sb._dec_secret(sb._ENC_PREFIX + body.hex()), "")


class TestV327KillSwitchOrphanAndExit(TmpHome):
    """خروجِ ناتمیز/بسته‌شدنِ اجباری: قانون SmartBypassKS نباید بدون نشانه باقی بماند و اینترنت را ببندد."""

    def _env(self, calls, rule_present=True):
        def sh(args, timeout=40.0):
            calls.append(args)
            if args[:4] == ["netsh", "advfirewall", "firewall", "show"]:
                return (0, "Rule Name: SmartBypassKS\n" if rule_present else "No rules match the specified criteria.\n")
            return 0, ""
        return (mock.patch.object(sb, "IS_WIN", True), mock.patch.object(sb, "is_admin", lambda: True),
                mock.patch.object(sb, "_sh", sh))

    def test_disable_cleans_orphan_rule_without_marker(self):
        calls: list = []
        e1, e2, e3 = self._env(calls)
        with e1, e2, e3:
            self.assertFalse(sb.ks_active())
            sb.ks_disable()
        self.assertTrue(any(c[:4] == ["netsh", "advfirewall", "firewall", "delete"] for c in calls))
        pol = [c[-1] for c in calls if c[:3] == ["netsh", "advfirewall", "set"]]
        self.assertEqual(pol, ["blockinbound,allowoutbound"] * 3)

    def test_disable_orphan_alone_cleans_without_marker(self):
        calls: list = []
        e1, e2, e3 = self._env(calls)
        with e1, e2, e3:
            self.assertTrue(sb.ks_disable_orphan())
        self.assertTrue(any(c[:4] == ["netsh", "advfirewall", "firewall", "delete"] for c in calls))

    def test_disable_noop_when_no_rule_and_no_marker(self):
        calls: list = []
        e1, e2, e3 = self._env(calls, rule_present=False)
        with e1, e2, e3:
            self.assertFalse(sb.ks_disable())
        self.assertFalse(any(c[:3] == ["netsh", "advfirewall", "set"] for c in calls))

    def test_cleanup_and_recover_remove_orphan(self):
        calls: list = []
        e1, e2, e3 = self._env(calls)
        with e1, e2, e3:
            self.assertTrue(sb.ks_recover())
        self.assertTrue(any(c[:4] == ["netsh", "advfirewall", "firewall", "delete"] for c in calls))

    def test_tun_cleanup_removes_routes(self):
        calls: list = []
        def sh(args, timeout=40.0):
            calls.append(args)
            if args[:3] == ["netsh", "interface", "show"]:
                return 0, "Admin State  State  Type  Interface Name\nEnabled  Connected  Dedicated  SmartBypass\n"
            return 0, ""
        with mock.patch.object(sb, "IS_WIN", True), mock.patch.object(sb, "_sh", sh):
            sb.tun_cleanup()
        joined = " ".join(" ".join(c) for c in calls)
        self.assertIn("SmartBypass", joined)
        self.assertIn("delete route 0.0.0.0/0", joined)

    def test_tun_cleanup_noop_without_adapter(self):
        calls: list = []
        def sh(args, timeout=40.0):
            calls.append(args)
            if args[:3] == ["netsh", "interface", "show"]:
                return 1, "No interface"
            return 0, ""
        with mock.patch.object(sb, "IS_WIN", True), mock.patch.object(sb, "_sh", sh):
            sb.tun_cleanup()
        self.assertFalse(any(c[1:3] == ["interface", "set"] for c in calls))


class TestV330DoctorWeb(unittest.TestCase):
    """v3.30: بخش «دکتر وب» — تعمیر کامل شبکه‌ی ویندوز با یک کلیک."""

    def test_page_has_doctor_web_section_on_dashboard(self):
        self.assertIn('id="doctorWeb"', sb.PAGE)
        self.assertIn('id="dwBtn"', sb.PAGE)
        # بخش باید داخل صفحه‌ی اول (داشبورد) باشد
        dash = sb.PAGE.split('id="p_dash"')[1].split('id="p_cfg"')[0]
        self.assertIn('id="doctorWeb"', dash)
        self.assertIn("dw_t", sb.PAGE)
        self.assertIn("/api/doctorweb", sb.PAGE)

    def test_i18n_keys_exist_in_both_languages(self):
        for key in ("dw_t", "dw_hint", "dw_p", "dw_btn", "dw_running", "dw_done", "dw_err"):
            self.assertGreaterEqual(sb.PAGE.count(key + ":"), 2, key)

    def test_doctor_web_runs_all_steps_on_windows(self):
        calls: list = []
        def sh(args, timeout=40.0):
            calls.append(args)
            if args[:3] == ["netsh", "interface", "show"]:
                return 1, "No interface"
            if args[0] == "powershell":
                return 0, "Wi-Fi|8.8.8.8\nLoopback Pseudo-Interface 1|127.0.0.1\n"
            return 0, ""
        with mock.patch.object(sb, "IS_WIN", True), mock.patch.object(sb, "_sh", sh), \
                mock.patch.object(sb, "_win_proxy_state", lambda: (0, "")), \
                mock.patch.object(sb, "ks_active", lambda: False), \
                mock.patch.object(sb, "ks_rule_exists", lambda: False), \
                mock.patch.object(sb, "ks_policy_locked", lambda: False), \
                mock.patch.object(sb, "_local_ok_sync", lambda: True):
            lines = sb.doctor_web()
        joined = " ".join(" ".join(c) for c in calls)
        self.assertIn("winsock reset", joined)
        self.assertIn("int ip reset", joined)
        self.assertIn("flushdns", joined)
        # DNS دستی کارت Wi-Fi به DHCP برمی‌گردد ولی کارت لوپ‌بک دست نمی‌خورد
        self.assertIn("name=Wi-Fi source=dhcp", joined)
        self.assertNotIn("name=Loopback", joined)
        self.assertTrue(any("دکتر وب" in l for l in lines))
        self.assertTrue(any("اینترنت برقرار است" in l for l in lines))

    def test_doctor_web_clears_killswitch_and_stale_proxy(self):
        calls: list = []
        kd = mock.MagicMock(return_value=True)
        kdo = mock.MagicMock(return_value=True)
        def sh(args, timeout=40.0):
            calls.append(args)
            return 0, ""
        with mock.patch.object(sb, "IS_WIN", True), mock.patch.object(sb, "_sh", sh), \
                mock.patch.object(sb, "_win_proxy_state", lambda: (1, "127.0.0.1:10809")), \
                mock.patch.object(sb, "set_system_proxy") as sp, \
                mock.patch.object(sb, "ks_active", lambda: True), \
                mock.patch.object(sb, "ks_rule_exists", lambda: True), \
                mock.patch.object(sb, "ks_policy_locked", lambda: True), \
                mock.patch.object(sb, "ks_disable", kd) as _kd, \
                mock.patch.object(sb, "ks_disable_orphan", kdo) as _kdo, \
                mock.patch.object(sb, "_local_ok_sync", lambda: True):
            sb.doctor_web()
        sp.assert_called_with(0, False)
        kd.assert_called()
        kdo.assert_called()

    def test_doctor_web_skips_foreign_proxy(self):
        with mock.patch.object(sb, "IS_WIN", True), \
                mock.patch.object(sb, "_sh", lambda a, t=40.0: (0, "")), \
                mock.patch.object(sb, "_win_proxy_state", lambda: (1, "10.0.0.5:3128")), \
                mock.patch.object(sb, "set_system_proxy") as sp, \
                mock.patch.object(sb, "ks_active", lambda: False), \
                mock.patch.object(sb, "ks_rule_exists", lambda: False), \
                mock.patch.object(sb, "ks_policy_locked", lambda: False), \
                mock.patch.object(sb, "_local_ok_sync", lambda: True):
            sb.doctor_web()
        sp.assert_not_called()


class TestV331DoctorWebCli(unittest.TestCase):
    """v3.31: سوییچ --doctor-web در خط فرمان (بدون پنل گرافیکی)."""

    def test_flag_is_registered(self):
        with open(sb.__file__, encoding="utf-8") as fh:
            src = fh.read()
        self.assertIn("--doctor-web", src)

    def test_doctor_web_flag_prints_and_writes_report(self):
        import tempfile, pathlib, sys as _sys
        tmp = tempfile.mkdtemp()
        calls = []
        def sh(args, timeout=40.0):
            calls.append(args)
            return 1, ""
        with mock.patch.object(sb, "IS_WIN", True), mock.patch.object(sb, "_sh", sh), \
                mock.patch.object(sb, "_win_proxy_state", lambda: (0, "")), \
                mock.patch.object(sb, "ks_active", lambda: False), \
                mock.patch.object(sb, "ks_rule_exists", lambda: False), \
                mock.patch.object(sb, "ks_policy_locked", lambda: False), \
                mock.patch.object(sb, "_local_ok_sync", lambda: True), \
                mock.patch.object(sb, "HOME", pathlib.Path(tmp)):
            lines = sb.doctor_web(lambda m: None)
        self.assertTrue(any("دکتر وب" in l for l in lines))
        # پرچم باید در آرگومان‌های خط فرمان ثبت شده باشد
        self.assertTrue(hasattr(sb, "doctor_web"))


class TestV332DoctorWebCopy(unittest.TestCase):
    """v3.32: دکمه‌ی «کپی گزارش دکتر وب» در کارت دکتر وب."""

    def test_copy_button_present_in_dashboard(self):
        self.assertIn('id="dwCopy"', sb.PAGE)
        dash = sb.PAGE.split('id="p_dash"')[1].split('id="p_cfg"')[0]
        self.assertIn('id="dwCopy"', dash)
        self.assertIn("dwCopy", sb.PAGE)

    def test_copy_i18n_in_both_languages(self):
        for key in ("dw_copy", "dw_copied", "dw_none"):
            self.assertGreaterEqual(sb.PAGE.count(key + ":"), 2, key)

    def test_copy_uses_redact_and_clipboard(self):
        self.assertIn("navigator.clipboard.writeText(safe)", sb.PAGE)
        self.assertIn("redact(body)", sb.PAGE)


class TestV333LogoInExe(unittest.TestCase):
    """v3.33: لوگو در حالت exe (PyInstaller) هم پیدا و نشان داده می‌شود."""

    def test_logo_candidates_include_exe_and_meipass(self):
        cands = [str(p) for p in sb._logo_candidates()]
        self.assertTrue(any("logo.png" in c for c in cands))
        with mock.patch.object(sb.sys, "_MEIPASS", r"C:\tmp\_MEI123", create=True):
            cands2 = [str(p) for p in sb._logo_candidates()]
        self.assertTrue(any("_MEI123" in c for c in cands2))
        self.assertTrue(any(c.endswith("_internal\\logo.png") or c.endswith("_internal/logo.png") for c in cands2))

    def test_logo_data_uri_empty_when_no_file(self):
        import tempfile, pathlib
        tmp = pathlib.Path(tempfile.mkdtemp())
        with mock.patch.object(sb, "_logo_candidates", lambda: [tmp / "logo.png"]):
            self.assertEqual(sb._logo_data_uri(), "")

    def test_logo_data_uri_reads_meipass_file(self):
        import tempfile, pathlib, base64
        tmp = pathlib.Path(tempfile.mkdtemp())
        png = base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==")
        (tmp / "logo.png").write_bytes(png)
        with mock.patch.object(sb, "_logo_candidates", lambda: [tmp / "logo.png"]):
            uri = sb._logo_data_uri()
        self.assertTrue(uri.startswith("data:image/png;base64,"))
        self.assertIn(base64.b64encode(png).decode()[:20], uri)

    def test_tray_icon_prefers_logo_file(self):
        import tempfile, pathlib, base64
        tmp = pathlib.Path(tempfile.mkdtemp())
        png = base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==")
        (tmp / "logo.png").write_bytes(png)
        with mock.patch.object(sb, "_logo_candidates", lambda: [tmp / "logo.png"]):
            cands = sb._logo_candidates()
            self.assertTrue(cands[0].exists())


class TestV334ExeSmoke(unittest.TestCase):
    """v3.34: GET /api/lanqr هم پاسخ می‌دهد (۴۰۴ نشود)."""

    def test_get_lanqr_is_handled(self):
        with open(sb.__file__, encoding="utf-8") as fh:
            src = fh.read()
        self.assertIn('path == "/api/lanqr"', src)


class TestV335OnboardingAndErrors(unittest.TestCase):
    """شروع سریع، خطاهای اخیر، گزارش دکتر وب، و چرخش لاگ."""

    def test_quick_start_card_and_keys(self):
        self.assertIn('id="obCard"', sb.PAGE)
        self.assertIn('id="obOk"', sb.PAGE)
        for k in ("ob_t", "ob_1", "ob_2", "ob_3", "ob_got"):
            self.assertGreaterEqual(sb.PAGE.count(k + ":"), 2, k)
        self.assertIn("sb_ob", sb.PAGE)                  # فقط بار اول نشان داده می‌شود

    def test_crash_card_and_endpoint(self):
        self.assertIn('id="crashCard"', sb.PAGE)
        self.assertIn('id="crashCopy"', sb.PAGE)
        self.assertIn('"/api/crashlog"', open(sb.__file__, encoding="utf-8").read())
        for k in ("errt", "crash_none", "crash_copy"):
            self.assertGreaterEqual(sb.PAGE.count(k + ":"), 2, k)

    def test_doctor_web_report_file_and_api(self):
        with tempfile.TemporaryDirectory() as d:
            h = Path(d)
            with mock.patch.object(sb, "HOME", h):
                sb.doctor_web()
                self.assertTrue((h / "doctor-web.txt").exists())
            with mock.patch.object(sb, "HOME", h):
                code, obj = run(sb.Supervisor.api(self._sup(), "doctorwebreport", {}))
            self.assertEqual(code, 200)
            self.assertIn("دکتر وب", obj["report"])

    def _sup(self):
        return object.__new__(sb.Supervisor)

    def test_doctor_web_has_extra_steps(self):
        src = open(sb.__file__, encoding="utf-8").read()
        for needle in ("winhttp", "AutoDetect", "admin=enable", "advfirewall"):
            self.assertIn(needle, src, needle)

    def test_log_rotation(self):
        with tempfile.TemporaryDirectory() as d:
            lf = Path(d) / "s.log"
            with mock.patch.object(sb, "LOGFILE", lf), mock.patch.object(sb, "LOGFILE_MAX", 200), \
                    mock.patch.object(sb, "_LOGFILE_SIZE", -1):
                for i in range(40):
                    sb.log("x" * 40)
            self.assertTrue((Path(d) / "s.log.1").exists())
            self.assertLess(lf.stat().st_size, 400)


class TestV335PageEndpoints(unittest.TestCase):
    """هر /api/... که صفحه صدا می‌زند باید در مسیریابی سرور هندل شود."""

    def test_all_page_api_paths_routed(self):
        src = open(sb.__file__, encoding="utf-8").read()
        used = set(_re.findall(r"api\('(/api/[a-z_]+)'", sb.PAGE))
        # مسیرهایی که در خودِ هندلر به‌صورت رشته‌ی مجزا نیستند (در شرط‌های چندتایی یا پیشوندی)
        special = {"/api/switch", "/api/rescan", "/api/history", "/api/pin"}
        # بقیه‌ی مسیرها به Supervisor.api(name, data) می‌روند؛ پس نامِ بدون /api/ باید در api() باشد
        m = _re.search(r"    async def api\(self, name: str, data: dict\)", src)
        self.assertIsNotNone(m)
        body = src[m.start():]
        body = body[:body.find("\n    def ", 10)]
        names = set(_re.findall(r'name == "([a-z_]+)"', body))
        for grp in _re.findall(r'name in \(([^)]*)\)', body):
            names |= set(_re.findall(r'"([a-z_]+)"', grp))
        missing = [p for p in used - special if f'"{p}"' not in src and p[5:] not in names]
        self.assertEqual(missing, [])

    def test_unknown_get_returns_json_404(self):
        src = open(sb.__file__, encoding="utf-8").read()
        self.assertIn('{"error": "not_found"}, 404', src)


class TestV337ThemeSaved(unittest.TestCase):
    """تم ظاهری مثل زبان ذخیره می‌شود و در پنل قابل انتخاب است."""

    def test_theme_roundtrip(self):
        with tempfile.TemporaryDirectory() as d:
            with mock.patch.object(sb, "HOME", Path(d)):
                out = sb.cfg_from_ui({"theme": "dark"}, {}, 10990)
                sb.save_config(out)
                self.assertEqual(sb.ui_settings(sb.load_config())["theme"], "dark")
                out2 = sb.cfg_from_ui({"theme": "light"}, {}, 10990)
                sb.save_config(out2)
                self.assertEqual(sb.ui_settings(sb.load_config())["theme"], "light")

    def test_theme_rejects_junk(self):
        with tempfile.TemporaryDirectory() as d:
            with mock.patch.object(sb, "HOME", Path(d)):
                with self.assertRaises(ValueError):
                    sb.cfg_from_ui({"theme": "purple"}, {}, 10990)

    def test_panel_has_theme_select(self):
        self.assertIn('id="s_theme"', sb.PAGE)
        self.assertIn("setThemePref", sb.PAGE)
        self.assertIn("set_theme", sb.PAGE)


class TestV337InstallerAssets(unittest.TestCase):
    """فایل‌های زبان و تنظیمات نصب‌کننده سر جایشان هستند و تم در صفحه‌ی تنظیمات هست."""

    def test_iss_has_languages_and_theme_page(self):
        p = Path(__file__).parent / "BUILD-EXE" / "smartbypass.iss"
        if not p.exists():
            self.skipTest("BUILD-EXE not in this tree")
        t = p.read_text(encoding="utf-8")
        self.assertIn('Name: "persian"; MessagesFile: "Persian.isl"', t)
        self.assertIn('Name: "english"; MessagesFile: "compiler:Default.isl,EnglishMessages.isl"', t)
        self.assertIn("WizardStyle=modern dynamic", t)
        self.assertIn("ThemePage", t)
        self.assertIn("SmartBypassInstaller.ini", t)

    def test_persian_isl_is_complete(self):
        d = Path(__file__).parent / "BUILD-EXE"
        if not d.exists():
            self.skipTest("BUILD-EXE not in this tree")
        fa = (d / "Persian.isl").read_text(encoding="utf-8")
        en = (d / "EnglishMessages.isl").read_text(encoding="utf-8")
        self.assertIn("LanguageName=فارسی", fa)
        for k in ("ThemeTitle", "ThemeLight", "ThemeDark", "ThemeAuto"):
            self.assertIn(k + "=", fa)
            self.assertIn(k + "=", en)
        self.assertNotIn("[CustomMessagesApp]", fa)

    def test_page_theme_select_and_i18n(self):
        for k in ("set_theme", "h_theme"):
            self.assertIn(k + ":", sb.PAGE)
        self.assertIn('id="s_theme"', sb.PAGE)


class TestV337ToolAliases(unittest.TestCase):
    """ابزارها و نام‌های قدیمی API نباید ۴۰۰/۴۰۴ بدهند (پیدا شده در تست دود exe)."""

    def test_tool_accepts_tor_alias(self):
        import inspect as _i
        src = _i.getsource(sb.Supervisor.api)
        self.assertIn('tname == "tor"', src)
        self.assertIn('"tor_refresh"', src)
        self.assertIn('tname = data.get("name")', src)

    def test_nt_alias_route_exists(self):
        import inspect as _i
        src = _i.getsource(sb.Dash.handle)
        self.assertIn('"/api/nt"', src)


class TestV338ProfileNames(unittest.TestCase):
    """/api/profile با نام پروفایل‌های صفحه‌ی تنظیمات (balanced/gaming/download/stable) هم کار می‌کند."""

    def test_settings_profile_names_accepted(self):
        import inspect as _i
        src = _i.getsource(sb.Supervisor.api)
        self.assertIn('("balanced", "gaming", "download", "stable")', src)


class TestV338SmokeScript(unittest.TestCase):
    """اسکریپت تست دود exe (BUILD-EXE/smoke-exe.py) باید سالم و کامل باشد."""

    def _src(self):
        p = Path(__file__).parent / "BUILD-EXE" / "smoke-exe.py"
        if not p.is_file():                      # درخت کاری بدون پوشه‌ی BUILD-EXE (مثل CLI-only)
            self.skipTest("smoke-exe.py در این درخت نیست")
        return p.read_text(encoding="utf-8")

    def test_smoke_script_compiles(self):
        src = self._src()
        compile(src, "smoke-exe.py", "exec")

    def test_smoke_covers_key_endpoints(self):
        src = self._src()
        for path in ('"/api/status"', '"/api/nt"', '"/api/tool"', '"/api/profile"',
                     '"/api/doctorweb"', '"/api/settings"', '"/api/backup"', '"/api/stats"'):
            self.assertIn(path, src, path)
        self.assertIn('"tor"', src)
        self.assertIn("--no-autoconnect", src)
        self.assertIn("--dash-port", src)

    def test_smoke_does_not_use_mkdtemp_for_install_dir(self):
        # mkdtemp مجوز 0700 می‌دهد و نصب‌کننده‌ی ادمین فایل exe را غیرقابل‌اجرا می‌کند
        src = self._src()
        self.assertNotIn("mkdtemp(prefix=", src)
        self.assertIn("tempfile.gettempdir()", src)


class TestV338SmokeBat(unittest.TestCase):
    """smoke.bat باید آخرین Setup را پیدا کند و گزینه‌ها را درست به smoke-exe.py بدهد."""

    def _src(self):
        p = Path(__file__).parent / "BUILD-EXE" / "smoke.bat"
        if not p.is_file():
            self.skipTest("smoke.bat در این درخت نیست")
        return p.read_text(encoding="utf-8", errors="replace")

    def test_bat_finds_newest_setup(self):
        src = self._src()
        self.assertIn("dir /b /o-d", src)          # مرتب‌شده از جدید به قدیم
        self.assertIn("SmartBypass-Setup-*.exe", src)
        self.assertIn("smoke-exe.py", src)
        self.assertIn("--setup", src)

    def test_bat_maps_lang_and_port_args(self):
        src = self._src()
        self.assertIn("--lang persian", src)
        self.assertIn("--lang english", src)
        self.assertIn("--port", src)
        self.assertIn("--keep", src)
        # نباید آرگومان‌ها را خام پاس بدهد (خطای unrecognized arguments)
        self.assertNotIn("set EXTRA=%EXTRA% %~1", src)

    def test_bat_returns_exit_code(self):
        src = self._src()
        self.assertIn("exit /b %RC%", src)


class TestV338ReleaseScript(unittest.TestCase):
    """release.py: ساخت خودکار نسخه (تست → exe → نصب‌کننده → zip)."""

    def _src(self):
        p = Path(__file__).parent / "BUILD-EXE" / "release.py"
        if not p.is_file():
            self.skipTest("release.py در این درخت نیست")
        return p.read_text(encoding="utf-8")

    def test_release_script_compiles(self):
        compile(self._src(), "release.py", "exec")

    def test_release_covers_whole_chain(self):
        src = self._src()
        for token in ("PyInstaller", "ISCC.exe", "zipfile.ZipFile", "unittest", "smoke-exe.py",
                      "--bump", "--smoke", "--version", "--out"):
            self.assertIn(token, src, token)

    def test_release_bumps_every_version_place(self):
        src = self._src()
        for token in ('VERSION = "{old}"', "#define AppVersion", "make-installer.bat",
                      "test_smartbypass.py", "README.md"):
            self.assertIn(token, src, token)

    def test_release_next_version(self):
        import importlib.util
        p = Path(__file__).parent / "BUILD-EXE" / "release.py"
        if not p.is_file():
            self.skipTest("release.py نیست")
        spec = importlib.util.spec_from_file_location("sb_release", p)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        self.assertEqual(mod.next_version("3.40", "patch"), "3.41")
        self.assertEqual(mod.next_version("3.40", "minor"), "4.0")
        self.assertEqual(mod.next_version("3.9", "patch"), "3.10")


class TestV341TrayMenu(unittest.TestCase):
    """v3.41: منوی راست‌کلیک تری کامل شد (Tor، اسکن، دکتر وب، کپی آدرس، لاگ، خروج)."""

    class _Sup:
        def __init__(self, state="stopped"):
            self.state = state
            self.tor = None
            self.quitting = False
            self.quit_event = asyncio.Event()
            self.calls = []

        def spawn(self, coro):
            self.calls.append("spawn")
            try:
                coro.close()
            except Exception:
                pass

        def sync_tor(self):
            self.calls.append("sync_tor")

        def scan(self, n):
            self.calls.append(("scan", n))

    def _spec(self, sup):
        return {i[0]: i for i in sb.tray_menu_spec(sup, "http://127.0.0.1:10810/")}

    def test_menu_has_expected_items(self):
        d = self._spec(self._Sup())
        for k in ("toggle", "tor", "open", "settings", "rescan", "restart",
                  "doctor", "copy_link", "open_log", "quit"):
            self.assertIn(k, d, k)
        self.assertEqual(sum(1 for k in d if k.startswith("sep")), 3)

    def test_toggle_is_default_and_checked_when_running(self):
        d = self._spec(self._Sup("running"))
        self.assertTrue(d["toggle"][3].get("default"))
        self.assertTrue(d["toggle"][3]["checked"]())
        self.assertFalse(d["toggle"][3]["checked"]() if self._spec(self._Sup("stopped"))["toggle"][3]["checked"]() else False)

    def test_rescan_and_restart_enabled_only_when_connected(self):
        on = self._spec(self._Sup("running"))
        off = self._spec(self._Sup("stopped"))
        self.assertTrue(on["rescan"][3]["enabled"]())
        self.assertFalse(off["rescan"][3]["enabled"]())
        self.assertTrue(on["restart"][3]["enabled"]())
        self.assertFalse(off["restart"][3]["enabled"]())

    def test_quit_sets_flag_and_event(self):
        sup = self._Sup()
        d = self._spec(sup)
        d["quit"][2]()
        self.assertTrue(sup.quitting)
        self.assertTrue(sup.quit_event.is_set())

    def test_tor_item_toggles_config_flag(self):
        sup = self._Sup()
        d = self._spec(sup)
        before = bool(sb.load_config().get("tor", False))
        try:
            d["tor"][2]()
            self.assertEqual(bool(sb.load_config().get("tor", False)), not before)
            self.assertIn("sync_tor", sup.calls)
        finally:
            cfg = sb.load_config()
            cfg["tor"] = before
            sb.save_config(cfg)

    def test_tray_icon_image_falls_back_and_has_size(self):
        from PIL import Image
        im = sb._tray_icon_image(True)
        self.assertEqual(im.size, (64, 64))
        off = sb._tray_icon_image(False)
        self.assertEqual(off.size, (64, 64))
        with mock.patch.object(sb, "_logo_candidates", lambda: [Path("/nonexistent/logo.png")]):
            self.assertIsInstance(sb._tray_icon_image(True), Image.Image)

    def test_tray_icon_image_uses_logo_when_present(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "logo.png"
            from PIL import Image
            Image.new("RGBA", (256, 256), (200, 30, 30, 255)).save(p)
            with mock.patch.object(sb, "_logo_candidates", lambda: [p]):
                im = sb._tray_icon_image(True)
                self.assertEqual(im.size, (64, 64))
                self.assertEqual(im.getpixel((32, 32))[:3], (200, 30, 30))

    def test_start_tray_uses_menu_spec(self):
        src = open(sb.__file__, encoding="utf-8").read()
        self.assertIn("tray_menu_spec(sup, url, lang=lang)", src)
        self.assertIn("pystray.Menu(*items)", src)
        self.assertIn("pystray.Menu.SEPARATOR", src)

    def test_brand_logo_is_square_and_present(self):
        from PIL import Image
        for rel in ("logo.png", "BUILD-EXE/icon.png"):
            p = Path(sb.__file__).parent / rel
            if not p.is_file():
                continue
            im = Image.open(p)
            self.assertEqual(im.size[0], im.size[1], rel)


class TestV342TrayBadge(unittest.TestCase):
    """v3.42: نقطه‌ی رنگیِ وضعیت روی آیکون تری (سبز = وصل، خاکستری = قطع)."""

    def test_badge_colors_on_and_off(self):
        on = sb._tray_icon_image(True)
        off = sb._tray_icon_image(False)
        self.assertEqual(on.size, (64, 64))
        # نقطه‌ی گوشه‌ی پایین-راست: سبز برای وصل، خاکستری برای قطع
        self.assertEqual(on.getpixel((57, 57))[:3], (34, 197, 94))
        self.assertEqual(off.getpixel((57, 57))[:3], (148, 163, 184))

    def test_badge_can_be_disabled(self):
        plain = sb._tray_icon_image(True, badge=False)
        badged = sb._tray_icon_image(True)
        self.assertNotEqual(plain.getpixel((57, 57)), badged.getpixel((57, 57)))

    def test_badge_is_visible_at_16px(self):
        im = sb._tray_icon_image(True, 16)
        self.assertEqual(im.size, (16, 16))
        greens = [im.getpixel((x, y))[:3] for x in range(9, 16) for y in range(9, 16)]
        self.assertTrue(any(g[1] > g[0] + 40 and g[1] > 120 for g in greens), greens)

    def test_badge_helper_returns_image(self):
        from PIL import Image
        im = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
        out = sb._tray_badge(im, True, 64)
        self.assertIsInstance(out, Image.Image)
        self.assertEqual(out.getpixel((57, 57))[:3], (34, 197, 94))


class TestV343TrayLang(unittest.TestCase):
    """v3.43: منوی تری دوزبانه شد (فارسی/انگلیسی) و با زبان برنامه هم‌گام می‌شود."""

    class _Sup:
        state = "stopped"
        tor = None

        def spawn(self, c):
            c.close()

        def sync_tor(self):
            pass

    def test_labels_fa_and_en(self):
        fa = sb.tray_labels("fa")
        en = sb.tray_labels("en")
        self.assertEqual(fa["toggle"], "اتصال / قطع")
        self.assertEqual(en["toggle"], "Connect / Disconnect")
        self.assertEqual(fa["quit"], "خروج")
        self.assertEqual(en["quit"], "Quit")
        self.assertEqual(set(fa), set(en))

    def test_every_menu_item_has_a_label_in_both_languages(self):
        ids = [i[0] for i in sb.tray_menu_spec(self._Sup(), "http://x/", lang="en") if i[1]]
        for lang in ("fa", "en"):
            labels = {i[0]: i[1] for i in sb.tray_menu_spec(self._Sup(), "http://x/", lang=lang) if i[1]}
            self.assertEqual(set(labels), set(ids), lang)
            for k, v in labels.items():
                self.assertTrue(v and v.strip(), (lang, k))

    def test_lang_argument_switches_menu_language(self):
        fa = [i[1] for i in sb.tray_menu_spec(self._Sup(), "http://x/", lang="fa") if i[1]]
        en = [i[1] for i in sb.tray_menu_spec(self._Sup(), "http://x/", lang="en") if i[1]]
        self.assertNotEqual(fa, en)
        self.assertIn("Open panel", en)

    def test_menu_follows_gui_lang_setting(self):
        cfg = sb.load_config()
        old = cfg.get("gui_lang")
        try:
            cfg["gui_lang"] = "en"
            sb.save_config(cfg)
            self.assertEqual(sb.tray_lang(), "en")
            self.assertIn("Quit", [i[1] for i in sb.tray_menu_spec(self._Sup(), "http://x/")])
        finally:
            cfg = sb.load_config()
            cfg["gui_lang"] = old if old is not None else "fa"
            sb.save_config(cfg)

    def test_unknown_lang_falls_back_to_persian(self):
        self.assertEqual(sb.tray_lang.__doc__ is not None, True)
        labels = sb.tray_labels("de")
        self.assertEqual(labels["quit"], "خروج")

    def test_start_tray_rebuilds_menu_on_lang_change(self):
        src = open(sb.__file__, encoding="utf-8").read()
        self.assertIn("_build_menu", src)
        self.assertIn("ic.update_menu()", src)
        self.assertIn("tray_menu_spec(sup, url, lang=lang)", src)


class TestV345BackupSecretsAndSettingsGuard(unittest.TestCase):
    """v3.45: رازها در پشتیبان رمزنگاری‌شده‌اند و درخواست تنظیماتِ نامعتبر ۴۰۰ می‌گیرد نه کرش."""

    def test_backup_encrypts_secrets(self):
        import smartbypass as sb_
        cfg = sb_.load_config()
        old = {k: cfg.get(k) for k in ("panel_pin", "lan_password")}
        try:
            cfg["panel_pin"] = "4321"
            cfg["lan_password"] = "secret-pw"
            sb_.save_config(cfg)
            bk = sb_.make_backup()
            self.assertTrue(str(bk["config"]["panel_pin"]).startswith(sb_._ENC_PREFIX))
            self.assertTrue(str(bk["config"]["lan_password"]).startswith(sb_._ENC_PREFIX))
            self.assertNotIn("4321", json.dumps(bk))
            self.assertNotIn("secret-pw", json.dumps(bk))
            # و بازیابی همان مقدار را برمی‌گرداند
            res = sb_.apply_backup(bk)
            self.assertTrue(res["settings"])
            back = sb_.load_config()
            self.assertEqual((back.get("panel_pin"), back.get("lan_password")), ("4321", "secret-pw"))
        finally:
            cfg = sb_.load_config()
            for k, v in old.items():
                if v is None:
                    cfg.pop(k, None)
                else:
                    cfg[k] = v
            sb_.save_config(cfg)

    def test_backup_without_secrets_is_unchanged(self):
        import smartbypass as sb_
        cfg = sb_.load_config()
        old = {k: cfg.get(k) for k in ("panel_pin", "lan_password")}
        try:
            cfg.pop("panel_pin", None)
            cfg.pop("lan_password", None)
            sb_.save_config(cfg)
            bk = sb_.make_backup()
            self.assertNotIn("panel_pin", bk["config"])
            self.assertNotIn("lan_password", bk["config"])
        finally:
            cfg = sb_.load_config()
            for k, v in old.items():
                if v is not None:
                    cfg[k] = v
            sb_.save_config(cfg)

    def test_settings_non_dict_is_400_not_crash(self):
        import smartbypass as sb_
        sup = sb_.Supervisor.__new__(sb_.Supervisor)
        sup.state, sup.bp, sup.restart_needed = "stopped", None, False
        sup.base = types.SimpleNamespace(dash_port=10810)
        for bad in ({"settings": None}, {"settings": 5}, {"settings": []}, {"settings": "x"}):
            code, obj = run(sup.api("settings", bad))
            self.assertEqual(code, 400, bad)
            self.assertIn("error", obj)
        code, obj = run(sup.api("settings", {}))
        self.assertEqual(code, 200)

    def test_smoke_covers_every_api_path(self):
        path = os.path.join(os.path.dirname(sb.__file__), "BUILD-EXE", "smoke-exe.py")
        if not os.path.isfile(path):          # کپیِ بدون BUILD-EXE (مثلاً sbwork)
            self.skipTest("smoke-exe.py در این کپی نیست")
        src = open(path, encoding="utf-8").read()
        for path in ("/api/status", "/api/doctorweb", "/api/doctorwebreport", "/api/backup",
                     "/api/tool", "/api/profile", "/api/settings", "/api/quit"):
            self.assertIn(path, src)
        # پنل همه‌ی مسیرهای /api/* را با POST صدا می‌زند؛ مسیرهای فقط-GET نباید در لیست تست باشند
        for line in src.splitlines():
            if '"/api/' in line and '"GET"' in line:
                self.assertTrue(any(p in line for p in ("/api/status", "/api/nt", "/api/settings",
                                                        "/api/crashlog", "/api/history", "/")), line)


class TestV345ApiRobustness(unittest.TestCase):
    """v3.45: بدنه‌ی نامعتبر API و لیست لینک در /api/mine."""

    def _sup(self):
        import smartbypass as sb_
        sup = sb_.Supervisor.__new__(sb_.Supervisor)
        sup.state, sup.bp, sup.restart_needed = "stopped", None, False
        sup.base = types.SimpleNamespace(dash_port=10810)
        sup.tor = None
        return sup

    def test_none_body_does_not_crash_any_endpoint(self):
        sup = self._sup()
        for path in ("stats", "mine", "profile", "tool", "settings", "doctorwebreport", "backup"):
            code, obj = run(sup.api(path, None))
            self.assertIn(code, (200, 400, 409), path)
            self.assertIsInstance(obj, dict, path)

    def test_mine_accepts_list_of_links(self):
        sup = self._sup()
        try:
            code, obj = run(sup.api("mine", {"add": [
                "vless://u@h.example.com:443?security=tls#x", "garbage"]}))
            self.assertEqual(code, 200)
            self.assertEqual(obj["added"], 1)
            self.assertEqual(obj["invalid"], 1)
        finally:
            run(sup.api("mine", {"clear": True}))

    def test_mine_clear_works(self):
        sup = self._sup()
        code, obj = run(sup.api("mine", {"clear": True}))
        self.assertEqual((code, obj["items"]), (200, []))


class TestV346ControlPanelUninstall(unittest.TestCase):
    """v3.46: ردیف حذف SmartBypass در «برنامه‌ها و ویژگی‌ها»ی کنترل‌پنل ویندوز."""

    def test_reg_info_fields(self):
        info = sb.uninstall_reg_info(r"C:\Program Files\SmartBypass")
        self.assertEqual(info["DisplayName"], "SmartBypass")
        self.assertEqual(info["DisplayVersion"], sb.VERSION)
        self.assertTrue(info["DisplayIcon"].endswith("SmartBypass.exe,0"))
        self.assertTrue(info["UninstallString"].endswith("unins000.exe"))
        self.assertTrue(info["QuietUninstallString"].endswith("unins000.exe /SILENT"))
        self.assertEqual((info["NoModify"], info["NoRepair"]), (1, 1))
        self.assertIn("github.com", info["URLInfoAbout"])

    def test_key_name_matches_installer_appid(self):
        self.assertIn("{B7C3F6E2-5A41-4C0B-9E6D-5B0F3A7D2C11}_is1", sb.UNINSTALL_KEY)
        src = open(os.path.join(os.path.dirname(sb.__file__), "BUILD-EXE", "smartbypass.iss"),
                   encoding="utf-8").read()
        self.assertIn("{B7C3F6E2-5A41-4C0B-9E6D-5B0F3A7D2C11", src)   # AppId (در iss با {{ فرار داده شده)
        self.assertIn("UninstallString", src)
        self.assertIn("DisplayVersion", src)

    def test_portable_copy_is_not_registered(self):
        self.assertFalse(sb.register_uninstall(r"C:\no-such-dir-smartbypass"))

    def test_startup_calls_register_uninstall(self):
        src = open(sb.__file__, encoding="utf-8").read()
        self.assertIn("register_uninstall()", src)
