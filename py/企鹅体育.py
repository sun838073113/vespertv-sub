import sys
sys.path.append('..')
from base.spider import Spider
import json
import math
import re
import requests


class Spider(Spider):
    CATES = [
        ("全部", "all"),
        ("足球", "Football"),
        ("篮球", "Basketball"),
        ("NBA", "NBA"),
        ("台球", "Billiards"),
        ("搏击", "Fight"),
        ("网排", "Tennis"),
        ("游戏", "Game"),
        ("其他", "Others"),
        ("橄棒冰", "MLB"),
    ]
    HEADERS = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; WOW64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/86.0.4240.198 Safari/537.36",
        "Referer": "https://m.live.qq.com/",
        "Accept-Encoding": "gzip, deflate",
    }

    def getName(self):
        return "企鹅体育"

    def init(self, extend=""):
        pass

    def isVideoFormat(self, url):
        return bool(re.search(r'\.(m3u8|mp4|flv)(\?|$)', url or '', re.I))

    def manualVideoCheck(self):
        return False

    def homeContent(self, filter=False):
        result = {"class": [{"type_name": n, "type_id": i} for n, i in self.CATES], "filters": {}, "list": []}
        try:
            result["list"] = self.categoryContent("all", "1", False, {}, timeout=5).get("list", [])[:30]
        except Exception:
            result["list"] = []
        return result

    def homeVideoContent(self):
        try:
            return {"list": self.categoryContent("all", "1", False, {}, timeout=5).get("list", [])[:30]}
        except Exception:
            return {"list": []}

    def categoryContent(self, tid, pg="1", filter=False, extend=None, timeout=8):
        short = "" if str(tid or "all") == "all" else str(tid)
        page = str(pg or "1")
        result = {"list": [], "page": int(page), "pagecount": 1, "limit": 60, "total": 0}
        try:
            url = "https://live.qq.com/api/live/vlist?page_size=60&shortName={0}&page={1}".format(short, page)
            rsp = requests.get(url, headers=self.HEADERS, timeout=timeout)
            jo = rsp.json()
            vod_list = ((jo.get("data") or {}).get("result")) or []
            videos = []
            for vod in vod_list:
                if not isinstance(vod, dict):
                    continue
                videos.append({
                    "vod_id": str(vod.get("room_id") or ""),
                    "vod_name": str(vod.get("room_name") or "").strip(),
                    "vod_pic": vod.get("room_src") or "",
                    "vod_remarks": str(vod.get("game_name") or "").strip(),
                })
            videos = [v for v in videos if v["vod_id"] and v["vod_name"]]
            result["list"] = videos
            result["pagecount"] = max(1, math.ceil(len(videos) / 15)) if videos else 1
            result["limit"] = len(videos)
            result["total"] = len(videos)
        except Exception:
            pass
        return result

    def detailContent(self, array=None):
        if not array:
            return {"list": []}
        aid = str(array[0])
        try:
            rsp = requests.get("https://m.live.qq.com/{0}".format(aid), headers=self.HEADERS, timeout=8)
            html = rsp.text or ""
            if not rsp.encoding or rsp.encoding.lower() == "iso-8859-1":
                html = rsp.content.decode("utf-8", "ignore")
        except Exception:
            return {"list": []}

        def grab(pat):
            m = re.search(pat, html)
            return m.group(1).replace("\\/", "/") if m else ""

        if grab(r'"show_status":"(\d)"') != "1":
            return {"list": []}
        title = grab(r'"room_name":"(.*?)"')
        pic = grab(r'"room_src":"(.*?)"')
        type_name = grab(r'"game_name":"(.*?)"')
        remark = grab(r'"nickname":"(.*?)"')
        purl = grab(r'"hls_url":"(.*?)"')
        if not purl:
            return {"list": []}
        vod = {
            "vod_id": aid,
            "vod_name": title,
            "vod_pic": pic,
            "type_name": type_name,
            "vod_year": "",
            "vod_area": "",
            "vod_remarks": remark,
            "vod_actor": "",
            "vod_director": "",
            "vod_content": "",
            "vod_play_from": "企鹅体育",
            "vod_play_url": "{0}${1}".format(type_name or "直播", purl),
        }
        return {"list": [vod]}

    def searchContent(self, key, quick=False, pg="1"):
        return {"list": [], "page": int(pg or 1)}

    def playerContent(self, flag="", id="", vipFlags=None):
        return {
            "parse": 0,
            "playUrl": "",
            "url": id or "",
            "header": {"Referer": "https://m.live.qq.com/", "User-Agent": self.HEADERS["User-Agent"]},
        }

    def localProxy(self, param):
        return [404, "text/plain", "", ""]

    def destroy(self):
        pass
