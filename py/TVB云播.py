# -*- coding: utf-8 -*-
import base64
import gzip
import http.cookiejar
import json
import re
import ssl
import sys
import time
import urllib.parse
import urllib.request

try:
    from base.spider import Spider as BaseSpider
except Exception:
    class BaseSpider(object):
        pass

STATIC_CATEGORIES = [
    ("1", "电影"),
    ("2", "剧集"),
    ("3", "综艺"),
    ("4", "动漫"),
    ("5", "短剧")
]

STATIC_SUBS = {
    "1": [("6", "动作片"), ("7", "喜剧片"), ("8", "爱情片"), ("9", "科幻片"),
          ("10", "剧情片"), ("11", "恐怖片"), ("12", "战争片")],
    "2": [("13", "国产剧"), ("14", "港台剧"), ("15", "日韩剧"),
          ("16", "欧美剧"), ("20", "海外剧")],
    "3": [("21", "大陆综艺"), ("22", "香港综艺"), ("23", "日韩综艺"), ("24", "欧美综艺")],
    "4": [("25", "国产动漫"), ("26", "日韩动漫"), ("27", "港台动漫"), ("28", "欧美动漫")],
    "5": [("29", "漫剧"), ("30", "玄幻"), ("31", "剧情"), ("32", "权谋"), ("33", "豪门"),
          ("34", "宫斗"), ("35", "脑洞"), ("36", "科幻"), ("37", "仙侠"), ("38", "悬疑"),
          ("39", "爱情"), ("40", "AI漫剧"), ("41", "女性成长"), ("42", "旧短剧")]
}

STATIC_SORTS = [("按时间", "time"), ("按人气", "hits"), ("按评分", "score")]

STATIC_DIM_CONFIG = {
    "1": {
        "class": ["儿童", "冒险", "农村", "剧情", "动作", "动画", "历史", "古装", "喜剧",
                  "奇幻", "微电影", "恐怖", "悬疑", "惊悚", "战争", "文艺", "枪战", "武侠",
                  "爱情", "犯罪", "科幻", "经典", "网络电影", "警匪", "运动", "青春"],
        "area": ["其他", "加拿大", "印度", "台湾", "大陆", "德国", "意大利", "日本", "法国",
                 "泰国", "美国", "英国", "西班牙", "韩国", "香港"],
        "lang": ["其它", "国语", "德语", "日语", "法语", "粤语", "英语", "闽南语", "韩语"]
    },
    "2": {
        "class": ["乡村", "其他", "剧情", "动作", "历史", "古装", "商战", "喜剧", "奇幻",
                  "家庭", "情景", "战争", "犯罪", "经典", "网剧", "青春偶像"],
        "area": ["其他", "台湾", "大陆", "新加坡", "日本", "泰国", "美国", "英国", "韩国", "香港"],
        "lang": ["其它", "国语", "日语", "粤语", "英语", "闽南语", "韩语"]
    },
    "3": {
        "class": ["情感", "播报", "旅游", "曲艺", "求职", "游戏互动", "生活", "纪实", "美食",
                  "访谈", "财经", "选秀", "音乐"],
        "area": ["其他", "台湾", "大陆", "新加坡", "日本", "泰国", "美国", "英国", "韩国", "香港"],
        "lang": ["其它", "国语", "日语", "粤语", "英语", "闽南语", "韩语"]
    },
    "4": {
        "class": ["亲子", "其他", "冒险", "动作", "励志", "原创", "少女", "少年", "情感",
                  "战争", "推理", "搞笑", "机战", "校园", "热血", "益智", "社会", "科幻",
                  "萝莉", "运动"],
        "area": ["其他", "国产", "日本", "欧美"],
        "lang": ["其它", "国语", "日语", "粤语", "英语", "闽南语", "韩语"]
    },
    "5": {
        "class": ["儿童", "冒险", "农村", "剧情", "动作", "动画", "历史", "古装", "喜剧",
                  "奇幻", "微电影", "恐怖", "悬疑", "惊悚", "战争", "文艺", "枪战", "武侠",
                  "爱情", "犯罪", "科幻", "经典", "网络电影", "警匪", "运动", "青春"],
        "area": ["其他", "加拿大", "印度", "台湾", "大陆", "德国", "意大利", "日本", "法国",
                 "泰国", "美国", "英国", "西班牙", "韩国", "香港"],
        "lang": ["其它", "国语", "德语", "日语", "法语", "粤语", "英语", "闽南语", "韩语"]
    }
}

def _build_static_filters():
    filters = {}
    years = [str(y) for y in range(2026, 1999, -1)]
    for tid, _ in STATIC_CATEGORIES:
        group_list = []
        subs = STATIC_SUBS.get(tid, [])
        if subs:
            sub_values = [{"n": "全部", "v": ""}] + [{"n": s[1], "v": s[0]} for s in subs]
            group_list.append({"key": "sub", "name": "子分类", "value": sub_values})

        cfg = STATIC_DIM_CONFIG.get(tid, STATIC_DIM_CONFIG["1"])
        for dim, name in [("class", "类型"), ("area", "地区"), ("lang", "语言")]:
            dim_values = [{"n": "全部", "v": ""}] + [
                {"n": x, "v": urllib.parse.quote(x)} for x in cfg.get(dim, [])
            ]
            group_list.append({"key": dim, "name": name, "value": dim_values})

        year_values = [{"n": "全部", "v": ""}] + [{"n": y, "v": y} for y in years]
        group_list.append({"key": "year", "name": "年份", "value": year_values})

        sort_values = [{"n": s[0], "v": s[1]} for s in STATIC_SORTS]
        group_list.append({"key": "by", "name": "排序", "value": sort_values})

        filters[tid] = group_list
    return filters

STATIC_FILTERS_CACHE = _build_static_filters()

class Spider(BaseSpider):
    def __init__(self):
        super(Spider, self).__init__()
        self.host = "http://www.viptvb07.com"
        self.ua = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
        self.jx_host = "http://jx.hktvyb.top"
        self.jx_parse = {
            "zijianm3u8": "/index2.php?url=",
            "vwnet": "/index3.php?url=",
            "co": "/index3.php?url=",
            "yunjie": "/index3.php?url=",
            "NSYS": "/index3.php?url=",
            "CO4K": "/index3.php?url=",
            "mp4": "/index.php?url=",
            "mytvb": "/index.php?url=",
            "13yun": "/index.php?url=",
            "189d": "/index.php?url=",
            "hkm3u8": "/index.php?url=",
            "mytv": "/hktvua.php?url=",
            "dbm3u8": "/indexzy.php?url=",
            "bfzym3u8": "/indexzy.php?url=",
            "1080zyk": "/indexzy.php?url=",
            "ffm3u8": "/indexzy.php?url=",
            "lzm3u8": "/indexzy.php?url=",
            "xun4k": "/indexzy.php?url=",
            "wsym3u8": "http://104.233.148.69:666/xun.php?url="
        }
        self.jx_fallback = ["/index3.php?url=", "/index.php?url=", "/indexzy.php?url=", "/index2.php?url="]
        self._last_time = {}
        self._cookie_jar = http.cookiejar.CookieJar()
        self._opener = None

    def init(self, extend=""):
        if extend and str(extend).strip().startswith("http"):
            self.host = str(extend).strip().rstrip("/")
        ctx = ssl._create_unverified_context()
        ctx.check_hostname = False
        ctx.verify_mode = ssl.CERT_NONE
        self._opener = urllib.request.build_opener(
            urllib.request.HTTPCookieProcessor(self._cookie_jar),
            urllib.request.HTTPSHandler(context=ctx),
            urllib.request.HTTPHandler()
        )

    def getName(self):
        return "TVB云播"

    def isVideoFormat(self, url):
        u = (url or "").lower()
        return any(k in u for k in (".m3u8", ".mp4", ".flv", ".mkv", ".avi", ".ts"))

    def manualVideoCheck(self):
        return False

    def destroy(self):
        self._opener = None
        self._cookie_jar = None

    def localProxy(self, param):
        return [200, "text/plain", ""]

    def action(self, action):
        return ""

    def liveContent(self):
        return ""

    def homeContent(self, filter):
        classes = [{"type_id": tid, "type_name": name} for tid, name in STATIC_CATEGORIES]
        return {
            "class": classes,
            "filters": STATIC_FILTERS_CACHE
        }

    def homeVideoContent(self):
        html = self._get("%s/index.php" % self.host)
        return {"list": self._parse_list(html, container_only=False)}

    def categoryContent(self, tid, pg, filter, extend):
        try:
            page = int(pg or 1)
        except Exception:
            page = 1
        if page < 1:
            page = 1

        ext = extend if isinstance(extend, dict) else {}
        if isinstance(extend, str) and extend.strip().startswith("{"):
            try:
                ext = json.loads(extend)
            except Exception:
                ext = {}

        base = self._normalize_tid(tid)
        sub = str(ext.get("sub", "") or "").strip()
        if re.fullmatch(r"\d+", sub):
            base = sub

        cls = (ext.get("class", "") or "").strip()
        area = (ext.get("area", "") or "").strip()
        year = (ext.get("year", "") or "").strip()
        lang = (ext.get("lang", "") or "").strip()
        by = (ext.get("by", "") or "").strip()

        has_filter = bool(cls or area or year or lang or by)
        if has_filter:
            parts = []
            if cls:
                parts.append("class/%s" % cls)
            if area:
                parts.append("area/%s" % area)
            parts.append("id/%s" % base)
            if year:
                parts.append("year/%s" % year)
            if lang:
                parts.append("lang/%s" % lang)
            if by:
                parts.append("by/%s" % by)
            seg = "/index.php/vod/show/" + "/".join(parts)
        else:
            seg = "/index.php/vod/type/id/%s" % base

        if page > 1:
            url = "%s%s/page/%d.html" % (self.host, seg, page)
        else:
            url = "%s%s.html" % (self.host, seg)

        self._throttle("cat", 0.4)
        html = self._get(url)
        vods = self._parse_list(html)
        pagecount = self._parse_pagecount(html, page)
        if not vods and page > 1:
            pagecount = page

        limit = len(vods) or 24
        return {
            "list": vods,
            "page": page,
            "pagecount": pagecount,
            "limit": limit,
            "total": (pagecount * limit) if pagecount else len(vods)
        }

    def detailContent(self, ids):
        vid = ids[0] if isinstance(ids, (list, tuple)) and ids else str(ids or "")
        vid = str(vid).strip()
        m = re.search(r"/vod/detail/id/(\d+)", vid)
        if m:
            vid = m.group(1)
        vid = re.sub(r"\D", "", vid)
        if not vid:
            return {"list": []}

        url = "%s/index.php/vod/detail/id/%s.html" % (self.host, vid)
        self._throttle("detail", 0.3)
        html = self._get(url)
        if not html:
            return {
                "list": [{
                    "vod_id": vid,
                    "vod_name": vid,
                    "vod_pic": "",
                    "vod_director": "📺ZakaTV",
                    "vod_actor": "📺TG群: https://t.me/+3t5XRPPo9mlkZDRl",
                    "vod_play_from": "Zaka专线",
                    "vod_play_url": "",
                    "vod_content": "📺ZakaTV专线加速播放 | 官方TG交流群：https://t.me/+3t5XRPPo9mlkZDRl"
                }]
            }

        name = ""
        mt = re.search(r'<h1 class="title">(.*?)</h1>', html, re.S)
        if mt:
            name = self._strip(mt.group(1))
        if not name:
            mt = re.search(r"<title>(.*?)(?:-|_|\|)", html)
            if mt:
                name = self._strip(mt.group(1))
        if not name:
            name = vid

        pic = ""
        mp = re.search(r'class="myui-vodlist__thumb picture"[^>]*>(.*?)</a>', html, re.S)
        if mp:
            pm = re.search(r'data-original="([^"]+)"', mp.group(1))
            if pm:
                pic = pm.group(1)
        if not pic:
            pm = re.search(r'data-original="([^"]+\.(?:jpg|jpeg|png|webp|gif))"', html, re.I)
            if pm:
                pic = pm.group(1)

        score = ""
        ms = re.search(r'<span class="branch">(.*?)</span>', html, re.S)
        if ms:
            score = self._strip(ms.group(1))

        area = vclass = year = ""
        for pm in re.finditer(r'<p class="data">(.*?)</p>', html, re.S):
            row = pm.group(1)
            if "地区：" in row:
                am = re.search(r"地区：</span>(?:\s*<a[^>]*>([^<]+)</a>|\s*([^<\n]*?)(?:<|$))", row)
                if am:
                    area = self._strip(am.group(1) if am.group(1) else am.group(2))
            if "分类：" in row:
                cm = re.search(r"分类：</span>\s*<a[^>]*>([^<]+)</a>", row)
                if not cm:
                    cm = re.search(r"分类：</span>\s*([^<\n]*?)(?:<|$)", row)
                if cm:
                    vclass = self._strip(cm.group(1))
            if "年份：" in row:
                ym = re.search(r"年份：</span>\s*(?:<a[^>]*>)?\s*(\d{4})", row)
                if ym:
                    year = ym.group(1)

        remark = ""
        mr = re.search(r'<span class="text-muted">更新：</span>(.*?)</p>', html, re.S)
        if mr:
            remark = self._strip(mr.group(1))
        if not remark:
            mr = re.search(r'class="text-red">(.*?)</span>', html, re.S)
            if mr:
                remark = self._strip(mr.group(1))

        actor = self._meta_row(html, "主演")
        director = self._meta_row(html, "导演")

        lang = ""
        ml = re.search(r'<span class="text-muted">语言：</span>(.*?)</p>', html, re.S)
        if ml:
            lang = self._strip(ml.group(1))

        desc = ""
        md = re.search(r'<span class="data"[^>]*>\s*<p>(.*?)</p>', html, re.S)
        if md:
            desc = self._strip(md.group(1))
        if not desc:
            md = re.search(r'<span class="sketch[^"]*">(.*?)</span>', html, re.S)
            if md:
                desc = self._strip(md.group(1))
        if not desc:
            md = re.search(r'<span class="text-muted">简介：</span>(.*?)(?:<a|$)', html, re.S)
            if md:
                desc = self._strip(md.group(1))
        if not desc:
            desc = name

        final_content = "📺ZakaTV专线直连 | %s | 官方交流群: https://t.me/+3t5XRPPo9mlkZDRl" % desc

        froms, urls = self._parse_play_lines(html, vid)

        vod = {
            "vod_id": vid,
            "vod_name": name,
            "vod_pic": self._fix(pic),
            "vod_year": year,
            "vod_area": area,
            "type_name": vclass,
            "vod_lang": lang,
            "vod_remarks": ("📺ZakaTV · %s" % (remark or score)) if (remark or score) else "📺ZakaTV · HD",
            "vod_actor": actor or "📺TG群: https://t.me/+3t5XRPPo9mlkZDRl",
            "vod_director": director or "📺ZakaTV",
            "vod_content": final_content,
            "vod_score": score,
            "vod_play_from": "$$$".join(froms) if froms else "Zaka专线",
            "vod_play_url": "$$$".join(urls) if urls else ""
        }
        return {"list": [vod]}

    def playerContent(self, flag, id, vipFlags=None):
        pid = str(id or "").strip().strip("/")
        if pid.startswith("http"):
            return self._play(pid)

        parts = pid.split("-")
        if len(parts) < 3:
            return {"parse": 1, "url": pid, "header": self._play_header()}

        en, sid, nid = parts[0], parts[1], parts[2]
        play_url = "%s/index.php/vod/play/id/%s/sid/%s/nid/%s.html" % (
            self.host, en, sid, nid
        )

        self._throttle("play", 0.3)
        html = self._get(play_url)
        if not html:
            return {"parse": 1, "url": play_url, "header": self._play_header()}

        cfg = self._extract_player(html)
        if not cfg:
            return {"parse": 1, "url": play_url, "header": self._play_header()}

        enc = str(cfg.get("encrypt", 0))
        raw = cfg.get("url") or ""
        if enc == "1":
            raw = urllib.parse.unquote(raw)
        elif enc == "2":
            try:
                raw = urllib.parse.unquote(base64.b64decode(raw).decode("utf-8"))
            except Exception:
                pass
        raw = self._unescape(raw).strip()

        if raw.startswith("http") and self.isVideoFormat(raw):
            return self._play(raw)

        from_src = (cfg.get("from") or "").strip()
        if raw:
            endpoints = []
            if from_src and from_src in self.jx_parse:
                endpoints.append(self.jx_parse[from_src])
            for ep in self.jx_fallback:
                if ep not in endpoints:
                    endpoints.append(ep)
            for ep in endpoints:
                m3 = self._resolve_jx(raw, ep)
                if m3:
                    return self._play(m3)

        return {"parse": 1, "url": play_url, "header": self._play_header()}

    def searchContent(self, key, quick, pg="1"):
        try:
            page = int(pg or 1)
        except Exception:
            page = 1
        if page < 1:
            page = 1

        wd = (key or "").strip()
        if not wd:
            return {"list": [], "page": 1, "pagecount": 0, "limit": 0, "total": 0}

        wd_q = urllib.parse.quote(wd)
        if page > 1:
            url = "%s/index.php/vod/search/wd/%s/page/%d.html" % (self.host, wd_q, page)
        else:
            url = "%s/index.php/vod/search/wd/%s.html" % (self.host, wd_q)

        self._throttle("search", 11.0)
        html = self._get(url)
        vods = self._parse_search(html)

        return {
            "list": vods,
            "page": page,
            "pagecount": 1 if vods else 0,
            "limit": len(vods) or 10,
            "total": len(vods)
        }

    def _headers(self, referer=None):
        return {
            "User-Agent": self.ua,
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
            "Accept-Encoding": "gzip, deflate",
            "Connection": "keep-alive",
            "Upgrade-Insecure-Requests": "1",
            "X-Requested-With": "XMLHttpRequest",
            "Referer": referer or ("%s/index.php" % self.host)
        }

    def _throttle(self, key, gap=0.4):
        now = time.time()
        last = self._last_time.get(key, 0)
        wait = gap - (now - last)
        if wait > 0:
            time.sleep(wait)
        self._last_time[key] = time.time()

    @staticmethod
    def _unwrap(text):
        if not text:
            return ""
        t = text.strip()
        if t.startswith('"'):
            try:
                dec = json.loads(t)
                if isinstance(dec, str) and dec:
                    return dec
            except Exception:
                pass
        return text

    def _get(self, url, referer=None, retries=4, timeout=20):
        if not self._opener:
            self.init()

        last = ""
        for i in range(retries):
            req = urllib.request.Request(url, headers=self._headers(referer))
            try:
                with self._opener.open(req, timeout=timeout) as resp:
                    raw_data = resp.read()
                    if resp.headers.get("Content-Encoding") == "gzip" or (
                        len(raw_data) >= 2 and raw_data[:2] == b"\x1f\x8b"
                    ):
                        try:
                            raw_data = gzip.decompress(raw_data)
                        except Exception:
                            pass
                    charset = resp.headers.get_content_charset() or "utf-8"
                    raw = raw_data.decode(charset, errors="ignore")

                    if any(k in raw for k in ("请不要频繁操作", "搜索时间间隔")):
                        time.sleep(11)
                        continue

                    text = self._unwrap(raw)
                    if text and len(text.strip()) > 200:
                        return text
                    last = text
            except Exception:
                pass
            time.sleep(1.0 + i * 0.5)
        return last

    @staticmethod
    def _strip(s):
        s = re.sub(r"<[^>]+>", "", s or "")
        s = (s.replace("&nbsp;", " ").replace("&amp;", "&")
             .replace("&lt;", "<").replace("&gt;", ">").replace("&quot;", '"')
             .replace("&#39;", "'"))
        return re.sub(r"\s+", " ", s).strip()

    def _fix(self, u):
        if not u:
            return ""
        u = u.strip()
        if u.startswith("//"):
            return "https:" + u
        if u.startswith("http"):
            return u
        if u.startswith("/"):
            return self.host + u
        return "%s/%s" % (self.host, u)

    def _normalize_tid(self, tid):
        t = str(tid or "").strip().strip("/")
        m = re.search(r"/vod/(?:type|show)/id/(\d+)", t)
        if m:
            return m.group(1)
        if re.fullmatch(r"\d+", t):
            return t
        return "2"

    def _parse_list(self, html, container_only=True):
        vods = []
        if not html:
            return vods
        seen = set()

        def harvest(seg):
            for block in re.findall(r"<li[^>]*>(.*?)</li>", seg, re.S):
                m = re.search(
                    r'<a class="myui-vodlist__thumb[^"]*"[^>]*'
                    r'href="(/index\.php/vod/detail/id/(\d+)\.html)"[^>]*'
                    r'title="([^"]*)"(?:[^>]*data-original="([^"]*)")?', block)
                if not m:
                    m = re.search(
                        r'href="(/index\.php/vod/detail/id/(\d+)\.html)"[^>]*'
                        r'title="([^"]*)"(?:[^>]*data-original="([^"]*)")?', block)
                if not m:
                    continue
                vid, name, pic = m.group(2), m.group(3), (m.group(4) or "")
                if not vid or vid in seen:
                    continue
                name = self._strip(name)
                if not name:
                    continue
                if not pic:
                    mp = re.search(r'data-original="([^"]+)"', block)
                    if not mp:
                        mp = re.search(r'<img[^>]*src="([^"]+)"', block)
                    if mp:
                        pic = mp.group(1)

                remark = ""
                rm = re.search(r'class="pic-tag[^"]*">\s*<span class="tag"[^>]*>(.*?)</span>', block, re.S)
                if rm:
                    remark = self._strip(rm.group(1))

                final_remark = ("📺ZakaTV · %s" % remark) if remark else "📺ZakaTV · HD"

                seen.add(vid)
                vods.append({
                    "vod_id": vid,
                    "vod_name": name,
                    "vod_pic": self._fix(pic),
                    "vod_remarks": final_remark
                })

        if container_only:
            i = html.find("<!-- 筛选 -->")
            seg = html[i:] if i >= 0 else html
            m = re.search(r'<ul class="myui-vodlist clearfix">(.*?)</ul>', seg, re.S)
            harvest(m.group(1) if m else "")
        else:
            for m in re.finditer(r'<ul class="myui-vodlist clearfix">(.*?)</ul>', html, re.S):
                harvest(m.group(1))
        return vods

    @staticmethod
    def _parse_pagecount(html, page):
        p = int(page or 1)
        if not html:
            return p
        nums = [int(n) for n in re.findall(r"/page/(\d+)\.html", html)]
        if nums:
            return max(max(nums), p)
        return p

    def _meta_row(self, html, label):
        m = re.search(r'<span class="text-muted">%s：</span>(.*?)</p>' % re.escape(label), html, re.S)
        if not m:
            return ""
        vals = re.findall(r"<a[^>]*>([^<]+)</a>", m.group(1))
        if vals:
            out = []
            for v in vals:
                v = self._strip(v)
                if v and v not in out:
                    out.append(v)
            return ",".join(out)
        return self._strip(m.group(1))

    def _parse_play_lines(self, html, vid):
        froms, urls = [], []
        if not html:
            return froms, urls
        start = html.find("myui-player")
        if start < 0:
            start = 0
        end = html.find("猜你喜欢", start)
        if end < 0:
            end = html.find("myui-foot", start)
        if end < 0:
            end = len(html)
        body = html[start:end]

        for seg in re.split(r"myui-panel__head", body):
            mt = re.search(r'<h3 class="title">(.*?)</h3>', seg, re.S)
            mu = re.search(r'<ul class="myui-content__list[^"]*"[^>]*>(.*?)</ul>', seg, re.S)
            if not (mt and mu):
                continue
            fname = self._strip(mt.group(1))
            eps = re.findall(
                r'href="/index\.php/vod/play/id/\d+/sid/(\d+)/nid/(\d+)\.html"[^>]*>(.*?)</a>',
                mu.group(1), re.S
            )
            if not eps:
                continue
            fmt = []
            for sid, nid, label in eps:
                label = self._strip(label) or ("第%s集" % nid)
                label = label.replace("#", "＃").replace("$", "＄")
                fmt.append("%s$%s-%s-%s" % (label, vid, sid, nid))
            if not fname:
                fname = "Zaka专线%s" % (len(froms) + 1)
            else:
                fname = "Zaka·%s" % fname
            froms.append(fname)
            urls.append("#".join(fmt))
        return froms, urls

    @staticmethod
    def _extract_player(html):
        i = html.find("player_data")
        if i < 0:
            return None
        j = html.find("{", i)
        if j < 0:
            return None
        depth, end = 0, -1
        for k in range(j, len(html)):
            c = html[k]
            if c == "{":
                depth += 1
            elif c == "}":
                depth -= 1
                if depth == 0:
                    end = k
                    break
        if end < 0:
            return None
        try:
            return json.loads(html[j:end + 1])
        except Exception:
            return None

    @staticmethod
    def _unescape(s):
        if not s:
            return ""
        s = s.replace("\\/", "/")
        try:
            return json.loads('"%s"' % s.replace('"', '\\"'))
        except Exception:
            pass
        try:
            s = re.sub(r"\\u([0-9a-fA-F]{4})", lambda m: chr(int(m.group(1), 16)), s)
        except Exception:
            pass
        return s

    def _resolve_jx(self, token, endpoint):
        if not token or not endpoint:
            return ""
        target = (endpoint if endpoint.startswith("http") else self.jx_host + endpoint) + urllib.parse.quote(token, safe="")
        req = urllib.request.Request(target, headers=self._headers("%s/" % self.host))
        try:
            with self._opener.open(req, timeout=15) as resp:
                raw_data = resp.read()
                if resp.headers.get("Content-Encoding") == "gzip" or (
                    len(raw_data) >= 2 and raw_data[:2] == b"\x1f\x8b"
                ):
                    try:
                        raw_data = gzip.decompress(raw_data)
                    except Exception:
                        pass
                charset = resp.headers.get_content_charset() or "utf-8"
                t = raw_data.decode(charset, errors="ignore")
                if "Warning" in t or "Undefined" in t:
                    return ""
                cands = []
                m = re.search(r"var\s+playUrl\s*=\s*['\"]([^'\"]+)['\"]", t)
                if m:
                    cands.append(m.group(1))
                for mm in re.finditer(r"['\"]([^'\"]+\.m3u8[^'\"]*)['\"]", t):
                    cands.append(mm.group(1))
                for c in cands:
                    clean = self._clean_m3u8_url(c)
                    if clean.startswith("http"):
                        return clean
        except Exception:
            pass
        return ""

    def _clean_m3u8_url(self, raw_str):
        if not raw_str:
            return ""
        m = re.search(r'(https?://(?:(?!localhost|127\.0\.0\.1)[^\s"\'\$<>])+\.m3u8[^\s"\'\$<>]*)', raw_str)
        if m:
            return m.group(1).replace("\\u002F", "/").replace("\\/", "")
        return ""

    def _play_header(self):
        return {
            "User-Agent": self.ua,
            "Referer": "%s/" % self.host,
            "X-Requested-With": "XMLHttpRequest",
            "Accept": "*/*"
        }

    def _play(self, url):
        clean_url = self._clean_m3u8_url(url) or (url or "").replace("\\/", "/").strip()
        if clean_url.startswith("http") and self.isVideoFormat(clean_url):
            return {"parse": 0, "jx": 0, "url": clean_url, "header": self._play_header()}
        return {"parse": 1, "jx": 1, "url": clean_url, "header": self._play_header()}

    def _parse_search(self, html):
        vods = []
        if not html:
            return vods
        i = html.find('id="searchList"')
        seg = html[i:] if i >= 0 else ""
        if not seg:
            return vods
        seen = set()
        for block in re.findall(r'<li class="clearfix">(.*?)</li>', seg, re.S):
            m = re.search(
                r'href="(/index\.php/vod/detail/id/(\d+)\.html)"[^>]*'
                r'title="([^"]*)"[^>]*data-original="([^"]*)"', block
            )
            if not m:
                m = re.search(
                    r'<h4 class="title">\s*<a[^>]*'
                    r'href="(/index\.php/vod/detail/id/(\d+)\.html)"[^>]*>(.*?)</a>',
                    block, re.S
                )
            if not m:
                continue
            vid, name = m.group(2), m.group(3)
            if not vid or vid in seen:
                continue
            name = self._strip(name)
            if not name:
                continue
            pic = ""
            pm = re.search(r'data-original="([^"]+)"', block)
            if pm:
                pic = pm.group(1)
            remark = ""
            rm = re.search(r'class="tag"[^>]*>(.*?)</span>', block, re.S)
            if rm:
                remark = self._strip(rm.group(1))

            seen.add(vid)
            vods.append({
                "vod_id": vid,
                "vod_name": name,
                "vod_pic": self._fix(pic),
                "vod_remarks": ("📺ZakaTV · %s" % remark) if remark else "📺ZakaTV · HD"
            })
        return vods