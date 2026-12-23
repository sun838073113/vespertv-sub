from __future__ import annotations
import base64
import html as _html
import json
import os
import re
import sys
import tempfile
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, quote, urlencode, urljoin, urlparse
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
SITE = "https://xduanju.net"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36"
MEDIA_UA = UA
CATEGORY_TREE = [{'type_id': 'all', 'type_name': '全部', 'subcategories': None, 'groups': [{'key': 'sort', 'name': '排序', 'value': [['按热度', 'hot'], ['最新上线', 'new'], ['评分最高', 'rating'], ['集数最多', 'episodes']]}]}, {'type_id': 'rank', 'type_name': '排行榜', 'subcategories': None, 'groups': []}, {'type_id': '都市', 'type_name': '都市', 'subcategories': None, 'groups': [{'key': 'sort', 'name': '排序', 'value': [['按热度', 'hot'], ['最新上线', 'new'], ['评分最高', 'rating'], ['集数最多', 'episodes']]}]}, {'type_id': '现代', 'type_name': '现代', 'subcategories': None, 'groups': [{'key': 'sort', 'name': '排序', 'value': [['按热度', 'hot'], ['最新上线', 'new'], ['评分最高', 'rating'], ['集数最多', 'episodes']]}]}, {'type_id': '熟女', 'type_name': '熟女', 'subcategories': None, 'groups': [{'key': 'sort', 'name': '排序', 'value': [['按热度', 'hot'], ['最新上线', 'new'], ['评分最高', 'rating'], ['集数最多', 'episodes']]}]}, {'type_id': '大男主', 'type_name': '大男主', 'subcategories': None, 'groups': [{'key': 'sort', 'name': '排序', 'value': [['按热度', 'hot'], ['最新上线', 'new'], ['评分最高', 'rating'], ['集数最多', 'episodes']]}]}, {'type_id': '高颜值', 'type_name': '高颜值', 'subcategories': None, 'groups': [{'key': 'sort', 'name': '排序', 'value': [['按热度', 'hot'], ['最新上线', 'new'], ['评分最高', 'rating'], ['集数最多', 'episodes']]}]}, {'type_id': '乱伦', 'type_name': '乱伦', 'subcategories': None, 'groups': [{'key': 'sort', 'name': '排序', 'value': [['按热度', 'hot'], ['最新上线', 'new'], ['评分最高', 'rating'], ['集数最多', 'episodes']]}]}, {'type_id': '后宫', 'type_name': '后宫', 'subcategories': None, 'groups': [{'key': 'sort', 'name': '排序', 'value': [['按热度', 'hot'], ['最新上线', 'new'], ['评分最高', 'rating'], ['集数最多', 'episodes']]}]}, {'type_id': '校园', 'type_name': '校园', 'subcategories': None, 'groups': [{'key': 'sort', 'name': '排序', 'value': [['按热度', 'hot'], ['最新上线', 'new'], ['评分最高', 'rating'], ['集数最多', 'episodes']]}]}, {'type_id': '古风', 'type_name': '古风', 'subcategories': None, 'groups': [{'key': 'sort', 'name': '排序', 'value': [['按热度', 'hot'], ['最新上线', 'new'], ['评分最高', 'rating'], ['集数最多', 'episodes']]}]}, {'type_id': '绿帽', 'type_name': '绿帽', 'subcategories': None, 'groups': [{'key': 'sort', 'name': '排序', 'value': [['按热度', 'hot'], ['最新上线', 'new'], ['评分最高', 'rating'], ['集数最多', 'episodes']]}]}, {'type_id': '奇幻', 'type_name': '奇幻', 'subcategories': None, 'groups': [{'key': 'sort', 'name': '排序', 'value': [['按热度', 'hot'], ['最新上线', 'new'], ['评分最高', 'rating'], ['集数最多', 'episodes']]}]}, {'type_id': '男同', 'type_name': '男同', 'subcategories': None, 'groups': [{'key': 'sort', 'name': '排序', 'value': [['按热度', 'hot'], ['最新上线', 'new'], ['评分最高', 'rating'], ['集数最多', 'episodes']]}]}, {'type_id': '剧情', 'type_name': '剧情', 'subcategories': None, 'groups': [{'key': 'sort', 'name': '排序', 'value': [['按热度', 'hot'], ['最新上线', 'new'], ['评分最高', 'rating'], ['集数最多', 'episodes']]}]}, {'type_id': '甜宠', 'type_name': '甜宠', 'subcategories': None, 'groups': [{'key': 'sort', 'name': '排序', 'value': [['按热度', 'hot'], ['最新上线', 'new'], ['评分最高', 'rating'], ['集数最多', 'episodes']]}]}, {'type_id': '职场', 'type_name': '职场', 'subcategories': None, 'groups': [{'key': 'sort', 'name': '排序', 'value': [['按热度', 'hot'], ['最新上线', 'new'], ['评分最高', 'rating'], ['集数最多', 'episodes']]}]}, {'type_id': '脑洞', 'type_name': '脑洞', 'subcategories': None, 'groups': [{'key': 'sort', 'name': '排序', 'value': [['按热度', 'hot'], ['最新上线', 'new'], ['评分最高', 'rating'], ['集数最多', 'episodes']]}]}, {'type_id': '大女主', 'type_name': '大女主', 'subcategories': None, 'groups': [{'key': 'sort', 'name': '排序', 'value': [['按热度', 'hot'], ['最新上线', 'new'], ['评分最高', 'rating'], ['集数最多', 'episodes']]}]}, {'type_id': '系统', 'type_name': '系统', 'subcategories': None, 'groups': [{'key': 'sort', 'name': '排序', 'value': [['按热度', 'hot'], ['最新上线', 'new'], ['评分最高', 'rating'], ['集数最多', 'episodes']]}]}, {'type_id': '逆袭', 'type_name': '逆袭', 'subcategories': None, 'groups': [{'key': 'sort', 'name': '排序', 'value': [['按热度', 'hot'], ['最新上线', 'new'], ['评分最高', 'rating'], ['集数最多', 'episodes']]}]}, {'type_id': '穿越', 'type_name': '穿越', 'subcategories': None, 'groups': [{'key': 'sort', 'name': '排序', 'value': [['按热度', 'hot'], ['最新上线', 'new'], ['评分最高', 'rating'], ['集数最多', 'episodes']]}]}, {'type_id': '禁忌', 'type_name': '禁忌', 'subcategories': None, 'groups': [{'key': 'sort', 'name': '排序', 'value': [['按热度', 'hot'], ['最新上线', 'new'], ['评分最高', 'rating'], ['集数最多', 'episodes']]}]}, {'type_id': '母子', 'type_name': '母子', 'subcategories': None, 'groups': [{'key': 'sort', 'name': '排序', 'value': [['按热度', 'hot'], ['最新上线', 'new'], ['评分最高', 'rating'], ['集数最多', 'episodes']]}]}, {'type_id': '玄幻', 'type_name': '玄幻', 'subcategories': None, 'groups': [{'key': 'sort', 'name': '排序', 'value': [['按热度', 'hot'], ['最新上线', 'new'], ['评分最高', 'rating'], ['集数最多', 'episodes']]}]}, {'type_id': '虐恋', 'type_name': '虐恋', 'subcategories': None, 'groups': [{'key': 'sort', 'name': '排序', 'value': [['按热度', 'hot'], ['最新上线', 'new'], ['评分最高', 'rating'], ['集数最多', 'episodes']]}]}, {'type_id': 'sm', 'type_name': 'sm', 'subcategories': None, 'groups': [{'key': 'sort', 'name': '排序', 'value': [['按热度', 'hot'], ['最新上线', 'new'], ['评分最高', 'rating'], ['集数最多', 'episodes']]}]}, {'type_id': '犯罪', 'type_name': '犯罪', 'subcategories': None, 'groups': [{'key': 'sort', 'name': '排序', 'value': [['按热度', 'hot'], ['最新上线', 'new'], ['评分最高', 'rating'], ['集数最多', 'episodes']]}]}, {'type_id': '乡村', 'type_name': '乡村', 'subcategories': None, 'groups': [{'key': 'sort', 'name': '排序', 'value': [['按热度', 'hot'], ['最新上线', 'new'], ['评分最高', 'rating'], ['集数最多', 'episodes']]}]}, {'type_id': '仙侠', 'type_name': '仙侠', 'subcategories': None, 'groups': [{'key': 'sort', 'name': '排序', 'value': [['按热度', 'hot'], ['最新上线', 'new'], ['评分最高', 'rating'], ['集数最多', 'episodes']]}]}, {'type_id': '超能力', 'type_name': '超能力', 'subcategories': None, 'groups': [{'key': 'sort', 'name': '排序', 'value': [['按热度', 'hot'], ['最新上线', 'new'], ['评分最高', 'rating'], ['集数最多', 'episodes']]}]}, {'type_id': 'ntr', 'type_name': 'ntr', 'subcategories': None, 'groups': [{'key': 'sort', 'name': '排序', 'value': [['按热度', 'hot'], ['最新上线', 'new'], ['评分最高', 'rating'], ['集数最多', 'episodes']]}]}]
LEGACY_TID = {}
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


def _get(url, headers=None, timeout=15, attempts=2):
    h = {"User-Agent": UA, "Accept-Language": "zh-CN,zh;q=0.9"}
    if headers:
        h.update(headers)
    last = None
    for i in range(attempts):
        try:
            r = requests.get(url, headers=h, timeout=timeout, verify=False)
            r.raise_for_status()
            r.encoding = "utf-8"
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



_LIST_CACHE = {}


def _clean(text):
    text = _html.unescape(str(text or ""))
    text = re.sub(r"<[^>]+>", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def _cards(page_html):
    rows = []
    seen = set()
    pattern = re.compile(r'<a class="drama-card" href="/drama/([A-Za-z0-9]+)"[^>]*>(.*?)</a>', re.S)
    for m in pattern.finditer(page_html or ""):
        vid, body = m.group(1), m.group(2)
        if vid in seen:
            continue
        seen.add(vid)
        img = re.search(r'<img[^>]+src="([^"]+)"', body)
        title = re.search(r"<h3>(.*?)</h3>", body, re.S)
        desc = re.search(r"<p>(.*?)</p>", body, re.S)
        eps = re.search(r'class="episode-count"[^>]*>(.*?)<', body, re.S)
        rows.append(_item({
            "vod_id": vid,
            "vod_name": _clean(title.group(1)) if title else "",
            "vod_pic": _html.unescape(img.group(1)) if img else "",
            "vod_remarks": _clean(eps.group(1)) if eps else "",
            "vod_content": _clean(desc.group(1)) if desc else "",
        }))
    return rows


def _rank_cards(page_html):
    rows = []
    seen = set()
    pattern = re.compile(r'<li class="rank-item">(.*?)</li>', re.S)
    for m in pattern.finditer(page_html or ""):
        body = m.group(1)
        link = re.search(r'href="/drama/([A-Za-z0-9]+)"', body)
        if not link or link.group(1) in seen:
            continue
        seen.add(link.group(1))
        img = re.search(r'<img[^>]+src="([^"]+)"', body)
        title = re.search(r'class="rank-title"[^>]*>(.*?)</a>', body, re.S)
        meta = re.search(r'class="rank-meta"[^>]*>(.*?)</p>', body, re.S)
        plays = re.search(r'class="rank-plays"[^>]*>(.*?)</span>', body, re.S)
        no = re.search(r'class="rank-no[^"]*"[^>]*>(.*?)</span>', body, re.S)
        remark = _clean(meta.group(1)) if meta else ""
        if plays:
            remark = (remark + " · " + _clean(plays.group(1)) + "播放").strip(" ·")
        if no:
            remark = ("第" + _clean(no.group(1)) + "名 " + remark).strip()
        rows.append(_item({
            "vod_id": link.group(1),
            "vod_name": _clean(title.group(1)) if title else "",
            "vod_pic": _html.unescape(img.group(1)) if img else "",
            "vod_remarks": remark,
            "vod_content": "",
        }))
    return rows


def _fetch(url):
    now = time.time()
    hit = _LIST_CACHE.get(url)
    if hit and now - hit[0] < 120:
        return hit[1]
    text = _get(url, headers={"Referer": SITE + "/"}, timeout=12, attempts=2)
    if len(_LIST_CACHE) > 24:
        _LIST_CACHE.clear()
    _LIST_CACHE[url] = (now, text)
    return text


def _pager(page_html, page):
    m = re.search(r"(\d+)\s*/\s*(\d+)\s*(?:<|下一页)", page_html or "")
    pagecount = int(m.group(2)) if m else page
    t = re.search(r"共\s*<b>(\d+)</b>", page_html or "")
    total = int(t.group(1)) if t else 0
    return pagecount, total


def _extend_dict(extend):
    if isinstance(extend, dict):
        return extend
    if isinstance(extend, str) and extend.strip():
        try:
            data = json.loads(extend)
            return data if isinstance(data, dict) else {}
        except Exception:
            return {}
    return {}


class Spider(_BaseSpider):
    def getName(self):
        return "X短剧"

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
        rows = []
        try:
            rows = _cards(_fetch(SITE + "/explore?sort=hot&page=1"))
        except Exception:
            rows = []
        return _stamp({"class": class_list, "filters": filters, "list": rows})

    def homeVideoContent(self):
        rows = []
        try:
            rows = _cards(_fetch(SITE + "/explore?sort=new&page=1"))
        except Exception:
            rows = []
        return _stamp({"list": rows})

    def categoryContent(self, tid, pg, filter, extend):
        try:
            page = max(1, int(pg))
        except (TypeError, ValueError):
            page = 1
        raw = str(tid or "all").strip() or "all"
        if "/" in raw:
            raw = raw.split("/", 1)[0]
        base = LEGACY_TID.get(raw, raw)
        ext = _extend_dict(extend)
        sort = str(ext.get("sort") or "hot").strip()
        if sort not in ("hot", "new", "rating", "episodes"):
            sort = "hot"
        rows = []
        pagecount = page
        total = 0
        try:
            if base == "rank":
                if page == 1:
                    rows = _rank_cards(_fetch(SITE + "/rank"))
                pagecount = 1
                total = len(rows)
            elif base == "all":
                page_html = _fetch(SITE + "/explore?sort=" + sort + "&page=" + str(page))
                rows = _cards(page_html)
                pagecount, total = _pager(page_html, page)
            else:
                page_html = _fetch(SITE + "/explore?tag=" + quote(base) + "&sort=" + sort + "&page=" + str(page))
                rows = _cards(page_html)
                pagecount, total = _pager(page_html, page)
        except Exception:
            rows = []
        if not total:
            total = len(rows)
        return _stamp({"page": page, "pagecount": max(pagecount, page), "limit": len(rows), "total": total, "list": rows})

    def searchContent(self, key, quick=False, pg="1"):
        try:
            page = max(1, int(pg))
        except (TypeError, ValueError):
            page = 1
        rows = []
        total = 0
        if page == 1 and str(key or "").strip():
            try:
                page_html = _fetch(SITE + "/search?q=" + quote(str(key).strip()))
                rows = _cards(page_html)
                m = re.search(r"共\s*<b>(\d+)</b>\s*条结果", page_html)
                total = int(m.group(1)) if m else len(rows)
            except Exception:
                rows = []
        return _stamp({"page": page, "pagecount": 1, "limit": len(rows), "total": total or len(rows), "list": rows})

    def detailContent(self, ids):
        sid = str(ids[0] if isinstance(ids, (list, tuple)) else ids).strip()
        m = re.search(r"/drama/([A-Za-z0-9]+)", sid)
        if m:
            sid = m.group(1)
        name = ""
        pic = ""
        desc = ""
        remark = ""
        tags = []
        episodes = []
        try:
            page_html = _fetch(SITE + "/drama/" + quote(sid))
            t = re.search(r'class="watch-title"[^>]*>(.*?)</h1>', page_html, re.S)
            if t:
                name = _clean(t.group(1))
            og = re.search(r'property="og:image" content="([^"]+)"', page_html)
            if og:
                pic = _html.unescape(og.group(1))
                if not re.search(r"\.(webp|jpg|jpeg|png)$", pic):
                    pic = pic + "/640.webp"
            d = re.search(r'id="drama-desc"[^>]*>(.*?)</p>', page_html, re.S)
            if d:
                desc = _clean(d.group(1))
            meta = re.search(r'class="hero-meta"[^>]*>(.*?)</div>', page_html, re.S)
            if meta:
                remark = " · ".join(_clean(x) for x in re.findall(r"<span[^>]*>(.*?)</span>", meta.group(1), re.S) if _clean(x))
            chips = re.search(r'<div class="chips">(.*?)</div>', page_html, re.S)
            if chips:
                tags = [_clean(x) for x in re.findall(r'class="chip"[^>]*>(.*?)</a>', chips.group(1), re.S)]
            for em in re.finditer(r'class="ep-btn"[^>]*data-src="([^"]+)"[^>]*data-seq="(\d+)"', page_html):
                episodes.append((int(em.group(2)), _html.unescape(em.group(1))))
            if not episodes:
                for em in re.finditer(r'data-seq="(\d+)"[^>]*data-src="([^"]+)"', page_html):
                    episodes.append((int(em.group(1)), _html.unescape(em.group(2))))
            episodes.sort(key=lambda x: x[0])
        except Exception:
            episodes = []
        play_url = "#".join("第%d集$%s" % (seq, url) for seq, url in episodes)
        return _stamp({"list": [{
            "vod_id": sid,
            "vod_name": name,
            "vod_pic": pic,
            "vod_year": "",
            "vod_area": "",
            "vod_director": "",
            "vod_actor": "",
            "vod_content": desc,
            "vod_remarks": _brand_mark(remark),
            "type_name": ",".join(tags),
            "vod_play_from": "X短剧" if episodes else "",
            "vod_play_url": play_url,
        }]})

    def _extract_direct(self, flag, vid):
        text = str(vid or "").strip()
        if text.startswith(("http://", "https://")) and (".m3u8" in text or ".mp4" in text):
            return text, {"Referer": SITE + "/"}
        m = re.search(r"/drama/([A-Za-z0-9]+)", text)
        sid = m.group(1) if m else text
        if re.fullmatch(r"[A-Za-z0-9]+", sid or ""):
            detail = self.detailContent([sid])
            rows = detail.get("list") or []
            if rows:
                first = str(rows[0].get("vod_play_url") or "").split("#")[0]
                if "$" in first:
                    url = first.split("$", 1)[1]
                    if url.startswith(("http://", "https://")):
                        return url, {"Referer": SITE + "/"}
        return "", {}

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
            return {
                "parse": 0,
                "jx": 0,
                "playUrl": "",
                "url": direct,
                "header": header,
            }
        text = str(id or "").strip()
        if text.startswith(("http://", "https://")):
            fallback = text
        else:
            m = re.search(r"/drama/([A-Za-z0-9]+)", text)
            sid = m.group(1) if m else text
            fallback = SITE + "/drama/" + quote(sid) if sid else SITE + "/"
        return {
            "parse": 1,
            "jx": 0,
            "playUrl": "",
            "url": fallback,
            "header": {"User-Agent": UA, "Referer": SITE + "/"},
        }

    def proxy(self, param):
        return self.localProxy(param)

    def localProxy(self, param):
        if isinstance(param, str):
            try:
                param = json.loads(param)
            except Exception:
                param = dict(parse_qs(param))
        param = param or {}
        flat = {}
        for key, value in param.items():
            if isinstance(value, (list, tuple)):
                flat[key] = str(value[0]) if value else ""
            else:
                flat[key] = str(value or "")
        url = flat.get("url") or flat.get("id") or flat.get("vid") or ""
        if not url.startswith(("http://", "https://")):
            return [400, "text/plain; charset=utf-8", b"missing url", {}]
        try:
            text = _get(url, headers={"Referer": SITE + "/"}, timeout=12, attempts=1)
        except Exception:
            return [502, "text/plain; charset=utf-8", b"fetch failed", {}]
        lines = []
        for line in text.splitlines():
            stripped = line.strip()
            if stripped and not stripped.startswith("#"):
                lines.append(urljoin(url, stripped))
            elif 'URI="' in line:
                lines.append(re.sub(r'URI="([^"]+)"', lambda mm: 'URI="' + urljoin(url, mm.group(1)) + '"', line))
            else:
                lines.append(line)
        body = ("\n".join(lines) + "\n").encode("utf-8")
        return [200, "application/vnd.apple.mpegurl", body, {"Access-Control-Allow-Origin": "*"}]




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
