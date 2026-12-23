# -*- coding: utf-8 -*-

import re
import sys
import gzip
import zlib
import base64
import html as html_lib
import urllib.request
import urllib.parse
from urllib.parse import quote, unquote
import http.cookiejar
import ssl

try:
    from base.spider import Spider as BaseSpider
except ImportError:
    class BaseSpider(object):
        def getCache(self, key): return None
        def setCache(self, key, value): return "fail"
        def delCache(self, key): return "fail"

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/128.0.0.0 Safari/537.36"
BASE = "https://animesex.club"
TIMEOUT = 8

CLASSES = [
    {"type_id": "latest", "type_name": "最新更新"},
    {"type_id": "anime/2d-hentai", "type_name": "2D Hentai"},
    {"type_id": "anime/3d-hentai", "type_name": "3D Hentai"},
    {"type_id": "genres/2d-hentai", "type_name": "2D 合集"},
    {"type_id": "genres/3d-hentai", "type_name": "3D 合集"},
    {"type_id": "genres/uncensored", "type_name": "无码"},
    {"type_id": "genres/ahegao", "type_name": "Ahegao"},
    {"type_id": "genres/3d", "type_name": "3D"},
    {"type_id": "genres/3dcg", "type_name": "3DCG"},
]

def format_remarks(brand="ZakaTV", meta=""):
    clean_meta = str(meta or "").strip()
    clean_meta = re.sub(r"[\r\n\t]+", " ", clean_meta).strip()
    if clean_meta:
        return "%s | %s" % (brand, clean_meta)
    return brand

class Spider(BaseSpider):
    def __init__(self):
        super(Spider, self).__init__()
        self.siteName = "AnimeSex"
        self.siteUrl = BASE
        self.brandActor = "📺TG群: https://t.me/+3t5XRPPo9mlkZDRl"
        self.brandDirector = "📺ZakaTV"
        self.brandLine = "Zaka专线"
        self.brandDesc = "📺ZakaTV专线直连 | 极速硬解秒播 | 官方交流群: https://t.me/+3t5XRPPo9mlkZDRl"

        self.ctx = ssl.create_default_context()
        self.ctx.check_hostname = False
        self.ctx.verify_mode = ssl.CERT_NONE

        self.cj = http.cookiejar.CookieJar()
        self.opener = urllib.request.build_opener(
            urllib.request.HTTPCookieProcessor(self.cj),
            urllib.request.HTTPSHandler(context=self.ctx)
        )

    def getName(self):
        return self.siteName

    def init(self, extend=""):
        if isinstance(extend, dict):
            if extend.get("siteUrl"):
                self.siteUrl = extend["siteUrl"].rstrip("/")
        elif isinstance(extend, str) and extend.startswith("http"):
            self.siteUrl = extend.rstrip("/")
        return True

    def getDependence(self):
        return []

    def _clean(self, s):
        if not s:
            return ""
        t = html_lib.unescape(str(s))
        t = re.sub(r"\s+", " ", t).strip()
        t = re.sub(r"\s*[-|]\s*Anime\s*Sex\s*$", "", t, flags=re.I)
        return t.strip()

    def _fix_url(self, u):
        if not u:
            return ""
        return quote(u, safe=":/?&=%#")

    def _fetch(self, target_url, referer=""):
        if not target_url:
            return ""
        if target_url.startswith("//"):
            target_url = "https:" + target_url
        elif target_url.startswith("/"):
            target_url = self.siteUrl + target_url

        headers = {
            "User-Agent": UA,
            "Referer": referer if referer else (self.siteUrl + "/"),
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
            "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
            "Accept-Encoding": "gzip, deflate",
            "Connection": "keep-alive"
        }

        for attempt in range(2):
            try:
                req = urllib.request.Request(target_url, headers=headers)
                with self.opener.open(req, timeout=TIMEOUT) as resp:
                    raw = resp.read()
                    enc = getattr(resp, "headers", {}).get("Content-Encoding", "")
                    if raw.startswith(b"\x1f\x8b") or enc == "gzip":
                        raw = gzip.decompress(raw)
                    elif enc == "deflate":
                        try:
                            raw = zlib.decompress(raw)
                        except Exception:
                            raw = zlib.decompress(raw, -zlib.MAX_WBITS)
                    try:
                        return raw.decode("utf-8")
                    except Exception:
                        return raw.decode("latin1", errors="ignore")
            except Exception:
                if attempt == 0:
                    continue
                return ""
        return ""

    def _parse_list(self, html):
        items = []
        seen = set()
        for m in re.finditer(r'<article\b[^>]*>', html):
            head = m.group(0)
            seg = html[m.start(): m.start() + 3000]
            am = re.search(r'href=["\']((?:%s)?/video/[^"\']+)["\']' % re.escape(self.siteUrl), seg)
            if not am:
                am = re.search(r'href=["\'](/video/[^"\']+)["\']', seg)
            if not am:
                continue

            link = am.group(1)
            if link.startswith("/"):
                link = self.siteUrl + link
            if link in seen:
                continue
            seen.add(link)

            cover = ""
            tm = re.search(r'data-main-thumb=["\']([^"\']+)["\']', head)
            if tm:
                cover = tm.group(1)
            if not cover:
                im = re.search(r'src=["\'](https?://[^"\']+/wp-content/uploads/[^"\']+)["\']', seg)
                if im:
                    cover = im.group(1)

            title = ""
            t1 = re.search(r'title=["\']([^"\']+)["\']', seg)
            if t1:
                title = self._clean(t1.group(1))
            if not title:
                al = re.search(r'alt=["\']([^"\']+)["\']', seg)
                if al:
                    title = self._clean(al.group(1))
            if not title:
                title = self._clean(link.rstrip("/").split("/")[-1].replace("-", " "))

            dur = ""
            dm = re.search(r'class=["\'][^"\']*(?:duration|time)[^"\']*["\'][^>]*>([^<]+)<', seg, re.I)
            if dm:
                dur = self._clean(dm.group(1))

            items.append({
                "id": link,
                "title": title,
                "cover": cover,
                "dur": dur
            })
        return items

    def _pagecount(self, html, pg, count):
        m = re.search(r'Page\s+\d+\s+of\s+(\d+)', html)
        if m:
            return int(m.group(1))
        nums = [int(x) for x in re.findall(r'/page/(\d+)/', html)]
        if nums:
            return max(nums)
        return pg + 1 if count >= 20 else pg

    def _vod(self, it):
        return {
            "vod_id": it["id"],
            "vod_name": it["title"] or "AnimeSex",
            "vod_pic": it["cover"],
            "vod_remarks": format_remarks(self.brandDirector, it["dur"]),
            "style": {"type": "rect", "ratio": 1.78}
        }

    def homeContent(self, filter):
        res = {"class": CLASSES}
        if filter:
            res["filters"] = {}
        return res

    def homeVideoContent(self):
        return {"list": []}

    def categoryContent(self, tid, page, filter, ext):
        try:
            pg = max(int(page), 1) if page else 1
        except Exception:
            pg = 1
        slug = (tid or "").strip().strip("/")
        if slug == "latest":
            url = "%s/?filter=latest" % self.siteUrl if pg <= 1 else "%s/page/%d/?filter=latest" % (self.siteUrl, pg)
        elif slug:
            url = "%s/%s/" % (self.siteUrl, slug) if pg <= 1 else "%s/%s/page/%d/" % (self.siteUrl, slug, pg)
        else:
            url = self.siteUrl + "/" if pg <= 1 else "%s/page/%d/" % (self.siteUrl, pg)

        html = self._fetch(url)
        items = self._parse_list(html)
        pc = self._pagecount(html, pg, len(items))
        total_val = pc * 30 if pc >= pg else len(items)
        return {
            "list": [self._vod(it) for it in items],
            "page": pg,
            "pagecount": pc,
            "limit": 30,
            "total": total_val
        }

    def searchContent(self, key, quick, page="1"):
        try:
            pg = max(int(page), 1) if page else 1
        except Exception:
            pg = 1
        q = quote(str(key))
        url = "%s/?s=%s" % (self.siteUrl, q) if pg <= 1 else "%s/page/%d/?s=%s" % (self.siteUrl, pg, q)
        html = self._fetch(url)
        items = self._parse_list(html)
        pc = self._pagecount(html, pg, len(items))
        total_val = pc * 30 if pc >= pg else len(items)
        return {
            "list": [self._vod(it) for it in items],
            "page": pg,
            "pagecount": pc,
            "limit": 30,
            "total": total_val
        }

    def _detail_title(self, html):
        m = re.search(r'<h1[^>]*class="[^"]*entry-title[^"]*"[^>]*>(.*?)</h1>', html, re.S)
        if not m:
            m = re.search(r'<h1[^>]*>(.*?)</h1>', html, re.S)
        if m:
            t = self._clean(re.sub(r"<[^>]+>", "", m.group(1)))
            if t:
                return t
        m = re.search(r'<title>(.*?)</title>', html, re.S)
        if m:
            return self._clean(m.group(1))
        return ""

    def _detail_pic(self, html):
        for pat in (
            r'<meta[^>]+property=["\']og:image["\'][^>]+content=["\']([^"\']+)["\']',
            r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+property=["\']og:image["\']',
            r'data-main-thumb=["\']([^"\']+)["\']',
        ):
            m = re.search(pat, html)
            if m:
                return m.group(1)
        return ""

    def _detail_desc(self, html):
        for pat in (
            r'<meta[^>]+property=["\']og:description["\'][^>]+content=["\']([^"\']*)["\']',
            r'<meta[^>]+name=["\']description["\'][^>]+content=["\']([^"\']*)["\']',
        ):
            m = re.search(pat, html)
            if m:
                clean_d = self._clean(m.group(1))
                if clean_d:
                    return "📺ZakaTV专线直连 | %s | 官方交流群: https://t.me/+3t5XRPPo9mlkZDRl" % clean_d
        return self.brandDesc

    def _play(self, html):
        for m in re.finditer(r'player-x\.php\?q=([A-Za-z0-9+/=]+)', html):
            try:
                dec = base64.b64decode(m.group(1)).decode("utf-8", "ignore")
            except Exception:
                continue
            qs = urllib.parse.parse_qs(dec)
            tag_raw = qs.get("tag", [""])[0]
            tag = unquote(tag_raw) if tag_raw else dec
            srcs = re.findall(r'src=["\']([^"\']+)["\']', tag)
            if not srcs:
                continue
            if "<iframe" in tag.lower():
                return srcs[0], 1
            return srcs[0], 0

        m2 = re.search(r'https?://[^"\']+\.(?:mp4|m3u8)[^"\']*', html)
        if m2:
            return m2.group(0), 0
        return "", 0

    def detailContent(self, ids):
        raw = ids[0] if isinstance(ids, (list, tuple)) else str(ids)
        target_str = str(raw).strip()
        url = target_str if target_str.startswith("http") else "%s/%s" % (self.siteUrl, target_str.lstrip("/"))
        html = self._fetch(url)
        title = self._detail_title(html)
        cover = self._detail_pic(html)
        desc = self._detail_desc(html)
        play, need = self._play(html)
        play_url = self._fix_url(play) if play else ""

        vod = {
            "vod_id": raw,
            "vod_name": title or "AnimeSex",
            "vod_pic": cover,
            "vod_bg": cover,
            "vod_background": cover,
            "vod_banner": cover,
            "vod_remarks": format_remarks(self.brandDirector, "超清画质" if not need else "解析播放"),
            "vod_play_from": self.brandLine,
            "vod_play_url": "正片$%s" % play_url,
            "vod_content": desc,
            "vod_director": self.brandDirector,
            "vod_actor": self.brandActor,
        }
        return {"list": [vod]}

    def playerContent(self, flag, pid, vipFlags):
        target = str(pid).strip()
        if "$" in target:
            target = target.split("$", 1)[1]
        if not target:
            return {"parse": 0, "url": "", "header": {}}

        header = {"User-Agent": UA, "Referer": self.siteUrl + "/"}
        low = target.lower()
        if ".mp4" in low or ".m3u8" in low:
            return {"parse": 0, "url": target, "header": header}
        return {"parse": 1, "url": target, "header": header}

    def isVideoFormat(self, url):
        low = str(url or "").lower()
        return (".mp4" in low) or (".m3u8" in low)

    def manualVideoCheck(self):
        return False

    def action(self, action):
        return {"msg": "ok"}

    def liveContent(self):
        return ""

    def localProxy(self, params):
        return [404, "text/plain; charset=utf-8", "Proxy not configured"]

    def destroy(self):
        pass