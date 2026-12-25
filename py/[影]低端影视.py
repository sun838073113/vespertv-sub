import sys
sys.path.append("..")
import re
import json
import html as html_mod
from urllib.parse import quote, urljoin
try:
    import requests
    import urllib3
    urllib3.disable_warnings()
except ImportError:
    requests = None
try:
    from base.spider import Spider as BaseSpider
except ImportError:
    class BaseSpider:
        def init(self, extend=""):
            self.extend = extend
        def getName(self):
            return ""
        def homeContent(self, filter):
            return {"class": [], "filters": {}}
        def homeVideoContent(self):
            return {"list": []}
        def categoryContent(self, tid, pg, filter, extend):
            return {"list": [], "page": 1, "pagecount": 1, "limit": 24, "total": 0}
        def detailContent(self, ids):
            return {"list": []}
        def playerContent(self, flag, id, vipFlags=None):
            return {"parse": 0, "playUrl": "", "url": "", "header": {}}
        def searchContent(self, key, quick, pg="1"):
            return {"list": [], "page": 1, "pagecount": 1, "limit": 24, "total": 0}
        def isVideoFormat(self, url):
            return False
        def manualVideoCheck(self):
            return False
        def localProxy(self, param):
            return [404, "text/plain", b""]
        def destroy(self):
            return ""

HOST = "https://ddys.one"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/132.0.0.0 Safari/537.36"
CLASSES = [("movie", "电影"), ("airing", "热映中"), ("western-drama", "欧美剧"), ("jp-drama", "日剧"), ("kr-drama", "韩剧"), ("cn-drama", "华语剧"), ("other", "其他剧集"), ("anime", "动画"), ("documentary", "纪录片"), ("variety", "综艺")]
PATHS = {"airing": "/category/airing/", "movie": "/category/movie/", "western-drama": "/category/drama/western-drama/", "jp-drama": "/category/drama/jp-drama/", "kr-drama": "/category/drama/kr-drama/", "cn-drama": "/category/drama/cn-drama/", "other": "/category/drama/other/", "anime": "/category/anime/", "documentary": "/category/documentary/", "variety": "/category/variety/"}
SUBS = {"movie": [("western-movie", "欧美电影"), ("asian-movie", "亚洲电影"), ("chinese-movie", "华语电影")], "anime": [("new-bangumi", "新番")]}

class Spider(BaseSpider):
    def getName(self):
        return "低端影视"
    def init(self, extend=""):
        self.extend = extend
    def _headers(self, referer=""):
        return {"User-Agent": UA, "Referer": referer or HOST + "/", "Accept-Encoding": "gzip, deflate", "Accept-Language": "zh-CN,zh;q=0.9"}
    def _get(self, url, referer=""):
        for _ in range(3):
            try:
                if requests is not None:
                    r = requests.get(url, headers=self._headers(referer), timeout=10, verify=False)
                    r.encoding = "utf-8"
                    text = r.text or ""
                else:
                    r = self.fetch(url, headers=self._headers(referer), timeout=10000)
                    text = r.text if hasattr(r, "text") else str(r)
                if text:
                    return text
            except Exception:
                pass
        return ""
    def _clean(self, text):
        return re.sub(r"\s+", " ", html_mod.unescape(re.sub(r"<[^>]+>", " ", text or ""))).strip()
    def _items(self, page):
        items = []
        seen = set()
        for m in re.finditer(r"data-href=\"/vod/(\d+)/\"(.*?)</article>", page or "", re.S):
            vid = m.group(1)
            block = m.group(2)
            title = re.search(r"post-box-title[^>]*>\s*<a[^>]*>(.*?)</a>", block, re.S)
            pic = re.search(r"background-image:\s*url\(([^)]+)\)", block)
            meta = re.search(r"post-box-meta[^>]*>(.*?)</span>", block, re.S)
            if not title or vid in seen:
                continue
            seen.add(vid)
            items.append({"vod_id": vid, "vod_name": self._clean(title.group(1)), "vod_pic": urljoin(HOST, pic.group(1).strip("\'\" ")) if pic else HOST + "/small/" + vid + ".jpg", "vod_remarks": self._clean(meta.group(1)) if meta else ""})
        return items
    def homeContent(self, filter):
        result = {"class": [{"type_id": k, "type_name": v} for k, v in CLASSES]}
        if filter:
            filters = {}
            for tid, _name in CLASSES:
                if SUBS.get(tid):
                    filters[tid] = [{"key": "sub", "name": "分类", "value": [{"n": "全部", "v": ""}] + [{"n": n, "v": s} for s, n in SUBS[tid]]}]
                else:
                    filters[tid] = []
            result["filters"] = filters
        result["list"] = self._items(self._get(HOST + "/category/airing/"))[:24]
        return result
    def homeVideoContent(self):
        return {"list": self._items(self._get(HOST + "/category/airing/"))[:24]}
    def categoryContent(self, tid, pg, filter, extend):
        page = int(pg) if str(pg).isdigit() else 1
        sub = extend.get("sub", "") if isinstance(extend, dict) else ""
        if sub == "western-movie":
            path = "/category/movie/western-movie/"
        elif sub == "asian-movie":
            path = "/category/movie/asian-movie/"
        elif sub == "chinese-movie":
            path = "/category/movie/chinese-movie/"
        elif sub == "new-bangumi":
            path = "/category/anime/new-bangumi/"
        else:
            path = PATHS.get(str(tid), "/category/movie/")
        url = HOST + path + ("" if page == 1 else "page/" + str(page) + "/")
        page_html = self._get(url)
        pages = [int(x) for x in re.findall(r"/page/(\d+)/", page_html or "")]
        return {"list": self._items(page_html), "page": page, "pagecount": max(pages) if pages else 999, "limit": 24, "total": 99999}
    def detailContent(self, ids):
        vid = str(ids[0]) if isinstance(ids, (list, tuple)) and ids else str(ids)
        m = re.search(r"(\d+)", vid)
        vid = m.group(1) if m else vid
        page = self._get(HOST + "/vod/" + vid + "/")
        if not page:
            return {"list": []}
        title = re.search(r"<h1[^>]*>(.*?)</h1>", page, re.S)
        pic = re.search(r"post-image.*?data-original=\"([^\"]+)\"", page, re.S) or re.search(r"post-image.*?<img[^>]+src=\"([^\"]+)\"", page, re.S)
        date = re.search(r"entry-date published\" datetime=\"([^\"]+)\"", page)
        year = re.search(r"(\d{4})", date.group(1)) if date else None
        eps = []
        for em in re.finditer(r"wp-playlist-item[^>]*ep_slug=\"([^\"]+)\"[^>]*>\s*<a[^>]*>(.*?)</a>", page, re.S):
            if em.group(1) == "other":
                continue
            name = self._clean(em.group(2)) or em.group(1)
            eps.append(name.replace("#", "-").replace("$", "|") + "$" + vid + "@" + em.group(1))
        if not eps:
            eps = ["正片$" + vid + "@ep1"]
        vod = {"vod_id": vid, "vod_name": self._clean(title.group(1)) if title else "", "vod_pic": urljoin(HOST, pic.group(1)) if pic else HOST + "/small/" + vid + ".jpg", "vod_remarks": "", "vod_year": year.group(1) if year else "", "vod_play_from": "低端影视", "vod_play_url": "#".join(eps)}
        return {"list": [vod]}
    def playerContent(self, flag, id, vipFlags=None):
        pid = str(id)
        if pid.startswith("http"):
            return {"parse": 0, "playUrl": "", "url": pid, "header": {"User-Agent": UA, "Referer": HOST + "/"}}
        vid, _, ep = pid.partition("@")
        ep = ep or "ep1"
        text = self._get(HOST + "/ddrk_plays/" + vid + "/" + ep, HOST + "/vod/" + vid + "/")
        try:
            plays = json.loads(text).get("video_plays", [])
        except Exception:
            plays = []
        for play in plays:
            url = play.get("play_data", "") if isinstance(play, dict) else ""
            if url.startswith("http"):
                return {"parse": 0, "playUrl": "", "url": url, "header": {"User-Agent": UA, "Referer": HOST + "/"}}
        return {"parse": 1, "playUrl": "", "url": HOST + "/vod/" + vid + "/", "header": {"User-Agent": UA, "Referer": HOST + "/"}}
    def searchContent(self, key, quick, pg="1"):
        page_no = int(pg) if str(pg).isdigit() else 1
        clean_key = re.sub(r"[(（].*?[)）]", "", str(key)).strip() or str(key)
        items = []
        for kw in [str(key), clean_key]:
            url = HOST + "/?s=" + quote(kw) + ("" if page_no == 1 else "&paged=" + str(page_no))
            items = self._items(self._get(url))
            if items:
                break
        return {"list": items, "page": page_no, "pagecount": 999, "limit": 24, "total": 99999}
    def isVideoFormat(self, url):
        return bool(re.search(r"\.(m3u8|mp4|flv)(\?|$)", str(url), re.I))
    def manualVideoCheck(self):
        return False
    def localProxy(self, param):
        return [404, "text/plain", b""]
    def destroy(self):
        return ""
