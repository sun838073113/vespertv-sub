# -*- coding: utf-8 -*-
# 哆啦新番社 (https://www.dora-video.cn) TVBox / CatVod Python 源
# 2026-12-16 按真实页面实测：Typecho 站点，分类 /category/{slug}/，
# 详情 /archives/{id}/，选集 ?action=get&p=N，播放页 iframe 内含 m3u8 直链，
# 搜索 /search/{关键词}/。
import html
import re
import sys
from urllib.parse import quote, urljoin

sys.path.append("..")
try:
    from base.spider import Spider as BaseSpider
except Exception:
    class BaseSpider(object):
        def fetch(self, url, headers=None, **kwargs):
            raise RuntimeError("no fetch available")


class Spider(BaseSpider):
    HOST = "https://www.dora-video.cn"
    UA = ("Mozilla/5.0 (Linux; Android 13; Pixel 7) AppleWebKit/537.36 "
          "(KHTML, like Gecko) Chrome/120.0.0.0 Mobile Safari/537.36")
    CLASSES = [
        {"type_id": "xinfan2020", "type_name": "哆啦A梦新番"},
        {"type_id": "duolatv", "type_name": "台配版"},
        {"type_id": "duolajcb", "type_name": "剧场版"},
        {"type_id": "dashanban", "type_name": "大山版"},
        {"type_id": "zhongpian", "type_name": "中篇附映"},
        {"type_id": "srtbp", "type_name": "生日特别篇"},
        {"type_id": "dlam7xz", "type_name": "七小子"},
        {"type_id": "duolamv", "type_name": "MV"},
        {"type_id": "zhibo", "type_name": "直播"},
        {"type_id": "other_videos", "type_name": "相关节目"},
    ]

    def getName(self):
        return "哆啦新番社"

    def init(self, extend=""):
        self.headers = {"User-Agent": self.UA, "Referer": self.HOST + "/"}

    def isVideoFormat(self, url):
        return bool(re.search(r"\.(m3u8|mp4|flv|mkv)(\?|$)", url or ""))

    def manualVideoCheck(self):
        return False

    def _headers(self, referer=None):
        h = dict(getattr(self, "headers", None) or
                 {"User-Agent": self.UA, "Referer": self.HOST + "/"})
        if referer:
            h["Referer"] = referer
        return h

    def _get(self, url, referer=None):
        if not url.startswith("http"):
            url = urljoin(self.HOST + "/", url)
        try:
            rsp = self.fetch(url, headers=self._headers(referer))
            if rsp.text:
                return rsp.text
        except Exception:
            pass
        from urllib.request import Request, urlopen
        req = Request(url, headers=self._headers(referer))
        with urlopen(req, timeout=20) as resp:
            return resp.read().decode("utf-8", "ignore")

    @staticmethod
    def _clean(text):
        return html.unescape(re.sub(r"<[^>]+>", "", text or "")).strip()

    @staticmethod
    def _first(pattern, text, default=""):
        m = re.search(pattern, text or "", re.S | re.I)
        return m.group(1).strip() if m else default

    def _parse_list(self, page_html):
        items, seen = [], set()
        # 卡片：<a href=".../archives/ID/"><img data-url="封面" alt="标题">
        for link, pic, title in re.findall(
                r'<a href="([^"]*/archives/\d+/)"[^>]*>\s*<img[^>]+'
                r'data-url="([^"]*)".*?<span class="title">(.*?)</span>',
                page_html or "", re.S | re.I):
            if link in seen or not title:
                continue
            seen.add(link)
            items.append({
                "vod_id": link,
                "vod_name": self._clean(title),
                "vod_pic": pic,
                "vod_remarks": "",
                "vod_year": "",
                "vod_actor": "",
                "vod_content": "",
            })
        if not items:  # 兜底：span.title 形式
            for link, title in re.findall(
                    r'<a href="([^"]*/archives/\d+/)"[^>]*>\s*'
                    r'<span class="title">(.*?)</span>',
                    page_html or "", re.S | re.I):
                if link in seen:
                    continue
                seen.add(link)
                items.append({
                    "vod_id": link,
                    "vod_name": self._clean(title),
                    "vod_pic": "",
                    "vod_remarks": "",
                    "vod_year": "",
                    "vod_actor": "",
                    "vod_content": "",
                })
        return items

    def homeContent(self, filter):
        result = {"class": self.CLASSES, "list": []}
        try:
            result["list"] = self._parse_list(self._get(self.HOST + "/"))
        except Exception:
            pass
        return result

    def homeVideoContent(self):
        return {"list": self.homeContent(False)["list"]}

    def categoryContent(self, tid, pg, filter, extend):
        pg = int(pg or 1)
        items = []
        try:
            url = "{}/category/{}/".format(self.HOST, tid)
            if pg > 1:
                url += "{}/".format(pg)
            items = self._parse_list(self._get(url))
        except Exception:
            pass
        return {
            "list": items,
            "page": pg,
            "pagecount": pg + 1 if items else pg,
            "limit": len(items) or 48,
            "total": 9999 if items else 0,
        }

    def detailContent(self, ids):
        detail_url = str(ids[0]) if ids else ""
        page = self._get(detail_url)
        title = self._first(r"<title>([^<]+?)\s*-\s*哆啦新番社", page)
        pic = (self._first(r'data-url="(https://img\.[^"]+)"', page)
               or self._first(r'<img[^>]+src="(https://img\.[^"]+)"', page))
        eps = []
        seen = set()
        for href, name in re.findall(
                r'<a href="([^"]*\?action=get&p=\d+)"[^>]*>(.*?)</a>',
                page, re.S | re.I):
            name = self._clean(name)
            if name and href not in seen:
                seen.add(href)
                eps.append((name, href))
        if not eps:  # 无选集按钮时整页当一集
            eps = [("正片", detail_url)]
        vod = {
            "vod_id": detail_url,
            "vod_name": html.unescape(title),
            "vod_pic": pic,
            "vod_remarks": "{}集".format(len(eps)) if len(eps) > 1 else "",
            "vod_year": "",
            "vod_actor": "",
            "vod_director": "",
            "vod_content": "",
            "vod_play_from": "哆啦新番社",
            "vod_play_url": "#".join(
                "{}${}".format(n.replace("$", "").replace("#", ""), h)
                for n, h in eps),
        }
        return {"list": [vod]}

    def searchContent(self, key, quick, pg="1"):
        pg = int(pg or 1)
        items = []
        try:
            url = "{}/search/{}/".format(self.HOST, quote(str(key)))
            if pg > 1:
                url += "{}/".format(pg)
            items = self._parse_list(self._get(url))
        except Exception:
            pass
        return {"list": items, "page": pg,
                "pagecount": pg + 1 if items else pg,
                "limit": len(items) or 48, "total": len(items)}

    def playerContent(self, flag, id, vipFlags):
        play_url = str(id).strip()
        url, parse = play_url, 1
        if self.isVideoFormat(play_url):
            url, parse = play_url, 0
        else:
            try:
                page = self._get(play_url)
                iframe = self._first(
                    r'<iframe[^>]+src="([^"]+)"', page)
                target = iframe or play_url
                if iframe:
                    inner = self._get(iframe, referer=play_url)
                    m = re.search(
                        r"https?://[^\s\"'<>]+\.(?:m3u8|mp4)"
                        r"(?:\?[^\s\"'<>]*)?",
                        html.unescape(inner).replace("\\/", "/"), re.I)
                    if m:
                        url, parse = m.group(0), 0
                    else:
                        url = target  # B站等外嵌线路交给播放器嗅探
                else:
                    m = re.search(
                        r"https?://[^\s\"'<>]+\.(?:m3u8|mp4)"
                        r"(?:\?[^\s\"'<>]*)?",
                        html.unescape(page).replace("\\/", "/"), re.I)
                    if m:
                        url, parse = m.group(0), 0
            except Exception:
                pass
        return {
            "parse": parse,
            "playUrl": "",
            "url": url,
            "header": {"User-Agent": self.UA, "Referer": self.HOST + "/"},
        }

    def localProxy(self, param):
        return None

    def destroy(self):
        pass
