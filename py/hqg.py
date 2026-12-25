import re
import requests
from urllib.parse import quote
try:
    from base.spider import Spider
except ImportError:
    class Spider:
        pass
HOST = "https://hqg.ndmt3.life"
BASE = "/cn/home/web"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
CATEGORIES = {"20": "日韩", "21": "偷拍", "22": "无码", "23": "自拍", "24": "巨乳", "25": "华人", "26": "嫩模", "27": "剧情", "28": "动漫"}
class Spider(Spider):
    def init(self, extend=""):
        self.headers = {"User-Agent": UA, "Referer": HOST + "/", "Accept-Encoding": "gzip, deflate"}
        self._home_list = []
    def getName(self):
        return "hqg"
    def isVideoFormat(self, url):
        return bool(re.search(r"\.(?:m3u8|mp4)(?:\?|$)", str(url or ""), re.I))
    def manualVideoCheck(self):
        return False
    def _get(self, url):
        try:
            r = requests.get(url, headers=self.headers, timeout=10, verify=False)
            if r.status_code != 200:
                return ""
            r.encoding = "utf-8"
            return r.text
        except Exception:
            return ""
    def homeContent(self, filter=False):
        items = self._items(self._get(HOST + BASE + "/"))
        if not items:
            items = self._items(self._get(HOST + BASE + "/index.php/vod/type/id/20/page/1.html"))
        self._home_list = items
        return {"class": [{"type_id": k, "type_name": v} for k, v in CATEGORIES.items()], "list": items}
    def homeVideoContent(self):
        if self._home_list:
            return {"list": self._home_list}
        return {"list": self.homeContent(False).get("list", [])}
    def categoryContent(self, tid, pg=1, filter=False, extend=None):
        try:
            pn = max(int(str(pg)), 1)
        except Exception:
            pn = 1
        cat = str(tid) if str(tid) in CATEGORIES else "20"
        h = self._get(f"{HOST}{BASE}/index.php/vod/type/id/{cat}/page/{pn}.html")
        items = self._items(h)
        pcs = [int(x) for x in re.findall(r"/vod/type/id/" + cat + r"/page/(\d+)\.html", h)]
        pc = max(pcs) if pcs else pn
        return {"page": pn, "pagecount": pc, "limit": len(items), "total": pc * len(items) if items else 0, "list": items}
    def detailContent(self, ids=None):
        vid = ids[0] if isinstance(ids, (list, tuple)) and ids else str(ids or "")
        m = re.search(r"(\d+)", str(vid))
        if not m:
            return {"list": []}
        vid = m.group(1)
        h = self._get(f"{HOST}{BASE}/index.php/vod/play/id/{vid}/sid/1/nid/1.html")
        if not h:
            return {"list": []}
        d = {"vod_id": vid, "vod_name": "", "vod_pic": "", "vod_year": "", "vod_area": "", "vod_class": "", "vod_director": "", "vod_actor": "", "vod_content": "", "vod_remarks": "", "vod_play_from": "高清", "vod_play_url": ""}
        tn = re.search(r"<title>([^<]+)</title>", h)
        if tn:
            d["vod_name"] = re.sub(r"\s*第\d+集$", "", tn.group(1).split("-")[0].replace("在线播放", "").strip())
        play = self._play_url(h)
        if play:
            d["vod_play_url"] = "1$" + play
        im = re.search(r'<img[^>]+src="((?:https?:)?//[^"]+/upload/vod/[^"]+)"', h)
        if im:
            d["vod_pic"] = ("https:" + im.group(1)) if im.group(1).startswith("//") else im.group(1)
        return {"list": [d]}
    def searchContent(self, key, quick=False, pg="1"):
        h = self._get(f"{HOST}{BASE}/index.php/vod/search.html?wd={quote(str(key or ''))}")
        return {"list": self._items(h), "page": 1, "pagecount": 1, "limit": 20, "total": 0}
    def playerContent(self, flag, id, vipFlags=None):
        url = str(id or flag or "")
        if url.startswith("http"):
            return {"parse": 0, "url": url, "header": dict(self.headers)}
        m = re.search(r"(\d+)", url)
        if m:
            play = self._play_url(self._get(f"{HOST}{BASE}/index.php/vod/play/id/{m.group(1)}/sid/1/nid/1.html"))
            if play:
                return {"parse": 0, "url": play, "header": dict(self.headers)}
            return {"parse": 1, "url": f"{HOST}{BASE}/index.php/vod/play/id/{m.group(1)}/sid/1/nid/1.html", "header": dict(self.headers)}
        return {"parse": 0, "url": "", "header": dict(self.headers)}
    def localProxy(self, param=None):
        return None
    def _play_url(self, h):
        pm = re.search(r"player_(?:data|aaaa)\s*=\s*(\{[^;]+\})", h or "")
        if pm:
            pu = re.search(r'"url"\s*:\s*"([^"]+)"', pm.group(1))
            if pu:
                return pu.group(1).replace("\\/", "/")
        mu = re.search(r"https?://[^\s\"'<>]+\.m3u8[^\s\"'<>]*", h or "")
        return mu.group(0) if mu else ""
    def _items(self, html):
        items, seen = [], set()
        for m in re.finditer(r'<a[^>]+href="[^"]*/vod/(?:play|detail)/id/(\d+)[^"]*"[^>]*>([\s\S]*?)</a>', html or ""):
            vid, seg = m.group(1), m.group(2)
            if vid in seen:
                continue
            name = re.search(r'class="title"[^>]*>([^<]+)</p>', seg) or re.search(r'alt="([^"]+)"', seg) or re.search(r'title="([^"]+)"', m.group(0))
            img = re.search(r'<img[^>]+(?:data-src|data-original|src)="((?:https?:)?//[^"]+)"', seg)
            cnt = re.search(r'class="one"[^>]*>([^<]+)</p>', seg)
            tag = re.search(r'class="three"[^>]*>([^<]+)</p>', seg)
            rm = (cnt.group(1).strip() if cnt else "") + ("·" + tag.group(1).strip() if tag else "")
            pic = img.group(1) if img else ""
            if pic.startswith("//"):
                pic = "https:" + pic
            seen.add(vid)
            items.append({"vod_id": vid, "vod_name": (name.group(1).strip() if name else "")[:50], "vod_pic": pic, "vod_remarks": rm[:20]})
        return items
