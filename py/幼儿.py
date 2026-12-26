import sys
sys.path.append('..')
from base.spider import Spider
import json
import re
import requests

class Spider(Spider):
    def getName(self):
        return "幼儿"
    def init(self, extend=""):
        self.headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36", "Referer": "https://www.bilibili.com/", "Accept-Encoding": "gzip, deflate"}
    def isVideoFormat(self, url):
        return False
    def manualVideoCheck(self):
        return False
    def destroy(self):
        pass
    def _api(self, url, params=None):
        try:
            r = requests.get(url, headers=self.headers, params=params, timeout=12)
            return r.json()
        except Exception:
            return {}
    def _clean(self, t):
        return re.sub(r"</?em[^>]*>", "", str(t or "")).strip()
    def _search(self, key, pg):
        jo = self._api("https://api.bilibili.com/x/web-interface/search/type", {"search_type": "video", "keyword": key, "page": pg})
        videos = []
        for vod in ((jo.get("data") or {}).get("result") or []):
            pic = str(vod.get("pic") or "")
            if pic.startswith("//"):
                pic = "https:" + pic
            videos.append({"vod_id": str(vod.get("aid") or ""), "vod_name": self._clean(vod.get("title")), "vod_pic": pic, "vod_remarks": str(vod.get("duration") or "")})
        return videos
    def homeContent(self, filter):
        cats = ["儿童早教", "儿童启蒙故事", "儿童英语启蒙", "儿童歌曲", "儿童玩具", "儿童绘画", "睡前故事", "儿童动画", "儿童音乐", "儿童安全教育", "贝瓦儿歌", "悟空识字", "宝宝巴士", "儿歌多多", "学而思"]
        return {"class": [{"type_name": c, "type_id": c} for c in cats], "filters": {}, "list": self._search(cats[0], 1)[:20]}
    def homeVideoContent(self):
        return {"list": self._search("儿童早教", 1)[:20]}
    def categoryContent(self, tid, pg, filter, extend):
        videos = self._search(tid, pg)
        return {"list": videos, "page": int(pg), "pagecount": 50 if videos else 1, "limit": 20, "total": 1000 if videos else 0}
    def detailContent(self, array):
        aid = str(array[0])
        jo = self._api("https://api.bilibili.com/x/web-interface/view", {"aid": aid})
        data = jo.get("data") or {}
        if not data:
            return {"list": [{"vod_id": aid, "vod_name": "B站视频" + aid, "vod_pic": "", "vod_remarks": "", "vod_content": "", "vod_play_from": "B站", "vod_play_url": "正片$" + aid}]}
        pages = data.get("pages") or ([{"part": "正片", "cid": data.get("cid")}] if data.get("cid") else [])
        play = "#".join("%s$%s_%s" % (re.sub(r"[$#]", " ", str(p.get("part") or "正片")), aid, p.get("cid")) for p in pages)
        vod = {"vod_id": aid, "vod_name": self._clean(data.get("title")), "vod_pic": data.get("pic") or "", "type_name": data.get("tname") or "", "vod_year": "", "vod_area": "", "vod_remarks": "", "vod_actor": (data.get("owner") or {}).get("name") or "", "vod_director": "", "vod_content": data.get("desc") or "", "vod_play_from": "B站", "vod_play_url": play}
        return {"list": [vod]}
    def searchContent(self, key, quick, pg="1"):
        return {"list": self._search(key, pg), "page": int(pg)}
    def playerContent(self, flag, id, vipFlags):
        ids = str(id).split("_")
        url = ""
        if len(ids) >= 2 and ids[1] and ids[1] != "None":
            jo = self._api("https://api.bilibili.com/x/player/playurl", {"avid": ids[0], "cid": ids[1], "qn": 80, "fnval": 1})
            durl = ((jo.get("data") or {}).get("durl") or [])
            if durl:
                url = max(durl, key=lambda d: int(d.get("size") or 0)).get("url") or ""
        if url:
            return {"parse": 0, "playUrl": "", "url": url, "header": {"Referer": "https://www.bilibili.com", "User-Agent": self.headers["User-Agent"]}}
        return {"parse": 1, "playUrl": "", "url": "https://www.bilibili.com/video/av" + ids[0], "header": {"Referer": "https://www.bilibili.com", "User-Agent": self.headers["User-Agent"]}}
    def localProxy(self, param):
        return [404, "text/plain", "", ""]
