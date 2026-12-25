import sys
sys.path.append("..")
import re
import json
import html as html_mod
from urllib.parse import quote, unquote, urljoin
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

HOST = "https://m.slwgb.com"
UA = "Mozilla/5.0 (Linux; Android 13; Pixel 7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Mobile Safari/537.36"
CLASSES = [("dianying", "电影"), ("dianshiju", "电视剧"), ("zongyi", "综艺"), ("dongman", "动漫"), ("xiaoshipin", "短剧大全")]
SUBS = {
    "dianying": [("dongzuopian", "动作片"), ("xijupian", "喜剧片"), ("aiqingpian", "爱情片"), ("kehuanpian", "科幻片"), ("kongbupian", "恐怖片"), ("juqingpian", "剧情片"), ("fanzuipian", "纪录片"), ("zhanzhengpian", "犯罪片")],
    "dianshiju": [("guochanju", "国产剧"), ("gangju", "港剧"), ("taiwanju", "台湾剧"), ("hanju", "韩剧"), ("riju", "日剧"), ("taiju", "泰剧"), ("oumeiju", "欧美剧"), ("haiwaiju", "海外剧")],
    "zongyi": [("daluzongyi", "大陆综艺"), ("rihanzongyi", "日韩综艺"), ("gangtaizongyi", "港台综艺"), ("oumeizongyi", "欧美综艺")],
    "dongman": [("guochandongman", "国产动漫"), ("ribendongman", "日本动漫"), ("oumeidongman", "欧美动漫"), ("haiwaidongman", "海外动漫")],
    "xiaoshipin": [],
}

class Spider(BaseSpider):
    def getName(self):
        return "仙腾影院"
    def init(self, extend=""):
        self.extend = extend
    def _headers(self):
        return {"User-Agent": UA, "Referer": HOST + "/", "Accept-Encoding": "gzip, deflate", "Accept-Language": "zh-CN,zh;q=0.9"}
    def _get(self, url):
        for _ in range(4):
            try:
                if requests is not None:
                    r = requests.get(url, headers=self._headers(), timeout=10, verify=False)
                    r.encoding = "utf-8"
                    text = r.text or ""
                else:
                    r = self.fetch(url, headers=self._headers(), timeout=10000)
                    text = r.text if hasattr(r, "text") else str(r)
                if len(text) > 1000 and "redis" not in text[:100]:
                    return text
            except Exception:
                pass
        return ""
    def _clean(self, text):
        return re.sub(r"\s+", " ", html_mod.unescape(re.sub(r"<[^>]+>", " ", text or ""))).strip()
    def _items(self, page):
        items = []
        seen = set()
        for m in re.finditer(r"<li class=\"a49-card\">(.*?)</li>", page or "", re.S):
            block = m.group(1)
            link = re.search(r"href=\"/[a-z]+/(\d+)\.html\"", block)
            title = re.search(r"<h3>\s*<a[^>]*>(.*?)</a>", block, re.S)
            pic = re.search(r"<img[^>]+src=\"([^\"]+)\"", block)
            remark = re.search(r"a49-remark[^>]*>([^<]*)<", block)
            if not link or not title:
                continue
            vid = link.group(1)
            if vid in seen:
                continue
            seen.add(vid)
            items.append({"vod_id": vid, "vod_name": self._clean(title.group(1)), "vod_pic": urljoin(HOST, pic.group(1)) if pic else "", "vod_remarks": self._clean(remark.group(1)) if remark else ""})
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
        result["list"] = self._items(self._get(HOST + "/type/dianying.html"))[:24]
        return result
    def homeVideoContent(self):
        return {"list": self._items(self._get(HOST + "/type/dianying.html"))[:24]}
    def categoryContent(self, tid, pg, filter, extend):
        page = int(pg) if str(pg).isdigit() else 1
        sub = ""
        if isinstance(extend, dict):
            sub = extend.get("sub", "") or ""
        slug = sub or str(tid)
        url = HOST + "/type/" + slug + (".html" if page == 1 else "-" + str(page) + ".html")
        items = self._items(self._get(url))
        return {"list": items, "page": page, "pagecount": 999, "limit": 24, "total": 99999}
    def detailContent(self, ids):
        vid = str(ids[0]) if isinstance(ids, (list, tuple)) and ids else str(ids)
        vid = re.search(r"(\d+)", vid).group(1) if re.search(r"(\d+)", vid) else vid
        page = self._get(HOST + "/pian/" + vid + ".html")
        if not page:
            return {"list": []}
        title = re.search(r"<h1[^>]*>(.*?)</h1>", page, re.S)
        pic = re.search(r"a49-detail[^>]*>.*?<img[^>]+src=\"([^\"]+)\"", page, re.S) or re.search(r"<img[^>]+src=\"([^\"]+\.(?:jpg|png|webp)[^\"]*)\"", page)
        remark = re.search(r"a49-tag[^>]*>([^<]*)<", page)
        meta = re.search(r"</h1>\s*<p>([^<]*)</p>", page)
        meta_text = self._clean(meta.group(1)) if meta else ""
        parts = [p.strip() for p in meta_text.split("/") if p.strip()]
        credits = {}
        for m in re.finditer(r"<dt>([^<]+)</dt>\s*<dd>(.*?)</dd>", page, re.S):
            credits[self._clean(m.group(1))] = self._clean(m.group(2))
        synopsis = re.search(r"a49-synopsis.*?<div>(.*?)</div>", page, re.S)
        lines = {}
        for m in re.finditer(r"href=\"/pianduo/(\d+)-(\d+)-(\d+)\.html\"[^>]*>(.*?)</a>", page, re.S):
            if m.group(1) != vid:
                continue
            name = self._clean(m.group(4)) or ("第" + m.group(3) + "集")
            ep = name.replace("#", "-").replace("$", "|") + "$" + vid + "-" + m.group(2) + "-" + m.group(3)
            lines.setdefault(m.group(2), [])
            if ep not in lines[m.group(2)]:
                lines[m.group(2)].append(ep)
        play_from = []
        play_url = []
        for sid in sorted(lines, key=lambda x: int(x)):
            play_from.append("线路" + sid)
            play_url.append("#".join(lines[sid]))
        vod = {"vod_id": vid, "vod_name": self._clean(title.group(1)) if title else "", "vod_pic": urljoin(HOST, pic.group(1)) if pic else "", "vod_remarks": self._clean(remark.group(1)) if remark else "", "vod_year": parts[0] if parts else "", "vod_area": "/".join(parts[1:]) if len(parts) > 1 else "", "vod_director": credits.get("导演", ""), "vod_actor": credits.get("主演", ""), "vod_content": self._clean(synopsis.group(1)) if synopsis else "", "vod_play_from": "$$$".join(play_from), "vod_play_url": "$$$".join(play_url)}
        return {"list": [vod]}
    def playerContent(self, flag, id, vipFlags=None):
        pid = str(id)
        if pid.startswith("http"):
            return {"parse": 0, "playUrl": "", "url": pid, "header": {"User-Agent": UA, "Referer": HOST + "/"}}
        page = self._get(HOST + "/pianduo/" + pid + ".html")
        url = ""
        m = re.search(r"player_aaaa\s*=\s*(\{.*?\})\s*</script>", page or "", re.S)
        if m:
            try:
                data = json.loads(m.group(1))
                url = data.get("url", "") or ""
                if data.get("encrypt") == 1:
                    url = unquote(url)
            except Exception:
                url = ""
        if not url:
            m2 = re.search(r"https?://[^\s\"\'<>]+\.m3u8[^\s\"\'<>]*", (page or "").replace("\\/", "/"))
            url = m2.group(0) if m2 else ""
        if url.startswith("http"):
            return {"parse": 0, "playUrl": "", "url": url, "header": {"User-Agent": UA, "Referer": HOST + "/"}}
        return {"parse": 1, "playUrl": "", "url": HOST + "/pianduo/" + pid + ".html", "header": {"User-Agent": UA, "Referer": HOST + "/"}}
    def searchContent(self, key, quick, pg="1"):
        page_no = int(pg) if str(pg).isdigit() else 1
        url = HOST + "/search/-------------.html?wd=" + quote(str(key))
        page = self._get(url)
        items = []
        seen = set()
        for m in re.finditer(r"<li class=\"a49-result\">(.*?)</li>", page or "", re.S):
            block = m.group(1)
            link = re.search(r"href=\"/[a-z]+/(\d+)\.html\"", block)
            title = re.search(r"<h2>\s*<a[^>]*>(.*?)</a>", block, re.S)
            pic = re.search(r"<img[^>]+src=\"([^\"]+)\"", block)
            remark = re.search(r"a49-tag[^>]*>([^<]*)<", block)
            if not link or not title or link.group(1) in seen:
                continue
            seen.add(link.group(1))
            items.append({"vod_id": link.group(1), "vod_name": self._clean(title.group(1)), "vod_pic": urljoin(HOST, pic.group(1)) if pic else "", "vod_remarks": self._clean(remark.group(1)) if remark else ""})
        if not items:
            items = self._items(page)
        return {"list": items, "page": page_no, "pagecount": 1, "limit": 24, "total": len(items)}
    def isVideoFormat(self, url):
        return bool(re.search(r"\.(m3u8|mp4|flv)(\?|$)", str(url), re.I))
    def manualVideoCheck(self):
        return False
    def localProxy(self, param):
        return [404, "text/plain", b""]
    def destroy(self):
        return ""
