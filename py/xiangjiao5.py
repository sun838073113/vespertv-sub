import base64
import os
import re
import uuid
from urllib.parse import quote, unquote
import requests
from base.spider import Spider as BaseSpider

HOST = "https://xiangjiaoai.ai"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36"


class Spider(BaseSpider):
    def getName(self):
        return "香蕉AI短剧"

    def init(self, extend=""):
        self._token = None

    def _get(self, url):
        r = requests.get(url, headers={"User-Agent": UA, "Referer": HOST + "/", "Accept-Encoding": "gzip, deflate"}, timeout=12)
        r.encoding = "utf-8"
        return r.text

    def _cards(self, html):
        out, seen = [], set()
        for m in re.finditer(r'<a class="pcard" href="/dramas/([a-f0-9-]{36})">(.*?)</a>', html, re.S):
            vid, body = m.group(1), m.group(2)
            if vid in seen:
                continue
            seen.add(vid)
            title = re.search(r'class="tt[^"]*">([^<]+)<', body)
            pic = re.search(r'<img src="([^"]+)"', body)
            remark = re.search(r'class="br">([^<]+)<', body)
            badge = re.search(r'class="badge[^"]*">([^<]+)<', body)
            out.append({
                "vod_id": vid,
                "vod_name": title.group(1).strip() if title else vid,
                "vod_pic": pic.group(1) if pic else "",
                "vod_remarks": ((badge.group(1) + " ") if badge else "") + (remark.group(1) if remark else ""),
            })
        return out

    def _pagecount(self, html, default=1):
        nums = [int(n) for n in re.findall(r'/page/(\d+)', html)]
        m = re.search(r'第\d+/(\d+)页', html)
        if m:
            nums.append(int(m.group(1)))
        return max(nums) if nums else default

    def homeContent(self, filter):
        classes = [
            {"type_id": "theater", "type_name": "全部"},
            {"type_id": "zone:updates", "type_name": "最近更新"},
            {"type_id": "zone:coin", "type_name": "香蕉原创"},
            {"type_id": "zone:vip", "type_name": "会员专区"},
        ]
        try:
            html = self._get(HOST + "/genres")
            seen = set()
            for slug, name in re.findall(r'href="/tags/([^"]+)"[^>]*>(?:<[^>]+>)*\s*([^<]{1,20})', html):
                name = name.strip()
                if slug not in seen and name:
                    seen.add(slug)
                    classes.append({"type_id": "tag:" + slug, "type_name": name})
        except Exception:
            pass
        return {"class": classes, "list": self._cards(self._get(HOST + "/theater"))}

    def homeVideoContent(self):
        return {"list": self._cards(self._get(HOST + "/theater"))}

    def categoryContent(self, tid, pg, filter, extend):
        pg = int(pg)
        if tid.startswith("tag:"):
            slug = tid[4:]
            url = HOST + "/tags/" + slug + ("/page/%d" % pg if pg > 1 else "")
        elif tid.startswith("zone:"):
            url = HOST + "/theater?zone=" + tid[5:] + ("&page=%d" % pg if pg > 1 else "")
        else:
            url = HOST + "/theater" + ("/page/%d" % pg if pg > 1 else "")
        html = self._get(url)
        cards = self._cards(html)
        pc = self._pagecount(html, pg)
        total = re.search(r'([\d,]+) 部', html)
        if total and cards:
            pc = max(pc, -(-int(total.group(1).replace(",", "")) // len(cards)))
        return {"list": cards, "page": pg, "pagecount": pc, "limit": 42, "total": 0}

    def detailContent(self, ids):
        vid = str(ids[0])
        html = self._get(HOST + "/dramas/" + vid)
        title = re.search(r"<title>([^<]+?)(?:短剧)?[－\-—]香蕉", html)
        pic = re.search(r'(https://mediacms\.[^"]+/catalog-covers/[^"]+)', html)
        eps = []
        plain = html.replace('\\"', '"')
        for m in re.finditer(r'\{"id":"([a-f0-9-]{36})","number":(\d+),.*?"access":"(\w+)"', plain):
            eps.append((int(m.group(2)), m.group(1), m.group(3)))
        eps = sorted({n: (i, a) for n, i, a in eps}.items())
        play = "#".join(
            "第%d集%s$%s" % (n, "" if a == "free" else "(付费)", i) for n, (i, a) in eps)
        return {"list": [{
            "vod_id": vid,
            "vod_name": title.group(1) if title else vid,
            "vod_pic": pic.group(1) if pic else "",
            "vod_play_from": "xj",
            "vod_play_url": play,
        }]}

    def _guest_token(self):
        if self._token:
            return self._token
        r = requests.post(HOST + "/api/guest-sessions",
                          headers={"User-Agent": UA, "Accept-Encoding": "gzip, deflate", "Content-Type": "application/json",
                                   "Idempotency-Key": str(uuid.uuid4())},
                          json={"device_id": str(uuid.uuid4())}, timeout=12)
        self._token = r.json()["data"]["access_token"]
        return self._token

    def playerContent(self, flag, id, vipFlags):
        m = re.search(r"[?&]eid=([a-f0-9-]{36})", str(id))
        if m:
            id = m.group(1)
        r = requests.post(HOST + "/api/playback/sessions",
                          headers={"User-Agent": UA, "Accept-Encoding": "gzip, deflate", "Content-Type": "application/json",
                                   "Authorization": "Bearer " + self._guest_token(),
                                   "Idempotency-Key": str(uuid.uuid4())},
                          json={"episode_id": str(id)}, timeout=12)
        data = r.json()
        media = (data.get("data") or {}).get("media") or {}
        url = media.get("manifest_url") or media.get("url") or ""
        if url:
            fn = self.getProxyUrl if hasattr(self, "getProxyUrl") else None
            try:
                proxy_base = fn() if fn else ""
            except Exception:
                proxy_base = ""
            if proxy_base:
                sep = "&" if "?" in proxy_base else "?"
                proxy = proxy_base + sep + "do=py&type=m3u8&url=" + quote(url, safe="")
                return {"parse": 0, "url": proxy, "header": {"User-Agent": UA}}
            return {"parse": 0, "url": url, "header": {"User-Agent": UA, "Referer": HOST + "/"}}
        msg = (data.get("error") or {}).get("message", "播放失败")
        return {"parse": 0, "url": "", "msg": msg}

    def searchContent(self, key, quick, pg="1"):
        r = requests.get(HOST + "/api/search",
                         params={"q": key, "limit": 30},
                         headers={"User-Agent": UA, "Accept": "application/json", "Accept-Encoding": "gzip, deflate"}, timeout=12)
        items = (r.json().get("data") or {}).get("items") or []
        out = []
        for it in items:
            if it.get("type") not in ("drama", "short_drama", None):
                continue
            pic = it.get("cover_url") or it.get("cover") or it.get("poster") or ""
            out.append({"vod_id": it.get("id", ""), "vod_name": it.get("title", ""),
                        "vod_pic": pic, "vod_remarks": it.get("subtitle", "")[:30]})
        return {"list": out, "page": 1, "pagecount": 1}

    def isVideoFormat(self, url):
        return ".m3u8" in url

    def manualVideoCheck(self):
        return False

    def destroy(self):
        pass

    def proxy(self, param):
        return self.localProxy(param)

    def localProxy(self, param):
        param = param or {}
        typ = param.get("type", "")
        if typ == "play":
            res = self.playerContent("xj", param.get("eid", ""), [])
            url = res.get("url", "")
            if not url:
                return [403, "text/plain; charset=utf-8",
                        (res.get("msg") or "播放失败").encode("utf-8")]
            from urllib.parse import urlparse, parse_qs
            q = {k: v[0] for k, v in parse_qs(urlparse(url).query).items()}
            return self.localProxy(q)
        if typ == "key":
            return [200, "application/octet-stream",
                    base64.b64decode(unquote(param.get("k", "")))]
        if typ == "m3u8":
            url = unquote(param.get("url", ""))
            r = requests.get(url, headers={"User-Agent": UA, "Accept-Encoding": "gzip, deflate"}, timeout=12)
            text = r.text
            fn = self.getProxyUrl if hasattr(self, "getProxyUrl") else None
            try:
                proxy_base = fn() if fn else ""
            except Exception:
                proxy_base = ""
            sep = "&" if "?" in proxy_base else "?"
            pre = proxy_base + sep + "do=py&type=key&k="
            text = re.sub(r'URI="data:application/octet-stream;base64,([^"]+)"',
                          lambda m: 'URI="' + pre + quote(m.group(1), safe="") + '"', text)
            return [200, "application/vnd.apple.mpegurl", text.encode("utf-8")]
        return [404, "text/plain", b"not found"]
