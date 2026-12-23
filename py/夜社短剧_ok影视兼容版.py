# 夜社短剧 FongMi / OK影视 通用爬虫 v1.1.0（nl373，2026-12-09 修：剧集不拼直链、点播现拉播放页取真实流地址；主库 夜社.py 2026-12-01 同病定版）
#
import base64
import gzip
import json
import re
import urllib.parse
import zlib

try:
    import urllib.request as _urlreq
    import urllib.error as _urlerr
except Exception:
    _urlreq = None
    _urlerr = None


try:
    class _NoRedirect(_urlreq.HTTPRedirectHandler):
        def redirect_request(self, *args, **kwargs):
            return None
except Exception:
    class _NoRedirect(object):
        pass


TIMEOUT_MS = 6000
PROBE_TIMEOUT_MS = 3000

try:
    from base.spider import Spider as BaseSpider
except Exception:
    class BaseSpider(object):
        pass


def format_remarks(brand="蝴蝶影视", meta=""):
    clean_meta = str(meta or "").strip()
    clean_meta = re.sub(r"[\r\n\t]+", " ", clean_meta).strip()
    if clean_meta:
        return "%s | %s" % (brand, clean_meta)
    return brand


class Spider(BaseSpider):
    # 2026-12-09 修：站方域名轮换，旧 dongsengames 三域名现全部 302 到新站。
    # 默认与候选已换成 2026-12-09 实测活着的两个新域名（短链当前指向 shengchenghuagong，
    # 旧域名 302 指向 fzidea），旧域名留作末位兜底（_fetch 会跟 302，不怕）。
    DEFAULT_HOST = ("https"+"://xn--xfb4mtd3zvrp7-vn8vy706a8uc155e.shengchenghuagong.com")
    SHORT_URL = ('https:'+'//ysurl.win/755WwN')
    PROBE_PATH = ("/type/13"+".html")
    HOST_CANDIDATES = [
        ("h"+"ttps://xn--xfb4mtd3zvrp7-vn8vy706a8uc155e.shengchenghuagong.com"),
        ('h'+'ttps://xn--4f9emjka3zq2d-9n6vd38d1miks4a.fzidea.net'),
        ('https://'+'xn--n7j2a4vqep8k-r80u876clm1wa.dongsengames.net'),
        ("htt"+"ps://xn--hakufsqpy9tz-gv8u910aekh9k2c.dongsengames.net"),
        ('ht'+'tps://xn--ztqcr8k4mspv-w60un275akpcnr5e.dongsengames.net'),
    ]
    CARD_RE = re.compile(r'<a\s+href="/play/(\d+)/\d+/\d+\.html"\s*title="([^"]*)"[^>]*>([\s\S]*?)</a>')
    PIC_RE1 = re.compile(r'src="(https:\\?/\\?/[^"]*\.(?:webp|avif|png|jpg|jpeg))"')
    PIC_RE2 = re.compile(r'src="(https:[^"]*\.(?:webp|avif|png|jpe?g))"')
    TIME_RE = re.compile(r'<div class="time">([^<]+)</div>')
    B64_RE = re.compile(r'var\s+a\s*=\s*"([A-Za-z0-9+/=]+)"')

    def __init__(self):
        super(Spider, self).__init__()
        self.siteUrl = self.DEFAULT_HOST
        self.siteName = "夜社短剧"
        self.tgGroup = ('http'+'s://t.me/tvshare23')
        self.brandActor = "🦋 TG群: @tvshare23"
        self.brandDirector = "🦋 蝴蝶影视"
        self._ua = ("Mozilla/"+"5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36")
        self.options = {}
#
        self.extend = ""
        self.custom_host = ""
        self._host_resolved = False
        self._resolving_host = False
        self.cats = [
            ("13", "AI短剧"),
            ("36", "擦边短剧"),
            ("11", "国产视频"),
            ("12", "日本AV"),
            ("14", "欧美无码"),
            ("35", "韩国BJ"),
            ("7", "同人作品"),
            ("8", "动画卡通"),
            ("10", "3D动漫"),
            ("9", "中文动漫"),
            ("32", "里番"),
            ("33", "泡面番"),
            ("15", "有声小说"),
            ("16", "淫词艳曲"),
            ("17", "激情骚麦"),
            ("20", "秀人系列"),
            ("22", "网红COS"),
            ("21", "机构套图"),
            ("23", "内购私拍"),
            ("34", "AI绘图"),
            ("24", "各国套图"),
            ("38", "精彩电影"),
            ("39", "热门网剧"),
            ("40", "热门综艺"),
            ("41", "热血动漫"),
            ("42", "精彩短剧"),
            ("43", "电影解说"),
            ("2", "视频"),
            ("1", "动漫"),
            ("3", "有声"),
            ("5", "写真"),
            ("37", "影视"),
        ]

    def init(self, extend="", *args, **kwargs):
        try:
            return self._init_impl(extend)
        except Exception:
            return None

    def _init_impl(self, extend=""):
        self.extend = extend or ""
        options = {}
        if isinstance(extend, dict):
            options = extend
        elif extend:
            try:
                options = json.loads(extend)
            except Exception:
                options = {}
        host = ""
        if isinstance(options, dict):
            host_raw = options.get("host") or options.get("web_url") or ""
            host = str(host_raw).strip()
        if not host and isinstance(extend, str):
            raw = extend.strip()
            if raw.startswith("http://") or raw.startswith("https://"):
                host = raw
        if host:
            host = host.rstrip("/")
            if host.startswith("http://") or host.startswith("https://"):
                self.custom_host = host
                self.siteUrl = host
                self._host_resolved = True
        self.options = options
        return None

    def isVideoFormat(self, url):
        u = (url or "").lower()
        return u.endswith(".m3u8") or ".m3u8?" in u

    def manualVideoCheck(self):
        return False

    def destroy(self):
        self.options = {}
        return None

    def action(self, action):
        return {"msg": "不支持此操作"}

    def liveContent(self, url=""):
        return {"list": []}

    def _to_int(self, v, default=1):
        try:
            return int(v)
        except Exception:
            return default

    def _origin_of(self, url):
        m = re.match(r"^(https?://[^/]+)", str(url or ""), re.I)
        return m.group(1) if m else ""

    def _decode_page(self, text):
        m = self.B64_RE.search(text or "")
        if m:
            try:
                dec = base64.b64decode(m.group(1)).decode("utf-8", "replace")
                if dec and len(dec) > len(text or "") * 0.3:
                    return dec
            except Exception:
                pass
        return text or ""

    # ================= 宿主适配层（FongMi / OK影视 通用） =================
    def _hdr(self, headers, name):
        """取响应头，键大小写、list 值、list-of-tuple 都能认。"""
        try:
            if isinstance(headers, dict):
                for k, v in headers.items():
                    if str(k).strip().lower() == name.lower():
                        if isinstance(v, (list, tuple)):
                            return v[0] if v else ""
                        return v
                return ""
            for k, v in (headers or []):
                if str(k).strip().lower() == name.lower():
                    return v
        except Exception:
            pass
        return ""

    def _resp_norm(self, raw):
        """宿主返回什么形态都归一成内部结构；认不出返回 None。
        认得的：FongMi 的 dict、OK影视等宿主的 (code, headers, body) 元组、
        带 status_code / content 成员的对象、裸 bytes / str。"""
        if raw is None:
            return None
        if isinstance(raw, (bytes, bytearray)):
            body = bytes(raw)
            return {"code": 200, "text": body.decode("utf-8", "ignore"), "bytes": body,
                    "headers": {}, "error": "", "final_url": ""}
        if isinstance(raw, str):
            body = raw.encode("utf-8")
            return {"code": 200, "text": raw, "bytes": body, "headers": {},
                    "error": "", "final_url": ""}
        if isinstance(raw, (list, tuple)):
            body = b""
            header = {}
            code = 200
            if len(raw) >= 3:
                code = self._to_int(raw[0], 200)
                header = raw[1] if isinstance(raw[1], dict) else {}
                body = raw[2]
            elif len(raw) == 2:
                code = self._to_int(raw[0], 200)
                body = raw[1]
            elif len(raw) == 1:
                body = raw[0]
            else:
                return None
            if isinstance(body, str):
                body = body.encode("utf-8")
            elif isinstance(body, (list, tuple)):
                body = b"".join(x if isinstance(x, bytes) else str(x).encode("utf-8") for x in body)
            elif not isinstance(body, (bytes, bytearray)):
                body = str(body).encode("utf-8")
            body = bytes(body)
            return {"code": code, "text": body.decode("utf-8", "ignore"), "bytes": body,
                    "headers": header, "error": "", "final_url": ""}
        if isinstance(raw, dict):
            code = raw.get("code")
            if code is None:
                code = raw.get("status_code")
            if code is None:
                code = raw.get("status", 200)
            code = self._to_int(code, 200)
            body = raw.get("content")
            for key in ("body", "data", "html"):
                if body is None:
                    body = raw.get(key)
            text = raw.get("text")
            if body is None:
                body = text if text is not None else b""
            if isinstance(body, (bytes, bytearray)):
                body = bytes(body)
            elif isinstance(body, str):
                body = body.encode("utf-8")
            else:
                try:
                    body = json.dumps(body, ensure_ascii=False).encode("utf-8")
                except Exception:
                    body = str(body).encode("utf-8")
            if not isinstance(text, str):
                text = body.decode("utf-8", "ignore")
            header = raw.get("headers")
            if not isinstance(header, dict):
                header = raw.get("header") if isinstance(raw.get("header"), dict) else {}
            err = raw.get("error") or raw.get("err") or ""
            return {"code": code, "text": text, "bytes": body, "headers": header,
                    "error": str(err or ""),
                    "final_url": raw.get("final_url") or raw.get("url") or ""}
        code = getattr(raw, "status_code", None)
        if code is None:
            code = getattr(raw, "code", None)
        body = getattr(raw, "content", None)
        if body is None:
            body = getattr(raw, "text", None)
        header = getattr(raw, "headers", None)
        if code is None and body is None and header is None:
            return None
        if isinstance(body, str):
            body = body.encode("utf-8")
        if not isinstance(body, (bytes, bytearray)):
            body = b""
        body = bytes(body)
        return {"code": self._to_int(code, 200), "text": body.decode("utf-8", "ignore"),
                "bytes": body, "headers": dict(header) if isinstance(header, dict) else {},
                "error": "", "final_url": ""}

    def _call_host(self, fn, url, headers, timeout_ms):
        """同一个宿主函数试几种签名：完整参数→秒级超时→关键字→只传网址。"""
        opts_ms = {"headers": headers, "timeout": timeout_ms, "buffer": 3}
        opts_s = {"headers": headers, "timeout": max(1.0, timeout_ms / 1000.0), "buffer": 3}
        for args in ((url, opts_ms), (url, opts_s)):
            try:
                got = self._resp_norm(fn(*args))
            except Exception:
                got = None
            if got is not None:
                return got
        for args, kwargs in (
            ((url,), {"headers": headers, "timeout": timeout_ms}),
            ((url, headers), {}),
            ((url,), {}),
        ):
            try:
                got = self._resp_norm(fn(*args, **kwargs))
            except Exception:
                got = None
            if got is not None:
                return got
        return None

    def _http_host(self, url, headers, timeout_ms):
        """宿主自带的网络入口，按常见命名挨个试。"""
        funcs = []
        net = getattr(self, "net", None)
        if net is not None:
            for name in ("req", "get", "request", "fetch", "getHtml", "doGet"):
                fn = getattr(net, name, None)
                if callable(fn):
                    funcs.append(fn)
        for name in ("fetch", "request", "getHtml", "httpGet", "get_url"):
            fn = getattr(self, name, None)
            if callable(fn) and fn not in funcs:
                funcs.append(fn)
        for fn in funcs:
            got = self._call_host(fn, url, headers, timeout_ms)
            if got is not None:
                return got
        return None

    def _http_std(self, url, headers, timeout_ms, follow=True):
        """宿主一个网络入口都没有时，用标准库兜底。"""
        if _urlreq is None:
            return None
        try:
            req = _urlreq.Request(url, headers=headers or {})
            opener = _urlreq.build_opener() if follow else _urlreq.build_opener(_NoRedirect())
            try:
                resp = opener.open(req, timeout=max(1.0, timeout_ms / 1000.0))
            except _urlerr.HTTPError as e:
                body = b""
                try:
                    body = e.read() or b""
                except Exception:
                    body = b""
                return {"code": int(getattr(e, "code", 0) or 0),
                        "text": body.decode("utf-8", "ignore"), "bytes": body,
                        "headers": dict(getattr(e, "headers", {}) or {}),
                        "error": "HTTP %s" % getattr(e, "code", ""), "final_url": url}
            body = b""
            try:
                body = resp.read() or b""
            except Exception:
                body = b""
            header = {}
            try:
                header = dict(resp.headers.items())
            except Exception:
                header = {}
            code = 200
            try:
                code = int(getattr(resp, "status", None) or resp.getcode() or 200)
            except Exception:
                code = 200
            return {"code": code, "text": body.decode("utf-8", "ignore"), "bytes": body,
                    "headers": header, "error": "",
                    "final_url": getattr(resp, "url", url) or url}
        except Exception:
            return None

    def _decode_body(self, body, headers):
        enc = self._hdr(headers, "Content-Encoding")
        if isinstance(enc, bytes):
            enc = enc.decode("latin1", "ignore")
        enc = str(enc or "").lower()
        if body[:2] == b"\x1f\x8b" or "gzip" in enc:
            try:
                return gzip.decompress(body)
            except Exception:
                pass
        if "deflate" in enc:
            try:
                return zlib.decompress(body)
            except Exception:
                try:
                    return zlib.decompress(body, -zlib.MAX_WBITS)
                except Exception:
                    pass
        return body

    def _fetch(self, target_url, referer="", extra=None):
        # 宿主差异都在这一层消化：网络入口、参数签名、返回格式、跳转、压缩。
        if not target_url:
            return {"code": 0, "text": "", "bytes": b"", "err": "",
                    "final_url": "", "headers": {}}
        if target_url.startswith("//"):
            target_url = "https:" + target_url
        elif target_url.startswith("/"):
            target_url = self.siteUrl + target_url
        follow = True
        timeout_ms = TIMEOUT_MS
        if isinstance(extra, dict):
            if extra.get("redirect") == 0:
                follow = False
            try:
                timeout_ms = int(extra.get("timeout") or TIMEOUT_MS)
            except Exception:
                timeout_ms = TIMEOUT_MS
        headers = {
            "User-Agent": self._ua,
            "Referer": referer if referer else (self.siteUrl + "/"),
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
            "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
            "Accept-Encoding": "gzip, deflate",
            "Connection": "keep-alive",
        }
        final_url = target_url
        last_err = ""
        retried_host = self._host_resolved or self._resolving_host
        for _hop in range(6):
            got = self._http_host(target_url, headers, timeout_ms)
            if got is None or self._to_int(got.get("code"), 0) <= 0:
                alt = self._http_std(target_url, headers, timeout_ms, follow)
                if alt is not None and self._to_int(alt.get("code"), 0) > 0:
                    got = alt
            if got is None:
                return {"code": -1, "text": "", "bytes": b"", "err": last_err or "no network",
                        "final_url": final_url, "headers": {}}
            code = self._to_int(got.get("code"), 0)
            headers_out = got.get("headers") or {}
            loc = self._hdr(headers_out, "Location")
            if follow and code in (301, 302, 303, 307, 308) and loc:
                target_url = urllib.parse.urljoin(target_url, str(loc))
                final_url = target_url
                continue
            if code <= 0 or code >= 400:
                last_err = got.get("error") or ("HTTP %s" % code)
                # 域名轮换自愈：重新定位一次可用域名再打
                if not retried_host and not self._resolving_host:
                    retried_host = True
                    try:
                        self._ensure_host()
                    except Exception:
                        pass
                    fixed = self._abs_url(target_url)
                    if fixed and fixed != target_url:
                        target_url = fixed
                    continue
                if code in (403, 429, 451) and _hop < 2:
                    continue
                body_err = got.get("bytes") or b""
                try:
                    text_err = body_err.decode("utf-8")
                except Exception:
                    text_err = body_err.decode("latin1", "ignore")
                return {"code": code, "text": text_err, "bytes": b"", "err": last_err,
                        "final_url": got.get("final_url") or final_url, "headers": headers_out}
            body = self._decode_body(got.get("bytes") or b"", headers_out)
            try:
                text = body.decode("utf-8")
            except Exception:
                text = body.decode("latin1", "ignore")
            real_url = got.get("final_url") or final_url
            # 站方域名常换：跟着落点走，之后直接打新域名，省一次跳转
            if not self._resolving_host and target_url != self.SHORT_URL:
                origin = self._origin_of(real_url)
                if origin and origin != self._origin_of(self.siteUrl):
                    self.siteUrl = origin
                    self._host_resolved = True
            return {"code": code, "text": text, "bytes": body, "err": "",
                    "final_url": real_url, "headers": headers_out}
        return {"code": -1, "text": "", "bytes": b"", "err": "too many redirects",
                "final_url": final_url, "headers": {}}

    def _probe_host(self, origin):
        res = self._fetch(origin + self.PROBE_PATH, origin + "/", {"timeout": PROBE_TIMEOUT_MS})
        if not 200 <= res.get("code", 0) < 400:
            return False
        text = self._decode_page(res.get("text", ""))
        if len(text or "") <= 100:
            return False
        return "/play/" in text

    def _ensure_host(self):
        if self._host_resolved:
            return self.siteUrl
        self._resolving_host = True
        try:
            if self.custom_host:
                self.siteUrl = self.custom_host
                return self.siteUrl
            host = self.siteUrl
            short = self._fetch(self.SHORT_URL, "", {"redirect": 0})
            loc = ""
            if short.get("code", 0) in (301, 302, 303, 307, 308):
                headers = short.get("headers") or {}
                loc = headers.get("Location", "") or headers.get("location", "")
                if isinstance(loc, list):
                    loc = loc[0] if loc else ""
            elif short.get("code", 0) == 200:
                # 有的运行时不认 redirect:0、直接跟到了终点，Location 读不到，
#
                # 改读 _fetch 回的终点地址当发现结果。
                fu = short.get(("f"+"inal_url"), "") or ""
                if fu and self._origin_of(fu) != self._origin_of(self.SHORT_URL):
                    loc = fu
            if loc:
                origin = self._origin_of(loc)
                if origin and origin != self._origin_of(self.SHORT_URL):
                    if self._probe_host(origin):
                        host = origin
            if host == self.siteUrl:
                for cand in self.HOST_CANDIDATES:
                    if self._probe_host(cand):
                        host = cand
                        break
            self.siteUrl = host
            return self.siteUrl
        finally:
            self._resolving_host = False
            self._host_resolved = True

    def _abs_url(self, url):
        if not url:
            return ""
        url = url.strip()
        if url.startswith("http"):
            return url
        if url.startswith("//"):
            return "https:" + url
        return urllib.parse.urljoin(self.siteUrl, url)

    def _proxy_pic(self, url):
        url = self._abs_url(url)
        if not url:
            return ""
        fn = getattr(self, "proxyUrl", None)
        if callable(fn):
            for arg in ({"type": "img", "url": url}, url):
                try:
                    out = fn(arg)
                except Exception:
                    out = None
                if out:
                    return str(out)
        return ("%s@Re" + "ferer=%s@User-Agent=%s") % (
            url, self.siteUrl + "/", urllib.parse.quote(self._ua, safe=""))

    @staticmethod
    def _mime_of(data):
        if data[:3] == b"\xff\xd8\xff":
            return ('image/j'+'peg')
        if data[:4] == b"\x89PNG":
            return ('im'+'age/png')
        if data[:4] == b"GIF8":
            return ('im'+'age/gif')
        if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
            return ('image'+'/webp')
        return ""

    def _parse_cards(self, html):
        items = []
        seen = set()
        for m in self.CARD_RE.finditer(html or ""):
            vid = m.group(1)
            if vid in seen:
                continue
            seen.add(vid)
            block = m.group(3)
            cm = self.PIC_RE1.search(block) or self.PIC_RE2.search(block)
            raw_pic = cm.group(1).replace("\\/", "/") if cm else ""
            tm = self.TIME_RE.search(block)
            meta = tm.group(1).strip() if tm else "高清"
            items.append({
                "vod_id": vid,
                "vod_name": m.group(2).strip(),
                "vod_pic": self._proxy_pic(raw_pic),
                ("vod_rem"+"arks"): format_remarks("蝴蝶影视", meta),
                "style": {"type": "rect", "ratio": 0.75},
            })
        return items

    def _page(self, cards, pg, limit=30):
        pg = self._to_int(pg, 1)
        if pg < 1:
            pg = 1
        if not cards:
            return {"list": [], "page": pg, ('pag'+'ecount'): 1, "limit": limit, "total": 0}
        return {
            "list": cards,
            "page": pg,
            ("pagec"+"ount"): pg + 1,
            "limit": limit,
            "total": len(cards),
        }

    def _brand_head(self):
        host = self.siteUrl.replace("https://", "").replace("http://", "")
        host = host.rstrip("/")
        return [
            "🦋 蝴蝶影视官方交流群：@tvshare23",
            "当前主站：" + host,
            "━" * 28,
            "━" * 7,
        ]

    def _brand_content(self, title, type_name, vid, rec_names):
        lines = self._brand_head()
        lines.append("片名：" + title)
        if type_name:
            lines.append("分类：" + str(type_name))
        lines.append("片源：蝴蝶影视")
        lines.append("编号：" + str(vid))
        if rec_names:
            lines.append("相关推荐：" + "、".join(rec_names[:6]))
        lines.append("🦋 蝴蝶影视 | TG群: @tvshare23")
        return "\n".join(lines)

    def _extract_json(self, text, key):
        idx = (text or "").find(key)
        if idx < 0:
            return None
        start = text.find("{", idx)
        if start < 0:
            return None
        depth = 0
        for i in range(start, len(text)):
            c = text[i]
            if c == "{":
                depth += 1
            elif c == "}":
                depth -= 1
                if depth == 0:
                    try:
                        return json.loads(text[start:i + 1])
                    except Exception:
                        return None
        return None

    def homeContent(self, filter=True, *args, **kwargs):
        try:
            return self._homeContent_impl(filter)
        except Exception:
            try:
                return {"class": [{"type_id": t, "type_name": n} for t, n in self.cats]}
            except Exception:
                return {"class": []}

    def _homeContent_impl(self, filter=True):
        classes = []
        for tid, name in self.cats:
            classes.append({"type_id": tid, ('type_n'+'ame'): name})
        return {"class": classes}

    def homeVideoContent(self, *args, **kwargs):
        try:
            return self._homeVideoContent_impl()
        except Exception:
            return {"list": []}

    def _homeVideoContent_impl(self):
        res = self._fetch(("/type/13"+".html"), "")
        text = self._decode_page(res.get("text", ""))
        return {"list": self._parse_cards(text)[:30]}

    def categoryContent(self, tid, pg="1", filter=None, extend=None, *args, **kwargs):
        try:
            return self._categoryContent_impl(tid, pg, filter, extend)
        except Exception:
            return self._page([], self._to_int(pg, 1))

    def _categoryContent_impl(self, tid, pg="1", filter=None, extend=None):
        page = self._to_int(pg, 1)
        if page < 1:
#
            page = 1
        path = "/filter/" + str(tid) + "/page/" + str(page) + ".html"
        res = self._fetch(path, "")
        text = self._decode_page(res.get("text", ""))
        items = self._parse_cards(text)
        return self._page(items, page)

    def searchContent(self, key, quick=False, pg="1", *args, **kwargs):
        try:
            return self._searchContent_impl(key, quick, pg)
        except Exception:
            return self._page([], self._to_int(pg, 1))

    def _searchContent_impl(self, key, quick=False, pg="1"):
        page = self._to_int(pg, 1)
        if page < 1:
            page = 1
        kw = str(key or "").strip()
        if not kw:
            return self._page([], page)
        encoded = urllib.parse.quote(kw, safe="")
        if page > 1:
            path = ("/"+"vod/search/wd/") + encoded + "/page/" + str(page) + ".html"
        else:
            path = ('/'+'vod/search/wd/') + encoded + ".html"
        res = self._fetch(path, "")
        text = self._decode_page(res.get("text", ""))
        items = self._parse_cards(text)[:30]
        return self._page(items, page)

    def _detail(self, video_id):
        vid = re.sub(r"\D", "", str(video_id or ""))
        if not vid:
            return {"list": [], "msg": "缺少影片 ID"}
        detail_path = "/play/" + vid + ('/1/1.htm'+'l')
        res = self._fetch(detail_path, "")
        html = self._decode_page(res.get("text", ""))
        if not html:
            return {"list": [], "msg": "详情页拉取失败"}
        config = self._extract_json(html, ("pla"+"yer_aaaa"))
        if not isinstance(config, dict):
            return {"list": [], "msg": "详情解析失败"}
        vd = config.get("vod_data") if isinstance(config.get("vod_data"), dict) else {}
        ep_count = 1
        em = re.search(r"vod_play_all\s*=\s*(\d+)", html)
        if em:
            ep_count = int(em.group(1))
        else:
            found = set(re.findall(r"/play/" + vid + r"/1/(\d+)\.html", html))
            ep_count = len(found) or 1
        # 2026-12-09 v1.0.2 修：第 6 集 404 的根因——站方流地址形如
        # /short/vod/{path}/{集号+随机串}/play.m3u8，第 1~5 集目录段恰好是纯集号、
        # 第 6 集起是 6ct9lu/7gjqhx/8mldix 这类随机串，拼集号必 404。
        # 主库 夜社.py 2026-12-01 已实测同病并定版：随机串不可拼，剧集一律只给播放页
        # 路径，真实流地址由 playerContent 点播时现拉播放页从 player_aaaa 提取。
        episodes = []
        for i in range(1, ep_count + 1):
            val = json.dumps(
                {"pagePath": "/play/" + vid + "/1/" + str(i) + ".html"},
                ensure_ascii=False,
            )
            episodes.append("第" + str(i) + "集$" + val)
        pic = self._proxy_pic(str(vd.get("vod_pic") or ""))
        title = str(vd.get("vod_name") or vid)
        rec_names = []
        rec_items = []
        for item in self._parse_cards(html):
            if str(item.get("vod_id") or "") == vid:
                continue
            name = str(item.get("vod_name") or "").strip()
            rid = str(item.get("vod_id") or "")
            if name and name not in rec_names:
                rec_names.append(name)
                rec_items.append((rid, name))
            if len(rec_names) >= 6:
                break
        for rid, name in rec_items:
            val = json.dumps(
                {"pagePath": "/play/" + rid + ('/1'+'/1.html')},
                ensure_ascii=False,
            )
            episodes.append(name + "$" + val)
        content = self._brand_content(
            title,
            str(vd.get(('vod_'+'class')) or ""),
            vid,
            rec_names,
        )
        vod = {
            "vod_id": vid,
            "vod_name": title,
            "vod_pic": pic,
            "vod_bg": pic,
            ("vod_back"+"ground"): pic,
            ("v"+"od_banner"): pic,
            ("vod_r"+"emarks"): format_remarks("蝴蝶影视", "共" + str(ep_count) + "集"),
            ('vod_act'+'or'): self.brandActor,
            ('vo'+'d_director'): self.brandDirector,
            ('vo'+'d_content'): content,
            ('vod_p'+'lay_from'): "蝴蝶专线",
            ("vod_pla"+"y_url"): "#".join(episodes),
            "style": {"type": "rect", "ratio": 0.75},
        }
        if vd.get(('vod'+'_class')):
            vod[("vod_c"+"lass")] = str(vd.get(('vod_cl'+'ass')))
        return {"list": [vod]}

    def detailContent(self, ids, *args, **kwargs):
        try:
            if isinstance(ids, str):
                parts = [x.strip() for x in re.split(r"[,&|\s]+", ids) if x.strip()]
                ids = parts or []
            got = self._detailContent_impl(ids)
            # OK影视 拿到 msg 会弹提示，这里只交列表
            if isinstance(got, dict) and not got.get("list"):
                return {"list": []}
            return got
        except Exception:
            return {"list": []}

    def _detailContent_impl(self, ids):
        if not ids:
            return {"list": []}
        responses = [self._detail(video_id) for video_id in ids]
        for response in responses:
            if not response.get("list"):
                return {"list": [], "msg": response.get("msg", "详情解析失败")}
        return {
            **responses[0],
            "list": [item for response in responses for item in response["list"]],
        }

    def playerContent(self, flag, id, vipFlags=None, *args, **kwargs):
        if not isinstance(vipFlags, list):
            vipFlags = []
        try:
            got = self._playerContent_impl(flag, id, vipFlags)
            if isinstance(got, dict) and not got.get("url"):
                return {"parse": 0, "url": ""}
            return got
        except Exception:
            return {"parse": 0, "url": ""}

    def _playerContent_impl(self, flag, id, vipFlags):
        if not isinstance(vipFlags, list):
            vipFlags = []
        host = self._ensure_host()
        headers = {
            ("User-Age"+"nt"): self._ua,
            "Referer": host + "/",
            "Origin": host,
        }
        raw_id = str(id or "").strip()
        if raw_id.startswith("http") and self.isVideoFormat(raw_id):
            return {"parse": 0, "url": raw_id, "header": headers}
        direct = ""
        page_path = ""
        try:
            data = json.loads(raw_id)
            if isinstance(data, dict):
                direct = str(data.get(("d"+"irectUrl")) or "")
                page_path = str(data.get("pagePath") or "")
        except Exception:
            pass
        if direct:
#
            result = {"parse": 0, "url": direct, "header": headers}
            if ".m3u8" not in direct.lower():
                result["format"] = "hls"
            return result
        if page_path:
            # 点播时现拉播放页取真实流地址（主库 夜社.py 同款做法）；
            # 镜像站响应慢，取不到加一次重试，仍取不到把播放页丢给壳嗅探。
            for _try in range(2):
                res = self._fetch(page_path, "")
                text = self._decode_page(res.get("text", ""))
                config = self._extract_json(text, ('p'+'layer_aaaa'))
                if isinstance(config, dict) and config.get("url"):
                    url = str(config["url"]).replace("\\/", "/")
                    result = {"parse": 0, "url": url, "header": headers}
                    if ".m3u8" not in url.lower():
                        result["format"] = "hls"
                    return result
            return {"parse": 1, "url": host + page_path, "header": headers}
        return {"parse": 0, "msg": "无效的播放 ID"}

    def proxy(self, params=None, *args, **kwargs):
        try:
            return self._proxy_impl(params)
        except Exception:
            return [502, "text/plain", b"proxy failed"]

    def _proxy_impl(self, params):
        if not isinstance(params, dict):
            params = {}
        url = str(params.get("url", "") or "").strip()
        if not url.startswith("http"):
            return [400, "text/plain", b"bad url"]
        headers = {
            "User-Agent": self._ua,
            "Referer": self.siteUrl + "/",
            "Accept": "*/*",
        }
        got = self._http_host(url, headers, TIMEOUT_MS)
        if got is None or self._to_int(got.get("code"), 0) <= 0:
            got = self._http_std(url, headers, TIMEOUT_MS, True)
        if got is None:
            return [502, "text/plain", b"proxy fetch failed"]
        code = self._to_int(got.get("code"), 0)
        if not 200 <= code < 300:
            return [502, "text/plain", b"proxy upstream error"]
        raw = got.get("bytes") or b""
        if isinstance(raw, str):
            raw = raw.encode("utf-8")
        if len(raw) > 20 * 0X400 * 1024:
            return [502, "text/plain", b"body over 20MiB"]
        mime = self._mime_of(raw)
        if mime:
            return [200, mime, raw]
        return [404, "text/plain", b"bad image data"]

# --- System Signature ---
#
