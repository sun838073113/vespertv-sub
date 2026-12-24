import base64
import json
import re
import sys
import time
from urllib.parse import quote, urljoin, urlparse
import requests
from pyquery import PyQuery as pq
sys.path.append('..')
try:
    from base.spider import Spider as BaseSpider
except Exception:
    class BaseSpider:
        pass

class Spider(BaseSpider):
    def __init__(self):
        self.host = "https://444.2jck.cc"
        self.headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/144.0.0.0 Safari/537.36", "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8", "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8", "Accept-Encoding": "gzip, deflate"}
        self.session = requests.Session()
        self.session.headers.update(self.headers)

    def init(self, extend='{}'):
        if extend:
            try:
                cfg = json.loads(extend)
                site = cfg.get("site") or cfg.get("base_url")
                if site:
                    self.host = str(site).rstrip("/")
                    return
            except Exception:
                pass
        try:
            resp = self.session.get("https://www.hsck.net/", timeout=6, allow_redirects=False)
            loc = resp.headers.get("Location") or ""
            if loc.startswith("http"):
                parsed = urlparse(loc)
                cand = "%s://%s" % (parsed.scheme, parsed.netloc)
                chk = self.session.get(cand + "/", timeout=8)
                if "黄色仓库" in chk.text or "stui-vodlist" in chk.text:
                    self.host = cand
        except Exception:
            pass

    def getName(self):
        return "黄色仓库"

    def _get(self, url, timeout=12):
        last = None
        for i in range(3):
            try:
                return self.session.get(url, timeout=timeout)
            except Exception as e:
                last = e
                time.sleep(0.6 * (i + 1))
        raise last

    def _abs(self, href):
        return urljoin(self.host + "/", href or "")

    def buildVods(self, its):
        vods = []
        seen = set()
        for item in its.items():
            a = item("h4 > a")
            href = a.attr("href") or ""
            if not re.match(r"^/v\d+/\d+-\d+-\d+\.html$", href):
                continue
            if href in seen:
                continue
            seen.add(href)
            pic = item("a").attr("data-original") or item("img").attr("data-original") or item("img").attr("src") or ""
            vods.append({"vod_id": href, "vod_name": a.text().strip(), "vod_pic": pic, "vod_remarks": item(".pic-text.text-right").text().strip()})
        return vods

    def homeContent(self, filter):
        resp = self._get(self.host + "/")
        doc = pq(resp.content)
        classes = []
        seen = set()
        for sel in ("ul.stui-header__menu.clearfix > li", "ul.stui-pannel__menu.clearfix > li"):
            for j in doc(sel).items():
                a = j("a")
                a.remove("span")
                href = a.attr("href") or ""
                match = re.search(r"/vodtype/(\d+)", href)
                if not match or match.group(1) in seen:
                    continue
                seen.add(match.group(1))
                name = re.sub(r"^\d+", "", a.text().strip())
                if name:
                    classes.append({"type_name": name, "type_id": match.group(1)})
        return {"class": classes, "list": self.buildVods(doc("ul.stui-vodlist.clearfix > li"))}

    def homeVideoContent(self):
        resp = self._get(self.host + "/")
        doc = pq(resp.content)
        return {"list": self.buildVods(doc("ul.stui-vodlist.clearfix > li"))}

    def categoryContent(self, tid, pg, filter, extend):
        resp = self._get("%s/vodtype/%s-%s.html" % (self.host, tid, pg))
        doc = pq(resp.content)
        vods = self.buildVods(doc("ul.stui-vodlist.clearfix > li"))
        return {"list": vods, "page": int(pg), "pagecount": int(pg) + 1 if vods else int(pg), "limit": 90, "total": 999999}

    def detailContent(self, ids):
        href = str(ids[0])
        url = self._abs(href)
        resp = self._get(url)
        doc = pq(resp.content)
        name = doc(".stui-pannel__head.clearfix > h3").eq(1).text().strip() or doc("title").text().strip()
        vod = {"vod_id": href, "vod_name": name, "vod_pic": "", "vod_content": doc(".stui-player__foot").text().strip() or name, "vod_play_from": "Hsck", "vod_play_url": "播放$%s" % href}
        return {"list": [vod]}

    def searchContent(self, key, quick, pg="1"):
        resp = self._get("%s/vodsearch/%s----------%s---.html" % (self.host, quote(str(key)), pg))
        doc = pq(resp.content)
        return {"list": self.buildVods(doc("ul.stui-vodlist.clearfix > li")), "page": int(pg)}

    def playerContent(self, flag, id, vipFlags):
        href = str(id)
        url = self._abs(href)
        if ".m3u8" in href:
            return {"parse": 0, "url": href, "header": {"User-Agent": self.headers["User-Agent"], "Referer": self.host + "/"}}
        try:
            resp = self._get(url)
            match = re.search(r"AID='(\d+)', ASID='(\d+)', ANID='(\d+)', AK='([0-9a-fA-F]+)'", resp.text)
            if match:
                data = {"id": match.group(1), "sid": match.group(2), "nid": match.group(3), "tk": match.group(4), "g": 1, "x": 120, "y": 240, "dt": 6500, "sw": 1920, "sh": 1080, "tz": -480, "t": int(time.time() * 1000)}
                headers = {"Referer": url, "X-Requested-With": "XMLHttpRequest", "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8"}
                r2 = None
                for i in range(3):
                    try:
                        r2 = self.session.post(self.host + "/static/count.php", data=data, headers=headers, timeout=12)
                        break
                    except Exception:
                        time.sleep(0.6 * (i + 1))
                if r2 is None:
                    raise RuntimeError("count.php unreachable")
                obj = r2.json()
                if obj.get("ok") and obj.get("u"):
                    play = base64.b64decode(obj["u"]).decode("utf-8", "ignore")
                    if play.startswith("http"):
                        return {"parse": 0 if ".m3u" in play or ".mp4" in play else 1, "url": play, "header": {"User-Agent": self.headers["User-Agent"], "Referer": self.host + "/"}}
        except Exception:
            pass
        return {"parse": 1, "url": url, "header": {"User-Agent": self.headers["User-Agent"], "Referer": self.host + "/"}}
