# Jable按摩SPA（Jable 按摩SPA相关）TVBox Python 源
# 站 jable01.net（2026-12-18 沙箱实测 200；jable666.net 镜像兜底，fs1.app 沙箱 CF 403 不用）。
# 真标签 1 个：按摩=/tags/massage/；其余 10 个走站内 /search/（站方 12 主题分类无按摩类，
# 精油推油/美容SPA 搜 0 条，分别用精油按摩/エステ 承载并标注）。播放详情页 var hlsUrl 现取
# m3u8 直链 parse 0；取不到回详情播放页 parse 1 兜底，不干净失败。
# v1.0.1（2026-12-18 手机实测修）：清单 AES-128 密钥 URI 伪装成 .ts（16 字节），
# 凡人修仙本机代理按假分片误杀密钥回 502。py 版改走 localProxy 重写清单：
# 分片绝对地址、密钥 URI 换成本地代理地址（不再以 .ts 结尾），并验清单总时长为整片。
# v1.0.2（2026-12-18 审计优化）：①内联 ERROR_CODE_PARSING_CONTAINER_UNSUPPORTED 根源：
# localProxy 播放地址 http://127.0.0.1:52020/proxy?... 无 .m3u8，内联判定只认
# PlayInfo.isM3u8/url 含 .m3u8（不看 localProxy 回的 Content-Type），清单被当渐进式
# 容器。修：playerContent 带 format="hls"（宿主 JsonUtil 认）且代理地址尾加
# &file=index.m3u8 双保险。②慢：站方 TTFB 沙箱 7-15s，旧版列表→详情→取播→清单
# 四次串行全价重拉。修：页面/卡片/hls/清单/密钥缓存，详情命中卡片缓存即回并后台
# 预取 hls+清单，双域名错峰竞速（主域名 3s 未回才并行打镜像），超时 18/25s 收紧
# 到 12s。③分片/密钥被防盗链 307 跳到 APK 时旧版会跟跳整包下载：现只跟同站跳转、
# 密钥/清单限大小，失败自动回详情页换新 hlsUrl 重试一次。
import base64
import re
import threading
import time
import urllib.parse
import urllib.request
try:
    from base.spider import Spider as _BaseSpider
except Exception:
    _BaseSpider = object


class _SafeRedirect(urllib.request.HTTPRedirectHandler):
    # 清单/密钥正常会 307 到站方 CDN 域名，放行；防盗链跳 APK（myapp/.apk）拒绝，
    # 避免跟跳把整个安装包下载下来。内容再由大小上限 + #EXTM3U/16 字节校验把关。
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        u = urllib.parse.urlparse(newurl)
        host = u.hostname or ""
        if host.endswith("myapp.com") or u.path.lower().endswith(".apk"):
            raise Exception("redirect to apk: " + host)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


class Spider(_BaseSpider):
    _lock = threading.Lock()
    _page_cache = {}
    _cards = {}
    _hls_cache = {}
    _pl_cache = {}
    _key_cache = {}
    _prefetching = set()
    _inflight = {}
    _pl_inflight = {}

    def __init__(self):
        self.hosts = ["https://jable01.net", "https://jable666.net"]
        self.host = self.hosts[0]
        self.ua = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
        self.cats = [
            {"type_id": "t:massage", "type_name": "按摩（真标签）"},
            {"type_id": "s:精油按摩", "type_name": "精油推油·精油按摩（搜索）"},
            {"type_id": "s:回春按摩", "type_name": "回春按摩（搜索）"},
            {"type_id": "s:男士SPA", "type_name": "男士SPA（搜索）"},
            {"type_id": "s:性感按摩", "type_name": "性感按摩（搜索）"},
            {"type_id": "s:マッサージ", "type_name": "マッサージ（按摩·搜索）"},
            {"type_id": "s:オイルマッサージ", "type_name": "オイルマッサージ（精油推油·搜索）"},
            {"type_id": "s:エステ", "type_name": "エステ（美容SPA·搜索）"},
            {"type_id": "s:回春マッサージ", "type_name": "回春マッサージ（回春按摩·搜索）"},
            {"type_id": "s:メンズエステ", "type_name": "メンズエステ（男士SPA·搜索）"},
            {"type_id": "s:性感マッサージ", "type_name": "性感マッサージ（性感按摩·搜索）"},
        ]

    def init(self, extend=""):
        return True

    def getName(self):
        return "Jable按摩SPA"

    def fix_url(self, u):
        if not u or u.startswith("data:"):
            return ""
        if u.startswith("//"):
            return "https:" + u
        if u.startswith("/"):
            return self.host + u
        return u

    def _fetch_host(self, host, path, timeout=12):
        headers = {"User-Agent": self.ua, "Referer": host + "/", "Accept-Language": "zh-CN,zh;q=0.9,ja;q=0.8,en;q=0.7", "Cookie": "x-index-auth=authed"}
        req = urllib.request.Request(host + path, headers=headers)
        with urllib.request.urlopen(req, timeout=timeout) as r:
            if r.status != 200:
                return ""
            text = r.read(2 * 1024 * 1024).decode("utf-8", "ignore")
        return text if ("video-img-box" in text or "hlsUrl" in text) else ""

    def _get_path(self, path):
        now = time.time()
        with Spider._lock:
            hit = Spider._page_cache.get(path)
            if hit and now - hit[0] < 120:
                return hit[1]
        with Spider._lock:
            pending = Spider._inflight.get(path)
            if pending is None:
                pending = threading.Event()
                Spider._inflight[path] = pending
                owner = True
            else:
                owner = False
        if not owner:
            pending.wait(16)
            with Spider._lock:
                hit = Spider._page_cache.get(path)
            return hit[1] if hit else ""
        try:
            return self._get_path_owned(path)
        finally:
            with Spider._lock:
                Spider._inflight.pop(path, None)
            pending.set()

    def _get_path_owned(self, path):
        order = [self.host] + [h for h in self.hosts if h != self.host]
        result = {}
        done = threading.Event()

        def run(host):
            try:
                text = self._fetch_host(host, path)
            except Exception:
                text = ""
            if text:
                with Spider._lock:
                    if "text" not in result:
                        result["text"] = text
                        result["host"] = host
                done.set()
            else:
                with Spider._lock:
                    result["fail"] = result.get("fail", 0) + 1
                    if result["fail"] >= len(order):
                        done.set()

        threading.Thread(target=run, args=(order[0],), daemon=True).start()
        # 错峰竞速：主域名 3 秒未回（或已快速失败）才并行打镜像，先到先用
        deadline = time.time() + 3
        while time.time() < deadline and not done.is_set():
            with Spider._lock:
                if result.get("fail"):
                    break
            done.wait(0.1)
        if not done.is_set():
            for host in order[1:]:
                threading.Thread(target=run, args=(host,), daemon=True).start()
        done.wait(14)
        text = result.get("text", "")
        if text:
            self.host = result.get("host", self.host)
            with Spider._lock:
                Spider._page_cache[path] = (time.time(), text)
                if len(Spider._page_cache) > 60:
                    Spider._page_cache.pop(next(iter(Spider._page_cache)))
            self._remember_hls(path, text)
        return text

    def _remember_hls(self, path, html):
        m = re.search(r"/videos/([^/]+)/", path or "")
        if not m:
            return
        hls = self._hls_of(html)
        if hls:
            with Spider._lock:
                Spider._hls_cache[m.group(1).lower()] = (time.time(), hls, self.host + path)

    def _hls_of(self, html):
        m = re.search(r"var\s+hlsUrl\s*=\s*'([^']+\.m3u8[^']*)'", html or "") or re.search(r'var\s+hlsUrl\s*=\s*"([^"]+\.m3u8[^"]*)"', html or "")
        return m.group(1).replace("&amp;", "&") if m else ""

    def _clean(self, s):
        if not s:
            return ""
        s = re.sub(r"&nbsp;", " ", str(s))
        s = s.replace("&amp;", "&").replace("&lt;", "<").replace("&gt;", ">").replace("&quot;", '"').replace("&#39;", "'")
        s = re.sub(r"&#(\d+);", lambda m: chr(int(m.group(1))), s)
        s = re.sub(r"<[^>]*>", "", s)
        return re.sub(r"\s+", " ", s).strip()

    def _list_path(self, tid, pg):
        t = str(tid or self.cats[0]["type_id"])
        kind, name = "t", t
        if ":" in t:
            kind, name = t.split(":", 1)
        p = ("/search/" if kind == "s" else "/tags/") + urllib.parse.quote(name) + "/"
        if pg and int(pg) > 1:
            p += "%d/" % int(pg)
        return p

    def _cards_parse(self, html):
        out, seen = [], set()
        for b in str(html or "").split("video-img-box")[1:]:
            lm = re.search(r'<a[^>]+href="[^"]*/videos/([^/" ]+)/?"', b)
            if not lm:
                continue
            code = lm.group(1).lower()
            if not code or code in seen:
                continue
            tm = re.search(r'<h6[^>]*class="[^"]*title[^"]*"[^>]*>\s*<a[^>]*>([\s\S]*?)</a>', b)
            title = self._clean(tm.group(1)) if tm else ""
            if not title:
                am = re.search(r'<img[^>]+alt="([^"]*)"', b)
                title = self._clean(am.group(1)) if am else ""
            if not title:
                continue
            pic = ""
            im = re.search(r"<img[^>]+>", b)
            if im:
                for attr in ("data-src", "data-original", "data-lazy-src", "src"):
                    am2 = re.search(attr + r'="([^"]+)"', im.group(0))
                    if am2 and "placeholder" not in am2.group(1):
                        pic = self.fix_url(am2.group(1).replace("&amp;", "&"))
                        break
            dm = re.search(r'<span[^>]+class="[^"]*label[^"]*"[^>]*>([^<]+)</span>', b)
            seen.add(code)
            card = {"vod_id": code, "vod_name": title, "vod_pic": pic, "vod_remarks": self._clean(dm.group(1)) if dm else "", "item_type": "video"}
            out.append(card)
            with Spider._lock:
                Spider._cards[code] = card
                if len(Spider._cards) > 400:
                    Spider._cards.pop(next(iter(Spider._cards)))
        return out

    def _page(self, tid, pg):
        page = max(1, int(pg or 1))
        lst = self._cards_parse(self._get_path(self._list_path(tid, page)))
        return {"class": self.cats, "list": lst, "page": page, "pagecount": page + 1 if len(lst) >= 24 else page}

    def homeContent(self, filter):
        r = self._page(self.cats[0]["type_id"], 1)
        return {"class": self.cats, "list": r["list"]}

    def homeVideoContent(self):
        return self._page(self.cats[0]["type_id"], 1)

    def categoryContent(self, tid, pg, filter, extend):
        return self._page(tid or self.cats[0]["type_id"], pg or 1)

    def searchContent(self, key, quick, pg=1):
        page = max(1, int(pg or 1))
        kw = self._clean(key or "")
        if not kw:
            return {"list": [], "page": page, "pagecount": page}
        lst = self._cards_parse(self._get_path(self._list_path("s:" + kw, page)))
        return {"list": lst, "page": page, "pagecount": page + 1 if len(lst) >= 24 else page}

    def _code_of(self, vid):
        s = str(vid or "")
        m = re.search(r"/videos/([^/?#]+)", s)
        return (m.group(1) if m else s.strip("/")).lower()

    def _prefetch(self, code):
        with Spider._lock:
            if code in Spider._prefetching:
                return
            hit = Spider._hls_cache.get(code)
            if hit and time.time() - hit[0] < 600 and hit[1] in Spider._pl_cache:
                return
            Spider._prefetching.add(code)

        def run():
            try:
                html = self._get_path("/videos/" + urllib.parse.quote(code) + "/")
                hls = self._hls_of(html)
                if hls:
                    page = self.host + "/videos/" + urllib.parse.quote(code) + "/"
                    try:
                        self._playlist_body(hls, page)
                    except Exception:
                        pass
            except Exception:
                pass
            finally:
                with Spider._lock:
                    Spider._prefetching.discard(code)

        threading.Thread(target=run, daemon=True).start()

    def detailContent(self, ids):
        vid = self._code_of(ids[0] if ids else "")
        vod = {"vod_id": vid, "vod_name": vid.upper(), "vod_pic": "", "type_name": "Jable按摩SPA", "vod_play_from": "默认线路", "vod_play_url": "正片$" + vid, "item_type": "video"}
        with Spider._lock:
            card = Spider._cards.get(vid)
        if card:
            # 列表已给标题/封面/时长：详情即回，不再串行等一次详情页；
            # 后台预取详情页 hls+清单，用户点播放时取播即命中缓存。
            vod["vod_name"] = card["vod_name"]
            vod["vod_pic"] = card["vod_pic"]
            vod["vod_remarks"] = card.get("vod_remarks", "")
            self._prefetch(vid)
            return {"list": [vod]}
        html = self._get_path("/videos/" + urllib.parse.quote(vid) + "/")
        if html:
            tm = re.search(r"<title>([^<]+)</title>", html)
            if tm:
                vod["vod_name"] = self._clean(tm.group(1)).split(" - ")[0] or vod["vod_name"]
            pm = re.search(r'property="og:image" content="([^"]+)"', html)
            if pm:
                vod["vod_pic"] = pm.group(1).replace("&amp;", "&")
            dm = re.search(r'<meta[^>]+name="description"[^>]+content="([^"]*)"', html) or re.search(r'property="og:description" content="([^"]*)"', html)
            if dm:
                vod["vod_content"] = self._clean(dm.group(1))
            self._prefetch(vid)
        return {"list": [vod]}

    def _fetch(self, url, referer, cap=3 * 1024 * 1024, timeout=12, attempts=2):
        headers = {"User-Agent": self.ua, "Referer": referer, "Cookie": "x-index-auth=authed"}
        opener = urllib.request.build_opener(_SafeRedirect)
        last = None
        for attempt in range(attempts):
            try:
                req = urllib.request.Request(url, headers=headers)
                with opener.open(req, timeout=timeout) as r:
                    body = r.read(cap + 1)
                    if len(body) > cap:
                        raise Exception("body too large")
                    return r.geturl(), body
            except Exception as e:
                last = e
                if "apk" in str(e) or "too large" in str(e):
                    raise
        raise last

    def _proxy_base(self):
        try:
            url = self.getProxyUrl() or ""
        except Exception:
            url = ""
        return url if str(url).startswith("http") else ""

    def _proxy_url(self, typ, url, referer):
        base = self._proxy_base()
        if not base:
            return ""
        sep = "" if base.endswith(("?", "&")) else "&" if "?" in base else "?"
        enc = lambda x: urllib.parse.quote(base64.urlsafe_b64encode(x.encode()).decode(), safe="")
        out = base + sep + ("" if "do=" in base else "do=py&") + "type=" + typ + "&u=" + enc(url) + "&r=" + enc(referer)
        if typ == "m3u8":
            # 宿主内联按 url 含 .m3u8 判 HLS（不看代理 Content-Type），尾参作标记
            out += "&file=index.m3u8"
        return out

    def _rewrite_playlist(self, text, final_url, referer):
        # 分片转绝对地址；EXT-X-KEY 的 URI（站方伪装成 .ts 的 16 字节密钥）
        # 换成本地代理地址，避免宿主代理按假分片误杀密钥。
        out, total, segs = [], 0.0, 0
        for line in text.splitlines():
            line = line.strip()
            if not line:
                continue
            if line.startswith("#EXTINF:"):
                try:
                    total += float(line.split(":", 1)[1].split(",")[0])
                except Exception:
                    pass
                out.append(line)
            elif line.startswith("#EXT-X-KEY:"):
                m = re.search(r'URI="([^"]+)"', line)
                if m:
                    key_url = urllib.parse.urljoin(final_url, m.group(1))
                    proxied = self._proxy_url("key", key_url, referer)
                    if proxied:
                        line = line[:m.start(1)] + proxied + line[m.end(1):]
                    else:
                        line = line[:m.start(1)] + key_url + line[m.end(1):]
                out.append(line)
            elif line.startswith("#"):
                out.append(line)
            else:
                segs += 1
                out.append(urllib.parse.urljoin(final_url, line))
        return "\n".join(out) + "\n", total, segs

    def _playlist_body(self, hls, referer):
        now = time.time()
        with Spider._lock:
            hit = Spider._pl_cache.get(hls)
            if hit and now - hit[0] < 300:
                return hit[1]
            pending = Spider._pl_inflight.get(hls)
            if pending is None:
                pending = threading.Event()
                Spider._pl_inflight[hls] = pending
                owner = True
            else:
                owner = False
        if not owner:
            pending.wait(30)
            with Spider._lock:
                hit = Spider._pl_cache.get(hls)
            if hit:
                return hit[1]
            raise Exception("playlist prefetch failed")
        try:
            return self._playlist_fetch(hls, referer)
        finally:
            with Spider._lock:
                Spider._pl_inflight.pop(hls, None)
            pending.set()

    def _playlist_fetch(self, hls, referer):
        # 清单 80KB+ 且站方慢滴：30s 单次不重试（重试只会重等），双域名同路径竞速
        urls = [hls]
        for a, b in (("jable01.net", "jable666.net"), ("jable666.net", "jable01.net")):
            if a in hls:
                urls.append(hls.replace(a, b, 1))
                break
        result = {}
        done = threading.Event()

        def run(u):
            try:
                final_url, body = self._fetch(u, referer, timeout=30, attempts=1)
                if b"#EXTM3U" in body:
                    with Spider._lock:
                        result.setdefault("ok", (final_url, body))
                    done.set()
                    return
            except Exception as e:
                with Spider._lock:
                    result.setdefault("err", e)
            with Spider._lock:
                result["fail"] = result.get("fail", 0) + 1
                if result["fail"] >= len(urls):
                    done.set()

        for u in urls:
            threading.Thread(target=run, args=(u,), daemon=True).start()
        done.wait(35)
        if "ok" not in result:
            raise result.get("err") or Exception("playlist fetch failed")
        final_url, body = result["ok"]
        text = body.decode("utf-8", "ignore")
        if "#EXTM3U" not in text:
            raise Exception("not playlist")
        rewritten, total, segs = self._rewrite_playlist(text, final_url, referer)
        if segs < 50 or total < 600:
            raise Exception("short playlist segs=%d total=%.0f" % (segs, total))
        data = rewritten.encode()
        with Spider._lock:
            Spider._pl_cache[hls] = (time.time(), data)
            if len(Spider._pl_cache) > 20:
                Spider._pl_cache.pop(next(iter(Spider._pl_cache)))
        return data

    def _fresh_hls(self, referer):
        # 防盗链跳 APK/清单失效时回详情页换一条新 hlsUrl（绕页面缓存）
        m = re.search(r"/videos/([^/]+)/", referer or "")
        if not m:
            return "", referer
        code = m.group(1).lower()
        with Spider._lock:
            Spider._page_cache.pop("/videos/" + code + "/", None)
            Spider._hls_cache.pop(code, None)
        html = self._get_path("/videos/" + urllib.parse.quote(code) + "/")
        page = self.host + "/videos/" + urllib.parse.quote(code) + "/"
        return self._hls_of(html), page

    def playerContent(self, flag, id, vipFlags):
        code = self._code_of(id)
        page = self.host + "/videos/" + urllib.parse.quote(code) + "/"
        hls = ""
        with Spider._lock:
            hit = Spider._hls_cache.get(code)
            if hit and time.time() - hit[0] < 600:
                hls, page = hit[1], hit[2]
        if not hls:
            html = self._get_path("/videos/" + urllib.parse.quote(code) + "/")
            page = self.host + "/videos/" + urllib.parse.quote(code) + "/"
            hls = self._hls_of(html)
        if hls:
            header = {"User-Agent": self.ua, "Referer": page, "Origin": self.host}
            proxied = self._proxy_url("m3u8", hls, page)
            if proxied:
                # 后台暖清单缓存，播放器来取时 localProxy 直接命中
                threading.Thread(target=lambda: self._safe_warm(hls, page), daemon=True).start()
                return {"parse": 0, "url": proxied, "header": header, "format": "hls", "item_type": "video"}
            # 无代理时验清单是整片（分片数/总时长），预览清单不给假直链
            try:
                self._playlist_body(hls, page)
            except Exception as e:
                if "short playlist" in str(e):
                    return {"parse": 1, "url": page, "header": {"User-Agent": self.ua, "Referer": self.host + "/"}, "item_type": "video"}
            return {"parse": 0, "url": hls, "header": header, "format": "hls", "item_type": "video"}
        return {"parse": 1, "url": page, "header": {"User-Agent": self.ua, "Referer": self.host + "/"}, "item_type": "video"}

    def _safe_warm(self, hls, page):
        try:
            self._playlist_body(hls, page)
        except Exception:
            pass

    def isVideoFormat(self, url):
        return bool(url) and (".m3u8" in url or ".mp4" in url)

    def manualVideoCheck(self):
        return False

    def localProxy(self, param):
        p = param or {}
        if isinstance(p, str):
            t = p.strip()
            p = dict(urllib.parse.parse_qsl(t.lstrip("?"))) if not t.startswith("{") else {}
        if isinstance(p, dict):
            p = {k: (v[0] if isinstance(v, list) and v else "" if isinstance(v, list) else v) for k, v in p.items()}
        typ = str(p.get("type") or "")
        if typ not in ("m3u8", "key"):
            return [404, "text/plain", b"", {}]
        def dec(x):
            x = str(x or "")
            return base64.urlsafe_b64decode((x + "=" * (-len(x) % 4)).encode()).decode()
        try:
            url, referer = dec(p.get("u")), dec(p.get("r")) or (self.host + "/")
            if typ == "key":
                with Spider._lock:
                    cached = Spider._key_cache.get(url)
                if cached:
                    return [200, "application/octet-stream", cached, {"Cache-Control": "no-store"}]
                try:
                    _, body = self._fetch(url, referer, cap=4096)
                    if len(body) != 16:
                        raise Exception("bad key len %d" % len(body))
                except Exception:
                    # 密钥被防盗链/过期：换新 hlsUrl 的清单再取新密钥，只试一次
                    hls, page = self._fresh_hls(referer)
                    if not hls:
                        raise
                    data = self._playlist_body(hls, page).decode("utf-8", "ignore")
                    km = re.search(r'#EXT-X-KEY:[^\n]*URI="([^"]+)"', data)
                    if not km:
                        raise
                    kq = dict(urllib.parse.parse_qsl(urllib.parse.urlparse(km.group(1)).query))
                    new_key = dec(kq.get("u")) if kq.get("u") else km.group(1)
                    _, body = self._fetch(new_key, page, cap=4096)
                    if len(body) != 16:
                        return [502, "text/plain", b"bad key", {}]
                    url = new_key
                with Spider._lock:
                    Spider._key_cache[url] = body
                return [200, "application/octet-stream", body, {"Cache-Control": "no-store"}]
            try:
                data = self._playlist_body(url, referer)
            except Exception:
                hls, page = self._fresh_hls(referer)
                if not hls or hls == url:
                    raise
                data = self._playlist_body(hls, page)
            return [200, "application/vnd.apple.mpegurl", data, {"Cache-Control": "no-store"}]
        except Exception as e:
            return [502, "text/plain", ("jable proxy failed %s" % e).encode(), {}]
