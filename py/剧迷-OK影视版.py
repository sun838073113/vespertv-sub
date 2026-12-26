import asyncio
import base64
import hashlib
import html as _html
import json
import re
import sys
import urllib.parse
from base.spider import Spider

                                                   
_spider = None
_HANDLERS = {}

def bind(spider):
    global _spider
    _spider = spider

def run(handlers):
    _HANDLERS.clear()
    if handlers:
        _HANDLERS.update(handlers)

def _require():
    if _spider is None:
        raise RuntimeError("spider_runner 未绑定 Spider（适配器 init 未执行）")
    return _spider

class OmniBox:

    @staticmethod
    async def request(url, options=None):
        spider = _require()
        return await spider._omnibox_request(url, options or {})

    @staticmethod
    async def log(level, msg):
        if _spider is not None:
            try:
                _spider._omnibox_log(level, msg)
            except Exception:
                pass

    @staticmethod
    async def sniffVideo(url, headers=None):
        return {"url": ""}

                                                   
def _drive(coro):
    value = None
    while True:
        try:
            coro.send(value)
        except StopIteration as done:
            return done.value
                                               
        value = None

def _run_sync(factory):
    try:
        loop = asyncio.new_event_loop()
    except Exception:
        return _drive(factory())
    try:
        return loop.run_until_complete(factory())
    except RuntimeError as e:
        msg = str(e).lower()
        if "loop" in msg or "already running" in msg:
            try:
                loop.close()
            except Exception:
                pass
            return _drive(factory())
        raise
    finally:
        try:
            loop.close()
        except Exception:
            pass

def _int(value, default=0):
    try:
        return int(value)
    except Exception:
        return default

def _str(value):
    return "" if value is None else str(value)

_VOD_FIELDS = (
    "vod_id", "vod_name", "vod_pic", "vod_remarks", "vod_year",
    "vod_area", "vod_director", "vod_actor", "vod_content", "vod_tag",
    "type_id", "type_name",
)

def _item(vod):
    if not isinstance(vod, dict):
        return {}
    out = {}
    for key in _VOD_FIELDS:
        value = vod.get(key)
        if value is None or value == "":
            continue
        out[key] = _str(value)
    return out

def _page(data):
    if not isinstance(data, dict):
        data = {}
    items = data.get("list") or []
    return {
        "page": _int(data.get("page"), 1),
        "pagecount": _int(data.get("pagecount"), 0),
        "limit": len(items) if items else 20,
        "total": _int(data.get("total"), 0),
        "list": [_item(v) for v in items],
    }

def _safe_ep_name(name):
    return _str(name).replace("$", "").replace("#", "").replace("\n", " ").strip()

def _vod_detail(vod):
    out = _item(vod)
    sources = vod.get("vod_play_sources") or []
    froms, urls = [], []
    for src in sources:
        if not isinstance(src, dict):
            continue
        eps = []
        for ep in src.get("episodes") or []:
            if not isinstance(ep, dict):
                continue
            play_id = _str(ep.get("playId"))
            if not play_id:
                continue
            eps.append("%s$%s" % (_safe_ep_name(ep.get("name") or "正片"),
                                  play_id))
        if eps:
            froms.append(_str(src.get("name") or "播放"))
            urls.append("#".join(eps))
    if froms:
        out["vod_play_from"] = "$$$".join(froms)
        out["vod_play_url"] = "$$$".join(urls)
    return out

class OmniBoxSpider(Spider):

    def __init__(self):
        super().__init__()
        self._module = None

    def getDependence(self):
        return []

    def init(self, extend=""):
        self.extend = extend or ""
        bind(self)
        self._module = sys.modules[__name__]

                                                                 

    async def _omnibox_request(self, url, options):
        opts = options or {}
        method = _str(opts.get("method") or "GET").upper() or "GET"
        headers = opts.get("headers") or {}
        if not isinstance(headers, dict):
            headers = {}
        headers = {_str(k): _str(v) for k, v in headers.items()}
        body = opts.get("body")
        if body is not None and not isinstance(body, str):
            body = json.dumps(body, ensure_ascii=False)
        req_opts = {"method": method, "headers": headers,
                    "timeout": 8000, "callTimeout": 8000}
        if body is not None:
            req_opts["body"] = body
        net = getattr(self, "net", None)
        if net is None:
            return self._direct_request(url, method, headers, body)
        try:
            res = net.req(url, req_opts)
        except Exception:
            return self._direct_request(url, method, headers, body)
        if not isinstance(res, dict):
            return {"statusCode": 0, "headers": {}, "body": ""}
        if res.get("error"):
            return {"statusCode": _int(res.get("code"), 0),
                    "headers": {}, "body": ""}
        content = res.get("content")
        if isinstance(content, (bytes, bytearray)):
            try:
                content = bytes(content).decode("utf-8", "ignore")
            except Exception:
                content = ""
        elif content is None:
            content = ""
        elif not isinstance(content, str):
            content = str(content)
        res_headers = res.get("headers") or {}
        if not isinstance(res_headers, dict):
            res_headers = {}
        return {"statusCode": _int(res.get("code"), 0),
                "headers": res_headers, "body": content}

    def _direct_request(self, url, method, headers, body):
        try:
            import requests as _rq
            hh = dict(headers or {})
            hh.setdefault("Accept-Encoding", "gzip, deflate")
            data = body.encode("utf-8") if isinstance(body, str) else body
            r = _rq.request(method, url, headers=hh, data=data, timeout=8)
            r.encoding = "utf-8"
            return {"statusCode": r.status_code, "headers": dict(r.headers), "body": r.text or ""}
        except Exception:
            return {"statusCode": 0, "headers": {}, "body": ""}

    def _omnibox_log(self, level, msg):
        try:
            self.log("[OmniBox:%s] %s" % (level, msg))
        except Exception:
            pass

                                                               

    def _ctx(self, extra=None):
        ctx = {"extend": getattr(self, "extend", ""),
               "siteKey": getattr(self, "siteKey", "")}
        if extra:
            ctx.update(extra)
        return ctx

    def _call(self, name, params, extra_ctx=None):
        if self._module is None:
            raise RuntimeError("原站模块未加载（init 未执行或加载失败）")
        fn = getattr(self._module, name, None)
        if fn is None:
            raise AttributeError("原站模块没有 handler: " + name)
        return _run_sync(lambda: fn(params, self._ctx(extra_ctx)))

    def homeContent(self, filter=False):
        try:
            data = self._call("home", {}) or {}
        except Exception as e:
            self.log("OmniBox home 异常: %s" % e)
            data = {}
        classes = data.get("class") or []
        return {
            "class": [{"type_id": _str(c.get("type_id")),
                       "type_name": _str(c.get("type_name"))}
                      for c in classes if isinstance(c, dict)],
            "filters": data.get("filters") or {},
            "list": [_item(v) for v in (data.get("list") or [])],
        }

    def homeVideoContent(self):
        try:
            data = self._call("home", {}) or {}
        except Exception as e:
            self.log("OmniBox homeVideo 异常: %s" % e)
            data = {}
        return {"list": [_item(v) for v in (data.get("list") or [])]}

    def categoryContent(self, tid="", pg=1, filter=False, extend=None):
        params = {"categoryId": _str(tid),
                  "page": _int(pg, 1),
                  "filters": extend if isinstance(extend, dict) else {}}
        try:
            data = self._call("category", params, {"extend": extend}) or {}
        except Exception as e:
            self.log("OmniBox category 异常: %s" % e)
            data = {}
        return _page(data)

    def detailContent(self, ids=None):
        ids = ids or []
        if not ids:
            return {"list": []}
        try:
            data = self._call("detail", {"videoId": _str(ids[0])}) or {}
        except Exception as e:
            self.log("OmniBox detail 异常: %s" % e)
            data = {}
        return {"list": [_vod_detail(v) for v in (data.get("list") or [])]}

    def searchContent(self, key="", quick=False, pg="1"):
        params = {"keyword": _str(key), "page": _int(pg, 1)}
        try:
            data = self._call("search", params) or {}
        except Exception as e:
            self.log("OmniBox search 异常: %s" % e)
            data = {}
        return _page(data)

    def playerContent(self, flag="", id="", vipFlags=None):
        params = {"playId": _str(id), "flag": _str(flag)}
        try:
            data = self._call("play", params, {"vipFlags": vipFlags}) or {}
        except Exception as e:
            self.log("OmniBox play 异常: %s" % e)
            data = {}
        urls = data.get("urls") or []
        url = ""
        if urls and isinstance(urls[0], dict):
            url = _str(urls[0].get("url"))
        parse = _int(data.get("parse"), 1)
        header = data.get("header") or {}
        if not isinstance(header, dict):
            header = {}
        header = {_str(k): _str(v) for k, v in header.items()}
        if not url:
                                       
            url = _str(id)
            parse = 1
        return {"parse": parse, "url": url, "header": header,
                "flag": _str(data.get("flag") or flag or "")}

                                          
class Spider(OmniBoxSpider):
    pass

                                                   
                       
          
                
                                                          
                     
 
                   
                                         
                                       
                                                         
                                              
                                                  
                                 
                           
                                                                           
                                                   
                                          
                                               
                                                    
                                               
                                     
                                           
                                          
                                                        
                                          
                                                 
                                          
                                                  
                                                     
                                                  
                                                   
                                                
                                           
             

import base64
import html as _html
import re
import urllib.parse

BASE = "https://www.gi-my.com"
MOBILE_UA = (
    "Mozilla/5.0 (Linux; Android 16) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/130.0 Mobile Safari/537.36"
)
CLASSES = [
    ("1", "电影"),
    ("2", "电视剧"),
    ("3", "综艺"),
    ("4", "动漫"),
    ("5", "短剧"),
]
CLASS_NAMES = dict(CLASSES)

_FILTER_DEFS = [
    {"key": "class", "name": "类型", "value": [
        {"n": "全部", "v": ""}, {"n": "剧情", "v": "剧情"},
        {"n": "动作", "v": "动作"}, {"n": "喜剧", "v": "喜剧"},
        {"n": "爱情", "v": "爱情"}, {"n": "战争", "v": "战争"},
        {"n": "科幻", "v": "科幻"}, {"n": "奇幻", "v": "奇幻"},
        {"n": "恐怖", "v": "恐怖"}]},
    {"key": "area", "name": "地区", "value": [
        {"n": "全部", "v": ""}, {"n": "大陆", "v": "大陆"},
        {"n": "香港", "v": "香港"}, {"n": "台湾", "v": "台湾"},
        {"n": "日本", "v": "日本"}, {"n": "韩国", "v": "韩国"},
        {"n": "美国", "v": "美国"}, {"n": "泰国", "v": "泰国"}]},
    {"key": "year", "name": "年份", "value": [
        {"n": "全部", "v": ""}] + [
        {"n": str(y), "v": str(y)} for y in range(2026, 2017, -1)]},
    {"key": "by", "name": "排序", "value": [
        {"n": "最新", "v": "time"}, {"n": "热门", "v": "hits"},
        {"n": "评分", "v": "score"}]},
]

async def _request(url):
    try:
        resp = await OmniBox.request(url, {"method": "GET", "headers": {
            "User-Agent": MOBILE_UA, "Referer": BASE + "/"}})
        if isinstance(resp, dict):
            return resp.get("body") or ""
        return str(resp or "")
    except Exception as e:
        await OmniBox.log("warn", "剧迷请求失败 %s: %s" % (url, e))
        return ""

def _strip_tags(s):
    s = re.sub(r"<[^>]+>", " ", s or "")
    s = _html.unescape(s)
    return re.sub(r"\s+", " ", s).strip()

def _abs_url(u):
    if not u:
        return ""
    u = _html.unescape(u).strip()
    if u.startswith("http"):
        return u
    if u.startswith("//"):
        return "https:" + u
    if u.startswith("/"):
        return BASE + u
    return BASE + "/" + u

def _parse_cards(page_html, type_id=""):
    items, seen = [], set()
    for m in re.finditer(
            r'href="/voddetail/(\d+)\.html"[^>]*>([\s\S]*?)</a>',
            page_html or ""):
        vid, block = m.group(1), m.group(2)
        if vid in seen:
            continue
        pm = re.search(r'data-original="([^"]+)"', block)
        if not pm:
            continue
        seen.add(vid)
        title = ""
        tm = re.search(
            r'<p class="text-base font-bold[^"]*">([^<]+)</p>', block)
        if tm:
            title = _html.unescape(tm.group(1)).strip()
        if not title:
            am = re.search(r'alt="([^"]*)"', block)
            title = _html.unescape(am.group(1)).strip() if am else ""
        remarks = ""
        rm = re.search(
            r'<p class="text-sm text-white/60[^"]*">([^<]*)</p>', block)
        if rm:
            remarks = _html.unescape(rm.group(1)).strip()
        year = ""
        ym = re.search(
            r'absolute top-2 left-2">\s*<span[^>]*>(\d{4})<', block)
        if ym:
            year = ym.group(1)
        items.append({
            "vod_id": vid,
            "vod_name": title or "影片",
            "vod_pic": _abs_url(pm.group(1)),
            "vod_remarks": remarks,
            "vod_year": year,
            "type_id": type_id,
            "type_name": CLASS_NAMES.get(type_id, ""),
        })
    return items

def _parse_search(page_html, keyword=""):
    items, seen = [], set()
    for block in (page_html or "").split('href="/voddetail/')[1:]:
        hm = re.match(r'(\d+)\.html"', block)
        if not hm:
            continue
        vid = hm.group(1)
        if vid in seen:
            continue
                                                 
        tm = re.search(
            r'href="/voddetail/%s\.html" class="text-base[^"]*">([^<]+)</a>'
            % vid, page_html)
        if not tm:
            continue
        seen.add(vid)
        title = _html.unescape(tm.group(1)).strip()
                                          
        pic = ""
        seg = page_html[max(0, tm.start() - 2500):tm.start()]
        pics = re.findall(r'data-original="([^"]+)"', seg)
        if not pics:
            pics = [p for p in re.findall(r'<img src="([^"]+)"', seg)
                    if "load.svg" not in p]
        if pics:
            pic = _abs_url(pics[-1])
        meta = ""
        mm = re.search(
            r'flex flex-wrap items-center[^"]*">([\s\S]*?)</div>',
            page_html[tm.end():tm.end() + 1200])
        if mm:
            meta = _strip_tags(mm.group(1))
        items.append({
            "vod_id": vid,
            "vod_name": title or "影片",
            "vod_pic": pic,
            "vod_remarks": meta,
            "type_id": "",
            "type_name": "",
        })
    if keyword:
        items.sort(key=lambda v: 0 if keyword in v["vod_name"] else 1)
    return items

def _list_url(cid, page, filters=None):
    f = filters or {}
    area = str(f.get("area") or "")
    by = str(f.get("by") or "")
    cls = str(f.get("class") or "")
    year = str(f.get("year") or "")
    if not (area or by or cls or year):
        if page > 1:
            return "%s/vodtype/%s-%d.html" % (BASE, cid, page)
        return "%s/vodtype/%s.html" % (BASE, cid)
    parts = [str(cid), area, by, cls, "", "", "", "",
             str(page), "", "", year]
    return "%s/vodshow/%s.html" % (
        BASE, "-".join(urllib.parse.quote(p) for p in parts))

async def home(params, context):
    classes = [{"type_id": tid, "type_name": name}
               for tid, name in CLASSES]
    filters = {tid: _FILTER_DEFS for tid, _ in CLASSES}
    try:
        page_html = await _request(_list_url("1", 1))
        items = _parse_cards(page_html, "1")
        return {"class": classes, "filters": filters, "list": items}
    except Exception as e:
        await OmniBox.log("warn", "剧迷 home 异常: %s" % e)
        return {"class": classes, "filters": filters, "list": []}

async def category(params, context):
    cid = str(params.get("categoryId") or "1")
    page = int(params.get("page") or 1)
    filters = {}
    if isinstance(context, dict) and isinstance(
            context.get("extend"), dict):
        filters = context["extend"]
    if isinstance(params.get("filters"), dict) and params["filters"]:
        filters = params["filters"]
    try:
        page_html = await _request(_list_url(cid, page, filters))
        items = _parse_cards(page_html, cid)
        pagecount = page + 1 if items else page
        return {"page": page, "pagecount": pagecount, "total": 0,
                "list": items}
    except Exception as e:
        await OmniBox.log("warn", "剧迷 category 异常: %s" % e)
        return {"page": page, "pagecount": 0, "total": 0, "list": []}

async def search(params, context):
    keyword = (params.get("keyword") or params.get("wd") or "").strip()
    page = int(params.get("page") or 1)
    if not keyword:
        return {"page": 1, "pagecount": 0, "total": 0, "list": []}
    try:
        url = "%s/vodsearch/%s----------%d---.html" % (
            BASE, urllib.parse.quote(keyword), page)
        page_html = await _request(url)
        items = _parse_search(page_html, keyword)
        pagecount = page + 1 if items else page
        return {"page": page, "pagecount": pagecount,
                "total": len(items), "list": items}
    except Exception as e:
        await OmniBox.log("warn", "剧迷 search 异常: %s" % e)
        return {"page": page, "pagecount": 0, "total": 0, "list": []}

def _label_value(page_html, label):
    m = re.search(
        r'>%s</p>\s*<p class="text-white text-sm">([^<]+)</p>' % label,
        page_html or "")
    return _html.unescape(m.group(1)).strip() if m else ""

async def detail(params, context):
    video_id = str(params.get("videoId") or "")
    if not video_id:
        return {"list": []}
    try:
        page_html = await _request(
            "%s/voddetail/%s.html" % (BASE, video_id)) or ""
        title = ""
        tm = re.search(r"<h1[^>]*>([^<]+)</h1>", page_html)
        if tm:
            title = _html.unescape(tm.group(1)).strip()
        if not title:
            tm = re.search(r"《([^》]+)》", page_html)
            title = tm.group(1).strip() if tm else ""
        pic = ""
        pm = re.search(r'data-original="([^"]+)"', page_html)
        if pm:
            pic = _abs_url(pm.group(1))
        year = _label_value(page_html, "年份")
        area = _label_value(page_html, "地区")
        cls = _label_value(page_html, "类型")
        if area == "暂无":
            area = ""
        intro = ""
        im = re.search(
            r'简介：</span>\s*<div[^>]*>\s*<span[^>]*>([\s\S]*?)</span>',
            page_html)
        if im:
            intro = _strip_tags(im.group(1))
            if intro.startswith("暂无简介"):
                intro = ""
        remarks = ""
        rm = re.search(
            r'<span class="[^"]*bg-primary[^"]*">([^<]{2,12})</span>',
            page_html)
        if rm and "播放" not in rm.group(1):
            remarks = _html.unescape(rm.group(1)).strip()
        source_names = {}
        for sm in re.finditer(
                r'data-sid="(\d+)"[^>]*>\s*<i[^>]*></i>([^<]+)<',
                page_html):
            source_names[sm.group(1)] = _html.unescape(
                sm.group(2)).strip()
        groups, order = {}, []
        for em in re.finditer(
                r'href="(/vodplay/(\d+)-(\d+)-(\d+)\.html)"'
                r'[^>]*class="episode-link[^"]*">\s*([^<]*?)\s*</a>',
                page_html):
            href, sid, nid = em.group(1), em.group(3), int(em.group(4))
            name = _html.unescape(em.group(5) or "").strip()
            if sid not in groups:
                groups[sid] = []
                order.append(sid)
            full = BASE + href
            if all(e["playId"] != full for e in groups[sid]):
                groups[sid].append({
                    "nid": nid,
                    "name": name or "第%d集" % nid,
                    "playId": full,
                })
        sources = []
        for sid in order:
            eps = sorted(groups[sid], key=lambda e: e["nid"])
            sources.append({
                "name": "%s（%d集）" % (
                    source_names.get(sid, "线路" + sid), len(eps)),
                "episodes": [{"name": e["name"], "playId": e["playId"]}
                             for e in eps],
            })
        return {"list": [{
            "vod_id": video_id,
            "vod_name": title or "影片",
            "vod_pic": pic,
            "vod_year": year,
            "vod_area": area,
            "vod_content": intro,
            "vod_remarks": remarks or cls,
            "vod_play_sources": sources,
        }]}
    except Exception as e:
        await OmniBox.log("warn", "剧迷 detail 异常: %s" % e)
        return {"list": []}

def _decode_player_url(raw):
    try:
        dec = base64.b64decode(raw).decode("utf-8", "ignore")
    except Exception:
        return ""
    dec = re.sub(r"%u([0-9a-fA-F]{4})",
                 lambda m: chr(int(m.group(1), 16)), dec)
    try:
        dec = urllib.parse.unquote(dec)
    except Exception:
        pass
    return dec

def _extract_play(page_html):
    page_html = page_html or ""
    segm = re.search(r"player_aaaa=\{([\s\S]*?)\}\s*</script>", page_html)
    seg = segm.group(1) if segm else ""
    if seg:
        em = re.search(r'"encrypt"\s*:\s*(\d+)', seg)
        um = re.search(r'"url"\s*:\s*"([^"]+)"', seg)
        if um and um.group(1):
            u = um.group(1).replace("\\/", "/")
            if em and em.group(1) in ("1", "2"):
                dec = _decode_player_url(u)
                if dec.startswith("http"):
                    return dec, 0
                mm = re.search(
                    r"https?://[^\s\"'<>]+\.(?:m3u8|mp4)", dec)
                if mm:
                    return mm.group(0), 0
            elif u.startswith("http"):
                return u, 0
    all_urls = re.findall(
        r"https?://[^\s\"'<>]+\.(?:m3u8|mp4)(?:[?#][^\s\"'<>]*)?",
        page_html)
    if all_urls:
        return all_urls[0], 0
    vm = re.search(r'<video[^>]+src="([^"]+)"', page_html)
    if vm and vm.group(1):
        return _abs_url(vm.group(1)), 0
    f = re.search(r'<iframe[^>]+src="([^"]+)"', page_html)
    if f and f.group(1):
        return _abs_url(f.group(1)), 1
    return None, None

async def play(params, context):
    play_id = params.get("playId") or ""
    flag = params.get("flag") or "play"
    if not play_id:
        raise ValueError("playId 不能为空")
    play_url = play_id if play_id.startswith("http") else BASE + play_id
    header = {"User-Agent": MOBILE_UA, "Referer": BASE + "/"}
    jiexi_url = ""
    try:
        page_html = await _request(play_url)
        raw_url, _ = _extract_play(page_html)
        if raw_url and raw_url.startswith("http"):
            jiexi_url = "%s/jiexi/?url=%s" % (BASE, raw_url)
            jiexi_html = await _request(jiexi_url) or ""
            vm = re.search(r'"vkey"\s*:\s*"([a-f0-9]+)"', jiexi_html)
            tm = re.search(r'"time"\s*:\s*"(\d+)"', jiexi_html)
            km = re.search(r'"key"\s*:\s*"([a-f0-9]+)"', jiexi_html)
            if vm and tm and km:
                                              
                                           
                try:
                    await OmniBox.request(
                        BASE + "/jiexi/api.php",
                        {"method": "POST",
                         "headers": {
                             "User-Agent": MOBILE_UA,
                             "Referer": jiexi_url,
                             "Content-Type":
                                 "application/x-www-form-urlencoded",
                             "X-Requested-With": "XMLHttpRequest"},
                         "body": urllib.parse.urlencode({
                             "url": raw_url,
                             "time": tm.group(1),
                             "key": km.group(1)})})
                except Exception as e:
                    await OmniBox.log(
                        "info", "剧迷 jiexi api 激活失败: %s" % e)
                real = "https://qu.ke-mi.vip:2087/m3u8/%s.m3u8" % vm.group(1)
                return {"urls": [{"name": "播放", "url": real}],
                        "flag": flag, "header": header, "parse": 0}
    except Exception as e:
        await OmniBox.log("info", "剧迷播放页解析失败: %s" % e)
    try:
        sniffed = await OmniBox.sniffVideo(play_url, header)
        url = ""
        if isinstance(sniffed, dict):
            url = sniffed.get("url") or ""
        elif isinstance(sniffed, str):
            url = sniffed
        if url.startswith("http"):
            return {"urls": [{"name": "播放", "url": url}],
                    "flag": flag, "header": header, "parse": 0}
    except Exception as e:
        await OmniBox.log("info", "剧迷 sniffVideo 未命中: %s" % e)
    return {"urls": [{"name": "播放", "url": jiexi_url or play_url}],
            "flag": flag, "header": header, "parse": 1}

if __name__ == "__main__":
    run({
        "home": home,
        "category": category,
        "detail": detail,
        "search": search,
        "play": play,
    })
