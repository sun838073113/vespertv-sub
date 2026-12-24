import base64
import re
import sys
import time
import urllib.parse
import requests
from pyquery import PyQuery as pq
sys.path.append('..')
from base.spider import Spider

ENTRY_URLS = ["http://hscangku.com", "https://hsck.net"]


class Spider(Spider):
    def __init__(self):
        self.name = "黄色仓库"
        self.host = ""
        self.header = {"User-Agent": "Mozilla/5.0 (iPhone; CPU iPhone OS 16_6 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/16.6 Mobile/15E148 Safari/604.1", "Accept-Encoding": "gzip, deflate"}
        self.classes = [{"type_name": "日韩AV", "type_id": "1"}, {"type_name": "国产系列", "type_id": "2"}, {"type_name": "欧美", "type_id": "3"}, {"type_name": "成人动漫", "type_id": "4"}, {"type_name": "日本有码", "type_id": "7"}, {"type_name": "无码中文字幕", "type_id": "8"}, {"type_name": "有码中文字幕", "type_id": "9"}, {"type_name": "日本无码", "type_id": "10"}, {"type_name": "国产视频", "type_id": "15"}, {"type_name": "欧美高清", "type_id": "21"}, {"type_name": "动漫剧情", "type_id": "22"}, {"type_name": "骑兵破解", "type_id": "26"}]

    def getName(self):
        return self.name

    def init(self, extend=""):
        pass

    def isVideoFormat(self, url):
        return bool(re.search(r"\.(m3u8|mp4)(\?|$)", url or "", re.I))

    def manualVideoCheck(self):
        return False

    def destroy(self):
        pass

    def _resolve(self):
        if self.host:
            return self.host
        for entry in ENTRY_URLS:
            try:
                rsp = requests.get(entry, headers=self.header, timeout=6, allow_redirects=False)
                loc = rsp.headers.get("Location") or rsp.headers.get("location")
                if loc and loc.startswith("http"):
                    self.host = loc.rstrip("/")
                    return self.host
                match = re.search(r'strU="(.*?)"', rsp.text)
                if match:
                    jump = match.group(1) + entry.rstrip("/") + "/&p=/"
                    rsp2 = requests.get(jump, headers=self.header, timeout=6, allow_redirects=False)
                    loc2 = rsp2.headers.get("Location") or rsp2.headers.get("location")
                    if loc2 and loc2.startswith("http"):
                        self.host = loc2.rstrip("/")
                        return self.host
            except Exception:
                continue
        self.host = "https://hsck.pw"
        return self.host

    def _get(self, url):
        headers = dict(self.header)
        headers["Referer"] = self._resolve() + "/"
        rsp = requests.get(url, headers=headers, timeout=10)
        rsp.encoding = "utf-8"
        return rsp

    def _full(self, url):
        if not url:
            return ""
        if url.startswith("http"):
            return url
        if url.startswith("//"):
            return "https:" + url
        return self._resolve() + (url if url.startswith("/") else "/" + url)

    def _parse_list(self, url):
        videos = []
        try:
            root = pq(self._get(url).text)
            seen = set()
            for item in root(".stui-vodlist li").items():
                anchor = item.find("a")
                href = anchor.attr("href") or ""
                if not (href.startswith("/v5/") or href.startswith("/vodplay/")) or href in seen:
                    continue
                seen.add(href)
                title = anchor.attr("title") or item.find("h4").text()
                if not title:
                    continue
                img = anchor.attr("data-original") or item.find(".lazyload").attr("data-original") or anchor.attr("src") or ""
                videos.append({"vod_id": href, "vod_name": title.strip(), "vod_pic": self._full(img), "vod_remarks": item.find(".pic-text").text().strip()})
        except Exception:
            pass
        return videos

    def homeContent(self, filter):
        result = {"class": self.classes, "filters": {}}
        try:
            result["list"] = self._parse_list(self._resolve() + "/")
        except Exception:
            result["list"] = []
        return result

    def homeVideoContent(self):
        return {"list": self._parse_list(self._resolve() + "/")}

    def categoryContent(self, tid, pg, filter, extend):
        videos = self._parse_list(self._resolve() + "/vodtype/" + str(tid) + "-" + str(pg) + ".html")
        return {"list": videos, "page": int(pg), "pagecount": 9999, "limit": 90, "total": 999999}

    def searchContent(self, key, quick, pg="1"):
        url = self._resolve() + "/vodsearch/-------------.html?wd=" + urllib.parse.quote(key)
        return {"list": self._parse_list(url), "page": pg}

    def detailContent(self, ids):
        vid = ids[0]
        url = self._full(vid)
        title = ""
        pic = ""
        try:
            root = pq(self._get(url).text)
            title = root(".stui-pannel__head .title").text() or root("title").text().split(" - ")[0]
            pic = root(".stui-vodlist__thumb").attr("data-original") or ""
        except Exception:
            pass
        title = title.replace("目录", "").replace("为你推荐", "").strip() or vid
        vod = {"vod_id": vid, "vod_name": title, "vod_pic": self._full(pic), "vod_content": title, "vod_play_from": "黄色仓库", "vod_play_url": "线路1$" + vid}
        return {"list": [vod]}

    def playerContent(self, flag, id, vipFlags):
        if id.startswith("http") and ".m3u8" in id:
            return {"parse": 0, "playUrl": "", "url": id, "header": self.header}
        url = self._full(id)
        for attempt in range(2):
            try:
                html = self._get(url).text
                match = re.search(r"AID='(\d+)', ASID='(\d+)', ANID='(\d+)', AK='([0-9a-f]+)'", html)
                if match:
                    headers = dict(self.header)
                    headers["Referer"] = url
                    headers["X-Requested-With"] = "XMLHttpRequest"
                    data = {"id": match.group(1), "sid": match.group(2), "nid": match.group(3), "tk": match.group(4), "g": 1, "x": 100, "y": 200, "dt": 6500, "sw": 390, "sh": 844, "tz": -480, "t": int(time.time() * 1000)}
                    rsp = requests.post(self._resolve() + "/static/count.php", data=data, headers=headers, timeout=10)
                    payload = rsp.json()
                    if payload.get("ok") and payload.get("u"):
                        play_url = base64.b64decode(payload["u"]).decode("utf-8", "ignore")
                        if play_url.startswith("http"):
                            return {"parse": 0, "playUrl": "", "url": play_url, "header": headers}
                urls = re.findall(r"https?://[^\s\"<>]+\.m3u8[^\s\"<>]*", html)
                if urls:
                    return {"parse": 0, "playUrl": "", "url": urls[0], "header": self.header}
                break
            except Exception:
                continue
        return {"parse": 1, "playUrl": "", "url": url, "header": self.header}

    def localProxy(self, param):
        return {}
