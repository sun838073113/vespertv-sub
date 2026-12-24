# -*- coding: utf-8 -*-
import sys
import re
import time
import hashlib
import urllib.parse
import requests
sys.path.append('..')
from base.spider import Spider
CATS = ["庄子", "论语", "博通", "丹道", "九宫八卦", "河图洛书", "道德经", "奇门遁甲", "大六壬", "梅花易数", "易经", "黄帝内经", "山海经", "南华经", "冲虚经", "文始真经"]
MIXIN = [46, 47, 18, 2, 53, 8, 23, 32, 15, 50, 10, 31, 58, 3, 45, 35, 27, 43, 5, 49, 33, 9, 42, 19, 29, 28, 14, 39, 12, 38, 41, 13, 37, 48, 7, 16, 24, 55, 40, 61, 26, 17, 0, 1, 60, 51, 30, 4, 22, 25, 54, 21, 56, 59, 6, 63, 57, 62, 11, 36, 20, 34, 44, 52]
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
class Spider(Spider):
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({"User-Agent": UA, "Accept-Encoding": "gzip, deflate", "Accept-Language": "zh-CN,zh;q=0.9", "Referer": "https://www.bilibili.com/"})
        self.mixin = ""
    def getName(self):
        return "中国文化"
    def init(self, extend=""):
        pass
    def isVideoFormat(self, url):
        return bool(re.search(r"\.(?:m3u8|mp4|flv)(?:[?#]|$)", str(url or ""), re.I))
    def manualVideoCheck(self):
        return False
    def destroy(self):
        pass
    def localProxy(self, param):
        return [404, "text/plain", ""]
    def _ensure(self, force=False):
        if self.mixin and not force:
            return True
        try:
            self.session.get("https://www.bilibili.com/", timeout=10)
            r = self.session.get("https://api.bilibili.com/x/web-interface/nav", timeout=10)
            img = r.json()["data"]["wbi_img"]
            ik = img["img_url"].rsplit("/", 1)[-1].split(".")[0]
            sk = img["sub_url"].rsplit("/", 1)[-1].split(".")[0]
            self.mixin = "".join((ik + sk)[i] for i in MIXIN)[:32]
            return bool(self.mixin)
        except Exception:
            return False
    def _sign(self, params):
        params = dict(params)
        params["wts"] = int(time.time())
        query = urllib.parse.urlencode(sorted(params.items()))
        params["w_rid"] = hashlib.md5((query + self.mixin).encode()).hexdigest()
        return params
    def _api(self, url, params=None, referer=None):
        headers = {"Referer": referer} if referer else None
        for attempt in range(2):
            if not self._ensure(force=attempt > 0):
                continue
            try:
                r = self.session.get(url, params=self._sign(params or {}), headers=headers, timeout=15)
                r.encoding = "utf-8"
                data = r.json()
                if data.get("code") == 0:
                    return data.get("data") or {}
            except Exception:
                continue
        return {}
    def _pic(self, pic):
        pic = str(pic or "").strip()
        if pic.startswith("//"):
            return "https:" + pic
        if pic.startswith("http://"):
            return "https://" + pic[7:]
        return pic
    def _clean(self, text):
        return re.sub(r"<[^>]+>", "", str(text or "")).strip()
    def _search(self, keyword, pg):
        data = self._api("https://api.bilibili.com/x/web-interface/search/type", {"search_type": "video", "keyword": keyword, "page": pg}, "https://search.bilibili.com/")
        items = []
        for vod in data.get("result") or []:
            aid = str(vod.get("aid") or "").strip()
            title = self._clean(vod.get("title"))
            if not aid or not title:
                continue
            items.append({"vod_id": aid, "vod_name": title, "vod_pic": self._pic(vod.get("pic")), "vod_remarks": str(vod.get("duration") or ""), "vod_year": ""})
        return items, int(data.get("numPages") or pg)
    def homeContent(self, filter=False):
        result = {"class": [{"type_id": c, "type_name": c} for c in CATS]}
        items, _ = self._search(CATS[0], 1)
        result["list"] = items
        if filter:
            result["filters"] = {}
        return result
    def homeVideoContent(self):
        items, _ = self._search(CATS[0], 1)
        return {"list": items}
    def categoryContent(self, tid, pg=1, filter=False, extend=None):
        try:
            page = max(1, int(pg or 1))
        except Exception:
            page = 1
        items, pages = self._search(str(tid or CATS[0]), page)
        return {"list": items, "page": page, "pagecount": max(pages, page), "limit": len(items) or 20, "total": 0}
    def detailContent(self, ids):
        aid = str(ids[0] if isinstance(ids, (list, tuple)) and ids else ids or "").strip()
        if not aid:
            return {"list": []}
        data = self._api("https://api.bilibili.com/x/web-interface/view", {"aid": aid})
        if not data:
            return {"list": []}
        episodes = []
        for page in data.get("pages") or []:
            name = re.sub(r"[$#]", " ", str(page.get("part") or "正片")).strip() or "正片"
            episodes.append(name + "$" + aid + "_" + str(page.get("cid") or ""))
        owner = (data.get("owner") or {}).get("name") or ""
        vod = {"vod_id": aid, "vod_name": self._clean(data.get("title")), "vod_pic": self._pic(data.get("pic")), "type_name": str(data.get("tname") or ""), "vod_year": "", "vod_area": "", "vod_remarks": "", "vod_actor": owner, "vod_director": owner, "vod_content": str(data.get("desc") or ""), "vod_play_from": "B站", "vod_play_url": "#".join(episodes)}
        return {"list": [vod]}
    def searchContent(self, key, quick=False, pg=1):
        try:
            page = max(1, int(pg or 1))
        except Exception:
            page = 1
        items, pages = self._search(str(key or ""), page)
        return {"list": items, "page": page, "pagecount": max(pages, page), "limit": len(items) or 20, "total": 0}
    def playerContent(self, flag, id, vipFlags=None):
        value = str(id or "").strip()
        if value.startswith("http"):
            return {"parse": 0, "url": value, "header": {"User-Agent": UA, "Referer": "https://www.bilibili.com/"}}
        parts = value.split("_", 1)
        if len(parts) != 2:
            return {"parse": 1, "url": value, "header": {"User-Agent": UA, "Referer": "https://www.bilibili.com/"}}
        data = self._api("https://api.bilibili.com/x/player/wbi/playurl", {"avid": parts[0], "cid": parts[1], "qn": 80, "fnval": 1, "fourk": 1})
        durl = data.get("durl") or []
        url = ""
        if durl:
            best = max(durl, key=lambda x: int(x.get("size") or 0))
            url = str(best.get("url") or "")
        if url:
            return {"parse": 0, "url": url, "header": {"User-Agent": UA, "Referer": "https://www.bilibili.com/"}}
        return {"parse": 1, "url": "https://www.bilibili.com/video/av" + parts[0], "header": {"User-Agent": UA, "Referer": "https://www.bilibili.com/"}}
