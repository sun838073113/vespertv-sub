# -*- coding: utf-8 -*-
# 魅惑人妻 四壳 Spider
# 站点: https://rz8ja.mhhrq101.lol/  (mhhrq)
# 反爬: AES-GCM 页壳，客户端 WebCrypto 解后 document.write
# 仅供个人学习研究

import base64
import re
import time
from html import unescape
from urllib.parse import quote, unquote, urljoin

try:
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
except Exception:
    AESGCM = None

try:
    from base.spider import Spider as BaseSpider
except Exception:
    class BaseSpider(object):
        def getName(self):
            return ""

        def init(self, extend=""):
            pass


HOSTS = [
    "https://rz8ja.mhhrq101.lol",
    "https://mhhrq101.lol",
]
UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/131.0.0.0 Safari/537.36"
)
MINOR_KW = (
    "幼女", "幼幼", "萝莉", "蘿莉", "正太", "underage", "loli", "shota",
    "小学生", "初中生", "儿童", "幼童", "炼铜", "練銅", "少女萝莉",
)
# 跳过分类 id
MINOR_CAT = {"8245794"}


class Spider(BaseSpider):
    def __init__(self):
        self.host = HOSTS[0]
        self.timeout = 20
        self.headers = {
            "User-Agent": UA,
            "Accept": "text/html,application/xhtml+xml,*/*",
            "Accept-Language": "zh-CN,zh;q=0.9",
            "Referer": self.host + "/",
        }

    def getName(self, *args):
        return "魅惑人妻"

    def getDependence(self, *args):
        return []

    def init(self, extend="", *args):
        if isinstance(extend, str) and extend.strip().startswith("http"):
            self.host = extend.strip().rstrip("/")
        elif isinstance(extend, dict) and extend.get("host"):
            self.host = str(extend["host"]).rstrip("/")
        self.headers["Referer"] = self.host + "/"

    def homeContent(self, filter=False, *args):
        classes = []
        try:
            html = self._get_html("/list.php?id=7985774&page=1")
            seen = set()
            for m in re.finditer(
                r'href="/list\.php\?id=(\d+)&page=1"[^>]*>([^<]+)</a>', html
            ):
                tid, name = m.group(1), unescape(m.group(2)).strip()
                if not name or tid in seen or tid in MINOR_CAT or self._is_minor(name):
                    continue
                seen.add(tid)
                classes.append({"type_id": tid, "type_name": name})
        except Exception:
            pass
        if not classes:
            classes = [
                {"type_id": "7985774", "type_name": "精品推荐"},
                {"type_id": "7995774", "type_name": "国产传媒"},
                {"type_id": "8005774", "type_name": "探花系列"},
                {"type_id": "8015774", "type_name": "偷拍自拍"},
                {"type_id": "8025774", "type_name": "熟女少妇"},
                {"type_id": "8035774", "type_name": "无码专区"},
                {"type_id": "8045774", "type_name": "欧美性爱"},
                {"type_id": "8115784", "type_name": "中文字幕"},
                {"type_id": "8145784", "type_name": "国产精品"},
            ]
        return {"class": classes, "filters": {}}

    def homeVideoContent(self, *args):
        try:
            html = self._get_html("/list.php?id=7985774&page=1")
            return {"list": self._filter_list(self._parse_list(html))[:36]}
        except Exception:
            return {"list": []}

    def categoryContent(self, tid, pg, filter, extend, *args):
        tid = str(tid or "7985774")
        pg = str(pg or "1")
        if tid in MINOR_CAT:
            return self._empty(pg)
        path = "/list.php?id=%s&page=%s" % (tid, pg)
        try:
            html = self._get_html(path)
            videos = self._filter_list(self._parse_list(html))
            pagecount = self._pagecount(html)
            return {
                "list": videos,
                "page": int(pg) if pg.isdigit() else 1,
                "pagecount": pagecount,
                "limit": 20,
                "total": pagecount * 20,
            }
        except Exception:
            return self._empty(pg)

    def detailContent(self, ids, *args):
        vid = ids[0] if isinstance(ids, list) and ids else str(ids or "")
        vid = re.sub(r"\D", "", str(vid))
        if not vid:
            return {"list": []}
        try:
            html = self._get_html("/video.php?id=%s" % vid)
        except Exception:
            return {"list": []}
        title = ""
        m = re.search(r"<title>([^<]+)</title>", html)
        if m:
            title = unescape(m.group(1).split("-")[0].split("_")[0]).strip()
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
        if m and "template" not in m.group(1):
            pic = m.group(1)
        play = self._extract_m3u8(html)
        if not play:
            play = ""
        return {
            "list": [
                {
                    "vod_id": vid,
                    "vod_name": title,
                    "vod_pic": pic,
                    "type_name": "",
                    "vod_remarks": "",
                    "vod_content": title,
                    "vod_play_from": "直连" if play else "无源",
                    "vod_play_url": ("正片$%s" % play) if play else "",
                }
            ]
        }

    def searchContent(self, key, quick, pg="1", *args):
        if not key or self._is_minor(str(key)):
            return {"list": [], "page": 1, "pagecount": 1, "limit": 20, "total": 0}
        pg = str(pg or "1")
        # search.php?content=
        path = "/search.php?content=%s&page=%s" % (quote(str(key)), pg)
        try:
            html = self._get_html(path)
            videos = self._filter_list(self._parse_list(html))
            return {
                "list": videos,
                "page": int(pg) if pg.isdigit() else 1,
                "pagecount": self._pagecount(html),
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
            "Origin": self.host.split("/")[0] + "//" + self.host.split("/")[2]
            if "://" in self.host
            else self.host,
            "Accept": "*/*",
        }
        if url.startswith("http") and (".m3u8" in url or ".mp4" in url):
            play = url
        elif url.isdigit() or url.startswith("/video"):
            play = self._resolve_play(url)
        else:
            play = self._resolve_play(url)
        if play and ".m3u8" in play:
            try:
                p = self.getProxyUrl(True) or self.getProxyUrl() or ""
            except Exception:
                p = ""
            if p:
                play = p + "&do=mhrq_m3u8&url=" + quote(play, safe="")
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

    # ---------- crypto / fetch ----------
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
            "limit": 20,
            "total": 0,
        }

    def _get_raw(self, path, retry=4):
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
                time.sleep(0.4 * (i + 1))
                try:
                    idx = HOSTS.index(self.host)
                except ValueError:
                    idx = 0
                self.host = HOSTS[(idx + 1) % len(HOSTS)]
                self.headers["Referer"] = self.host + "/"
        raise RuntimeError(str(last))

    def _get_html(self, path):
        body = self._get_raw(path)
        if "AES-GCM" in body and "<script>" in body:
            return self._decrypt_shell(body)
        return body

    def _decrypt_shell(self, body):
        if AESGCM is None:
            raise RuntimeError("cryptography not installed")
        sm = re.search(r"<script>([\s\S]+)</script>", body)
        if not sm:
            return body
        script = sm.group(1)

        def parse_chunk_array(s):
            items = []
            for m in re.finditer(r'\[(\d+)\s*,\s*"((?:[^"\\]|\\.)*)"\]', s):
                items.append((int(m.group(1)), m.group(2).replace("\\/", "/")))
            items.sort(key=lambda x: x[0])
            return "".join(x[1] for x in items)

        def extract_array(name):
            m = re.search(r"(?:const\s+|,\s*)?%s\s*=\s*\[" % re.escape(name), script)
            if not m:
                return None
            start = m.end() - 1
            depth = 0
            for i, ch in enumerate(script[start : start + 500000]):
                if ch == "[":
                    depth += 1
                elif ch == "]":
                    depth -= 1
                    if depth == 0:
                        return parse_chunk_array(script[start : start + i + 1])
            return None

        def b64u(s):
            return base64.b64decode(s + "=" * ((4 - len(s) % 4) % 4))

        k_assigns = re.findall(r"(\w+)=(\w+)\((\w+)\((\w+)\)\)", script)
        xor = re.search(r"(\w+)\[(\w+)\]=(\w+)\[(\w+)\]\^(\w+)\[(\w+)\]", script)
        if not xor:
            raise RuntimeError("decrypt: no xor")
        d1, d2 = xor.group(3), xor.group(5)
        raw1 = raw2 = None
        for full, _, _, raw in k_assigns:
            if full == d1:
                raw1 = raw
            if full == d2:
                raw2 = raw
        dec = re.search(
            r"iv:(\w+)\((\w+)\((\w+)\)\),\s*additionalData:(\w+)\((\w+)\((\w+)\)\)",
            script,
            re.S,
        )
        if not dec:
            raise RuntimeError("decrypt: no iv/ad")
        ivn, adn = dec.group(3), dec.group(6)
        dec2 = re.search(
            r"subtle\.decrypt\([^;]+?,\s*\w+,\s*\w+\((\w+)\((\w+)\)\)\)",
            script,
            re.S,
        )
        if not dec2:
            raise RuntimeError("decrypt: no cipher")
        cn = dec2.group(2)
        k1 = b64u(extract_array(raw1))
        k2 = b64u(extract_array(raw2))
        key = bytes(a ^ b for a, b in zip(k1[:32], k2[:32]))
        iv = b64u(extract_array(ivn))
        ad = b64u(extract_array(adn))
        ct = b64u(extract_array(cn))
        return AESGCM(key).decrypt(iv, ct, ad).decode("utf-8")

    def _pagecount(self, html):
        # 当前1/2063页 or page=N
        m = re.search(r"当前\s*\d+\s*/\s*(\d+)\s*页", html or "")
        if m:
            return int(m.group(1))
        nums = [int(x) for x in re.findall(r"[?&]page=(\d+)", html or "")]
        return max(nums) if nums else 1

    def _parse_list(self, html):
        items = []
        seen = set()
        html = html or ""
        for m in re.finditer(r'href="/video\.php\?id=(\d+)"[^>]*>([^<]*)</a>', html):
            vid, text = m.group(1), unescape(m.group(2) or "").strip()
            if vid in seen:
                continue
            # 找封面：往前/后扫
            pos = m.start()
            block = html[max(0, pos - 400) : pos + 200]
            pic = ""
            pm = re.search(
                r'(?:data-original|data-src|src)="(https?://[^"]+\.(?:jpg|jpeg|png|webp)[^"]*)"',
                block,
                re.I,
            )
            if pm and "template" not in pm.group(1) and "logo" not in pm.group(1):
                pic = pm.group(1)
            title = text
            if not title or title in ("播放", "查看"):
                # 另一处 a 标签可能无字，用邻近 title 或纯文本
                tm = re.search(r'title="([^"]{4,120})"', block)
                if tm:
                    title = unescape(tm.group(1)).strip()
            if not title:
                # 下一截文本
                after = html[m.end() : m.end() + 300]
                tm = re.search(r">\s*([^<>]{6,80})\s*<", after)
                if tm:
                    title = tm.group(1).strip()
            if not title:
                title = "视频%s" % vid
            seen.add(vid)
            items.append(
                {
                    "vod_id": vid,
                    "vod_name": title,
                    "vod_pic": pic,
                    "vod_remarks": "",
                }
            )
        # 有的卡片结构：先 img 再 a
        if not items:
            for m in re.finditer(r'href="/video\.php\?id=(\d+)"', html):
                vid = m.group(1)
                if vid in seen:
                    continue
                block = html[max(0, m.start() - 200) : m.end() + 400]
                title = ""
                tm = re.search(r">([^<>]{6,80})</a>", block)
                if tm:
                    title = unescape(tm.group(1)).strip()
                pic = ""
                pm = re.search(
                    r'(?:data-original|src)="(https?://[^"]+\.(?:jpg|jpeg|png|webp)[^"]*)"',
                    block,
                    re.I,
                )
                if pm:
                    pic = pm.group(1)
                seen.add(vid)
                items.append(
                    {
                        "vod_id": vid,
                        "vod_name": title or ("视频%s" % vid),
                        "vod_pic": pic,
                        "vod_remarks": "",
                    }
                )
        return items

    def _extract_m3u8(self, html):
        m = re.search(
            r"""loadSource\(\s*['"](https?://[^'"]+\.m3u8[^'"]*)['"]""",
            html or "",
        )
        if m:
            return m.group(1)
        m = re.search(r'(https?://[^"\'\s]+\.m3u8[^"\'\s]*)', html or "")
        return m.group(1) if m else ""

    def _resolve_play(self, path):
        path = str(path or "")
        if path.startswith("http") and ".m3u8" in path:
            return path
        if path.isdigit():
            path = "/video.php?id=%s" % path
        if not path.startswith("http") and not path.startswith("/"):
            path = "/" + path
        try:
            html = self._get_html(path)
            return self._extract_m3u8(html)
        except Exception:
            return ""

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
    print("class", len(h.get("class") or []), [c["type_name"] for c in (h.get("class") or [])[:8]])
    hv = sp.homeVideoContent()
    print("home", len(hv.get("list") or []), (hv.get("list") or [{}])[0])
    c = sp.categoryContent("7985774", "1", False, {})
    print("cat", len(c.get("list") or []), "pc", c.get("pagecount"), (c.get("list") or [{}])[0].get("vod_name", "")[:40])
    if hv.get("list"):
        vid = hv["list"][0]["vod_id"]
        d = sp.detailContent([vid])
        item = (d.get("list") or [{}])[0]
        print("detail", item.get("vod_name", "")[:40])
        print("play", (item.get("vod_play_url") or "")[:100])
        p = sp.playerContent("", (item.get("vod_play_url") or "").split("$")[-1], [])
        print("player", (p.get("url") or "")[:100])
