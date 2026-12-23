# -*- coding: utf-8 -*-
# Netdrama短剧 v1.0.1 — 凡人修仙 Python Spider（纯直连，内联起播优化）
# v1.0.1(2026-12-23 手机反馈能播但内联起播慢): 根因=冷连接串行叠加
#   (detail冷2.5s/冷实例取播2.4s vs 同实例0.4s/清单冷2.3s/分片冷TTFB2.1s vs 热0.12s;
#    分片带Referer必403、只给UA正确; 签名ticket约10分钟过期)。
#   修: 模块级共享session保活 + 取播/清单/密钥缓存(TTL240s) + 详情预取首集
#   + 默认线清单/密钥走localProxy缓存(分片仍直连CDN) + 直链兜底线。
# 站点: https://netdramatv.com/zh/dramas
# 侦察(2026-12-23): SSR站; 全部617部/2995集, 每页24部; 7题材分类+全部;
#   排序筛选 最近更新/最热门/趋势（7天）/最新/集数最多;
#   详情 /zh/drama/<id>, 选集 /zh/drama/<id>/episode-<n>;
#   播放页 video data-source 为签名 m3u8(AES-128), 无付费墙(末集亦有源);
#   封面须走 /api/poster?src= 代理(原图直拉403); 搜索 /zh/search?q=
import re
import json
import time
import html as html_lib
import requests
from urllib.parse import urljoin, quote, parse_qs

# 模块级共享: 宿主每调用新建实例时仍保活连接/缓存, 免冷连接串行叠加
_SESSION = requests.Session()
_PLAY_CACHE = {}   # ep_id -> (ts, m3u8_url)
_LIST_CACHE = {}   # ep_id -> (ts, playlist_text, key_bytes)
_CACHE_TTL = 240   # 签名ticket约600s过期, 缓存只用240s
from base.spider import Spider

CATEGORIES = [
    ("all", "全部短剧"),
    ("ycjx", "原创精选"),
    ("mzlr", "母子乱伦"),
    ("dsqs", "都市情色"),
    ("guzwx", "古装武侠"),
    ("xxsx", "修仙双修"),
    ("kgxt", "开挂系统"),
    ("aimg", "AI魔改"),
]
SORTS = [("", "最近更新"), ("popular", "最热门"), ("trend", "趋势（7天）"),
         ("latest", "最新"), ("episodes", "集数最多")]
PAGE_SIZE = 24


class Spider(Spider):
    def __init__(self):
        self.host = "https://netdramatv.com"
        self.name = "Netdrama短剧"
        self.headers = {
            "User-Agent": "Mozilla/5.0 (Linux; Android 12; Pixel 6) "
                          "AppleWebKit/537.36 (KHTML, like Gecko) "
                          "Chrome/122.0 Mobile Safari/537.36",
            "Referer": self.host + "/zh/dramas",
        }
        self.session = _SESSION
        self._pic_cache = {}

    def init(self, extend=""):
        return True

    def getName(self):
        return self.name

    def isVideoFormat(self, url):
        return bool(url) and bool(re.search(
            r"\.(m3u8|mp4|flv|mkv|mpd|mov)(\?|#|$)", url, re.I))

    def manualVideoCheck(self):
        return False

    def _fix(self, u):
        return urljoin(self.host + "/", html_lib.unescape(u)) if u else ""

    def _req(self, method, url, timeout=15, attempts=3, **kw):
        headers = dict(self.headers)
        headers.update(kw.pop("headers", {}) or {})
        for attempt in range(attempts):
            try:
                r = self.session.request(method, url, headers=headers,
                                         timeout=timeout, **kw)
                if r.status_code in (200, 206):
                    r.encoding = "utf-8"
                    return r
            except requests.exceptions.SSLError:
                try:
                    r = self.session.request(method, url, headers=headers,
                                             timeout=timeout, verify=False, **kw)
                    if r.status_code in (200, 206):
                        r.encoding = "utf-8"
                        return r
                except Exception:
                    pass
            except Exception:
                pass
            if attempt < attempts - 1:
                time.sleep(0.35 * (attempt + 1))
        return None

    def _get_text(self, url, timeout=15, attempts=3):
        r = self._req("GET", url, timeout=timeout, attempts=attempts)
        return r.text if r is not None else ""

    # ---------- 列表卡片 ----------
    def _items(self, page_html):
        out, seen = [], set()
        pat = re.compile(
            r'class="ndh-cardLink" href="/zh/drama/(\d+)">.*?'
            r'<img src="([^"]+)"[^>]*>.*?'
            r'<h3 class="ndh-cardTitle">(.*?)</h3>'
            r'(?:<p class="ndh-cardMeta">(.*?)</p>)?', re.S)
        for m in pat.finditer(page_html or ""):
            vid = m.group(1)
            if vid in seen:
                continue
            seen.add(vid)
            name = html_lib.unescape(re.sub(r"<[^>]+>", "", m.group(3))).strip()
            if not name:
                continue
            out.append({
                "vod_id": vid,
                "vod_name": name,
                "vod_pic": self._fix(m.group(2)),
                "vod_remarks": html_lib.unescape(
                    re.sub(r"<[^>]+>", "", m.group(4) or "")).strip(),
            })
        if out:
            return out
        # 兜底: JSON-LD ItemList
        for m in re.finditer(
                r'<script type="application/ld\+json">(.*?)</script>',
                page_html or "", re.S):
            try:
                data = json.loads(m.group(1))
            except Exception:
                continue
            graph = data.get("@graph", []) if isinstance(data, dict) else []
            for node in graph:
                if not isinstance(node, dict):
                    continue
                main = node.get("mainEntity") or {}
                for el in main.get("itemListElement", []) or []:
                    item = el.get("item") or {}
                    mm = re.search(r"/zh/drama/(\d+)", item.get("url", ""))
                    if not mm or mm.group(1) in seen:
                        continue
                    seen.add(mm.group(1))
                    eps = item.get("numberOfEpisodes")
                    out.append({
                        "vod_id": mm.group(1),
                        "vod_name": item.get("name", ""),
                        "vod_pic": item.get("image", ""),
                        "vod_remarks": ("共%s集" % eps) if eps else "",
                    })
        return out

    def _list_url(self, tid, page, sort):
        if tid == "all":
            base = self.host + "/zh/dramas"
        else:
            base = self.host + "/zh/category/" + tid
        params = []
        if sort:
            params.append("sort=" + sort)
        if page > 1:
            params.append("page=%d" % page)
        return base + (("?" + "&".join(params)) if params else "")

    def _filters(self):
        group = [{"key": "sort", "name": "排序",
                  "value": [{"n": n, "v": v} for v, n in SORTS]}]
        return dict((tid, group) for tid, _ in CATEGORIES)

    # ---------- 入口 ----------
    def homeContent(self, filter=False):
        page_html = self._get_text(self.host + "/zh/dramas")
        return {
            "class": [{"type_id": tid, "type_name": name}
                      for tid, name in CATEGORIES],
            "filters": self._filters(),
            "list": self._items(page_html),
        }

    def homeVideoContent(self):
        try:
            return {"list": self.homeContent(True).get("list", [])}
        except Exception:
            return {"list": []}

    def categoryContent(self, tid, pg="1", filter=False, extend=None):
        tid = str(tid or "all")
        if tid not in dict(CATEGORIES):
            tid = "all"
        page = int(pg) if str(pg).isdigit() and int(pg) > 0 else 1
        sort = ""
        if isinstance(extend, dict):
            sort = str(extend.get("sort") or "")
        if sort not in dict(SORTS):
            sort = ""
        page_html = self._get_text(self._list_url(tid, page, sort))
        items = self._items(page_html)
        total = 0
        m = re.search(r"共\s*([\d,]+)\s*部", page_html or "")
        if m:
            total = int(m.group(1).replace(",", ""))
        if total:
            pagecount = (total + PAGE_SIZE - 1) // PAGE_SIZE
        else:
            pagecount = page + (1 if len(items) >= PAGE_SIZE else 0)
        return {"list": items, "page": page, "pagecount": pagecount,
                "limit": PAGE_SIZE, "total": total}

    def detailContent(self, ids):
        vid = str(ids[0]) if ids else ""
        vid = re.sub(r"\D", "", vid)
        page_html = self._get_text("%s/zh/drama/%s" % (self.host, vid))
        title, pic, desc = "", "", ""
        m = re.search(r'property="og:title" content="([^"]+)"', page_html or "")
        if m:
            title = html_lib.unescape(m.group(1)).split(" | ")[0].strip()
        m = re.search(r'property="og:image" content="([^"]+)"', page_html or "")
        if m:
            pic = self._fix(m.group(1))
        m = re.search(r'name="description" content="([^"]+)"', page_html or "")
        if m:
            desc = html_lib.unescape(m.group(1)).strip()
        ep_nums = sorted(set(int(x) for x in re.findall(
            r"/zh/drama/%s/episode-(\d+)" % vid, page_html or "")))
        if not ep_nums:
            m = re.search(r"共\s*(\d+)\s*集", page_html or "")
            if m:
                ep_nums = list(range(1, int(m.group(1)) + 1))
        eps = ["第%d集$%s/episode-%d" % (n, vid, n) for n in ep_nums]
        remarks = "共%d集" % len(ep_nums) if ep_nums else ""
        if "已完结" in (page_html or ""):
            remarks = (remarks + " 已完结").strip()
        # 预取首集取播+清单+密钥进缓存: 内联播放器紧接着取播时零等待
        # (同session热连接约0.4s, 换内联冷连接串行数秒; 失败不影响详情)
        if ep_nums:
            try:
                self._warm("%s/episode-%d" % (vid, ep_nums[0]))
            except Exception:
                pass
        return {"list": [{
            "vod_id": vid,
            "vod_name": title,
            "vod_pic": pic,
            "vod_remarks": remarks,
            "vod_year": "",
            "vod_area": "",
            "vod_content": desc,
            # 默认线=清单/密钥本地代理缓存(起播快); 直链线=v1.0.0原路兜底
            "vod_play_from": "Netdrama$$$Netdrama直链",
            "vod_play_url": "#".join(eps) + "$$$" + "#".join(eps),
        }]}

    def searchContent(self, key, quick=False, pg="1"):
        page = int(pg) if str(pg).isdigit() and int(pg) > 0 else 1
        url = "%s/zh/search?q=%s" % (self.host, quote(str(key or "")))
        if page > 1:
            url += "&page=%d" % page
        items = self._items(self._get_text(url))
        return {"list": items, "page": page, "pagecount": page}

    def _ep_id(self, id):
        ep = str(id or "").strip().lstrip("/")
        m = re.search(r"(\d+)/episode-(\d+)", ep)
        return "%s/episode-%s" % (m.group(1), m.group(2)) if m else ep

    def _fetch_m3u8(self, ep_id):
        """取签名m3u8: 缓存240s内直接用, 否则单请求现取(限时8s,重试1次)。"""
        now = time.time()
        hit = _PLAY_CACHE.get(ep_id)
        if hit and now - hit[0] < _CACHE_TTL:
            return hit[1]
        play_page = "%s/zh/drama/%s" % (self.host, ep_id)
        page_html = self._get_text(play_page, timeout=8, attempts=2)
        m = re.search(r'data-source="([^"]+)"', page_html or "")
        if not m:
            m = re.search(r'(https?://[^\s"\'<>]+\.m3u8[^\s"\'<>]*)',
                          page_html or "")
        if not m:
            return ""
        url = self._fix(m.group(1))
        _PLAY_CACHE[ep_id] = (now, url)
        return url

    def _warm(self, ep_id):
        """预热清单+密钥进缓存(热session), 供localProxy零等待回。"""
        now = time.time()
        hit = _LIST_CACHE.get(ep_id)
        if hit and now - hit[0] < _CACHE_TTL:
            return hit[1]
        url = self._fetch_m3u8(ep_id)
        if not url:
            return ""
        r = self._req("GET", url, timeout=8, attempts=2,
                      headers={"User-Agent": self.headers["User-Agent"]})
        if r is None or "#EXTM3U" not in r.text:
            return ""
        text = r.text
        # 分片补绝对地址(密钥行在localProxy回时再重写)
        lines = []
        for ln in text.splitlines():
            s = ln.strip()
            if s and not s.startswith("#"):
                lines.append(urljoin(url, s))
            else:
                lines.append(ln)
        text = "\n".join(lines) + "\n"
        key_bytes = b""
        km = re.search(r'#EXT-X-KEY[^>]*URI="([^"]+)"', text)
        if km:
            kr = self._req("GET", urljoin(url, km.group(1)), timeout=8,
                           attempts=2,
                           headers={"User-Agent": self.headers["User-Agent"]})
            if kr is not None and len(kr.content) == 16:
                key_bytes = kr.content
        _LIST_CACHE[ep_id] = (now, text, key_bytes)
        return text

    def _proxy_base(self):
        base = ""
        if hasattr(self, "getProxyUrl"):
            try:
                base = (self.getProxyUrl() or "").strip()
            except Exception:
                base = ""
        return base if base.startswith("http") else ""

    def playerContent(self, flag, id, vipFlags=None):
        ep_id = self._ep_id(id)
        play_page = "%s/zh/drama/%s" % (self.host, ep_id)
        # 分片CDN带Referer回403、不带200(实测)，播放头只给UA
        headers = {"User-Agent": self.headers["User-Agent"]}
        direct = "直链" in str(flag or "")
        base = "" if direct else self._proxy_base()
        if base:
            # 默认线: 清单/密钥走本地代理缓存, 分片仍直连CDN
            if self._warm(ep_id):
                sep = "&" if "?" in base else "?"
                url = (base + sep + ("" if "do=" in base else "do=py&")
                       + "type=m3u8&id=" + quote(ep_id, safe="")
                       + "&f=.m3u8")
                return {"parse": 0, "url": url, "format": "hls",
                        "header": headers}
            # 预热失败自动落直链, 不干净失败
        url = self._fetch_m3u8(ep_id)
        if url:
            return {"parse": 0, "url": url, "format": "hls",
                    "header": headers}
        return {"parse": 1, "url": play_page, "header": headers}

    # ---------- localProxy（封面兜底） ----------
    @staticmethod
    def _norm_param(param):
        if isinstance(param, str):
            s = param.strip()
            if s.startswith("{"):
                try:
                    param = json.loads(s)
                except Exception:
                    param = {}
            else:
                param = parse_qs(s)
        if not isinstance(param, dict):
            return {}
        return {k: (v[0] if isinstance(v, (list, tuple)) and v else v)
                for k, v in param.items()}

    def localProxy(self, param):
        p = self._norm_param(param)
        ptype = str(p.get("type") or "")
        if ptype in ("m3u8", "key"):
            ep_id = self._ep_id(p.get("id") or "")
            text = self._warm(ep_id)
            if not text:
                return [404, "text/plain", b"", {}]
            if ptype == "key":
                key_bytes = _LIST_CACHE.get(ep_id, (0, "", b""))[2]
                if not key_bytes:
                    return [404, "text/plain", b"", {}]
                return [200, "application/octet-stream", key_bytes, {}]
            base = self._proxy_base()
            if base:
                sep = "&" if "?" in base else "?"
                key_url = (base + sep + ("" if "do=" in base else "do=py&")
                           + "type=key&id=" + quote(ep_id, safe=""))
                text = re.sub(r'(#EXT-X-KEY[^>]*URI=")[^"]+(")',
                              r"\g<1>" + key_url + r"\g<2>", text)
            return [200, "application/vnd.apple.mpegurl",
                    text.encode("utf-8"), {}]
        if ptype != "pic":
            return None
        raw = p.get("u") or ""
        if raw in self._pic_cache:
            return self._pic_cache[raw]
        r = self._req("GET", raw, timeout=10)
        if r is None or not r.content:
            return [404, "text/plain", b"", {}]
        out = [200, r.headers.get("Content-Type", "image/jpeg"),
               r.content, {}]
        if len(self._pic_cache) < 200:
            self._pic_cache[raw] = out
        return out
