# -*- coding: utf-8 -*-
"""AV汇（avvhh85.cfd）· TVBox py 插件（标准 Spider 接口）

只用 Python 标准库，不依赖 requests。

站点特点：
  整站页面（首页 / 分类 / 详情 / 搜索跳转后的列表）都是 AES-GCM 加密外壳，
  每次响应变量名随机，要在本地按响应自带的密钥解出来才是真 HTML。
  这里自带纯 Python AES-256-GCM 解密（环境里有 cryptography / pycryptodome 就用快的）。

站点结构：
  首页       /                       导航 20 个视频分类 + 各分类推荐
  分类       /list.php?id=<tid>&page=N   每页 19 条，页面写「共 [N] 部」
  详情       /video.php?id=<vid>         直接给 m3u8 直链（loadSource）
  搜索       /search.php?content=<kw>    302 到 /list.php?id=<搜索id>&page=1
  域名       主域 avvhh85.cfd，任何子域（xx.avvhh85.cfd）都是同一个站
"""

import re
import time
import gzip
import json
import base64
import html as _html
import urllib.parse
import urllib.request
import urllib.error

try:
    from base.spider import Spider as _TVBoxSpider
except Exception:
    try:
        from base.spider import BaseSpider as _TVBoxSpider
    except Exception:
        class _TVBoxSpider(object):
            pass


NAME = 'AV汇'
BASE = 'https://avvhh85.cfd'
_FALLBACK = ['https://avvhh85.cfd', 'https://www.avvhh85.cfd']

UA = ('Mozilla/5.0 (Linux; Android 13; Pixel 7) AppleWebKit/537.36 '
      '(KHTML, like Gecko) Chrome/131.0.0.0 Mobile Safari/537.36')

_CACHE = {}
_LAST = [0.0]
_GAP = 0.25

# 首页导航抓不到时的兜底（站方 20 个视频分类）
_FALLBACK_CLASSES = [
    ('8862548', '精品推荐'), ('8872548', '国产传媒'), ('8882548', '探花系列'),
    ('8892548', '偷拍自拍'), ('8902548', '熟女少妇'), ('8912548', '无码专区'),
    ('8922548', '欧美性爱'), ('8932548', '颜值正义'), ('9162578', '精品网红'),
    ('9172578', '多人群交'), ('8962558', '美乳巨乳'), ('8972558', '网曝事件'),
    ('8982558', '国产主播'), ('8992558', '中文字幕'), ('9002558', '制服丝袜'),
    ('9012558', '口交自慰'), ('9022558', '国产精品'), ('9032558', '大秀视频'),
    ('9182578', 'S M 调教'), ('9202578', '变性伪娘'),
]


# ── 纯 Python AES-GCM ─────────────────────────────────────────────────────
_SBOX = [0x63,0x7c,0x77,0x7b,0xf2,0x6b,0x6f,0xc5,0x30,0x01,0x67,0x2b,0xfe,0xd7,0xab,0x76,
0xca,0x82,0xc9,0x7d,0xfa,0x59,0x47,0xf0,0xad,0xd4,0xa2,0xaf,0x9c,0xa4,0x72,0xc0,
0xb7,0xfd,0x93,0x26,0x36,0x3f,0xf7,0xcc,0x34,0xa5,0xe5,0xf1,0x71,0xd8,0x31,0x15,
0x04,0xc7,0x23,0xc3,0x18,0x96,0x05,0x9a,0x07,0x12,0x80,0xe2,0xeb,0x27,0xb2,0x75,
0x09,0x83,0x2c,0x1a,0x1b,0x6e,0x5a,0xa0,0x52,0x3b,0xd6,0xb3,0x29,0xe3,0x2f,0x84,
0x53,0xd1,0x00,0xed,0x20,0xfc,0xb1,0x5b,0x6a,0xcb,0xbe,0x39,0x4a,0x4c,0x58,0xcf,
0xd0,0xef,0xaa,0xfb,0x43,0x4d,0x33,0x85,0x45,0xf9,0x02,0x7f,0x50,0x3c,0x9f,0xa8,
0x51,0xa3,0x40,0x8f,0x92,0x9d,0x38,0xf5,0xbc,0xb6,0xda,0x21,0x10,0xff,0xf3,0xd2,
0xcd,0x0c,0x13,0xec,0x5f,0x97,0x44,0x17,0xc4,0xa7,0x7e,0x3d,0x64,0x5d,0x19,0x73,
0x60,0x81,0x4f,0xdc,0x22,0x2a,0x90,0x88,0x46,0xee,0xb8,0x14,0xde,0x5e,0x0b,0xdb,
0xe0,0x32,0x3a,0x0a,0x49,0x06,0x24,0x5c,0xc2,0xd3,0xac,0x62,0x91,0x95,0xe4,0x79,
0xe7,0xc8,0x37,0x6d,0x8d,0xd5,0x4e,0xa9,0x6c,0x56,0xf4,0xea,0x65,0x7a,0xae,0x08,
0xba,0x78,0x25,0x2e,0x1c,0xa6,0xb4,0xc6,0xe8,0xdd,0x74,0x1f,0x4b,0xbd,0x8b,0x8a,
0x70,0x3e,0xb5,0x66,0x48,0x03,0xf6,0x0e,0x61,0x35,0x57,0xb9,0x86,0xc1,0x1d,0x9e,
0xe1,0xf8,0x98,0x11,0x69,0xd9,0x8e,0x94,0x9b,0x1e,0x87,0xe9,0xce,0x55,0x28,0xdf,
0x8c,0xa1,0x89,0x0d,0xbf,0xe6,0x42,0x68,0x41,0x99,0x2d,0x0f,0xb0,0x54,0xbb,0x16]


def _xtime(a):
    a <<= 1
    if a & 0x100:
        a ^= 0x11B
    return a & 0xFF


def _key_expand(key):
    nk = len(key) // 4
    nr = nk + 6
    w = [list(key[4 * i:4 * i + 4]) for i in range(nk)]
    rcon = 1
    for i in range(nk, 4 * (nr + 1)):
        t = list(w[i - 1])
        if i % nk == 0:
            t = t[1:] + t[:1]
            t = [_SBOX[b] for b in t]
            t[0] ^= rcon
            rcon <<= 1
            if rcon & 0x100:
                rcon ^= 0x11B
        elif nk > 6 and i % nk == 4:
            t = [_SBOX[b] for b in t]
        w.append([w[i - nk][j] ^ t[j] for j in range(4)])
    return [sum(w[4 * r:4 * r + 4], []) for r in range(nr + 1)]


def _aes_encrypt_block(rk, block):
    s = [block[i] ^ rk[0][i] for i in range(16)]
    nr = len(rk) - 1
    sb = _SBOX
    for r in range(1, nr):
        k = rk[r]
        t = [
            sb[s[0]], sb[s[5]], sb[s[10]], sb[s[15]],
            sb[s[4]], sb[s[9]], sb[s[14]], sb[s[3]],
            sb[s[8]], sb[s[13]], sb[s[2]], sb[s[7]],
            sb[s[12]], sb[s[1]], sb[s[6]], sb[s[11]],
        ]
        n = [0] * 16
        for c in range(0, 16, 4):
            a0, a1, a2, a3 = t[c], t[c + 1], t[c + 2], t[c + 3]
            x = a0 ^ a1 ^ a2 ^ a3
            n[c] = a0 ^ x ^ _xtime(a0 ^ a1)
            n[c + 1] = a1 ^ x ^ _xtime(a1 ^ a2)
            n[c + 2] = a2 ^ x ^ _xtime(a2 ^ a3)
            n[c + 3] = a3 ^ x ^ _xtime(a3 ^ a0)
        s = [n[i] ^ k[i] for i in range(16)]
    k = rk[nr]
    return bytes([
        sb[s[0]] ^ k[0], sb[s[5]] ^ k[1], sb[s[10]] ^ k[2], sb[s[15]] ^ k[3],
        sb[s[4]] ^ k[4], sb[s[9]] ^ k[5], sb[s[14]] ^ k[6], sb[s[3]] ^ k[7],
        sb[s[8]] ^ k[8], sb[s[13]] ^ k[9], sb[s[2]] ^ k[10], sb[s[7]] ^ k[11],
        sb[s[12]] ^ k[12], sb[s[1]] ^ k[13], sb[s[6]] ^ k[14], sb[s[11]] ^ k[15],
    ])


def _gf_mul(x, y):
    R = 0xE1000000000000000000000000000000
    z = 0
    v = y
    for i in range(128):
        if (x >> (127 - i)) & 1:
            z ^= v
        if v & 1:
            v = (v >> 1) ^ R
        else:
            v >>= 1
    return z


def _ghash(h, data):
    y = 0
    for i in range(0, len(data), 16):
        blk = data[i:i + 16].ljust(16, b'\0')
        y = _gf_mul(y ^ int.from_bytes(blk, 'big'), h)
    return y


def _j0(h, iv):
    if len(iv) == 12:
        return iv + b'\x00\x00\x00\x01'
    pad = (-len(iv)) % 16
    data = iv + b'\x00' * pad + b'\x00' * 8 + (len(iv) * 8).to_bytes(8, 'big')
    return _ghash(h, data).to_bytes(16, 'big')


def _aes_gcm_decrypt_pure(key, iv, ct):
    rk = _key_expand(key)
    h = int.from_bytes(_aes_encrypt_block(rk, b'\x00' * 16), 'big')
    ctr = bytearray(_j0(h, iv))
    out = bytearray()
    for i in range(0, len(ct), 16):
        c = (int.from_bytes(ctr[12:16], 'big') + 1) & 0xFFFFFFFF
        ctr[12:16] = c.to_bytes(4, 'big')
        ks = _aes_encrypt_block(rk, bytes(ctr))
        out += bytes(a ^ b for a, b in zip(ct[i:i + 16], ks))
    return bytes(out)


def _aes_gcm_decrypt(key, iv, ct, aad=b''):
    try:
        from cryptography.hazmat.primitives.ciphers.aead import AESGCM
        return AESGCM(key).decrypt(iv, ct, aad)
    except ImportError:
        pass
    except Exception:
        return None
    try:
        from Crypto.Cipher import AES  # pycryptodome
        c = AES.new(key, AES.MODE_GCM, nonce=iv)
        if aad:
            c.update(aad)
        return c.decrypt(ct)
    except ImportError:
        pass
    except Exception:
        return None
    try:
        return _aes_gcm_decrypt_pure(key, iv, ct[:-16])   # 末尾 16 字节是 GCM tag
    except Exception:
        return None


# ── 解站点外壳 ────────────────────────────────────────────────────────────
_JSON_DEC = json.JSONDecoder()


def _b64_blobs(js):
    """把脚本里 [[序号,"片段"],...] 形式的数组按序号拼起来再 base64 解码。"""
    out = []
    for m in re.finditer(r'=\s*(\[\[)', js):
        try:
            arr, _ = _JSON_DEC.raw_decode(js[m.start(1):])
            if not isinstance(arr, list):
                continue
            arr = sorted(arr, key=lambda x: int(x[0]))
            s = ''.join(str(x[1]) for x in arr)
            out.append(base64.b64decode(s))
        except Exception:
            continue
    return out


def _unwrap(page):
    """站点外壳（AES-GCM）→ 真实 HTML。已经是明文（比如搜索跳转页）就原样返回。"""
    if not page:
        return ''
    if '<script>(async' not in page and 'crypto.subtle.decrypt' not in page:
        return page
    m = re.search(r'<script[^>]*>(.*?)</script>', page, re.S)
    if not m:
        return page
    js = m.group(1)
    blobs = _b64_blobs(js)
    if len(blobs) < 5:
        return page
    ci = max(range(len(blobs)), key=lambda i: len(blobs[i]))
    ct = blobs[ci]
    keys = [i for i in range(len(blobs)) if i != ci and len(blobs[i]) == 32]
    if len(keys) < 2:
        return page
    k1, k2 = blobs[keys[0]], blobs[keys[1]]
    key = bytes(a ^ b for a, b in zip(k1, k2))
    others = [i for i in range(len(blobs)) if i != ci and i not in keys[:2]]
    for a in others:
        for b in others:
            if a == b:
                continue
            pt = _aes_gcm_decrypt(key, blobs[a], ct, blobs[b])
            if not pt:
                continue
            try:
                txt = pt.decode('utf-8')
            except Exception:
                continue
            if '<' in txt[:200] or '<html' in txt[:400].lower():
                return txt
    return page


# ── 基础工具 ──────────────────────────────────────────────────────────────
def _throttle():
    gap = time.time() - _LAST[0]
    if gap < _GAP:
        time.sleep(_GAP - gap)
    _LAST[0] = time.time()


def _cache_get(key, ttl):
    it = _CACHE.get(key)
    if it and it[0] > time.time():
        return it[1]
    return None


def _cache_set(key, val, ttl):
    _CACHE[key] = (time.time() + ttl, val)
    return val


def _decode(raw):
    for enc in ('utf-8', 'gbk', 'gb18030'):
        try:
            return raw.decode(enc)
        except Exception:
            continue
    return raw.decode('utf-8', 'ignore')


def _headers(ref=''):
    return {
        'User-Agent': UA,
        'Accept': 'text/html,application/xhtml+xml,*/*;q=0.8',
        'Accept-Language': 'zh-CN,zh;q=0.9',
        'Accept-Encoding': 'gzip',
        'Referer': ref or (BASE + '/'),
    }


def _raw_get(url, timeout=15, tries=1):
    for i in range(tries + 1):
        try:
            _throttle()
            req = urllib.request.Request(url, headers=_headers())
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                raw = resp.read()
                if (resp.headers.get('Content-Encoding') or '').lower() == 'gzip':
                    try:
                        raw = gzip.decompress(raw)
                    except Exception:
                        pass
            return _decode(raw)
        except urllib.error.HTTPError:
            time.sleep(0.4)
        except Exception:
            time.sleep(0.4)
    return ''


def _looks_page(page):
    if not page:
        return False
    head = page[:400].lower()
    return ('<html' in head) or ('<!doctype' in head)


def _fetch(url, timeout=15):
    """取一页并解开外壳；主域不通就换备用主机。"""
    if url.startswith('/'):
        url = BASE + url
    hit = _cache_get('p:' + url, 180)
    if hit is not None:
        return hit
    page = _unwrap(_raw_get(url, timeout=timeout))
    if not _looks_page(page) and url.startswith(BASE):
        tail = url[len(BASE):]
        for h in _FALLBACK:
            if h == BASE:
                continue
            p2 = _unwrap(_raw_get(h + tail, timeout=timeout))
            if _looks_page(p2):
                page = p2
                break
    if _looks_page(page):
        _cache_set('p:' + url, page, 180)
    return page


_TAG_RE = re.compile(r'<[^>]+>')


def _txt(s):
    if not s:
        return ''
    s = _TAG_RE.sub('', s)
    s = _html.unescape(s)
    s = s.replace('\u3000', ' ').replace('\xa0', ' ')
    return re.sub(r'\s+', ' ', s).strip()


def _abs(u):
    u = (u or '').strip()
    if not u:
        return ''
    if u.startswith('//'):
        return 'https:' + u
    if u.startswith('/'):
        return BASE + u
    return u


def _b64e(s):
    return base64.urlsafe_b64encode(s.encode('utf-8')).decode('ascii').rstrip('=')


def _b64d(s):
    pad = '=' * ((4 - len(s) % 4) % 4)
    return base64.urlsafe_b64decode(s + pad).decode('utf-8', 'ignore')


# ── 解析 ──────────────────────────────────────────────────────────────────
_CARD_RE = re.compile(
    r'<a\b[^>]*href=["\']([^"\']+)["\'][^>]*class=["\'][^"\']*list_item[^"\']*["\'][^>]*>(.*?)</a>',
    re.S | re.I)
_IMG_RE = re.compile(r'<img\b[^>]+src=["\']([^"\']+)["\']', re.I)
_TITLE_RE = re.compile(r'<div\b[^>]*class=["\'][^"\']*list_title[^"\']*["\'][^>]*>(.*?)</div>', re.S | re.I)
_VID_RE = re.compile(r'/video\.php\?id=(\d+)')


def _parse_cards(page):
    out = []
    seen = set()
    for m in _CARD_RE.finditer(page or ''):
        href = _html.unescape(m.group(1))
        vm = _VID_RE.search(href)
        if not vm:          # 跳转广告 /link/jump.php，丢掉
            continue
        vid = vm.group(1)
        if vid in seen:
            continue
        body = m.group(2)
        tm = _TITLE_RE.search(body)
        title = _txt(tm.group(1)) if tm else _txt(body)
        im = _IMG_RE.search(body)
        pic = _abs(im.group(1)) if im else ''
        if not title:
            continue
        seen.add(vid)
        out.append({
            'vod_id': vid + ('@' + _b64e(pic) if pic else ''),
            'vod_name': title,
            'vod_pic': pic,
            'vod_remarks': '',
        })
    return out


def _page_count(page, pg, per_page):
    m = re.search(r'&page=(\d+)[^"\']*["\'][^>]*>\s*<button[^>]*>\s*尾页', page or '')
    if m:
        try:
            return max(1, int(m.group(1)))
        except Exception:
            pass
    t = re.search(r'共\s*\[?\s*(?:<span[^>]*>)?(\d+)', page or '')
    if t and per_page:
        try:
            n = int(t.group(1))
            return max(1, (n + per_page - 1) // per_page)
        except Exception:
            pass
    return max(pg, 1)


def _nav_classes(page):
    out = []
    for m in re.finditer(
            r"<a\b[^>]*href=['\"]/list\.php\?id=(\d+)&page=1['\"][^>]*class=['\"][^'\"]*nav_item[^'\"]*['\"][^>]*>(.*?)</a>",
            page or '', re.S | re.I):
        tid, nm = m.group(1), _txt(m.group(2))
        if not nm or tid == '8992558' and False:
            continue
        out.append({'type_id': tid, 'type_name': nm})
    # 去重保序
    seen = set()
    res = []
    for c in out:
        if c['type_id'] in seen:
            continue
        seen.add(c['type_id'])
        res.append(c)
    return res


def _extract_m3u8(page):
    if not page:
        return ''
    for pat in (r"loadSource\(\s*['\"]([^'\"]+)['\"]",
                r"source\s*[:=]\s*['\"]([^'\"]+\.m3u8[^'\"]*)['\"]",
                r"(https?://[^'\"\s<>\\]+\.m3u8[^'\"\s<>\\]*)"):
        m = re.search(pat, page)
        if m:
            return _html.unescape(m.group(1))
    return ''


def _search_sid(key, timeout=15):
    """搜索会生成一个临时的列表 id（/list.php?id=xxx），翻页要拿这个 id。"""
    hit = _cache_get('sid:' + key, 600)
    if hit is not None:
        return hit
    url = '%s/search.php?content=%s' % (BASE, urllib.parse.quote(key))
    page = _unwrap(_raw_get(url, timeout=timeout))
    sid = ''
    m = re.search(r'location\.replace\(\s*["\']([^"\']+)["\']', page)
    if m:
        mm = re.search(r'id=(\d+)', m.group(1))
        sid = mm.group(1) if mm else ''
    if not sid:
        # 导航里的分类链接都是 page=1，搜索结果的翻页链接才是 page>=2
        cand = re.findall(r'href=["\']/list\.php\?id=(\d+)&page=(\d+)', page)
        for cid, cpg in cand:
            try:
                if int(cpg) >= 2:
                    sid = cid
                    break
            except Exception:
                continue
        if not sid:
            mm = re.findall(r'/list\.php\?id=(\d+)&page=\d+', page)
            for cid in mm:
                if cid not in ('8862548', '8872548', '8882548', '8892548', '8902548',
                               '8912548', '8922548', '8932548', '9162578', '9172578'):
                    sid = cid
                    break
    if sid:
        _cache_set('sid:' + key, sid, 600)
    return sid


def _search_page(key, sid, pg, timeout=15):
    if sid:
        page = _fetch('%s/list.php?id=%s&page=%d' % (BASE, sid, pg), timeout=timeout)
        if page and _parse_cards(page):
            return page
    url = '%s/search.php?content=%s&page=%d' % (BASE, urllib.parse.quote(key), pg)
    return _unwrap(_raw_get(url, timeout=timeout))


# ── Spider ────────────────────────────────────────────────────────────────
class Spider(_TVBoxSpider):

    def getName(self):
        return NAME

    def init(self, extend=''):
        global BASE
        _CACHE.clear()
        ext = (extend or '').strip()
        if ext.startswith('http'):
            try:
                u = urllib.parse.urlsplit(ext)
                if u.netloc:
                    BASE = '%s://%s' % (u.scheme or 'https', u.netloc)
            except Exception:
                pass
        return None

    def destroy(self):
        return None

    def _base(self):
        return BASE

    # ── 首页 ────────────────────────────────────────────────────────────
    def homeContent(self, filter=False):
        try:
            page = _fetch(BASE + '/')
            classes = _nav_classes(page) or [{'type_id': t, 'type_name': n} for t, n in _FALLBACK_CLASSES]
            items = _parse_cards(page)[:24]
            return {'class': classes, 'filters': {}, 'list': items}
        except Exception:
            return {'class': [{'type_id': t, 'type_name': n} for t, n in _FALLBACK_CLASSES],
                    'filters': {}, 'list': []}

    def homeVideoContent(self):
        try:
            return {'list': _parse_cards(_fetch(BASE + '/'))}
        except Exception:
            return {'list': []}

    # ── 分类 ────────────────────────────────────────────────────────────
    def categoryContent(self, tid='', pg='1', filter=False, extend=None):
        tid = str(tid or '').strip()
        try:
            pg = max(1, int(pg or 1))
        except Exception:
            pg = 1
        try:
            url = '%s/list.php?id=%s&page=%d' % (BASE, urllib.parse.quote(tid), pg)
            page = _fetch(url)
            vlist = _parse_cards(page)
            pc = _page_count(page, pg, len(vlist) or 19)
            return {'list': vlist, 'page': pg, 'pagecount': pc,
                    'limit': len(vlist) or 19, 'total': 0}
        except Exception:
            return {'list': [], 'page': pg, 'pagecount': pg, 'limit': 19, 'total': 0}

    # ── 详情 ────────────────────────────────────────────────────────────
    def detailContent(self, ids=None):
        raw = ''
        if isinstance(ids, (list, tuple)):
            raw = str(ids[0]) if ids else ''
        elif ids is not None:
            raw = str(ids)
        raw = raw.strip()
        if not raw:
            return {'list': []}
        vid, pic = raw, ''
        if '@' in raw:
            vid, pb = raw.split('@', 1)
            try:
                pic = _b64d(pb)
            except Exception:
                pic = ''
        try:
            page = _fetch('%s/video.php?id=%s' % (BASE, vid))
            tm = re.search(r'<div\b[^>]*class=["\'][^"\']*play_title[^"\']*["\'][^>]*>(.*?)</div>', page, re.S | re.I)
            name = _txt(tm.group(1)) if tm else ''
            if not name:
                tt = re.search(r'<title>(.*?)</title>', page, re.S | re.I)
                name = _txt(tt.group(1)).split('-')[0].strip() if tt else ('视频 %s' % vid)
            if not pic:
                im = _IMG_RE.search(page)
                pic = _abs(im.group(1)) if im else ''
            m3u8 = _extract_m3u8(page)
            link = 'avh~%s~%s' % (vid, _b64e(m3u8)) if m3u8 else ('https://%s/video.php?id=%s' % (BASE.split('//')[-1], vid))
            return {'list': [{
                'vod_id': vid,
                'vod_name': name,
                'vod_pic': pic,
                'vod_remarks': '',
                'vod_content': name,
                'vod_play_from': NAME,
                'vod_play_url': '正片$' + link,
            }]}
        except Exception:
            return {'list': []}

    # ── 搜索 ────────────────────────────────────────────────────────────
    def searchContent(self, key='', quick=False, pg='1'):
        key = (key or '').strip()
        try:
            pg = max(1, int(pg or 1))
        except Exception:
            pg = 1
        if not key:
            return {'list': [], 'page': pg, 'pagecount': 1, 'limit': 0, 'total': 0}
        try:
            page = _search_page(key, _search_sid(key), pg)
            vlist = _parse_cards(page)
            pc = _page_count(page, pg, len(vlist) or 19)
            return {'list': vlist, 'page': pg, 'pagecount': pc,
                    'limit': len(vlist) or 19, 'total': 0}
        except Exception:
            return {'list': [], 'page': pg, 'pagecount': pg, 'limit': 0, 'total': 0}

    # ── 播放 ────────────────────────────────────────────────────────────
    def playerContent(self, flag='', id='', vipFlags=None):
        s = (id or '').strip()
        url = ''
        if s.startswith('avh~'):
            parts = s.split('~', 2)
            vid = parts[1] if len(parts) > 1 else ''
            if len(parts) > 2 and parts[2]:
                try:
                    url = _b64d(parts[2])
                except Exception:
                    url = ''
            if not url and vid:
                page = _fetch('%s/video.php?id=%s' % (BASE, vid))
                url = _extract_m3u8(page)
        elif s.startswith('http'):
            url = s
        else:
            page = _fetch('%s/video.php?id=%s' % (BASE, s))
            url = _extract_m3u8(page)
        if not url:
            return {'parse': 1, 'playUrl': '', 'url': ''}
        return {
            'parse': 0,
            'playUrl': '',
            'url': url,
            'header': {'User-Agent': UA, 'Referer': BASE + '/'},
        }

    def localProxy(self, param=None):
        return None

    def isVideoFormat(self, url):
        u = (url or '').lower()
        return '.m3u8' in u or '.mp4' in u

    def manualVideoCheck(self):
        return False

    def action(self, action=None):
        return None
