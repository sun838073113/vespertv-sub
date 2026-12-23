# 7MMTV 按摩SPA源（只做按摩SPA相关，不做全站）TVBox Python 版
# 站：https://7mmtv.sx/en（2026-12-18 沙箱实测可达）
# 真分类（站方 genre 表实测）：censored Massage(162)/Massage Parlor(29,日文エステ)/Lotion(188)；
#   amateurjav Esthetic massage(19,エステ・マッサージ)/Lotion・Oil(56,ローション・オイル)。
# 搜索类（站方无此分类，走站内搜索 /en/searchall_search/all/{词}/{页}.html，实测每页20条）：
#   オイルマッサージ/回春マッサージ/メンズエステ/性感マッサージ。
# 播放 v1.3.0（2026-12-18）：playmogo/dood 镜像沙箱出口全超时、手机WebView过不了CF，直链取不到；只有playmogo线时按番号站内搜索同番号其他版本自动换线，无则线路名标注需过验证；embed/清单验超时收紧。
# 播放 v1.2.0（2026-12-18 再修）：线路排序 VidHide>play.php>playmogo；play.php 线逐部验清单正文，活线出直链（MLW-2200 实测整片），死线跳过；只剩 playmogo(CF) 时回嵌页 parse 1 进 WebView，不回详情页转圈；unknown 不再放行。
# 播放 v1.1.0（2026-12-18 修）：详情页 mvarr 全部线路编码串经进制/异或+AES-128-CBC 解出嵌页地址。
#   旧版只走 play.php 路，其 streamsuperpro m3u8 实测手机+沙箱均回 200 一字节空体（死线），已弃用不取。
#   新版优先 VidHide/StreamHG 系嵌页（mmvh/mmsi 等）：packer 解包取 links.hls2 master.m3u8，
#   脚本内验清单正文（#EXTM3U+变体/分片）才出 parse 0；清单是空体/假页则换线。
#   playmogo 路有 Cloudflare 挑战、脚本取不到，只剩这类线时回详情页 parse 1 进 WebView 播。
import base64
import html as _html
import re
import urllib.parse
import urllib.request

try:
    from base.spider import Spider as _BaseSpider
except Exception:
    _BaseSpider = object

try:
    import requests as _requests
except Exception:
    _requests = None


def _gf_mul(a, b):
    r = 0
    while b:
        if b & 1:
            r ^= a
        a = ((a << 1) ^ (0x1B if a & 0x80 else 0)) & 0xFF
        b >>= 1
    return r


def _build_sboxes():
    sbox = []
    for i in range(256):
        inv = 0
        if i:
            inv = 1
            for _ in range(254):
                inv = _gf_mul(inv, i)
        x = inv
        for n in (1, 2, 3, 4):
            x ^= ((inv << n) | (inv >> (8 - n))) & 0xFF
        sbox.append((x ^ 0x63) & 0xFF)
    inv_sbox = [0] * 256
    for i, v in enumerate(sbox):
        inv_sbox[v] = i
    return sbox, inv_sbox


_SBOX, _INV_SBOX = _build_sboxes()
_RCON = [1, 2, 4, 8, 16, 32, 64, 128, 27, 54]


def _aes128_cbc_decrypt(data, key, iv):
    if not data or len(data) % 16 or len(key) != 16 or len(iv) != 16:
        return b""
    w = [list(key[4 * i:4 * i + 4]) for i in range(4)]
    for i in range(4, 44):
        t = list(w[i - 1])
        if i % 4 == 0:
            t = [_SBOX[t[1]] ^ _RCON[i // 4 - 1], _SBOX[t[2]], _SBOX[t[3]], _SBOX[t[0]]]
        w.append([w[i - 4][j] ^ t[j] for j in range(4)])

    def decrypt_block(block):
        s = [[block[4 * c + r] for c in range(4)] for r in range(4)]

        def add_rk(rnd):
            for c in range(4):
                for r in range(4):
                    s[r][c] ^= w[rnd * 4 + c][r]

        def shift_rows():
            for r in range(1, 4):
                row = s[r][:]
                for c in range(4):
                    s[r][c] = row[(c - r) % 4]

        def sub_bytes():
            for r in range(4):
                for c in range(4):
                    s[r][c] = _INV_SBOX[s[r][c]]

        def mix_columns():
            for c in range(4):
                a = [s[r][c] for r in range(4)]
                s[0][c] = _gf_mul(a[0], 14) ^ _gf_mul(a[1], 11) ^ _gf_mul(a[2], 13) ^ _gf_mul(a[3], 9)
                s[1][c] = _gf_mul(a[0], 9) ^ _gf_mul(a[1], 14) ^ _gf_mul(a[2], 11) ^ _gf_mul(a[3], 13)
                s[2][c] = _gf_mul(a[0], 13) ^ _gf_mul(a[1], 9) ^ _gf_mul(a[2], 14) ^ _gf_mul(a[3], 11)
                s[3][c] = _gf_mul(a[0], 11) ^ _gf_mul(a[1], 13) ^ _gf_mul(a[2], 9) ^ _gf_mul(a[3], 14)

        add_rk(10)
        for rnd in range(9, 0, -1):
            shift_rows()
            sub_bytes()
            add_rk(rnd)
            mix_columns()
        shift_rows()
        sub_bytes()
        add_rk(0)
        return bytes(s[r][c] for c in range(4) for r in range(4))

    out = bytearray()
    prev = iv
    for i in range(0, len(data), 16):
        blk = data[i:i + 16]
        dec = decrypt_block(blk)
        out.extend(dec[j] ^ prev[j] for j in range(16))
        prev = blk
    pad = out[-1] if out else 0
    if 1 <= pad <= 16:
        out = out[:-pad]
    return bytes(out)


class Spider(_BaseSpider):
    def __init__(self):
        self.host = "https://7mmtv.sx"
        self.ua = "Mozilla/5.0 (Linux; Android 12; Pixel 6) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0 Mobile Safari/537.36"
        self.headers = {"User-Agent": self.ua, "Referer": self.host + "/", "Accept-Language": "en-US,en;q=0.9,ja;q=0.8,zh;q=0.7"}
        self._line_cache = {}
        self.cats = [
            {"type_id": "c:censored:162:Massage", "type_name": "Massage（マッサージ・按摩）"},
            {"type_id": "c:censored:29:Massage Parlor", "type_name": "Massage Parlor（エステ・美容SPA）"},
            {"type_id": "c:censored:188:Lotion", "type_name": "Lotion（ローション・精油润滑）"},
            {"type_id": "c:amateurjav:19:Esthetic massage", "type_name": "Esthetic massage（エステ・マッサージ・美容按摩·素人）"},
            {"type_id": "c:amateurjav:56:Lotion・Oil", "type_name": "Lotion・Oil（ローション・オイル・精油·素人）"},
            {"type_id": "s:オイルマッサージ", "type_name": "オイルマッサージ（精油推油·搜索）"},
            {"type_id": "s:回春マッサージ", "type_name": "回春マッサージ（回春按摩·搜索）"},
            {"type_id": "s:メンズエステ", "type_name": "メンズエステ（男士SPA·搜索）"},
            {"type_id": "s:性感マッサージ", "type_name": "性感マッサージ（性感按摩·搜索）"},
        ]

    def init(self, extend=""):
        return True

    def getName(self):
        return "7MMTV按摩SPA"

    def fix_url(self, u):
        if not u:
            return ""
        if u.startswith("//"):
            return "https:" + u
        if u.startswith("/"):
            return self.host + u
        return u

    def _get(self, url, ref=None, timeout=9):
        headers = dict(self.headers)
        if ref:
            headers["Referer"] = ref
        if _requests is not None:
            try:
                r = _requests.get(url, headers=headers, timeout=timeout)
                return r.text if r.status_code == 200 else ""
            except Exception:
                return ""
        try:
            req = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(req, timeout=timeout) as r:
                if r.status != 200:
                    return ""
                return r.read().decode("utf-8", "ignore")
        except Exception as e:
            partial = getattr(e, "partial", None)
            if partial:
                return partial.decode("utf-8", "ignore")
            return ""

    def _clean(self, s):
        if not s:
            return ""
        s = re.sub(r"<[^>]*>", " ", str(s))
        return " ".join(_html.unescape(s).split())

    def _list_url(self, tid, pg):
        t = str(tid or self.cats[0]["type_id"])
        try:
            page = max(1, int(pg))
        except Exception:
            page = 1
        if t.startswith("s:"):
            return self.host + "/en/searchall_search/all/" + urllib.parse.quote(t[2:]) + "/" + str(page) + ".html"
        parts = t.split(":")
        if len(parts) >= 4 and parts[0] == "c":
            return self.host + "/en/" + parts[1] + "_category/" + parts[2] + "/" + urllib.parse.quote(":".join(parts[3:])) + "/" + str(page) + ".html"
        return self.host + "/en/censored_category/162/Massage/" + str(page) + ".html"

    def _search_url(self, kw, pg):
        try:
            page = max(1, int(pg))
        except Exception:
            page = 1
        return self.host + "/en/searchall_search/all/" + urllib.parse.quote(kw or "") + "/" + str(page) + ".html"

    def _cards(self, page_html):
        out = []
        seen = set()
        if not page_html:
            return out
        for block in page_html.split("col-item")[1:]:
            m = re.search(r'video-title.*?href="([^"]+)"[^>]*>(.*?)</a>', block, re.S)
            if not m:
                continue
            href = self.fix_url(m.group(1))
            if href in seen:
                continue
            title = self._clean(m.group(2))
            if not title:
                continue
            pm = re.search(r"<img[^>]*class='lazyload'[^>]*data-src='([^']+)'", block) or re.search(r"<img[^>]*data-src='([^']+)'", block)
            pic = self.fix_url(pm.group(1)) if pm else ""
            dm = re.search(r"small text-muted'>\s*([\d-]+)", block)
            seen.add(href)
            out.append({"vod_id": href, "vod_name": title, "vod_pic": pic, "vod_remarks": dm.group(1) if dm else "", "item_type": "video"})
        return out

    def _has_next(self, page_html, pg, n):
        if not page_html or not n:
            return False
        return ("/" + str(pg + 1) + ".html") in page_html

    def _page(self, tid, pg):
        try:
            page = max(1, int(pg))
        except Exception:
            page = 1
        page_html = self._get(self._list_url(tid, page))
        lst = self._cards(page_html)
        return {"class": self.cats, "list": lst, "page": page, "pagecount": page + 1 if self._has_next(page_html, page, len(lst)) else page}

    def homeContent(self, filter):
        try:
            r = self._page(self.cats[0]["type_id"], 1)
            return {"class": self.cats, "list": r["list"]}
        except Exception:
            return {"class": self.cats, "list": []}

    def homeVideoContent(self):
        try:
            return {"list": self._page(self.cats[0]["type_id"], 1)["list"]}
        except Exception:
            return {"list": []}

    def categoryContent(self, tid, pg, filter, extend):
        try:
            return self._page(tid or self.cats[0]["type_id"], pg or 1)
        except Exception:
            return {"class": self.cats, "list": [], "page": pg or 1, "pagecount": pg or 1}

    def searchContent(self, key, quick, pg=1):
        try:
            try:
                page = max(1, int(pg))
            except Exception:
                page = 1
            page_html = self._get(self._search_url(key or "", page))
            lst = self._cards(page_html)
            return {"class": self.cats, "list": lst, "page": page, "pagecount": page + 1 if self._has_next(page_html, page, len(lst)) else page}
        except Exception:
            return {"class": self.cats, "list": [], "page": 1, "pagecount": 1}

    def detailContent(self, ids):
        vid = str(ids[0]) if ids else ""
        vod = {"vod_id": vid, "vod_name": vid, "vod_pic": "", "type_name": "7MMTV按摩SPA", "vod_play_from": "默认线路", "vod_play_url": "正片$" + vid, "item_type": "video"}
        try:
            page_html = self._get(vid)
            if page_html:
                lines = self._lines(page_html)
                self._line_cache[vid] = lines
                if lines and all("playmogo" in u for u in lines):
                    alt = self._alt_detail(vid)
                    if alt:
                        vod["vod_play_from"] = "同番号换线$$$需过验证"
                        vod["vod_play_url"] = "正片$" + alt + "$$$正片$" + vid
                    else:
                        vod["vod_play_from"] = "需过验证"
                h1 = re.search(r"<h1[^>]*>(.*?)</h1>", page_html, re.S | re.I)
                if h1 and self._clean(h1.group(1)):
                    vod["vod_name"] = self._clean(h1.group(1))
                pm = re.search(r'"thumbnailUrl":\s*"([^"]+)"', page_html)
                if pm:
                    vod["vod_pic"] = self.fix_url(pm.group(1))
                dm = re.search(r'<meta[^>]*name=["\']description["\'][^>]*content=["\']([^"\']+)["\']', page_html, re.I)
                if dm:
                    vod["vod_content"] = self._clean(dm.group(1))
            return {"list": [vod]}
        except Exception:
            return {"list": [vod]}

    def _code_of(self, url):
        m = re.search(r"/([A-Za-z]{2,}-?\d{2,})\.html", str(url or ""))
        return m.group(1).upper() if m else ""

    def _alt_detail(self, vid):
        code = self._code_of(vid)
        if not code:
            return ""
        try:
            cards = self._cards(self._get(self._search_url(code, 1), timeout=5))
            tried = 0
            for c in cards:
                u = c.get("vod_id") or ""
                if not u or u == vid or code not in (c.get("vod_name") or "").upper():
                    continue
                if tried >= 2:
                    break
                tried += 1
                lines = self._lines(self._get(u, timeout=5))
                if lines and any("playmogo" not in x for x in lines):
                    self._line_cache[u] = lines
                    return u
        except Exception:
            pass
        return ""

    def _lines(self, page_html):
        out = []
        try:
            radix_m = re.search(r"hcdeedg252\s*=\s*(\d+)", page_html)
            xor_m = re.search(r"hadeedg252\s*=\s*(\d+)", page_html)
            key_m = re.search(r"var argdeqweqweqwe\s*=\s*'([^']+)'", page_html)
            iv_m = re.search(r"var hdddedg252\s*=\s*'([^']+)'", page_html)
            if not (radix_m and key_m and iv_m):
                return out
            radix = int(radix_m.group(1))
            xorv = int(xor_m.group(1)) if xor_m else 0
            r = radix if radix <= 25 else radix % 25
            for m in re.finditer(r"mvarr\['(\d+_\d+)'\]=\[\['([^']*)','([^']*)','[^']*','([^']*)'", page_html):
                enc, host = m.group(3), m.group(4)
                if not enc or not host:
                    continue
                try:
                    b64 = "".join(chr(int(p, r) ^ xorv) for p in enc.split(chr(r + 97)) if p)
                    plain = _aes128_cbc_decrypt(base64.b64decode(b64), key_m.group(1).encode(), iv_m.group(1).encode())
                    if not plain:
                        continue
                    out.append(self.fix_url(host + plain.decode("utf-8", "ignore")))
                except Exception:
                    continue
        except Exception:
            pass
        return out

    def _unpack(self, page_html):
        try:
            m = re.search(r"eval\(function\(p,a,c,k,e,d\)\{.*?\}\('(.*)',(\d+),(\d+),'([^']*)'\.split\('\|'\)", page_html or "", re.S)
            if not m:
                return ""
            p, a, c, k = m.group(1), int(m.group(2)), int(m.group(3)), m.group(4).split("|")

            def enc(n):
                s = "" if n < a else enc(n // a)
                n = n % a
                return s + (chr(n + 29) if n > 35 else "0123456789abcdefghijklmnopqrstuvwxyz"[n])

            d = {}
            for i in range(c - 1, -1, -1):
                d[enc(i)] = k[i] if i < len(k) and k[i] else enc(i)
            return re.sub(r"\b\w+\b", lambda mm: d.get(mm.group(0), mm.group(0)), p)
        except Exception:
            return ""

    def _candidates(self, embed_html, embed_url):
        out = []
        text = embed_html or ""
        unpacked = self._unpack(text)
        for src in (unpacked, text):
            if not src:
                continue
            links = dict(re.findall(r'"(hls\d)":"([^"]+)"', src))
            for name in ("hls2", "hls3", "hls4"):
                u = links.get(name, "")
                if u:
                    out.append(urllib.parse.urljoin(embed_url, u.replace("\\/", "/")))
            if out:
                break
        if not out:
            for m in re.finditer(r"https?://[^\s\"'<>\\]+\.m3u8[^\s\"'<>\\]*", text):
                out.append(m.group(0))
        seen = set()
        uniq = []
        for u in out:
            if u not in seen:
                seen.add(u)
                uniq.append(u)
        return uniq

    def _verify_playlist(self, url, ref):
        try:
            headers = {"User-Agent": self.ua, "Referer": ref}
            if _requests is not None:
                r = _requests.get(url, headers=headers, timeout=8, stream=True)
                body = ""
                try:
                    for chunk in r.iter_content(8192):
                        body += chunk.decode("utf-8", "ignore")
                        if len(body) >= 16384 or "#EXTINF" in body or "#EXT-X-STREAM-INF" in body:
                            break
                finally:
                    r.close()
                if r.status_code != 200:
                    return "bad" if body.strip() else "unknown"
            else:
                req = urllib.request.Request(url, headers=headers)
                with urllib.request.urlopen(req, timeout=8) as r:
                    body = r.read().decode("utf-8", "ignore")
            if "#EXTM3U" in body[:64] and ("#EXT-X-STREAM-INF" in body or "#EXTINF" in body):
                return "ok"
            return "bad" if body.strip() else "unknown"
        except Exception:
            return "unknown"

    def _rank(self, u):
        if "playmogo" in u:
            return 2
        if "play.php" in u:
            return 1
        return 0

    def _try_line(self, embed_url, page):
        embed_html = self._get(embed_url, ref=page, timeout=8)
        if not embed_html:
            return None
        cands = self._candidates(embed_html, embed_url)
        cands.sort(key=lambda u: ("/2/" not in u, "/1/" not in u))
        unknown = None
        for cand in cands[:2]:
            v = self._verify_playlist(cand, embed_url)
            if v == "ok":
                return {"parse": 0, "url": cand, "header": {"User-Agent": self.ua, "Referer": embed_url}, "item_type": "video"}
            if v == "unknown" and unknown is None:
                unknown = cand
        if unknown:
            return {"parse": 0, "url": unknown, "header": {"User-Agent": self.ua, "Referer": embed_url}, "item_type": "video"}
        return None

    def playerContent(self, flag, id, vipFlags):
        page = str(id or "")
        lines = []
        try:
            lines = self._line_cache.get(page) or []
            if not lines:
                page_html = self._get(page, timeout=6)
                lines = self._lines(page_html) if page_html else []
                if lines:
                    self._line_cache[page] = lines
            ordered = sorted(lines, key=self._rank)
            fetchable = [u for u in ordered if "playmogo" not in u][:3]
            results = {}
            if len(fetchable) > 1:
                try:
                    from concurrent.futures import ThreadPoolExecutor
                    with ThreadPoolExecutor(max_workers=len(fetchable)) as ex:
                        futs = {ex.submit(self._try_line, u, page): u for u in fetchable}
                        for fut, u in futs.items():
                            try:
                                results[u] = fut.result(timeout=10)
                            except Exception:
                                results[u] = None
                except Exception:
                    results = {}
            for u in fetchable:
                r = results.get(u) if results else self._try_line(u, page)
                if r:
                    return r
            if ordered and all("playmogo" in u for u in ordered) and "需过验证" not in str(flag or ""):
                alt = self._alt_detail(page)
                if alt:
                    return self.playerContent("同番号换线", alt, vipFlags)
            if ordered:
                return {"parse": 1, "url": ordered[0], "header": {"User-Agent": self.ua, "Referer": page}, "msg": "直链线不可用，进播放页", "item_type": "video"}
        except Exception:
            pass
        return {"parse": 1, "url": page, "header": {"User-Agent": self.ua, "Referer": self.host + "/"}, "item_type": "video"}

    def isVideoFormat(self, url):
        return bool(url) and (".m3u8" in url or ".mp4" in url)

    def manualVideoCheck(self):
        return False

    def localProxy(self, param):
        return None
