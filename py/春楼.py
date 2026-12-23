from __future__ import annotations
import base64
import json
import os
import re
import sys
import tempfile
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlencode, urlparse
import requests

try:
    import urllib3
    urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
except Exception:
    pass
try:
    from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
except ImportError:
    Cipher = algorithms = modes = None
try:
    from Crypto.Cipher import AES as CryptoAES
except ImportError:
    CryptoAES = None
try:
    from base.spider import Spider as _BaseSpider
except Exception:
    try:
        sys.path.append("..")
        from base.spider import Spider as _BaseSpider
    except Exception:
        class _BaseSpider:
            pass

if Cipher is not None:
    AES_BACKEND = "cryptography"
elif CryptoAES is not None:
    AES_BACKEND = "pycryptodome"
else:
    AES_BACKEND = "none"

_BRAND_B64 = "VEct54G16aOO"
SITE = "https://chunlou.tv"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36"
MEDIA_UA = UA
CATEGORY_TREE = json.loads('[{"type_id": "all", "type_name": "全部", "subcategories": null, "groups": [{"key": "sort", "name": "排序", "value": [["最热", "hot"], ["最新", "new"]]}, {"key": "since", "name": "上新", "value": [["近 7 天", "7"], ["近 30 天", "30"]]}, {"key": "vip", "name": "会员", "value": [["会员特权剧", "pool"], ["会员专享", "only"]]}]}, {"type_id": "首发", "type_name": "首发", "subcategories": null, "groups": [{"key": "sort", "name": "排序", "value": [["最热", "hot"], ["最新", "new"]]}, {"key": "since", "name": "上新", "value": [["近 7 天", "7"], ["近 30 天", "30"]]}, {"key": "vip", "name": "会员", "value": [["会员特权剧", "pool"], ["会员专享", "only"]]}]}, {"type_id": "熟女", "type_name": "熟女", "subcategories": null, "groups": [{"key": "sort", "name": "排序", "value": [["最热", "hot"], ["最新", "new"]]}, {"key": "since", "name": "上新", "value": [["近 7 天", "7"], ["近 30 天", "30"]]}, {"key": "vip", "name": "会员", "value": [["会员特权剧", "pool"], ["会员专享", "only"]]}]}, {"type_id": "出轨", "type_name": "出轨", "subcategories": null, "groups": [{"key": "sort", "name": "排序", "value": [["最热", "hot"], ["最新", "new"]]}, {"key": "since", "name": "上新", "value": [["近 7 天", "7"], ["近 30 天", "30"]]}, {"key": "vip", "name": "会员", "value": [["会员特权剧", "pool"], ["会员专享", "only"]]}]}, {"type_id": "办公室", "type_name": "办公室", "subcategories": null, "groups": [{"key": "sort", "name": "排序", "value": [["最热", "hot"], ["最新", "new"]]}, {"key": "since", "name": "上新", "value": [["近 7 天", "7"], ["近 30 天", "30"]]}, {"key": "vip", "name": "会员", "value": [["会员特权剧", "pool"], ["会员专享", "only"]]}]}, {"type_id": "保姆", "type_name": "保姆", "subcategories": null, "groups": [{"key": "sort", "name": "排序", "value": [["最热", "hot"], ["最新", "new"]]}, {"key": "since", "name": "上新", "value": [["近 7 天", "7"], ["近 30 天", "30"]]}, {"key": "vip", "name": "会员", "value": [["会员特权剧", "pool"], ["会员专享", "only"]]}]}, {"type_id": "邻居", "type_name": "邻居", "subcategories": null, "groups": [{"key": "sort", "name": "排序", "value": [["最热", "hot"], ["最新", "new"]]}, {"key": "since", "name": "上新", "value": [["近 7 天", "7"], ["近 30 天", "30"]]}, {"key": "vip", "name": "会员", "value": [["会员特权剧", "pool"], ["会员专享", "only"]]}]}, {"type_id": "度假", "type_name": "度假", "subcategories": null, "groups": [{"key": "sort", "name": "排序", "value": [["最热", "hot"], ["最新", "new"]]}, {"key": "since", "name": "上新", "value": [["近 7 天", "7"], ["近 30 天", "30"]]}, {"key": "vip", "name": "会员", "value": [["会员特权剧", "pool"], ["会员专享", "only"]]}]}, {"type_id": "都市", "type_name": "都市", "subcategories": null, "groups": [{"key": "sort", "name": "排序", "value": [["最热", "hot"], ["最新", "new"]]}, {"key": "since", "name": "上新", "value": [["近 7 天", "7"], ["近 30 天", "30"]]}, {"key": "vip", "name": "会员", "value": [["会员特权剧", "pool"], ["会员专享", "only"]]}]}, {"type_id": "职场制服", "type_name": "职场制服", "subcategories": null, "groups": [{"key": "sort", "name": "排序", "value": [["最热", "hot"], ["最新", "new"]]}, {"key": "since", "name": "上新", "value": [["近 7 天", "7"], ["近 30 天", "30"]]}, {"key": "vip", "name": "会员", "value": [["会员特权剧", "pool"], ["会员专享", "only"]]}]}, {"type_id": "婚恋家庭", "type_name": "婚恋家庭", "subcategories": null, "groups": [{"key": "sort", "name": "排序", "value": [["最热", "hot"], ["最新", "new"]]}, {"key": "since", "name": "上新", "value": [["近 7 天", "7"], ["近 30 天", "30"]]}, {"key": "vip", "name": "会员", "value": [["会员特权剧", "pool"], ["会员专享", "only"]]}]}, {"type_id": "豪门逆袭", "type_name": "豪门逆袭", "subcategories": null, "groups": [{"key": "sort", "name": "排序", "value": [["最热", "hot"], ["最新", "new"]]}, {"key": "since", "name": "上新", "value": [["近 7 天", "7"], ["近 30 天", "30"]]}, {"key": "vip", "name": "会员", "value": [["会员特权剧", "pool"], ["会员专享", "only"]]}]}, {"type_id": "青春恋爱", "type_name": "青春恋爱", "subcategories": null, "groups": [{"key": "sort", "name": "排序", "value": [["最热", "hot"], ["最新", "new"]]}, {"key": "since", "name": "上新", "value": [["近 7 天", "7"], ["近 30 天", "30"]]}, {"key": "vip", "name": "会员", "value": [["会员特权剧", "pool"], ["会员专享", "only"]]}]}, {"type_id": "豪门", "type_name": "豪门", "subcategories": null, "groups": [{"key": "sort", "name": "排序", "value": [["最热", "hot"], ["最新", "new"]]}, {"key": "since", "name": "上新", "value": [["近 7 天", "7"], ["近 30 天", "30"]]}, {"key": "vip", "name": "会员", "value": [["会员特权剧", "pool"], ["会员专享", "only"]]}]}, {"type_id": "古风", "type_name": "古风", "subcategories": null, "groups": [{"key": "sort", "name": "排序", "value": [["最热", "hot"], ["最新", "new"]]}, {"key": "since", "name": "上新", "value": [["近 7 天", "7"], ["近 30 天", "30"]]}, {"key": "vip", "name": "会员", "value": [["会员特权剧", "pool"], ["会员专享", "only"]]}]}, {"type_id": "奇幻", "type_name": "奇幻", "subcategories": null, "groups": [{"key": "sort", "name": "排序", "value": [["最热", "hot"], ["最新", "new"]]}, {"key": "since", "name": "上新", "value": [["近 7 天", "7"], ["近 30 天", "30"]]}, {"key": "vip", "name": "会员", "value": [["会员特权剧", "pool"], ["会员专享", "only"]]}]}, {"type_id": "欧美", "type_name": "欧美", "subcategories": null, "groups": [{"key": "sort", "name": "排序", "value": [["最热", "hot"], ["最新", "new"]]}, {"key": "since", "name": "上新", "value": [["近 7 天", "7"], ["近 30 天", "30"]]}, {"key": "vip", "name": "会员", "value": [["会员特权剧", "pool"], ["会员专享", "only"]]}]}, {"type_id": "同性", "type_name": "同性", "subcategories": null, "groups": [{"key": "sort", "name": "排序", "value": [["最热", "hot"], ["最新", "new"]]}, {"key": "since", "name": "上新", "value": [["近 7 天", "7"], ["近 30 天", "30"]]}, {"key": "vip", "name": "会员", "value": [["会员特权剧", "pool"], ["会员专享", "only"]]}]}]')
LEGACY_TID = {}
CAT_COUNTS = {'首发': 43, '熟女': 88, '出轨': 103, '办公室': 23, '保姆': 4, '邻居': 21, '度假': 13, '都市': 159, '职场制服': 80, '婚恋家庭': 45, '豪门逆袭': 33, '青春恋爱': 42, '豪门': 18, '古风': 114, '奇幻': 135, '欧美': 13, '同性': 1}
TOTAL_DRAMAS = 570
SB = "https://grzjuztzhrexhvmetnvd.supabase.co"
SB_KEY = "sb_publishable_MZmcyXUk8aPRXZpLuAnjrw_O0RP4-_7"
MEDIA = "https://hls.chunlou.tv"
QUALITY_ORDER = ("1080", "720", "540", "480", "360")
_CACHE_DIR = None
_CACHE_MAX_FILES = 8
_CACHE_MAX_BYTES = 400 * 1024 * 1024
_CACHE_MAX_AGE = 6 * 3600
_STREAM_PORT = 0


class _PureAES128:
    _S = (
        99,124,119,123,242,107,111,197,48,1,103,43,254,215,171,118,202,130,201,125,250,89,71,240,
        173,212,162,175,156,164,114,192,183,253,147,38,54,63,247,204,52,165,229,241,113,216,49,21,
        4,199,35,195,24,150,5,154,7,18,128,226,235,39,178,117,9,131,44,26,27,110,90,160,82,59,214,
        179,41,227,47,132,83,209,0,237,32,252,177,91,106,203,190,57,74,76,88,207,208,239,170,251,67,
        77,51,133,69,249,2,127,80,60,159,168,81,163,64,143,146,157,56,245,188,182,218,33,16,255,243,
        210,205,12,19,236,95,151,68,23,196,167,126,61,100,93,25,115,96,129,79,220,34,42,144,136,70,
        238,184,20,222,94,11,219,224,50,58,10,73,6,36,92,194,211,172,98,145,149,228,121,231,200,55,
        109,141,213,78,169,108,86,244,234,101,122,174,8,186,120,37,46,28,166,180,198,232,221,116,31,
        75,189,139,138,112,62,181,102,72,3,246,14,97,53,87,185,134,193,29,158,225,248,152,17,105,
        217,142,148,155,30,135,233,206,85,40,223,140,161,137,13,191,230,66,104,65,153,45,15,176,84,
        187,22
    )
    _RCON = (0x00,0x01,0x02,0x04,0x08,0x10,0x20,0x40,0x80,0x1B,0x36)

    def __init__(self, key):
        if len(key) != 16:
            raise ValueError("AES-128 only")
        self._rk = self._expand(key)

    def _expand(self, key):
        s = self._S
        w = list(key)
        for i in range(4, 44):
            t0, t1, t2, t3 = w[-4], w[-3], w[-2], w[-1]
            if i % 4 == 0:
                t0, t1, t2, t3 = s[t1], s[t2], s[t3], s[t0]
                t0 ^= self._RCON[i // 4]
            base = (i - 4) * 4
            w.extend((w[base] ^ t0, w[base + 1] ^ t1, w[base + 2] ^ t2, w[base + 3] ^ t3))
        return w

    @staticmethod
    def _xtime(a):
        return ((a << 1) ^ 0x1B) & 0xFF if (a & 0x80) else ((a << 1) & 0xFF)

    def encrypt_block(self, block):
        s = list(block)
        rk = self._rk
        for i in range(16):
            s[i] ^= rk[i]
        for rnd in range(1, 10):
            s = [self._S[b] for b in s]
            s = [s[0], s[5], s[10], s[15], s[4], s[9], s[14], s[3],
                 s[8], s[13], s[2], s[7], s[12], s[1], s[6], s[11]]
            for c in range(4):
                i = c * 4
                a, b, c0, d = s[i], s[i + 1], s[i + 2], s[i + 3]
                t = a ^ b ^ c0 ^ d
                u = a
                a ^= t ^ self._xtime(a ^ b)
                b ^= t ^ self._xtime(b ^ c0)
                c0 ^= t ^ self._xtime(c0 ^ d)
                d ^= t ^ self._xtime(d ^ u)
                s[i], s[i + 1], s[i + 2], s[i + 3] = a, b, c0, d
            off = rnd * 16
            for i in range(16):
                s[i] ^= rk[off + i]
        s = [self._S[b] for b in s]
        s = [s[0], s[5], s[10], s[15], s[4], s[9], s[14], s[3],
             s[8], s[13], s[2], s[7], s[12], s[1], s[6], s[11]]
        for i in range(16):
            s[i] ^= rk[160 + i]
        return bytes(s)

    def decrypt_block(self, block):
        def mul(a, b):
            p = 0
            for _ in range(8):
                if b & 1:
                    p ^= a
                hi = a & 0x80
                a = (a << 1) & 0xFF
                if hi:
                    a ^= 0x1B
                b >>= 1
            return p

        s = list(block)
        rk = self._rk
        for i in range(16):
            s[i] ^= rk[160 + i]
        for rnd in range(9, 0, -1):
            s = [s[0], s[13], s[10], s[7], s[4], s[1], s[14], s[11],
                 s[8], s[5], s[2], s[15], s[12], s[9], s[6], s[3]]
            s = [self._SI[b] for b in s]
            off = rnd * 16
            for i in range(16):
                s[i] ^= rk[off + i]
            for c in range(4):
                i = c * 4
                a, b, c0, d = s[i], s[i + 1], s[i + 2], s[i + 3]
                s[i] = mul(a, 0x0E) ^ mul(b, 0x0B) ^ mul(c0, 0x0D) ^ mul(d, 0x09)
                s[i + 1] = mul(a, 0x09) ^ mul(b, 0x0E) ^ mul(c0, 0x0B) ^ mul(d, 0x0D)
                s[i + 2] = mul(a, 0x0D) ^ mul(b, 0x09) ^ mul(c0, 0x0E) ^ mul(d, 0x0B)
                s[i + 3] = mul(a, 0x0B) ^ mul(b, 0x0D) ^ mul(c0, 0x09) ^ mul(d, 0x0E)
        s = [s[0], s[13], s[10], s[7], s[4], s[1], s[14], s[11],
             s[8], s[5], s[2], s[15], s[12], s[9], s[6], s[3]]
        s = [self._SI[b] for b in s]
        for i in range(16):
            s[i] ^= rk[i]
        return bytes(s)


_PureAES128._SI = tuple({v: i for i, v in enumerate(_PureAES128._S)}[i] for i in range(256))


def _aes_is_fast():
    return AES_BACKEND in ("cryptography", "pycryptodome")


def _pure_ctr_decrypt(key, counter, data):
    if not data:
        return b""
    counter = counter[:16].ljust(16, b"\0") if len(counter) >= 16 else counter.ljust(16, b"\0")
    aes = _PureAES128(key)
    ctr = int.from_bytes(counter, "big")
    out = bytearray()
    for offset in range(0, len(data), 16):
        ks = aes.encrypt_block(ctr.to_bytes(16, "big"))
        ctr = (ctr + 1) & ((1 << 128) - 1)
        chunk = data[offset:offset + 16]
        out.extend(c ^ k for c, k in zip(chunk, ks))
    return bytes(out)


def _pure_cbc_decrypt(key, iv, data):
    if not data:
        return b""
    if len(data) % 16:
        data = data[:len(data) - (len(data) % 16)]
    aes = _PureAES128(key)
    prev = (iv[:16] if len(iv) >= 16 else iv).ljust(16, b"\0")
    out = bytearray()
    for i in range(0, len(data), 16):
        block = data[i:i + 16]
        dec = aes.decrypt_block(block)
        out.extend(d ^ p for d, p in zip(dec, prev))
        prev = block
    return bytes(out)


def _aes_ctr_decrypt(key, counter, data):
    if AES_BACKEND == "cryptography":
        decryptor = Cipher(algorithms.AES(key), modes.CTR(counter)).decryptor()
        return decryptor.update(data) + decryptor.finalize()
    if AES_BACKEND == "pycryptodome":
        return CryptoAES.new(key, CryptoAES.MODE_CTR, nonce=b"", initial_value=counter).decrypt(data)
    return _pure_ctr_decrypt(key, counter, data)


def _aes_cbc_decrypt(key, iv, data):
    if AES_BACKEND == "cryptography":
        decryptor = Cipher(algorithms.AES(key), modes.CBC(iv)).decryptor()
        return decryptor.update(data) + decryptor.finalize()
    if AES_BACKEND == "pycryptodome":
        return CryptoAES.new(key, CryptoAES.MODE_CBC, iv).decrypt(data)
    return _pure_cbc_decrypt(key, iv, data)


def _cache_dir():
    global _CACHE_DIR
    if _CACHE_DIR and os.path.isdir(_CACHE_DIR):
        return _CACHE_DIR
    roots = (
        "/data/user/0/com.fongmi.android.oktv/cache",
        "/data/data/com.fongmi.android.oktv/cache",
        "/data/user/0/com.fongmi.android.tv/cache",
        "/data/data/com.fongmi.android.tv/cache",
        "/sdcard/Android/data/com.fongmi.android.oktv/cache",
        "/sdcard/Android/data/com.fongmi.android.tv/cache",
        "/sdcard/Download",
    )
    candidates = [os.path.join(root, "spider_cache") for root in roots]
    try:
        candidates.append(os.path.join(tempfile.gettempdir(), "spider_cache"))
    except Exception:
        pass
    try:
        candidates.append(os.path.join(os.getcwd(), "spider_cache"))
    except Exception:
        pass
    for path in candidates:
        try:
            os.makedirs(path, exist_ok=True)
            test = os.path.join(path, ".w")
            with open(test, "wb") as fh:
                fh.write(b"1")
            os.remove(test)
            _CACHE_DIR = path
            return path
        except Exception:
            continue
    _CACHE_DIR = tempfile.mkdtemp(prefix="spider_cache_")
    return _CACHE_DIR


def _get(url, headers=None, timeout=12, attempts=2):
    h = {"User-Agent": UA, "Accept-Language": "zh-CN,zh;q=0.9"}
    if headers:
        h.update(headers)
    last = None
    for i in range(attempts):
        try:
            r = requests.get(url, headers=h, timeout=timeout)
            r.raise_for_status()
            r.encoding = r.encoding or "utf-8"
            if not r.text:
                raise RuntimeError("empty response")
            return r.text
        except Exception as err:
            last = err
            time.sleep(0.6 * (i + 1))
    raise RuntimeError("fetch failed: %s %s" % (url, last))


def _brand():
    return base64.b64decode(_BRAND_B64).decode("utf-8")


def _brand_mark(remark):
    brand = _brand()
    text = re.sub(r"[\s\u3000\u00a0]+", " ", str(remark or "")).strip()
    if not text:
        return brand
    if text.startswith(brand):
        return text
    return brand + " · " + text


def _stamp(result):
    rows = result.get("list") if isinstance(result, dict) else None
    if isinstance(rows, list):
        for row in rows:
            if isinstance(row, dict):
                row["vod_remarks"] = _brand_mark(row.get("vod_remarks"))
    return result


def _item(x):
    x = x or {}
    return {
        "vod_id": str(x.get("vod_id") or ""),
        "vod_name": str(x.get("vod_name") or ""),
        "vod_pic": str(x.get("vod_pic") or ""),
        "vod_remarks": _brand_mark(x.get("vod_remarks")),
        "vod_content": str(x.get("vod_content") or ""),
    }


def _media_total(vid):
    return 0


def _media_range(vid, start, end):
    return b""


def _stream_params(path):
    parsed = urlparse(path)
    q = parse_qs(parsed.query)
    vid = (q.get("vid") or q.get("id") or [""])[0]
    if not vid:
        vid = parsed.path.rsplit("/", 1)[-1].split(".")[0]
    return {"vid": vid, "q": (q.get("q") or [""])[0]}


def _parse_range(value, total):
    text = str(value or "").strip().lower()
    if not text.startswith("bytes=") or not total:
        return None
    spec = text[6:].split(",")[0].strip()
    if "-" not in spec:
        return None
    left, right = spec.split("-", 1)
    if not left:
        if not right.isdigit():
            return None
        length = min(int(right), total)
        return (total - length, total - 1) if length else "unsatisfiable"
    if not left.isdigit():
        return None
    start = int(left)
    end = int(right) if right.isdigit() else total - 1
    end = min(end, total - 1)
    if start >= total or start > end:
        return "unsatisfiable"
    return start, end


class _StreamHandler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *args):
        return None

    def _fail(self, code, message):
        self.send_response(code)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Content-Length", str(len(message)))
        self.send_header("Connection", "close")
        self.end_headers()
        try:
            self.wfile.write(message)
        except OSError:
            pass

    def do_HEAD(self):
        self._serve(False)

    def do_GET(self):
        self._serve(True)

    def _serve(self, body):
        route = urlparse(self.path).path
        if not route.endswith(".mp4"):
            self._fail(404, b"not found")
            return
        params = _stream_params(self.path)
        total = _media_total(params["vid"])
        if not params["vid"] or not total:
            self._fail(502, b"media session failed")
            return
        requested = _parse_range(self.headers.get("Range"), total)
        if requested == "unsatisfiable":
            self.send_response(416)
            self.send_header("Content-Range", "bytes */%d" % total)
            self.send_header("Content-Length", "0")
            self.send_header("Connection", "close")
            self.end_headers()
            return
        start, end = requested if requested else (0, total - 1)
        data = _media_range(params["vid"], start, end) if body else b""
        self.send_response(206 if requested else 200)
        self.send_header("Content-Type", "video/mp4")
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Content-Length", str(len(data)))
        if requested:
            self.send_header("Content-Range", "bytes %d-%d/%d" % (start, end, total))
        self.end_headers()
        if body and data:
            try:
                self.wfile.write(data)
            except Exception:
                self.close_connection = True


def _start_stream_server():
    global _STREAM_PORT
    if _STREAM_PORT:
        return _STREAM_PORT
    for port in range(9990, 10000):
        try:
            server = ThreadingHTTPServer(("127.0.0.1", port), _StreamHandler)
        except OSError:
            continue
        server.daemon_threads = True
        threading.Thread(target=server.serve_forever, daemon=True).start()
        _STREAM_PORT = port
        return port
    return 0


def _api(path, params=None):
    headers = {"User-Agent": UA, "apikey": SB_KEY, "Authorization": "Bearer " + SB_KEY, "Origin": SITE, "Referer": SITE + "/browse"}
    last = None
    for i in range(2):
        try:
            r = requests.get(SB + path, headers=headers, params=params or {}, timeout=15, verify=False)
            r.raise_for_status()
            return r.json()
        except Exception as err:
            last = err
            time.sleep(0.5 * (i + 1))
    raise RuntimeError("api failed: %s %s" % (path, last))


def _title(row):
    t = row.get("title_i18n") or {}
    if isinstance(t, dict):
        return str(t.get("zh") or t.get("zh-Hant") or t.get("en") or row.get("slug") or "")
    return str(t or row.get("slug") or "")


def _desc(row):
    t = row.get("desc_i18n") or {}
    if isinstance(t, dict):
        return str(t.get("zh") or t.get("zh-Hant") or t.get("en") or "")
    return str(t or "")


def _pic(row):
    path = row.get("poster_path") or row.get("cover_path") or row.get("banner_path") or ""
    return (MEDIA + "/cover/" + str(path).lstrip("/")) if path else ""


def _card(row):
    eps = row.get("ep_count")
    free = row.get("free_ep_count")
    if free is None:
        free = row.get("free_episodes")
    if row.get("vip_only"):
        remark = "VIP专享"
        if eps:
            remark = "%s集 · VIP专享" % eps
    elif eps:
        remark = "%s集" % eps
        if free:
            remark += " · 前%s集免费" % free
    else:
        remark = "更新中"
    cats = row.get("categories") or []
    tags = row.get("tags") or []
    return {
        "vod_id": str(row.get("slug") or row.get("id") or ""),
        "vod_name": _title(row),
        "vod_pic": _pic(row),
        "vod_remarks": _brand_mark(remark),
        "vod_year": str(row.get("created_at") or "")[:4],
        "vod_area": " ".join([str(x) for x in cats]),
        "vod_content": _desc(row) or " ".join([str(x) for x in tags]),
    }


def _browse(params, page):
    rows = []
    cursor = None
    for _ in range(max(1, page)):
        q = dict(params)
        q["p_limit"] = 24
        if cursor:
            q.update(cursor)
        rows = _api("/rest/v1/rpc/browse_dramas", q) or []
        if len(rows) < 24:
            break
        last = rows[-1]
        cursor = {"p_after_sort": last.get("sort_order"), "p_after_created": last.get("created_at"), "p_after_id": last.get("id")}
        if params.get("p_sort") == "hot":
            cursor["p_after_heat"] = last.get("heat") or 0
    return rows


def _extend_dict(extend):
    if isinstance(extend, str) and extend:
        try:
            extend = json.loads(extend)
        except Exception:
            extend = {}
    return extend if isinstance(extend, dict) else {}


class Spider(_BaseSpider):
    def getName(self):
        return "春楼"

    def isVideoFormat(self, url):
        u = str(url or "").lower()
        return any(k in u for k in (".mp4", ".m3u8", "video_mp4", "mime_type=video"))

    def manualVideoCheck(self):
        return False

    def getDependence(self):
        return []

    def download(self, path, url):
        return ""

    def liveContent(self):
        return {}

    def isVPAYard(self, flag):
        return False

    def action(self, action):
        return ""

    def init(self, extend=""):
        return None

    def destroy(self):
        return None

    def homeContent(self, filter):
        class_list = [
            {"type_id": c["type_id"], "type_name": c["type_name"]}
            for c in CATEGORY_TREE
        ]
        filters = {}
        for c in CATEGORY_TREE:
            groups = []
            source_groups = []
            if c.get("subcategories"):
                source_groups.append(c["subcategories"])
            source_groups.extend(c.get("groups", []))
            for g in source_groups:
                opts = [{"n": n, "v": v} for n, v in g.get("value", [])]
                if not opts:
                    continue
                values = [{"n": "全部", "v": ""}]
                values += opts
                groups.append({"key": g["key"], "name": g["name"], "value": values})
            filters[c["type_id"]] = groups
        try:
            rows = _browse({}, 1)
        except Exception:
            rows = []
        return _stamp({"class": class_list, "filters": filters, "list": [_card(r) for r in rows]})

    def homeVideoContent(self):
        try:
            rows = _browse({"p_sort": "hot"}, 1)
        except Exception:
            rows = []
        return _stamp({"list": [_card(r) for r in rows]})

    def categoryContent(self, tid, pg, filter, extend):
        try:
            page = max(1, int(pg))
        except (TypeError, ValueError):
            page = 1
        raw = str(tid or "").strip()
        sub = ""
        if "/" in raw:
            raw, sub = raw.split("/", 1)
        base = LEGACY_TID.get(raw, raw)
        if isinstance(extend, str) and extend:
            try:
                extend = json.loads(extend)
            except Exception:
                extend = {}
        params = {}
        groups = []
        for c in CATEGORY_TREE:
            if c["type_id"] == base:
                if c.get("subcategories"):
                    groups.append(c["subcategories"])
                groups.extend(c.get("groups", []))
                break
        ext = _extend_dict(extend)
        for g in groups:
            value = ext.get(g["key"])
            if value:
                params[g["key"]] = str(value).strip()
        query = {}
        if base and base != "all":
            query["p_cat"] = base
        if params.get("sort") in ("hot", "new"):
            query["p_sort"] = params["sort"]
        if params.get("since") in ("7", "30"):
            import datetime
            days = int(params["since"])
            since = datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(days=days)
            query["p_since"] = since.strftime("%Y-%m-%dT%H:%M:%SZ")
        if params.get("vip") == "pool":
            query["p_vip_pool"] = "true"
        elif params.get("vip") == "only":
            query["p_vip_only"] = "true"
        try:
            rows = _browse(query, page)
        except Exception:
            rows = []
        total = 0
        if not query:
            total = TOTAL_DRAMAS
        elif set(query.keys()) == {"p_cat"}:
            total = CAT_COUNTS.get(base, 0)
        if total:
            pagecount = max(1, (total + 23) // 24)
        else:
            pagecount = page + 1 if len(rows) >= 24 else page
            total = (pagecount - 1) * 24 + len(rows) if rows else 0
        return _stamp({"page": page, "pagecount": pagecount, "limit": 24, "total": total, "list": [_card(r) for r in rows]})

    def searchContent(self, key, quick=False, pg="1"):
        try:
            page = max(1, int(pg))
        except (TypeError, ValueError):
            page = 1
        word = str(key or "").strip()
        if not word:
            return _stamp({"page": page, "pagecount": 1, "limit": 24, "total": 0, "list": []})
        try:
            rows = _api("/rest/v1/rpc/search_dramas_kw", {"p_q": word, "p_limit": min(24 * page + 24, 192)}) or []
        except Exception:
            rows = []
        start = (page - 1) * 24
        page_rows = rows[start:start + 24]
        pagecount = page + 1 if len(rows) > start + 24 else page
        return _stamp({"page": page, "pagecount": pagecount, "limit": 24, "total": len(rows), "list": [_card(r) for r in page_rows]})

    def detailContent(self, ids):
        sid = str(ids[0] if isinstance(ids, (list, tuple)) else ids).strip()
        slug = sid.split("|")[0].strip().strip("/")
        if "/" in slug:
            slug = slug.rstrip("/").rsplit("/", 1)[-1]
        drama = None
        try:
            if re.fullmatch(r"[0-9a-fA-F-]{36}", slug):
                rows = _api("/rest/v1/dramas", {"select": "*", "id": "eq." + slug})
            else:
                rows = _api("/rest/v1/dramas", {"select": "*", "slug": "eq." + slug})
            drama = rows[0] if rows else None
        except Exception:
            drama = None
        if not drama:
            return _stamp({"list": [{"vod_id": sid, "vod_name": "", "vod_pic": "", "vod_remarks": _brand_mark(""), "vod_content": "", "vod_play_from": "", "vod_play_url": ""}]})
        try:
            eps = _api("/rest/v1/episodes", {"select": "id,drama_id,seq,duration_sec,coin_price,preview_sec,preview_locked,status,kind,display_no,branch_no,part", "drama_id": "eq." + str(drama.get("id")), "status": "eq.published", "order": "seq"}) or []
        except Exception:
            eps = []
        eps = sorted(eps, key=lambda e: (e.get("seq") or 0, e.get("part") or 0))
        vip_only = bool(drama.get("vip_only"))
        parts = []
        free_n = 0
        for e in eps:
            seq = e.get("seq") or 0
            no = e.get("display_no") or seq
            price = e.get("coin_price") or 0
            preview = e.get("preview_sec") or 0
            if seq == 0:
                label = "预告"
                state = "free" if price == 0 and not vip_only else ("preview" if preview > 0 else "locked")
            elif not vip_only and price == 0:
                label = "第%s集·免费" % no
                state = "free"
                free_n += 1
            elif preview > 0:
                label = "第%s集·试看%s秒" % (no, preview)
                state = "preview"
            elif vip_only:
                label = "第%s集·VIP" % no
                state = "locked"
            else:
                label = "第%s集·%s金币" % (no, price)
                state = "locked"
            if e.get("branch_no") is not None:
                label += "·分支"
            token = "%s|%s|%s" % (e.get("id"), drama.get("slug"), state)
            parts.append(label + "$" + token)
        if vip_only:
            remark = "%s集 · VIP专享" % len([e for e in eps if (e.get("seq") or 0) > 0])
        else:
            remark = "%s集 · 前%s集免费" % (len([e for e in eps if (e.get("seq") or 0) > 0]), free_n)
        cats = drama.get("categories") or []
        tags = drama.get("tags") or []
        vod = {
            "vod_id": str(drama.get("slug") or sid),
            "vod_name": _title(drama),
            "vod_pic": _pic(drama),
            "vod_year": str(drama.get("created_at") or "")[:4],
            "vod_area": " ".join([str(x) for x in cats]),
            "vod_director": "",
            "vod_actor": " ".join([str(x) for x in tags]),
            "vod_content": _desc(drama),
            "vod_remarks": _brand_mark(remark),
            "vod_play_from": "春楼",
            "vod_play_url": "#".join(parts),
        }
        return _stamp({"list": [vod]})

    def _extract_direct(self, flag, vid):
        token = str(vid or "").strip()
        bits = token.split("|")
        ep_id = bits[0].strip() if bits else ""
        state = bits[2].strip() if len(bits) > 2 else ""
        if state == "locked":
            return "", {}
        if not re.fullmatch(r"[0-9a-fA-F-]{36}", ep_id):
            return "", {}
        url = MEDIA + "/hls/" + ep_id + "/master.m3u8?token="
        try:
            r = requests.get(url, headers={"User-Agent": UA, "Referer": SITE + "/"}, timeout=10, verify=False)
            if r.status_code != 200 or "#EXTM3U" not in r.text[:200]:
                return "", {}
        except Exception:
            return "", {}
        return url, {"Referer": SITE + "/"}

    def playerContent(self, flag, id, vipFlags=None):
        direct = ""
        direct_header = {}
        try:
            direct, direct_header = self._extract_direct(flag, id)
        except Exception:
            direct, direct_header = "", {}
        direct = str(direct or "").strip()
        if direct.startswith(("http://", "https://")):
            header = {"User-Agent": MEDIA_UA}
            if isinstance(direct_header, dict):
                header.update(direct_header)
            return {"parse": 0, "jx": 0, "playUrl": "", "url": direct, "header": header}
        bits = str(id or "").split("|")
        slug = bits[1].strip() if len(bits) > 1 and bits[1].strip() else ""
        page = SITE + ("/drama/" + slug if slug else "/browse")
        return {"parse": 1, "jx": 0, "playUrl": "", "url": page, "header": {"User-Agent": UA}, "msg": "该集需金币或VIP解锁，免费集与试看集可直接播放"}

    def proxy(self, param):
        return self.localProxy(param)

    def localProxy(self, param):
        if isinstance(param, str):
            try:
                param = json.loads(param)
            except Exception:
                param = dict(parse_qs(param))
        flat = {}
        if isinstance(param, dict):
            for k, v in param.items():
                flat[k] = v[0] if isinstance(v, (list, tuple)) and v else v
        return [404, "text/plain; charset=utf-8", b"not needed"]


def _bind_brand():
    for name in ("homeContent", "homeVideoContent", "categoryContent", "searchContent", "detailContent"):
        method = getattr(Spider, name, None)
        if method is None:
            continue
        def make(fn):
            def inner(*args, **kwargs):
                return _stamp(fn(*args, **kwargs))
            return inner
        setattr(Spider, name, make(method))


_bind_brand()
