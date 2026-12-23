# TokyoMotion按摩SPA（TokyoMotion 按摩SPA相关）TVBox Python 源
# 站 www.tokyomotion.net；站方真分类 9 个无按摩类（/categories 实测），全部走站内搜索
# /search?search_query={词}&search_type=videos&type=public（2026-12-18 实测）。
# 日文 6 词与中文 按摩/回春按摩/性感按摩 实测有结果；精油推油/美容SPA/男士SPA 实测 0 条不放空分类。
# 必须带 Accept-Encoding: gzip：不带时响应会被截断（列表只剩约 12/20 条，2026-12-18 实测）；
# requests 优先，urllib+gzip 解压兜底。
# 播放详情页 /vsrc/hd|sd/{hash} 带 Referer 跳签名 mp4（现验 206）parse 0；取不到回播放页 parse 1。
# v1.0.2（2026-12-18 审计优化）：init 不联网、分类写死；硬总时限（home 9s、其余 12s，
# 原 socket 超时慢时可叠加超限、home 8s 在站方慢时恒空且每次重拉）；类级共享缓存
# （列表新鲜10分钟+stale6小时、详情5分钟、新实例/预热复用）、同 URL 并发去重、失败负缓存
# （home 20s、详情刚失败 player 立即 parse1）、Session 连接复用、详情读到 vsrc+og 即停、
# player HEAD 解析 /vsrc 301 到签名 mp4 并带 Referer（CDN 无 Referer 实测 403、moov 在文件尾）。
import re
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import zlib
try:
    import requests
except Exception:
    requests = None
try:
    from base.spider import Spider as _BaseSpider
except Exception:
    _BaseSpider = object


class Spider(_BaseSpider):
    _vsrc_cache = {}

    def __init__(self):
        self.host = "https://www.tokyomotion.net"
        self.headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36", "Referer": self.host + "/", "Accept-Language": "ja,en;q=0.8,zh-CN;q=0.7"}
        self.cats = [
            {"type_id": "s:マッサージ", "type_name": "マッサージ（按摩）"},
            {"type_id": "s:オイルマッサージ", "type_name": "オイルマッサージ（精油推油）"},
            {"type_id": "s:エステ", "type_name": "エステ（美容SPA）"},
            {"type_id": "s:回春マッサージ", "type_name": "回春マッサージ（回春按摩）"},
            {"type_id": "s:メンズエステ", "type_name": "メンズエステ（男士SPA）"},
            {"type_id": "s:性感マッサージ", "type_name": "性感マッサージ（性感按摩）"},
            {"type_id": "s:按摩", "type_name": "按摩（中文搜索）"},
            {"type_id": "s:回春按摩", "type_name": "回春按摩（中文搜索）"},
            {"type_id": "s:性感按摩", "type_name": "性感按摩（中文搜索）"},
        ]
        self._vsrc_cache = Spider._vsrc_cache

    def init(self, extend=""):
        return True

    def getName(self):
        return "TokyoMotion按摩SPA"

    def fix_url(self, u):
        if not u or u.startswith("data:"):
            return ""
        if u.startswith("//"):
            return "https:" + u
        if u.startswith("/"):
            return self.host + u
        return u

    _cache = {}
    _fail = {}
    _locks = {}
    _guard = threading.Lock()
    _session = None
    _resolved = {}

    def _url_lock(self, url):
        with Spider._guard:
            lk = Spider._locks.get(url)
            if lk is None:
                lk = threading.Lock()
                Spider._locks[url] = lk
            return lk

    def _sess(self):
        if requests is None:
            return None
        if Spider._session is None:
            Spider._session = requests.Session()
        return Spider._session

    def _fetch_once(self, url, headers, deadline, markers):
        remain = deadline - time.time()
        if remain < 0.8:
            return ""
        sess = self._sess()
        if sess is not None:
            r = sess.get(url, headers=headers, timeout=(min(4.0, remain), remain), stream=True)
            try:
                if r.status_code != 200:
                    return ""
                chunks = []
                for chunk in r.iter_content(16384):
                    if chunk:
                        chunks.append(chunk)
                    if time.time() >= deadline:
                        break
                    if markers and len(chunks) % 2 == 0:
                        joined = b"".join(chunks)
                        if all(joined.count(m.encode()) >= n for m, n in markers):
                            break
                return b"".join(chunks).decode("utf-8", "ignore")
            finally:
                r.close()
        req = urllib.request.Request(url, headers=headers)
        with urllib.request.urlopen(req, timeout=remain) as resp:
            if resp.status != 200:
                return ""
            enc = resp.headers.get("Content-Encoding") or ""
            dec = zlib.decompressobj(31) if "gzip" in enc else None
            out = []
            while True:
                if time.time() >= deadline:
                    break
                chunk = resp.read(16384)
                if not chunk:
                    break
                out.append(dec.decompress(chunk) if dec else chunk)
                if markers and all(b"".join(out).count(m.encode()) >= n for m, n in markers):
                    break
            if dec:
                try:
                    out.append(dec.flush())
                except Exception:
                    pass
            return b"".join(out).decode("utf-8", "ignore")

    def _get(self, url, ref=None, timeout=12, ttl=0, stale=21600, neg=20, markers=None, need=""):
        now = time.time()
        hit = Spider._cache.get(url)
        if ttl and hit and now - hit[0] < ttl:
            return hit[1]
        if neg and now - Spider._fail.get(url, 0) < neg:
            return hit[1] if hit and stale and now - hit[0] < stale else ""
        lock = self._url_lock(url)
        if not lock.acquire(timeout=timeout + 3):
            hit = Spider._cache.get(url)
            return hit[1] if hit and stale and time.time() - hit[0] < stale else ""
        try:
            now = time.time()
            hit = Spider._cache.get(url)
            if ttl and hit and now - hit[0] < ttl:
                return hit[1]
            if neg and now - Spider._fail.get(url, 0) < neg:
                return hit[1] if hit and stale and now - hit[0] < stale else ""
            headers = dict(self.headers)
            headers["Accept-Encoding"] = "gzip"
            if ref:
                headers["Referer"] = ref
            deadline = time.time() + timeout
            html = ""
            for attempt in range(3):
                try:
                    html = self._fetch_once(url, headers, deadline, markers)
                except Exception:
                    html = ""
                    Spider._session = None
                if html and (not markers or all(html.count(m) >= n for m, n in markers) or "</html>" in html or len(html) > 8000):
                    break
                if time.time() > deadline - 3 or time.time() - (deadline - timeout) > 6:
                    break
            if html and len(html) > 2000 and (not need or need in html):
                complete = "</html>" in html or (markers and all(html.count(m) >= n for m, n in markers))
                if complete:
                    Spider._cache[url] = (time.time(), html)
                    Spider._fail.pop(url, None)
                return html
            Spider._fail[url] = time.time()
            hit = Spider._cache.get(url)
            if hit and stale and time.time() - hit[0] < stale:
                return hit[1]
            return ""
        finally:
            lock.release()

    def _resolve(self, url, ref):
        hit = Spider._resolved.get(url)
        if hit and time.time() - hit[0] < 120:
            return hit[1]
        final = ""
        headers = {"User-Agent": self.headers["User-Agent"], "Referer": ref}
        try:
            sess = self._sess()
            if sess is not None:
                r = sess.head(url, headers=headers, timeout=(4, 6), allow_redirects=False)
                try:
                    if r.status_code in (301, 302, 303, 307, 308):
                        loc = r.headers.get("Location") or ""
                        if loc.startswith("http"):
                            final = loc
                finally:
                    r.close()
            else:
                class _NoRedir(urllib.request.HTTPRedirectHandler):
                    def redirect_request(self, req, fp, code, msg, hdrs, newurl):
                        return None
                opener = urllib.request.build_opener(_NoRedir)
                req = urllib.request.Request(url, headers=headers, method="HEAD")
                try:
                    opener.open(req, timeout=6)
                except urllib.error.HTTPError as e:
                    if e.code in (301, 302, 303, 307, 308):
                        loc = e.headers.get("Location") or ""
                        if loc.startswith("http"):
                            final = loc
        except Exception:
            final = ""
        if final:
            Spider._resolved[url] = (time.time(), final)
        return final or url

    def _clean(self, s):
        if not s:
            return ""
        s = re.sub(r"&nbsp;", " ", str(s))
        s = s.replace("&amp;", "&").replace("&lt;", "<").replace("&gt;", ">").replace("&quot;", '"').replace("&#39;", "'")
        s = re.sub(r"&#(\d+);", lambda m: chr(int(m.group(1))), s)
        s = re.sub(r"<[^>]*>", "", s)
        return re.sub(r"\s+", " ", s).strip()

    def _search_url(self, word, pg):
        u = self.host + "/search?search_query=" + urllib.parse.quote(str(word)) + "&search_type=videos&type=public"
        if pg and int(pg) > 1:
            u += "&page=" + str(int(pg))
        return u

    def _list_url(self, tid, pg):
        t = str(tid or self.cats[0]["type_id"])
        word = t.split(":", 1)[1] if ":" in t else t
        return self._search_url(word, pg)

    def _detail_url(self, vid):
        s = str(vid or "")
        m = re.search(r"/video/(\d+)(?:/([^?#]*))?", s)
        if m:
            num, slug = m.group(1), m.group(2) or ""
        elif "/" in s:
            num, slug = s.split("/", 1)
        else:
            num, slug = s, ""
        num = re.sub(r"[^0-9]", "", num)
        if not num:
            return self.host + "/"
        if not slug:
            return self.host + "/video/" + num
        return self.host + "/video/" + num + "/" + urllib.parse.quote(urllib.parse.unquote(slug))

    def _cards(self, html):
        out, seen = [], set()
        if not html or "thumb-popu" not in html:
            return out
        for m in re.finditer(r'<a\s+href="/video/(\d+)/([^"]*)"\s+class="thumb-popu">(.*?)</a>', html, re.S | re.I):
            try:
                num, slug, b = m.group(1), re.sub(r"[$#]", "", self._clean(m.group(2))), m.group(3)
                if num in seen:
                    continue
                tm = re.search(r'<span\s+class="video-title[^"]*">(.*?)</span>', b, re.S | re.I)
                title = self._clean(tm.group(1)) if tm else ""
                im = re.search(r'<img\b[^>]*\bsrc="([^"]+)"', b, re.I)
                pic = self._clean(im.group(1)) if im else ""
                if not title:
                    am = re.search(r'<img\b[^>]*\b(?:title|alt)="([^"]+)"', b, re.I)
                    title = self._clean(am.group(1)) if am else urllib.parse.unquote(slug)
                if not title:
                    continue
                pic = self.fix_url(pic)
                if not pic.startswith("http"):
                    pic = "https://cdn.tokyo-motion.net/media/videos/tmb229/" + num + "/1.jpg"
                dm = re.search(r'<div\s+class="duration">(.*?)</div>', b, re.S | re.I)
                remark = self._clean(dm.group(1)) if dm else ""
                if re.search(r"hd-text-icon", b, re.I):
                    remark = ("HD " + remark).strip()
                seen.add(num)
                out.append({"vod_id": (num + "/" + slug) if slug else num, "vod_name": title, "vod_pic": pic, "vod_remarks": remark, "item_type": "video"})
            except Exception:
                continue
        return out

    def _has_next(self, html, pg, n):
        if not html or not n:
            return False
        return bool(re.search(r"(?:[?&]|&amp;)page=" + str(int(pg) + 1) + r"(?:[&#\"']|$)", html, re.I))

    def _page(self, tid, pg, timeout=12, neg=0):
        page = int(pg or 1)
        html = self._get(self._list_url(tid, page), timeout=timeout, ttl=600, neg=neg, need="thumb-popu")
        lst = self._cards(html)
        return {"class": self.cats, "list": lst, "page": page, "pagecount": page + 1 if self._has_next(html, page, len(lst)) else page}

    def homeContent(self, filter):
        r = self._page(self.cats[0]["type_id"], 1, timeout=9, neg=20)
        return {"class": self.cats, "list": r["list"]}

    def homeVideoContent(self):
        return {"list": self._page(self.cats[0]["type_id"], 1, timeout=9, neg=20)["list"]}

    def categoryContent(self, tid, pg, filter, extend):
        return self._page(tid or self.cats[0]["type_id"], pg or 1)

    def searchContent(self, key, quick, pg=1):
        page = int(pg or 1)
        html = self._get(self._search_url(str(key or ""), page), timeout=12, ttl=600, neg=0, need="thumb-popu")
        lst = self._cards(html)
        return {"list": lst, "page": page, "pagecount": page + 1 if self._has_next(html, page, len(lst)) else page}

    def _meta(self, html, prop):
        m = re.search(r'<meta\b[^>]*property=["\']' + prop + r'["\'][^>]*content=["\']([^"\']*)["\']', html, re.I)
        if not m:
            m = re.search(r'<meta\b[^>]*content=["\']([^"\']*)["\'][^>]*property=["\']' + prop + r'["\']', html, re.I)
        return self._clean(m.group(1)) if m else ""

    def detailContent(self, ids):
        vid = str(ids[0]) if ids else ""
        num = (re.search(r"\d+", vid).group(0) if re.search(r"\d+", vid) else "")
        vod = {"vod_id": vid, "vod_name": vid, "vod_pic": ("https://cdn.tokyo-motion.net/media/videos/tmb229/" + num + "/default.jpg") if num else "", "type_name": "TokyoMotion按摩SPA", "vod_play_from": "默认线路", "vod_play_url": "正片$" + vid, "item_type": "video"}
        html = self._get(self._detail_url(vid), timeout=12, ttl=300, stale=1800, neg=0, markers=[("/vsrc/", 1), ("og:title", 1)], need="og:title")
        if html:
            vsrc = self._extract_vsrc(html)
            if vsrc:
                Spider._vsrc_cache[vid] = (time.time(), vsrc)
            title = self._meta(html, "og:title")
            if not title:
                tm = re.search(r"<title>(.*?)</title>", html, re.S | re.I)
                title = re.sub(r"\s*-\s*TOKYO Motion\s*$", "", self._clean(tm.group(1)), flags=re.I) if tm else ""
            if title:
                vod["vod_name"] = title
            pic = self.fix_url(self._meta(html, "og:image"))
            if pic.startswith("http"):
                vod["vod_pic"] = pic
            desc = self._meta(html, "og:description")
            if desc:
                vod["vod_content"] = desc
        return {"list": [vod]}

    def _extract_vsrc(self, html):
        hd = re.search(r"/vsrc/hd/([A-Za-z0-9]+)", html or "")
        if hd:
            return self.host + "/vsrc/hd/" + hd.group(1)
        sd = re.search(r"/vsrc/sd/([A-Za-z0-9]+)", html or "")
        if sd:
            return self.host + "/vsrc/sd/" + sd.group(1)
        return ""

    def playerContent(self, flag, id, vipFlags):
        page = self._detail_url(str(id or ""))
        hit = Spider._vsrc_cache.get(str(id or ""))
        stream = hit[1] if hit and time.time() - hit[0] < 1800 else ""
        if not stream:
            stream = self._extract_vsrc(self._get(page, timeout=12, ttl=300, stale=0, neg=90, markers=[("/vsrc/", 1)], need="/vsrc/"))
            if stream:
                Spider._vsrc_cache[str(id or "")] = (time.time(), stream)
        if stream:
            return {"parse": 0, "url": self._resolve(stream, page), "header": {"User-Agent": self.headers["User-Agent"], "Referer": page}, "item_type": "video"}
        return {"parse": 1, "url": page, "header": self.headers, "item_type": "video"}

    def isVideoFormat(self, url):
        return bool(url) and (".m3u8" in url or ".mp4" in url or "/vsrc/" in url)

    def manualVideoCheck(self):
        return False

    def localProxy(self, param):
        return None
