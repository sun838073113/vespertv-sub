# 亚洲按摩SPA（MissAV 按摩分类）TVBox Python 源 v1.1.0（2026-12-18 审计优化）
# 慢点：站方页沙箱 3.2-5.2s/页，旧版列表→详情→取播三次串行全价重拉，播放器再拉
# master/variant/首分片（CDN TTFB 3-5s）。修：页面/卡片/stream/master 档位缓存，
# 详情命中卡片缓存即回并后台预取 stream+master，取播带 format="hls" 与
# 720p/480p candidates 备线，超时 18s 收紧 12s、快速失败重试一次。
import re
import threading
import time
import urllib.parse
import urllib.request
try:
    from base.spider import Spider as _BaseSpider
except Exception:
    _BaseSpider = object


class Spider(_BaseSpider):
    _lock = threading.Lock()
    _page_cache = {}
    _card_cache = {}
    _stream_cache = {}
    _variant_cache = {}
    _prefetching = set()
    _inflight = {}

    def __init__(self):
        self.host = "https://missav.rest"
        self.base = self.host + "/cn"
        self.headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36", "Referer": self.host + "/", "Accept-Language": "zh-CN,zh;q=0.9,ja;q=0.8,en;q=0.7"}
        self.cats = [
            {"type_id": "g:エステ・マッサージ", "type_name": "エステ・マッサージ（美容SPA按摩）"},
            {"type_id": "g:マッサージ", "type_name": "マッサージ（按摩）"},
            {"type_id": "s:オイルマッサージ", "type_name": "オイルマッサージ（精油推油）"},
            {"type_id": "s:エステ", "type_name": "エステ（美容SPA）"},
            {"type_id": "s:回春マッサージ", "type_name": "回春マッサージ（回春按摩）"},
            {"type_id": "s:メンズエステ", "type_name": "メンズエステ（男士SPA）"},
            {"type_id": "s:性感マッサージ", "type_name": "性感マッサージ（性感按摩）"},
        ]

    def init(self, extend=""):
        return True

    def getName(self):
        return "亚洲按摩SPA"

    def fix_url(self, u):
        if not u or u.startswith("data:"):
            return ""
        if u.startswith("//"):
            return "https:" + u
        if u.startswith("/"):
            return self.host + u
        return u

    def _get(self, url, timeout=12, cache=True):
        if cache:
            with Spider._lock:
                hit = Spider._page_cache.get(url)
                if hit and time.time() - hit[0] < 120:
                    return hit[1]
        if cache:
            with Spider._lock:
                pending = Spider._inflight.get(url)
                if pending is None:
                    pending = threading.Event()
                    Spider._inflight[url] = pending
                    owner = True
                else:
                    owner = False
            if not owner:
                pending.wait(16)
                with Spider._lock:
                    hit = Spider._page_cache.get(url)
                return hit[1] if hit else ""
        else:
            pending = None
        try:
            return self._get_owned(url, timeout, cache)
        finally:
            if pending is not None:
                with Spider._lock:
                    Spider._inflight.pop(url, None)
                pending.set()

    def _get_owned(self, url, timeout, cache):
        for attempt in range(2):
            t0 = time.time()
            try:
                req = urllib.request.Request(url, headers=self.headers)
                with urllib.request.urlopen(req, timeout=timeout) as r:
                    if r.status != 200:
                        raise Exception("http %d" % r.status)
                    text = r.read(3 * 1024 * 1024).decode("utf-8", "ignore")
                if cache and text:
                    with Spider._lock:
                        Spider._page_cache[url] = (time.time(), text)
                        if len(Spider._page_cache) > 60:
                            Spider._page_cache.pop(next(iter(Spider._page_cache)))
                    self._remember_stream(url, text)
                return text
            except Exception:
                # 快速失败（重置/403）才重试；慢超时再重试只会更慢
                if attempt == 0 and time.time() - t0 < 4:
                    continue
                return ""
        return ""

    def _remember_stream(self, url, html):
        m = re.match(r"https://missav\.rest/cn/([a-z0-9_-]+)$", url or "")
        if not m:
            return
        stream = self._stream(html)
        if stream:
            with Spider._lock:
                Spider._stream_cache[m.group(1)] = (time.time(), stream)

    def _clean(self, s):
        if not s:
            return ""
        s = re.sub(r"&nbsp;", " ", str(s))
        s = s.replace("&amp;", "&").replace("&lt;", "<").replace("&gt;", ">").replace("&quot;", '"').replace("&#39;", "'")
        s = re.sub(r"&#(\d+);", lambda m: chr(int(m.group(1))), s)
        s = re.sub(r"<[^>]*>", "", s)
        return re.sub(r"\s+", " ", s).strip()

    def _list_url(self, tid, pg):
        t = str(tid or self.cats[0]["type_id"])
        kind, name = ("g", t)
        if ":" in t:
            kind, name = t.split(":", 1)
        u = self.base + ("/search/" if kind == "s" else "/genres/") + urllib.parse.quote(name)
        if pg and int(pg) > 1:
            u += "?page=" + str(int(pg))
        return u

    def _slug(self, href):
        if not href:
            return ""
        p = re.split(r"[?#]", str(href))[0].rstrip("/")
        segs = [x for x in p.split("/") if x]
        if not segs:
            return ""
        slug = segs[-1].lower()
        if slug in ("cn", "en", "zh", "ja", "ko", "fil", "genres", "search", "actresses", "makers", "series", "labels", "directors", "tags", "playlists", "saved", "new", "release"):
            return ""
        if not re.match(r"^[a-z0-9_-]{3,120}$", slug) or not re.search(r"[0-9-]", slug):
            return ""
        return slug

    def _bad_pic(self, u):
        if not u or u.startswith("data:"):
            return True
        s = re.split(r"[?#]", u)[0]
        return bool(re.search(r"\.(mp4|webm|m3u8|ts|mov|mkv|avi|mp3|m4a|ogg)$", s, re.I) or re.search(r"(placeholder|loading|blank|spacer|1x1|logo|favicon|avatar|empty)\.(gif|png|svg|jpg|webp)", s, re.I))

    def _poster(self, block, slug):
        for tag in re.findall(r"<img\b.*?>", block, re.S | re.I):
            for attr in ("data-src", "data-original", "data-lazy-src", "srcset", "src"):
                m = re.search(r"\b" + attr + r'=["\']([^"\']+)["\']', tag, re.I)
                if not m:
                    continue
                cand = m.group(1).split(",")[0].strip().split()[0] if m.group(1).strip() else ""
                if self._bad_pic(cand):
                    continue
                u = self.fix_url(cand)
                if u.startswith("http"):
                    return u
        return "https://d-surrit.mrstcdn.store/" + re.sub(r"-uncensored-leak$", "", slug) + "/cover-t.jpg" if slug else ""

    def _cards(self, html):
        out, seen = [], set()
        if not html or "thumbnail" not in html:
            return out
        idx = [m.start() for m in re.finditer(r'<div\b[^>]*class=["\'][^"\']*\bthumbnail\b[^"\']*["\'][^>]*>', html, re.I)]
        for i, start in enumerate(idx):
            end = idx[i + 1] if i + 1 < len(idx) else min(len(html), start + 4500)
            b = html[start:end]
            try:
                hm = re.search(r'<a\b[^>]*href=["\']([^"\']+)["\']', b, re.I)
                if not hm:
                    continue
                slug = self._slug(self._clean(hm.group(1)))
                if not slug or slug in seen:
                    continue
                title = ""
                for am in re.finditer(r"<a\b[^>]*>(.*?)</a>", b, re.S | re.I):
                    t = self._clean(am.group(1))
                    if len(t) >= 3 and not re.match(r"^\d{1,2}:\d{2}(:\d{2})?$", t) and t.upper() not in ("HD", "4K", "NEW", "VR") and len(t) > len(title):
                        title = t
                if not title:
                    alt = re.search(r'<img\b.*?\balt=["\']([^"\']+)["\']', b, re.S | re.I)
                    title = self._clean(alt.group(1)) if alt else slug.upper()
                dm = re.search(r"\b((?:\d{1,2}:)?\d{2}:\d{2})\b", b)
                seen.add(slug)
                card = {"vod_id": slug, "vod_name": title, "vod_pic": self._poster(b, slug), "vod_remarks": dm.group(1) if dm else "", "item_type": "video"}
                out.append(card)
                with Spider._lock:
                    Spider._card_cache[slug] = card
                    if len(Spider._card_cache) > 400:
                        Spider._card_cache.pop(next(iter(Spider._card_cache)))
            except Exception:
                continue
        return out

    def _has_next(self, html, pg, n):
        if not html or not n:
            return False
        return bool(re.search(r"[?&]page=" + str(int(pg) + 1) + r'(?:[&#"\']|$)', html, re.I) or re.search(r'rel=["\']next["\']', html, re.I))

    def _page(self, tid, pg):
        page = int(pg or 1)
        html = self._get(self._list_url(tid, page))
        lst = self._cards(html)
        return {"class": self.cats, "list": lst, "page": page, "pagecount": page + 1 if self._has_next(html, page, len(lst)) else page}

    def homeContent(self, filter):
        r = self._page(self.cats[0]["type_id"], 1)
        return {"class": self.cats, "list": r["list"]}

    def homeVideoContent(self):
        return {"list": self._page(self.cats[0]["type_id"], 1)["list"]}

    def categoryContent(self, tid, pg, filter, extend):
        return self._page(tid or self.cats[0]["type_id"], pg or 1)

    def searchContent(self, key, quick, pg=1):
        page = int(pg or 1)
        url = self.base + "/search/" + urllib.parse.quote(str(key or ""))
        if page > 1:
            url += "?page=" + str(page)
        html = self._get(url)
        lst = self._cards(html)
        return {"list": lst, "page": page, "pagecount": page + 1 if self._has_next(html, page, len(lst)) else page}

    def _prefetch(self, slug):
        with Spider._lock:
            if slug in Spider._prefetching:
                return
            hit = Spider._stream_cache.get(slug)
            if hit and time.time() - hit[0] < 1800 and hit[1] in Spider._variant_cache:
                return
            Spider._prefetching.add(slug)

        def run():
            try:
                stream = self._stream_of(slug)
                if stream:
                    self._variants(stream)
            except Exception:
                pass
            finally:
                with Spider._lock:
                    Spider._prefetching.discard(slug)

        threading.Thread(target=run, daemon=True).start()

    def _stream_of(self, slug):
        with Spider._lock:
            hit = Spider._stream_cache.get(slug)
            if hit and time.time() - hit[0] < 1800:
                return hit[1]
        stream = self._stream(self._get(self.base + "/" + urllib.parse.quote(slug)))
        if stream:
            with Spider._lock:
                Spider._stream_cache[slug] = (time.time(), stream)
        return stream

    def _variants(self, master):
        with Spider._lock:
            hit = Spider._variant_cache.get(master)
            if hit and time.time() - hit[0] < 1800:
                return hit[1]
        out = []
        try:
            headers = {"User-Agent": self.headers["User-Agent"], "Referer": self.host + "/", "Origin": self.host}
            req = urllib.request.Request(master, headers=headers)
            with urllib.request.urlopen(req, timeout=10) as r:
                text = r.read(256 * 1024).decode("utf-8", "ignore")
            bw = 0
            for line in text.splitlines():
                line = line.strip()
                if line.startswith("#EXT-X-STREAM-INF"):
                    m = re.search(r"BANDWIDTH=(\d+)", line)
                    bw = int(m.group(1)) if m else 0
                    rm = re.search(r"RESOLUTION=(\d+)x(\d+)", line)
                    name = (rm.group(2) + "p") if rm else "档位"
                elif line and not line.startswith("#"):
                    out.append((bw, name, urllib.parse.urljoin(master, line)))
                    bw, name = 0, "档位"
            out.sort(key=lambda x: -x[0])
        except Exception:
            out = []
        with Spider._lock:
            Spider._variant_cache[master] = (time.time(), out)
        return out

    def detailContent(self, ids):
        vid = str(ids[0]).lower() if ids else ""
        vod = {"vod_id": vid, "vod_name": vid.upper(), "vod_pic": "https://d-surrit.mrstcdn.store/" + re.sub(r"-uncensored-leak$", "", vid) + "/cover-n.jpg", "type_name": "亚洲按摩SPA", "vod_play_from": "默认线路", "vod_play_url": "正片$" + vid, "item_type": "video"}
        with Spider._lock:
            card = Spider._card_cache.get(vid)
        if card:
            vod["vod_name"] = card["vod_name"]
            if card.get("vod_pic"):
                vod["vod_pic"] = card["vod_pic"]
            vod["vod_remarks"] = card.get("vod_remarks", "")
            self._prefetch(vid)
            return {"list": [vod]}
        html = self._get(self.base + "/" + urllib.parse.quote(vid))
        if html:
            h1 = re.search(r"<h1\b[^>]*>(.*?)</h1>", html, re.S | re.I)
            title = self._clean(h1.group(1)) if h1 else ""
            if not title:
                og = re.search(r'<meta\b[^>]*property=["\']og:title["\'][^>]*content=["\']([^"\']+)["\']', html, re.I)
                title = re.sub(r"\s*[-|]\s*MissAV.*$", "", self._clean(og.group(1)), flags=re.I) if og else ""
            if title:
                vod["vod_name"] = title
            ogi = re.search(r'<meta\b[^>]*property=["\']og:image["\'][^>]*content=["\']([^"\']+)["\']', html, re.I)
            if ogi and not self._bad_pic(ogi.group(1)):
                vod["vod_pic"] = self.fix_url(ogi.group(1))
            od = re.search(r'<meta\b[^>]*property=["\']og:description["\'][^>]*content=["\']([^"\']+)["\']', html, re.I)
            if od:
                vod["vod_content"] = self._clean(od.group(1))
            self._prefetch(vid)
        return {"list": [vod]}

    def _unpack(self, html):
        chunks = []
        chars = "0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ"

        def enc(num, base):
            return (enc(num // base, base) if num >= base else "") + (chr(num % base + 29) if num % base > 35 else chars[num % base])

        pat = re.compile(r"eval\(function\(p,a,c,k,e,[dr]\)\{.*?\}\(\s*(['\"])(.*?)\1\s*,\s*(\d+)\s*,\s*(\d+)\s*,\s*(['\"])(.*?)\5\.split\(['\"]\|['\"]\)", re.S)
        for m in pat.finditer(html or ""):
            try:
                payload = m.group(2).replace("\\'", "'").replace('\\"', '"')
                radix, count = int(m.group(3)), int(m.group(4))
                sym = m.group(6).split("|")
                if not radix or not count or not sym:
                    continue
                d = {enc(i, radix): (sym[i] or enc(i, radix)) for i in range(count - 1, -1, -1)}
                chunks.append(re.sub(r"\b\w+\b", lambda w: d.get(w.group(0), w.group(0)), payload))
            except Exception:
                continue
        return "\n".join(chunks)

    def _stream(self, html):
        if not html:
            return ""
        combined = self._unpack(html) + "\n" + html
        best = ""
        for m in re.finditer(r"(https?:\\?/\\?/[^\s\"'<>\\]+\.m3u8(?:\?[^\s\"'<>\\]*)?)", combined, re.I):
            u = m.group(1).replace("\\/", "/")
            if not re.match(r"^https?://[^\s\"'<>]+\.m3u8(?:\?[^\s\"'<>]*)?$", u, re.I):
                continue
            if "playlist.m3u8" in u.lower():
                return u
            if not best:
                best = u
        if best:
            return best
        hm = re.search(r"(https?://[a-z0-9.-]*(?:surrit|mrstcdn)[a-z0-9.-]*/[a-f0-9]{8}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{12})", combined, re.I)
        return hm.group(1) + "/playlist.m3u8" if hm else ""

    def playerContent(self, flag, id, vipFlags):
        slug = str(id or "").lower()
        page = self.base + "/" + urllib.parse.quote(slug)
        stream = self._stream_of(slug)
        if stream:
            header = {"User-Agent": self.headers["User-Agent"], "Referer": self.host + "/", "Origin": self.host}
            out = {"parse": 0, "url": stream, "header": header, "format": "hls", "item_type": "video"}
            with Spider._lock:
                hit = Spider._variant_cache.get(stream)
            if hit and hit[1]:
                # 预取到的档位作备线：master/ABR 出错时宿主可切 720p/480p 直链
                out["candidates"] = [{"url": u, "name": n, "format": "hls", "header": header} for _, n, u in hit[1][:2]]
            else:
                self._prefetch(slug)
            return out
        return {"parse": 1, "url": page, "header": self.headers, "item_type": "video"}

    def isVideoFormat(self, url):
        return bool(url) and (".m3u8" in url or ".mp4" in url)

    def manualVideoCheck(self):
        return False

    def localProxy(self, param):
        return None
