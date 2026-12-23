# AsianMassage按摩SPA（Asian Massage）TVBox Python 源
# 站：asianmassage.xyz（FapFlamingo 网络，WordPress，2026-12-18 沙箱实测可达）
# 分类：站方筛选 Latest/Most viewed/Popular/Longest/Random videos（/?filter=）
#       + 站方真分类 Big Boobs/Japanese/Small Tits/Twitter/Uncategorized（/category/，WP REST 实测共5个）
#       标签共1001个不做分类。整站即亚洲按摩内容，无搜索类凑数。
# 列表主区 .videos-list 第一段 article.loop-video（侧栏推荐已排除）；搜索 /?s=
# 播放：详情页 iframe 为 xhamster embed；改走 xhamster 视频页 /videos/x-<embedId> 提直链 parse 0：
#       原生 h264 HLS 优先；只有 av1 HLS 时改用页内 noscript 的 h264 mp4（480p，ffprobe 验 h264/整片时长）；
#       av1 模板换 h264 是假的（master 偶 200、variant 断连）已废弃，不再换。提不到回 embed 播放页 parse 1。
# v1.0.1（2026-12-18）：init 零联网零重 import（顶层只 import re，urllib/gzip 懒加载，分类写死）；
#       联网全在 home/category/search/detail/player 且短超时（列表10s/详情8s/xhamster页15s）+ gzip；
#       detail 把 embedId 带进集 id，player 免二次抓详情页。
# v1.0.2（2026-12-18）：慢在网络不在解析（解析<10ms；站 TTFB 4-15s、xhamster 页 3-15s，沙箱实测）。
#       内存缓存：列表180s（home/homeVideo/分类/搜索共用，random 不缓存）、详情/embedId 600s、
#       直链900s（签名约3h过期），重复打开/重播零联网；detail 后台线程预取直链进缓存，点播免等；
#       xhamster 用 slug-eid 直达省 301 跳；超时列表/搜索12s、详情10s、xhamster 12s，
#       快失败（未耗满超时）才重试一次，超时即 parse1 兜底；直链扫描先 m3u8 后 mp4、免整页拷贝；
#       缓存上限80条、响应体上限3MB防内存涨；各入口异常兜底不抛错。
import re
try:
    from base.spider import Spider as _BaseSpider
except Exception:
    _BaseSpider = object


class Spider(_BaseSpider):
    def __init__(self):
        self.host = "https://asianmassage.xyz"
        self.headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36", "Referer": self.host + "/", "Accept-Language": "en-US,en;q=0.9,zh-CN;q=0.8"}
        self.cats = [
            {"type_id": "f:latest", "type_name": "Latest videos（最新）"},
            {"type_id": "f:most-viewed", "type_name": "Most viewed videos（最热）"},
            {"type_id": "f:popular", "type_name": "Popular videos（热门）"},
            {"type_id": "f:longest", "type_name": "Longest videos（最长）"},
            {"type_id": "f:random", "type_name": "Random videos（随机）"},
            {"type_id": "c:big-boobs", "type_name": "Big Boobs"},
            {"type_id": "c:japanese", "type_name": "Japanese"},
            {"type_id": "c:small-tits", "type_name": "Small Tits"},
            {"type_id": "c:twitter", "type_name": "Twitter"},
            {"type_id": "c:uncategorized", "type_name": "Uncategorized"},
        ]
        self._cache = {}
        self._prefetching = set()

    def _cache_get(self, key, ttl):
        import time
        e = self._cache.get(key)
        if not e:
            return None
        if time.time() - e[0] > ttl:
            self._cache.pop(key, None)
            return None
        return e[1]

    def _cache_put(self, key, val):
        import time
        if key not in self._cache and len(self._cache) >= 80:
            self._cache.clear()
        self._cache[key] = (time.time(), val)

    def _xh_url(self, vid, eid):
        slug = str(vid or "").split("/")[-1]
        if slug and re.match(r"^[a-z0-9_-]+$", slug, re.I):
            return "https://xhamster.com/videos/%s-%s" % (slug, eid)
        return "https://xhamster.com/videos/x-" + eid

    def init(self, extend=""):
        return True

    def getName(self):
        return "AsianMassage按摩SPA"

    def fix_url(self, u):
        if not u or u.startswith("data:"):
            return ""
        if u.startswith("//"):
            return "https:" + u
        if u.startswith("/"):
            return self.host + u
        return u

    def _get(self, url, referer=None, timeout=12):
        import time
        for _ in range(2):
            t0 = time.time()
            try:
                import gzip
                import urllib.request
                h = dict(self.headers)
                h["Accept-Encoding"] = "gzip"
                if referer:
                    h["Referer"] = referer
                req = urllib.request.Request(url, headers=h)
                with urllib.request.urlopen(req, timeout=timeout) as r:
                    if r.status == 200:
                        body = r.read(3145728)
                        if r.headers.get("Content-Encoding") == "gzip":
                            body = gzip.decompress(body)
                        text = body.decode("utf-8", "ignore")
                        if text:
                            return text
            except Exception:
                pass
            if time.time() - t0 >= timeout * 0.5:
                break
        return ""

    def _clean(self, s):
        if not s:
            return ""
        s = str(s).replace("&nbsp;", " ").replace("&#8211;", "-").replace("&#8217;", "'")
        s = s.replace("&amp;", "&").replace("&lt;", "<").replace("&gt;", ">").replace("&quot;", '"').replace("&#39;", "'")
        s = re.sub(r"&#(\d+);", lambda m: chr(int(m.group(1))), s)
        s = re.sub(r"<[^>]*>", "", s)
        return re.sub(r"\s+", " ", s).strip()

    def _list_url(self, tid, pg):
        import urllib.parse
        t = str(tid or "f:latest")
        kind, name = ("f", t)
        if ":" in t:
            kind, name = t.split(":", 1)
        pg = int(pg or 1)
        if kind == "c":
            u = self.host + "/category/" + urllib.parse.quote(name) + "/"
            if pg > 1:
                u += "page/%d/" % pg
            return u
        if pg > 1:
            return self.host + "/page/%d/?filter=%s" % (pg, urllib.parse.quote(name))
        return self.host + "/?filter=" + urllib.parse.quote(name)

    def _search_url(self, wd, pg):
        import urllib.parse
        q = urllib.parse.quote(str(wd or ""))
        pg = int(pg or 1)
        if pg > 1:
            return self.host + "/page/%d/?s=%s" % (pg, q)
        return self.host + "/?s=" + q

    def _id_of(self, href):
        if not href:
            return ""
        p = re.sub(r"^https?://[^/]+", "", str(href), flags=re.I)
        p = re.split(r"[?#]", p)[0].strip("/")
        segs = [x for x in p.split("/") if x]
        if len(segs) != 2:
            return ""
        if segs[0] in ("category", "tag", "tags", "categories", "actors", "fap-partners", "page"):
            return ""
        if not re.match(r"^[a-z0-9_-]+$", segs[0], re.I) or not re.match(r"^[a-z0-9_-]+$", segs[1], re.I):
            return ""
        return segs[0] + "/" + segs[1]

    def _main_html(self, html):
        if not html:
            return ""
        a = html.find("content-area")
        if a < 0:
            a = html.find("videos-list")
        if a < 0:
            return html
        b = html.find('class="pagination"', a)
        w = html.find("widget-area", a)
        if b < 0 or (w >= 0 and w < b):
            b = w
        if b < 0:
            b = min(len(html), a + 120000)
        return html[a:b]

    def _cards(self, html):
        out, seen = [], set()
        main = self._main_html(html)
        if not main or "loop-video" not in main:
            return out
        idx = [m.start() for m in re.finditer(r'<article\b[^>]*class=["\'][^"\']*\bloop-video\b[^"\']*["\'][^>]*>', main, re.I)]
        for i, start in enumerate(idx):
            end = idx[i + 1] if i + 1 < len(idx) else min(len(main), start + 3500)
            b = main[start:end]
            try:
                hm = re.search(r'<a\b[^>]*href=["\']([^"\']+)["\'][^>]*?(?:title=["\']([^"\']*)["\'])?', b, re.I)
                if not hm:
                    continue
                vid = self._id_of(self._clean(hm.group(1)))
                if not vid or vid in seen:
                    continue
                title = self._clean(hm.group(2)) if hm.group(2) else ""
                if not title:
                    alt = re.search(r'<img\b.*?\balt=["\']([^"\']+)["\']', b, re.S | re.I)
                    title = self._clean(alt.group(1)) if alt else ""
                if not title:
                    hd = re.search(r'entry-header.*?<span>(.*?)</span>', b, re.S | re.I)
                    title = self._clean(hd.group(1)) if hd else vid.split("/")[1].replace("-", " ")
                pic = ""
                im = re.search(r'<img\b[^>]*\bdata-src=["\']([^"\']+)["\']', b, re.I) or re.search(r'<img\b[^>]*\bsrc=["\']([^"\']+)["\']', b, re.I)
                if im and re.match(r"https?://", im.group(1), re.I):
                    pic = self._clean(im.group(1))
                dm = re.search(r'class=["\'][^"\']*\bduration\b[^"\']*["\'].*?(\d{1,2}:\d{2}(?::\d{2})?)', b, re.S | re.I)
                seen.add(vid)
                out.append({"vod_id": vid, "vod_name": title, "vod_pic": pic, "vod_remarks": dm.group(1) if dm else "", "item_type": "video"})
            except Exception:
                continue
        return out

    def _page_count(self, html, pg):
        mx = int(pg or 1)
        if not html:
            return mx
        a = html.find('class="pagination"')
        seg = html[a:a + 6000] if a >= 0 else html
        for m in re.finditer(r"/page/(\d+)/", seg):
            mx = max(mx, int(m.group(1)))
        if mx <= int(pg or 1) and re.search(r'rel=["\']next["\']', html, re.I):
            mx = int(pg or 1) + 1
        return mx

    def _embed_of(self, html):
        if not html:
            return ""
        m = re.search(r'<iframe\b[^>]*(?:data-src|src)=["\']([^"\']*xhamster[^"\']*/embed/[^"\']+)["\']', html, re.I)
        if m:
            return self._clean(m.group(1))
        m = re.search(r'(https?://[^\s"\'<>]*xhamster[^\s"\'<>]*/embed/[A-Za-z0-9_-]+)', html, re.I)
        return m.group(1) if m else ""

    def _scan_sources(self, html):
        mp4, best, first_video = "", "", ""
        for i, m in enumerate(re.finditer(r'(https?://[^\s"\'<>\\]+\.m3u8(?:\?[^\s"\'<>\\]*)?)', html, re.I)):
            if i >= 20:
                break
            u = m.group(1).replace("&amp;", "&")
            if re.search(r"thumb|preview|trailer", u, re.I):
                continue
            if ".h264." in u.lower():
                return "", u
            if not first_video and re.search(r"video-[a-z0-9]+\.xhcdn\.com", u, re.I):
                first_video = u
            if not best:
                best = u
        for i, m in enumerate(re.finditer(r'(https?://[^\s"\'<>\\]+?\.h264\.mp4)', html, re.I)):
            if i >= 20:
                break
            u = m.group(1).replace("&amp;", "&")
            if re.search(r"thumb|preview|trailer|_TPL_", u, re.I):
                continue
            mp4 = u
            break
        return mp4, (first_video or best)

    def _sources_of(self, html):
        if not html:
            return "", ""
        mp4, m3u8 = self._scan_sources(html)
        if not mp4 and not m3u8 and "\\/" in html:
            mp4, m3u8 = self._scan_sources(html.replace("\\/", "/"))
        return mp4, m3u8

    def _prefetch_stream(self, vid, eid):
        try:
            if not eid or eid in self._prefetching or self._cache_get("P:" + eid, 900):
                return
            self._prefetching.add(eid)
            import threading
            def run():
                try:
                    mp4, m3u8 = self._sources_of(self._get(self._xh_url(vid, eid), self.host + "/", timeout=12))
                    stream = self._pick(mp4, m3u8)
                    if stream:
                        self._cache_put("P:" + eid, stream)
                except Exception:
                    pass
                finally:
                    self._prefetching.discard(eid)
            threading.Thread(target=run, daemon=True).start()
        except Exception:
            pass

    def _pick(self, mp4, m3u8):
        if m3u8 and ".h264." in m3u8.lower():
            return m3u8
        if mp4:
            return mp4
        return m3u8

    def _detail_info(self, html, vid):
        title = vid.split("/")[-1].replace("-", " ")
        pic, desc = "", ""
        if html:
            h1 = re.search(r"<h1\b[^>]*>(.*?)</h1>", html, re.S | re.I)
            if h1 and self._clean(h1.group(1)):
                title = self._clean(h1.group(1))
            else:
                og = re.search(r'<meta\b[^>]*property=["\']og:title["\'][^>]*content=["\']([^"\']+)["\']', html, re.I)
                if og and self._clean(og.group(1)):
                    title = self._clean(og.group(1))
            oi = re.search(r'<meta\b[^>]*property=["\']og:image["\'][^>]*content=["\']([^"\']+)["\']', html, re.I)
            if oi and re.match(r"https?://", oi.group(1), re.I):
                pic = self._clean(oi.group(1))
            od = re.search(r'<meta\b[^>]*property=["\']og:description["\'][^>]*content=["\']([^"\']+)["\']', html, re.I)
            if od:
                desc = self._clean(od.group(1))
        return title, pic, desc

    def _list_resp(self, url, pg, cacheable=True):
        if cacheable:
            hit = self._cache_get("L:" + url, 180)
            if hit:
                return hit
        html = self._get(url, timeout=12)
        resp = {"list": self._cards(html), "page": pg, "pagecount": self._page_count(html, pg)}
        if cacheable and resp["list"]:
            self._cache_put("L:" + url, resp)
        return resp

    def homeContent(self, filter):
        try:
            resp = self._list_resp(self._list_url("f:latest", 1), 1)
            return {"class": self.cats, "list": resp["list"]}
        except Exception:
            return {"class": self.cats, "list": []}

    def homeVideoContent(self):
        try:
            return {"list": self._list_resp(self._list_url("f:latest", 1), 1)["list"]}
        except Exception:
            return {"list": []}

    def categoryContent(self, tid, pg, filter, extend):
        pg = int(pg or 1)
        try:
            return self._list_resp(self._list_url(tid, pg), pg, "random" not in str(tid or ""))
        except Exception:
            return {"list": [], "page": pg, "pagecount": pg}

    def detailContent(self, ids):
        vid = str(ids[0]) if ids else ""
        try:
            hit = self._cache_get("D:" + vid, 600)
            if hit:
                self._prefetch_stream(vid, self._cache_get("E:" + vid, 600) or "")
                return hit
            html = self._get(self.host + "/" + vid + "/", timeout=10)
            title, pic, desc = self._detail_info(html, vid)
            embed = self._embed_of(html)
            ep, eid = vid, ""
            if embed and "/embed/" in embed:
                eid = re.split(r"[?#/]", embed.split("/embed/")[1])[0]
                if eid:
                    ep = vid + "|" + eid
                    self._cache_put("E:" + vid, eid)
            resp = {"list": [{"vod_id": vid, "vod_name": title, "vod_pic": pic, "vod_content": desc, "type_name": "Asian Massage", "vod_play_from": "默认线路", "vod_play_url": "正片$" + ep, "item_type": "video"}]}
            if html:
                self._cache_put("D:" + vid, resp)
            self._prefetch_stream(vid, eid)
            return resp
        except Exception:
            return {"list": [{"vod_id": vid, "vod_name": vid.split("/")[-1].replace("-", " "), "vod_pic": "", "type_name": "Asian Massage", "vod_play_from": "默认线路", "vod_play_url": "正片$" + vid, "item_type": "video"}]}

    def searchContent(self, key, quick, pg=1):
        pg = int(pg or 1)
        try:
            return self._list_resp(self._search_url(key, pg), pg)
        except Exception:
            return {"list": [], "page": pg, "pagecount": pg}

    def playerContent(self, flag, id, vipFlags):
        raw = str(id or "")
        vid, _, eid = raw.partition("|")
        page = self.host + "/" + vid + "/"
        embed = ("https://xhamster.com/embed/" + eid) if eid else ""
        try:
            if not eid:
                eid = self._cache_get("E:" + vid, 600) or ""
                if eid and not embed:
                    embed = "https://xhamster.com/embed/" + eid
            if eid and eid in self._prefetching:
                import time
                t0 = time.time()
                while eid in self._prefetching and time.time() - t0 < 8:
                    if self._cache_get("P:" + eid, 900):
                        break
                    time.sleep(0.2)
            if eid:
                cached = self._cache_get("P:" + eid, 900)
                if cached:
                    return {"parse": 0, "url": cached, "header": {"User-Agent": self.headers["User-Agent"], "Referer": "https://xhamster.com/"}, "item_type": "video"}
            if not eid:
                html = self._get(page, timeout=10)
                mp4, m3u8 = self._sources_of(html)
                stream = self._pick(mp4, m3u8)
                if stream:
                    return {"parse": 0, "url": stream, "header": {"User-Agent": self.headers["User-Agent"], "Referer": self.host + "/"}, "item_type": "video"}
                embed = self._embed_of(html)
                if embed and "/embed/" in embed:
                    eid = re.split(r"[?#/]", embed.split("/embed/")[1])[0]
                    if eid:
                        self._cache_put("E:" + vid, eid)
            if eid:
                mp4, m3u8 = self._sources_of(self._get(self._xh_url(vid, eid), self.host + "/", timeout=12))
                stream = self._pick(mp4, m3u8)
                if stream:
                    self._cache_put("P:" + eid, stream)
                    return {"parse": 0, "url": stream, "header": {"User-Agent": self.headers["User-Agent"], "Referer": "https://xhamster.com/"}, "item_type": "video"}
            if embed:
                return {"parse": 1, "url": embed, "header": {"User-Agent": self.headers["User-Agent"], "Referer": page}, "item_type": "video"}
        except Exception:
            pass
        return {"parse": 1, "url": page, "header": {"User-Agent": self.headers["User-Agent"], "Referer": self.host + "/"}, "item_type": "video"}

    def isVideoFormat(self, url):
        return bool(url) and (".m3u8" in url or ".mp4" in url)

    def manualVideoCheck(self):
        return False

    def localProxy(self, param):
        return None
