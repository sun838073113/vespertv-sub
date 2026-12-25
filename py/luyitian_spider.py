import json
import re
from urllib.parse import quote, unquote

import requests
from bs4 import BeautifulSoup

try:
    from base.spider import Spider as SpiderBase
except Exception:
    class SpiderBase(object):
        pass


class Spider(SpiderBase):
    def getName(self):
        return "撸一天"

    def init(self, extend=""):
        self.host = "https://luyitian.com"
        self.headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Referer": self.host + "/",
            "Accept-Encoding": "gzip, deflate",
        }

    def fetch(self, url, headers=None, timeout=10):
        try:
            res = requests.get(url, headers=headers or self.headers, timeout=timeout)
            if res.status_code >= 400:
                return None
            res.encoding = "utf-8"
            return res
        except Exception:
            return None

    def _parse_cards(self, soup):
        vod_list = []
        seen = set()
        items = soup.select("div#mdym > div") or soup.select(".stui-vodlist__item") or soup.select(".video-item")
        anchors = []
        if items:
            for item in items:
                a = item.select_one("a[href*='/vodplay/']")
                if a:
                    anchors.append((a, item.select_one("img")))
        else:
            for a in soup.select("a[href*='/vodplay/']"):
                anchors.append((a, a.select_one("img")))
        for a, img in anchors:
            href = a.get("href", "") or ""
            vid_match = re.search(r"/vodplay/(\d+)", href)
            if not vid_match:
                continue
            vid = vid_match.group(1)
            if vid in seen:
                continue
            name = ""
            pic = ""
            if img:
                name = img.get("alt", "") or ""
                pic = img.get("data-src", "") or img.get("data-original", "") or img.get("src", "") or ""
            name = name or a.get("title", "") or a.get_text(" ", strip=True)
            if not name:
                continue
            seen.add(vid)
            if pic.startswith("//"):
                pic = "https:" + pic
            vod_list.append({
                "vod_id": vid,
                "vod_name": name.strip(),
                "vod_pic": pic,
                "vod_remarks": "",
            })
        return vod_list

    def homeContent(self, filter=False):
        result = {}
        result["class"] = [
            {"type_name": "中文字幕", "type_id": "28"},
            {"type_name": "日本中字", "type_id": "51"},
            {"type_name": "日本无码", "type_id": "22"},
            {"type_name": "日本有码", "type_id": "21"},
            {"type_name": "国产精品", "type_id": "26"},
            {"type_name": "国产剧情", "type_id": "27"},
            {"type_name": "国产自拍", "type_id": "29"},
            {"type_name": "国产主播", "type_id": "35"},
            {"type_name": "欧美精品", "type_id": "104"},
            {"type_name": "动漫精品", "type_id": "103"},
        ]
        result["list"] = self.homeVideoContent().get("list", [])
        result["filters"] = {}
        return result

    def homeVideoContent(self):
        res = self.fetch(self.host + "/")
        if not res:
            return {"list": []}
        soup = BeautifulSoup(res.text, "html.parser")
        return {"list": self._parse_cards(soup)[:30]}

    def categoryContent(self, tid="", pg=1, filter=False, extend=None):
        pg = int(pg) if str(pg).isdigit() else 1
        result = {"list": [], "page": pg, "pagecount": pg, "limit": 0, "total": 0}
        url = f"{self.host}/vodtype/{tid}-{pg}/"
        res = self.fetch(url)
        if not res:
            return result
        soup = BeautifulSoup(res.text, "html.parser")
        vod_list = self._parse_cards(soup)
        pages = [int(x) for x in re.findall(rf"/vodtype/{re.escape(str(tid))}-(\d+)/", res.text)]
        pagecount = max(pages) if pages else pg
        result.update({
            "list": vod_list,
            "pagecount": pagecount,
            "limit": len(vod_list),
            "total": pagecount * len(vod_list),
        })
        return result

    def detailContent(self, ids=None):
        if not ids:
            return {"list": []}
        vid = str(ids[0])
        url = f"{self.host}/vodplay/{vid}-1-1/"
        res = self.fetch(url)
        if not res:
            return {"list": []}
        soup = BeautifulSoup(res.text, "html.parser")
        title = ""
        if soup.title and soup.title.text:
            title = soup.title.text.split("|")[0].replace("在线播放在线观看", "").replace("《", "").replace("》", "").strip()
        pic = ""
        og = soup.select_one("meta[property='og:image']")
        if og:
            pic = og.get("content", "") or ""
        vod = {
            "vod_id": vid,
            "vod_name": title,
            "vod_pic": pic,
            "vod_type": "视频",
            "vod_play_from": "Luyitian",
            "vod_play_url": f"播放${vid}-1-1",
        }
        return {"list": [vod]}

    def searchContent(self, key="", quick=False, pg=1):
        pg = int(pg) if str(pg).isdigit() else 1
        url = f"{self.host}/vodsearch/{quote(str(key or ''))}----------{pg}---/"
        res = self.fetch(url)
        if not res:
            return {"list": [], "page": pg, "pagecount": pg, "limit": 0, "total": 0}
        soup = BeautifulSoup(res.text, "html.parser")
        vod_list = self._parse_cards(soup)
        return {"list": vod_list, "page": pg, "pagecount": pg, "limit": len(vod_list), "total": len(vod_list)}

    def playerContent(self, flag="", id="", vipFlags=None):
        pid = str(id or "").strip()
        url = f"{self.host}/vodplay/{pid}/"
        res = self.fetch(url)
        if res:
            play_url = ""
            seg_match = re.search(r"var player_aaaa\s*=\s*(\{.*?\})</script>", res.text, re.S)
            if seg_match:
                try:
                    config = json.loads(seg_match.group(1))
                    play_url = unquote(str(config.get("url", "") or ""))
                except Exception:
                    play_url = ""
            if not play_url:
                url_match = re.search(r'"url"\s*:\s*"(https?:\\?/\\?/[^"]+)"', res.text)
                if url_match:
                    play_url = unquote(url_match.group(1).replace("\\/", "/"))
            if play_url.startswith("http"):
                return {
                    "parse": 0 if (".m3u8" in play_url.lower() or ".mp4" in play_url.lower()) else 1,
                    "playUrl": "",
                    "url": play_url,
                    "header": {
                        "User-Agent": self.headers["User-Agent"],
                        "Referer": self.host + "/",
                        "Accept-Encoding": "gzip, deflate",
                    },
                }
        return {"parse": 1, "playUrl": "", "url": url, "header": {"User-Agent": self.headers["User-Agent"], "Referer": self.host + "/", "Accept-Encoding": "gzip, deflate"}}

    def localProxy(self, param=None):
        return None

    def isVideoFormat(self, url=""):
        if not url:
            return False
        return bool(re.search(r"\.(m3u8|mp4)(?:\?|$|[&#])", str(url), re.I))

    def manualVideoCheck(self):
        return False
