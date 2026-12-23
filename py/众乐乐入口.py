# -*- coding: utf-8 -*-
# 众乐乐入口 / 免费短视频分享大全 四壳 Spider
# 站点: https://wnn-wpsn-96n.hwayaway26s113.cc/hwyayl/
# 路径: /vodtype/{id}/  /vodtype/{id}-{page}/  /voddetail/{id}/  /vodplay/{id}-{sid}-{nid}/
# player_aaaa encrypt=0
# 仅供个人学习研究

import base64
import json
import re
import time
from html import unescape
from urllib.parse import quote, unquote, urljoin

try:
    from base.spider import Spider as BaseSpider
except Exception:
    class BaseSpider(object):
        def getName(self):
            return ""

        def init(self, extend=""):
            pass


HOSTS = [
    "https://wnn-wpsn-96n.hwayaway26s113.cc",
]
UA = (
    "Mozilla/5.0 (Linux; Android 13; Mobile) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/131.0.0.0 Mobile Safari/537.36"
)
MINOR_KW = (
    "幼女", "幼幼", "萝莉", "蘿莉", "正太", "underage", "loli", "shota",
    "小学生", "初中生", "儿童", "幼童", "炼铜", "練銅", "少女萝莉",
)
MINOR_TYPE = {"73"}  # 少女萝莉

FALLBACK_TYPES = [
    ("56", "AI短剧"),
    ("49", "国产情色"),
    ("50", "日本无码"),
    ("51", "日本有码"),
    ("52", "中文字幕"),
    ("53", "欧美极品"),
    ("54", "动漫精品"),
    ("65", "国产主播"),
    ("61", "熟女人妻"),
    ("57", "自拍偷拍"),
    ("67", "网曝吃瓜"),
    ("66", "探花约炮"),
    ("71", "网红黑料"),
    ("72", "传媒剧情"),
]


class Spider(BaseSpider):
    def __init__(self):
        self.host = HOSTS[0]
        self.timeout = 18
        self.headers = {
            "User-Agent": UA,
            "Accept": "text/html,application/xhtml+xml,application/json;q=0.9,*/*;q=0.8",
            "Accept-Language": "zh-CN,zh;q=0.9",
            "Referer": self.host + "/hwyayl/",
        }

    def getName(self, *args):
        return "众乐乐入口"

    def getDependence(self, *args):
        return []

    def init(self, extend="", *args):
        if isinstance(extend, str) and extend.strip().startswith("http"):
            u = extend.strip().rstrip("/")
            self.host = u.split("/hwyayl")[0].rstrip("/")
        elif isinstance(extend, dict) and extend.get("host"):
            self.host = str(extend["host"]).rstrip("/")
        self.headers["Referer"] = self.host + "/hwyayl/"

    def homeContent(self, filter=False, *args):
        classes = []
        try:
            html = self._get("/hwyayl/")
            seen = set()
            for m in re.finditer(r'href="/vodtype/(\d+)/"[^>]*>([^<]+)</a>', html):
                tid, name = m.group(1), unescape(m.group(2)).strip()
                if (
                    not name
                    or name == "更多"
                    or tid in seen
                    or tid in MINOR_TYPE
                    or self._is_minor(name)
                ):
                    continue
                seen.add(tid)
                classes.append({"type_id": tid, "type_name": name})
        except Exception:
            pass
        if not classes:
            classes = [
                {"type_id": t, "type_name": n}
                for t, n in FALLBACK_TYPES
                if t not in MINOR_TYPE
            ]
        return {"class": classes, "filters": {}}

    def homeVideoContent(self, *args):
        try:
            html = self._get("/hwyayl/")
            return {"list": self._filter_list(self._parse_list(html))[:36]}
        except Exception:
            return {"list": []}

    def categoryContent(self, tid, pg, filter, extend, *args):
        tid = str(tid or "")
        pg = str(pg or "1")
        if tid in MINOR_TYPE:
            return self._empty(pg)
        if pg in ("1", "0", ""):
            path = "/vodtype/%s/" % tid
        else:
            path = "/vodtype/%s-%s/" % (tid, pg)
        try:
            html = self._get(path)
            videos = self._filter_list(self._parse_list(html))
            pagecount = self._pagecount(html, tid)
            return {
                "list": videos,
                "page": int(pg) if pg.isdigit() else 1,
                "pagecount": pagecount,
                "limit": 24,
                "total": pagecount * 24,
            }
        except Exception:
            return self._empty(pg)

    def detailContent(self, ids, *args):
        vid = ids[0] if isinstance(ids, list) and ids else str(ids or "")
        vid = re.sub(r"\D", "", str(vid))
        if not vid:
            return {"list": []}
        try:
            html = self._get("/voddetail/%s/" % vid)
        except Exception:
            return {"list": []}

        title = ""
        m = re.search(r"<h1[^>]*>([^<]+)</h1>", html)
        if m:
            title = unescape(re.sub(r"\s+", " ", m.group(1))).strip()
        if not title:
            m = re.search(r"<title>([^<]+)</title>", html)
            if m:
                t = unescape(m.group(1))
                title = t.split("_")[0].split("-")[0].strip()
        if not title:
            title = "视频%s" % vid
        if self._is_minor(title):
            return {"list": []}

        pic = ""
        m = re.search(
            r'(?:data-original|data-src|src)="(https?://[^"]+\.(?:jpg|jpeg|png|webp)[^"]*)"',
            html,
            re.I,
        )
        if m and "static" not in m.group(1) and "template" not in m.group(1):
            pic = m.group(1)

        from collections import OrderedDict

        lines = OrderedDict()
        for m in re.finditer(
            r'href="(/vodplay/%s-(\d+)-(\d+)/)"[^>]*>([^<]*)</a>' % vid, html
        ):
            path, sid, nid, name = (
                m.group(1),
                m.group(2),
                m.group(3),
                unescape(m.group(4) or "").strip(),
            )
            if not name or name in ("播放", "播放影片", "在线播放"):
                name = "第%s集" % nid if nid != "1" else "正片"
            lines.setdefault(sid, []).append("%s$%s" % (name, path))
        if not lines:
            lines["1"] = ["正片$/vodplay/%s-1-1/" % vid]

        play_from = "$$$".join(["线路%s" % s for s in lines.keys()])
        play_url = "$$$".join(["#".join(v) for v in lines.values()])

        return {
            "list": [
                {
                    "vod_id": vid,
                    "vod_name": title,
                    "vod_pic": pic,
                    "type_name": "",
                    "vod_remarks": "",
                    "vod_content": title,
                    "vod_play_from": play_from,
                    "vod_play_url": play_url,
                }
            ]
        }

    def searchContent(self, key, quick, pg="1", *args):
        if not key or self._is_minor(str(key)):
            return {"list": [], "page": 1, "pagecount": 1, "limit": 20, "total": 0}
        pg = str(pg or "1")
        # MacCMS 常见搜索
        if pg in ("1", "0", ""):
            path = "/vodsearch/-------------.html?wd=%s" % quote(str(key))
        else:
            path = "/vodsearch/%s----------%s---.html?wd=%s" % (
                quote(str(key)),
                pg,
                quote(str(key)),
            )
        try:
            html = self._get(path)
            videos = self._filter_list(self._parse_list(html))
            if not videos:
                path2 = "/index.php/vod/search.html?wd=%s" % quote(str(key))
                html = self._get(path2)
                videos = self._filter_list(self._parse_list(html))
            return {
                "list": videos,
                "page": int(pg) if pg.isdigit() else 1,
                "pagecount": 1,
                "limit": 20,
                "total": len(videos),
            }
        except Exception:
            return {"list": [], "page": 1, "pagecount": 1, "limit": 20, "total": 0}

    def playerContent(self, flag, id, vipFlags, *args):
        url = str(id or "")
        headers = {
            "User-Agent": UA,
            "Referer": self.host + "/",
            "Origin": self.host,
            "Accept": "*/*",
        }
        if url.startswith("http") and (".m3u8" in url or ".mp4" in url):
            play = url
        else:
            play = self._resolve_play(url)
        if play and ".m3u8" in play:
            try:
                p = self.getProxyUrl(True) or self.getProxyUrl() or ""
            except Exception:
                p = ""
            if p:
                play = p + "&do=zll_m3u8&url=" + quote(play, safe="")
        return {"parse": 0, "jx": 0, "url": play or "", "header": headers}

    def isVideoFormat(self, url, *args):
        if not url:
            return False
        u = url.lower()
        return any(x in u for x in (".m3u8", ".mp4", ".flv"))

    def manualVideoCheck(self, *args):
        return False

    def localProxy(self, param, *args):
        try:
            if not isinstance(param, dict):
                return [400, "text/plain", b"bad param"]
            url = param.get("url") or ""
            if isinstance(url, bytes):
                url = url.decode("utf-8", "ignore")
            url = unquote(str(url))
            import urllib.request
            import ssl

            ctx = ssl._create_unverified_context()
            req = urllib.request.Request(
                url,
                headers={
                    "User-Agent": UA,
                    "Referer": self.host + "/",
                    "Origin": self.host,
                },
            )
            r = urllib.request.urlopen(req, context=ctx, timeout=15)
            text = r.read().decode("utf-8", "ignore")
            text = self._clean_m3u8(text, url)
            return [200, "application/vnd.apple.mpegurl", text.encode("utf-8")]
        except Exception as e:
            return [500, "text/plain", str(e).encode()]

    def destroy(self, *args):
        return None

    # ---------- internal ----------
    @staticmethod
    def _is_minor(text):
        t = (text or "").lower()
        return any(k.lower() in t for k in MINOR_KW)

    def _filter_list(self, items):
        return [x for x in items if not self._is_minor(x.get("vod_name") or "")]

    def _empty(self, pg):
        return {
            "list": [],
            "page": int(pg) if str(pg).isdigit() else 1,
            "pagecount": 1,
            "limit": 24,
            "total": 0,
        }

    def _get(self, path, retry=3):
        import urllib.request
        import ssl

        ctx = ssl._create_unverified_context()
        last = None
        for i in range(retry):
            try:
                url = path if str(path).startswith("http") else (self.host + path)
                req = urllib.request.Request(url, headers=self.headers)
                r = urllib.request.urlopen(req, context=ctx, timeout=self.timeout)
                return r.read().decode("utf-8", "ignore")
            except Exception as e:
                last = e
                time.sleep(0.35 * (i + 1))
                try:
                    idx = HOSTS.index(self.host)
                except ValueError:
                    idx = 0
                self.host = HOSTS[(idx + 1) % len(HOSTS)]
                self.headers["Referer"] = self.host + "/hwyayl/"
        raise RuntimeError(str(last))

    def _pagecount(self, html, tid):
        nums = [
            int(x)
            for x in re.findall(
                r"/vodtype/%s-(\d+)/" % re.escape(str(tid)), html or ""
            )
        ]
        return max(nums) if nums else 1

    def _parse_list(self, html):
        items = []
        seen = set()
        html = html or ""
        for m in re.finditer(r'href="(/voddetail/(\d+)/)"', html):
            path, vid = m.group(1), m.group(2)
            if vid in seen:
                continue
            window = html[max(0, m.start() - 80) : m.end() + 900]
            title = ""
            tm = re.search(r'(?:title|alt)="([^"]{2,500})"', window)
            if tm:
                title = unescape(tm.group(1)).strip()
            if not title:
                tm = re.search(r">([^<>]{4,80})</a>", window)
                if tm:
                    title = unescape(tm.group(1)).strip()
            if not title or title in ("更多",):
                title = "视频%s" % vid
            pic = ""
            pm = re.search(
                r'(?:data-original|data-src|src)="(https?://[^"]+\.(?:jpg|jpeg|png|webp)[^"]*)"',
                window,
                re.I,
            )
            if pm and "static" not in pm.group(1) and "template" not in pm.group(1):
                pic = pm.group(1)
            seen.add(vid)
            items.append(
                {
                    "vod_id": vid,
                    "vod_name": title,
                    "vod_pic": pic,
                    "vod_remarks": "",
                }
            )
        return items

    def _resolve_play(self, path):
        path = str(path or "")
        if not path:
            return ""
        if path.startswith("http") and (".m3u8" in path or ".mp4" in path):
            return path
        if path.isdigit():
            path = "/vodplay/%s-1-1/" % path
        if not path.startswith("http") and not path.startswith("/"):
            path = "/" + path
        try:
            html = self._get(path)
        except Exception:
            return ""
        m = re.search(r"player_aaaa\s*=\s*(\{.*?\})\s*[;<]", html, re.S)
        if not m:
            m = re.search(r"player_aaaa\s*=\s*(\{.*?\})\s*</script>", html, re.S)
        if m:
            try:
                j = json.loads(m.group(1))
            except Exception:
                j = {}
            url = str(j.get("url") or "")
            enc = j.get("encrypt", 0)
            try:
                enc = int(enc)
            except Exception:
                enc = 0
            if enc == 1:
                url = unquote(url)
            elif enc == 2:
                try:
                    url = base64.b64decode(url).decode("utf-8", "ignore")
                except Exception:
                    pass
            if url:
                return url
        m = re.search(r'(https?://[^"\'\s]+\.m3u8[^"\'\s]*)', html)
        return m.group(1) if m else ""

    def _clean_m3u8(self, text, base_url):
        lines = (text or "").splitlines()
        out = []
        skip_next = False
        base = base_url.rsplit("/", 1)[0] + "/"
        for line in lines:
            s = line.strip()
            if skip_next:
                skip_next = False
                if not s.startswith("#"):
                    continue
            low = s.lower()
            if s.startswith("#") and any(
                k in low for k in ("preroll", "ggtrack", "banner-ad")
            ):
                skip_next = True
                continue
            if s and not s.startswith("#"):
                if "://" not in s:
                    s = urljoin(base, s)
                if re.search(r"/ad[s]?/", s, re.I):
                    continue
            out.append(s)
        return "\n".join(out) + "\n"


if __name__ == "__main__":
    sp = Spider()
    sp.init("")
    print("name", sp.getName())
    h = sp.homeContent()
    print(
        "class",
        len(h.get("class") or []),
        [c["type_name"] for c in (h.get("class") or [])[:10]],
    )
    hv = sp.homeVideoContent()
    print("home", len(hv.get("list") or []), (hv.get("list") or [{}])[0])
    c = sp.categoryContent("49", "1", False, {})
    print(
        "cat49",
        len(c.get("list") or []),
        "pc",
        c.get("pagecount"),
        (c.get("list") or [{}])[0].get("vod_name", "")[:40],
    )
    if hv.get("list"):
        vid = hv["list"][0]["vod_id"]
        d = sp.detailContent([vid])
        item = (d.get("list") or [{}])[0]
        print("detail", item.get("vod_name", "")[:40])
        first = (item.get("vod_play_url") or "").split("$$$")[0].split("#")[0]
        play_path = first.split("$")[-1] if first else ""
        p = sp.playerContent("", play_path, [])
        print("player", (p.get("url") or "")[:100])
