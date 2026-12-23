# KissJAV按摩SPA v1.2.0：init 不联网、分类写死；home 只拉 1 类搜索页。
# 审计（2026-12-18）：站方 TLS+TTFB 每请求数秒、urllib 超时是单次 socket 超时不是总时限，
# 慢时各阶段叠加可达 35 秒。改：硬总时限（home 9s/分类搜索详情取播 12s，到期回分类+空/旧列表）、
# 类级共享缓存（新实例/预热复用，列表新鲜10分钟+stale6小时兜底）、同 URL 并发去重、
# 失败负缓存（home 20s 内不重拉；详情刚失败时 player 立即 parse1 不再等一轮）、
# requests Session 连接复用、详情读到 flashvars 即停、player HEAD 解析 get_file 到 CDN mp4 直链。
import base64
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
    def __init__(self):
        self.host = "https://kissjav.li"
        self.headers = {"User-Agent": "Mozilla/5.0 (Linux; Android 12; Pixel 6) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Mobile Safari/537.36", "Referer": self.host + "/", "Accept-Language": "zh-CN,zh;q=0.9,ja;q=0.8,en;q=0.7"}
        self.cats = [
            {"type_id": "s:massage", "type_name": "massage（按摩）"},
            {"type_id": "s:マッサージ", "type_name": "マッサージ（按摩·日文）"},
            {"type_id": "s:oil massage", "type_name": "oil massage（精油推油）"},
            {"type_id": "s:オイルマッサージ", "type_name": "オイルマッサージ（精油推油·日文）"},
            {"type_id": "s:spa", "type_name": "spa（美容SPA）"},
            {"type_id": "s:エステ", "type_name": "エステ（美容SPA·日文）"},
            {"type_id": "s:rejuvenation massage", "type_name": "rejuvenation massage（回春按摩）"},
            {"type_id": "s:メンズエステ", "type_name": "メンズエステ（男士SPA）"},
            {"type_id": "s:sensual massage", "type_name": "sensual massage（性感按摩）"},
        ]

    def init(self, extend=""):
        return True

    def getName(self):
        return "KissJAV按摩SPA"

    def fix_url(self, u):
        if not u or u.startswith("data:"):
            return ""
        if u.startswith("//"):
            return "https:" + u
        if u.startswith("/"):
            return self.host + u
        return u if u.startswith("http") else ""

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

    def _enc_query(self, q):
        return "+".join(urllib.parse.quote(p) for p in str(q or "").split() if p)

    def _list_url(self, tid, pg):
        t = str(tid or self.cats[0]["type_id"])
        name = t.split(":", 1)[1] if ":" in t else t
        u = self.host + "/search/" + self._enc_query(name) + "/"
        if pg and int(pg) > 1:
            u += str(int(pg)) + "/"
        return u

    def _detail_url(self, vid):
        segs = [urllib.parse.quote(s) for s in str(vid or "").split("/") if s]
        return self.host + "/video/" + "/".join(segs) + "/"

    def _bad_pic(self, u):
        if not u or u.startswith("data:"):
            return True
        s = re.split(r"[?#]", u)[0]
        return bool(re.search(r"\.(mp4|webm|m3u8|ts|mov|mkv|avi|mp3|m4a|ogg)$", s, re.I) or re.search(r"(placeholder|loading|blank|spacer|1x1|logo|favicon|avatar|empty)\.(gif|png|svg|jpg|webp)", s, re.I))

    def _cards(self, html):
        out, seen = [], set()
        if not html or "/video/" not in html:
            return out
        idx = [m.start() for m in re.finditer(r'<div\b[^>]*class=["\'][^"\']*\bthumb\b[^"\']*["\'][^>]*>', html, re.I)]
        for i, start in enumerate(idx):
            end = idx[i + 1] if i + 1 < len(idx) else min(len(html), start + 4500)
            b = html[start:end]
            try:
                hm = re.search(r'href=["\'][^"\']*/video/(\d+)/([^"\'/]+)/["\']', b, re.I)
                if not hm:
                    continue
                slug = urllib.parse.unquote(hm.group(2))
                vid = hm.group(1) + "/" + slug
                if vid in seen:
                    continue
                tm = re.search(r'<a\b[^>]*\btitle=["\']([^"\']+)["\']', b, re.I)
                title = self._clean(tm.group(1)) if tm else ""
                if not title:
                    alt = re.search(r'<img\b.*?\balt=["\']([^"\']+)["\']', b, re.S | re.I)
                    title = self._clean(alt.group(1)) if alt else slug
                poster = ""
                for attr in ("data-original", "data-src", "data-webp", "src"):
                    am = re.search(r"\b" + attr + r'=["\']([^"\']+)["\']', b, re.I)
                    if am and not self._bad_pic(am.group(1)):
                        poster = self.fix_url(self._clean(am.group(1)))
                        if poster:
                            break
                dm = re.search(r'class=["\'][^"\']*\btime\b[^"\']*["\'][^>]*>\s*([\d:]+)', b, re.I)
                qm = re.search(r'class=["\'][^"\']*\bqualtiy\b[^"\']*["\'][^>]*>\s*([^<]+)', b, re.I)
                remark = dm.group(1) if dm else ""
                if qm and self._clean(qm.group(1)):
                    remark = (remark + " " + self._clean(qm.group(1))).strip()
                seen.add(vid)
                out.append({"vod_id": vid, "vod_name": title, "vod_pic": poster, "vod_remarks": remark, "item_type": "video"})
            except Exception:
                continue
        return out

    def _has_next(self, html, pg, n):
        if not html or not n:
            return False
        return any(int(m.group(1)) > int(pg) for m in re.finditer(r'<a\b[^>]*href=["\']/search/(?:[^/"\']+/)?(\d+)/["\']', html, re.I))

    def _page(self, tid, pg, timeout=12, neg=0):
        page = int(pg or 1)
        html = self._get(self._list_url(tid, page), timeout=timeout, ttl=600, neg=neg, need="/video/")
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
        url = self.host + "/search/" + self._enc_query(key) + "/"
        if page > 1:
            url += str(page) + "/"
        html = self._get(url, timeout=12, ttl=600, neg=0, need="/video/")
        lst = self._cards(html)
        return {"list": lst, "page": page, "pagecount": page + 1 if self._has_next(html, page, len(lst)) else page}

    def detailContent(self, ids):
        vid = str(ids[0]) if ids else ""
        vod = {"vod_id": vid, "vod_name": vid.split("/", 1)[1] if "/" in vid else vid, "vod_pic": "", "type_name": "KissJAV按摩SPA", "vod_play_from": "默认线路", "vod_play_url": "正片$" + vid, "item_type": "video"}
        html = self._get(self._detail_url(vid), timeout=12, ttl=300, stale=1800, neg=0, markers=[("video_url", 1), ("og:image", 1)], need="og:title")
        if html:
            h1 = re.search(r"<h1\b[^>]*>(.*?)</h1>", html, re.S | re.I)
            title = self._clean(h1.group(1)) if h1 else ""
            if not title:
                og = re.search(r'<meta\b[^>]*property=["\']og:title["\'][^>]*content=["\']([^"\']+)["\']', html, re.I)
                title = self._clean(og.group(1)) if og else ""
            if title:
                vod["vod_name"] = title
            ogi = re.search(r'<meta\b[^>]*property=["\']og:image["\'][^>]*content=["\']([^"\']+)["\']', html, re.I)
            if ogi and not self._bad_pic(ogi.group(1)):
                vod["vod_pic"] = self.fix_url(self._clean(ogi.group(1)))
            od = re.search(r'<meta\b[^>]*property=["\']og:description["\'][^>]*content=["\']([^"\']+)["\']', html, re.I)
            if od and self._clean(od.group(1)) and self._clean(od.group(1)) != "Default site description.":
                vod["vod_content"] = self._clean(od.group(1))
        return {"list": [vod]}

    def _flash_url(self, html, key):
        if not html:
            return ""
        m = re.search(key + r":\s*'([^']*)'", html)
        if not m or not m.group(1):
            return ""
        v = m.group(1)
        if v.startswith("http"):
            return v
        try:
            dec = base64.b64decode(v + "=" * (-len(v) % 4)).decode("utf-8", "ignore")
        except Exception:
            return ""
        return dec if dec.startswith("http") else ""

    def _stream(self, html):
        for key in ("video_url_hd", "video_url"):
            u = self._flash_url(html, key)
            if u and re.search(r"\.(mp4|m3u8)([/?#]|$)", u, re.I):
                return u
        if html:
            m = re.search(r"(https?:\\?/\\?/[^\s\"'<>\\]+\.(?:m3u8|mp4)(?:\?[^\s\"'<>\\]*)?)", html, re.I)
            if m:
                return m.group(1).replace("\\/", "/")
        return ""

    def playerContent(self, flag, id, vipFlags):
        vid = str(id or "")
        page = self._detail_url(vid)
        stream = self._stream(self._get(page, timeout=12, ttl=300, stale=0, neg=90, markers=[("video_url", 1)], need="video_url"))
        if stream:
            return {"parse": 0, "url": self._resolve(stream, page), "header": {"User-Agent": self.headers["User-Agent"], "Referer": page}, "item_type": "video"}
        return {"parse": 1, "url": page, "header": self.headers, "item_type": "video"}

    def isVideoFormat(self, url):
        return bool(url) and (".m3u8" in url or ".mp4" in url)

    def manualVideoCheck(self):
        return False

    def localProxy(self, param):
        return None
