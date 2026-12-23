# -*- coding: utf-8 -*-
# 橙果短剧 chengguodj.com 凡人修仙 Python Spider v1.0.1
# 数据走原站 SSR 页面内嵌数据（Nuxt payload），分类按原站：5 频道 + 15 题材标签。
# v1.0.1 修海报：封面为 AES-128-CBC 加密图（前端 media_key/media_iv），
# vod_pic 走 localProxy 拉取解密后回图片字节；无原生 AES 库时留空走列表模式，
# 不用纯 Python 解密（1.2MB 封面纯 Python 约 55 秒，会堵死串行锁）。
# 铁律：init 不联网；取播限时；无后台线程；链接写死，不留 ext。
import re
import json
import base64
import requests
from urllib.parse import quote, parse_qsl
from base.spider import Spider

try:
    from Crypto.Cipher import AES as _CryptoAES
except Exception:
    _CryptoAES = None
try:
    from cryptography.hazmat.primitives.ciphers import Cipher as _Cipher
    from cryptography.hazmat.primitives.ciphers import algorithms as _algorithms
    from cryptography.hazmat.primitives.ciphers import modes as _modes
except Exception:
    _Cipher = _algorithms = _modes = None

_COVER_KEY = b"f5d965df75336270"
_COVER_IV = b"97b60394abc2fbe1"
_HAS_AES = _CryptoAES is not None or _Cipher is not None


def _aes_cbc_decrypt(data):
    if _CryptoAES is not None:
        return _CryptoAES.new(_COVER_KEY, _CryptoAES.MODE_CBC, _COVER_IV).decrypt(data)
    dec = _Cipher(_algorithms.AES(_COVER_KEY), _modes.CBC(_COVER_IV)).decryptor()
    return dec.update(data) + dec.finalize()


class Spider(Spider):
    def __init__(self):
        self.host = "https://chengguodj.com"
        self.name = "橙果短剧"
        self.headers = {
            "User-Agent": "Mozilla/5.0 (Linux; Android 15) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Mobile Safari/537.36",
            "Referer": self.host + "/",
        }
        self.session = requests.Session()
        self._pic_cache = {}
        # 原站频道（navigation/channels）+ 分类页题材标签（filter_options.tags），不缺不改名不合并
        self.classes = [
            {"type_id": "yuanchuang", "type_name": "橙果原创"},
            {"type_id": "aiduanju", "type_name": "AI短剧"},
            {"type_id": "zhenren", "type_name": "真人短剧"},
            {"type_id": "mogai", "type_name": "AI魔改"},
            {"type_id": "manju", "type_name": "AI漫剧"},
            {"type_id": "tag:tag", "type_name": "甜宠恋爱"},
            {"type_id": "tag:xuanhuan", "type_name": "古装玄幻"},
            {"type_id": "tag:tag-d2d363", "type_name": "乱伦精选"},
            {"type_id": "tag:nixi", "type_name": "屌丝逆袭"},
            {"type_id": "tag:chuanyue", "type_name": "穿越重生"},
            {"type_id": "tag:tag-06118f", "type_name": "虐恋情深"},
            {"type_id": "tag:fuchou", "type_name": "复仇翻盘"},
            {"type_id": "tag:tianchong", "type_name": "霸总激情"},
            {"type_id": "tag:xuanyi", "type_name": "惊悚悬疑"},
            {"type_id": "tag:zhanshen", "type_name": "末世生存"},
            {"type_id": "tag:tag-88650e", "type_name": "战神归来"},
            {"type_id": "tag:tag-474939", "type_name": "网红明星"},
            {"type_id": "tag:dushi", "type_name": "都市邻里"},
            {"type_id": "tag:tag-c83717", "type_name": "校园恋爱"},
            {"type_id": "tag:tag-120544", "type_name": "天菜男同"},
        ]

    def init(self, extend=""):
        return True

    def getName(self):
        return self.name

    def isVideoFormat(self, url):
        return bool(url) and bool(re.search(r"\.(m3u8|mp4|flv|mkv|ts|mpd|mov)(\?|#|$)", url, re.I))

    def manualVideoCheck(self):
        return False

    def _get(self, url, timeout=12):
        try:
            r = self.session.get(url, headers=self.headers, timeout=timeout)
            r.encoding = "utf-8"
            return r.text if r.status_code == 200 else ""
        except Exception:
            return ""

    def _proxy_base(self):
        try:
            url = self.getProxyUrl() or ""
        except Exception:
            url = ""
        return url if str(url).startswith("http") else ""

    def _pic(self, cover, encrypted=None):
        """cover 三种形态：dict{url,fallback_url,encrypted} / 字符串+cover_encrypted / 空。
        明文直链直接回；加密图回 localProxy 地址；无原生 AES 或无代理基址时留空。"""
        url, enc = "", encrypted
        if isinstance(cover, dict):
            url = str(cover.get("url") or cover.get("fallback_url") or "").strip()
            if enc is None:
                enc = cover.get("encrypted")
        elif isinstance(cover, str):
            url = cover.strip()
        if not url.startswith("http"):
            return ""
        if not enc:
            return url
        if not _HAS_AES:
            return ""
        base = self._proxy_base()
        if not base:
            return ""
        sep = "&" if "?" in base else "?"
        return base + sep + ("" if "do=" in base else "do=py&") + "type=pic&u=" + quote(
            base64.urlsafe_b64encode(url.encode()).decode(), safe="")

    def _payload(self, html):
        """解析 Nuxt SSR 内嵌数据（devalue 索引引用），返回 data 字典列表。"""
        m = re.search(r'id="__NUXT_DATA__">(.*?)</script>', html or "", re.S)
        if not m:
            return []
        try:
            data = json.loads(m.group(1))
        except Exception:
            return []

        def resolve(i, seen=frozenset()):
            if i in seen or not isinstance(i, int) or i < 0 or i >= len(data):
                return None
            seen = seen | {i}
            v = data[i]
            if isinstance(v, dict):
                return {k: (resolve(x, seen) if isinstance(x, int) else x) for k, x in v.items()}
            if isinstance(v, list):
                if v and isinstance(v[0], str) and v[0] in ("ShallowReactive", "Reactive", "Set", "Map"):
                    return resolve(v[1], seen) if len(v) > 1 else None
                return [resolve(x, seen) if isinstance(x, int) else x for x in v]
            return v

        try:
            root = resolve(1) or {}
            out = []
            for v in (root.get("data") or {}).values():
                if isinstance(v, dict) and isinstance(v.get("data"), dict):
                    out.append(v["data"])
            return out
        except Exception:
            return []

    def _items(self, raw):
        out, seen = [], set()
        for it in raw or []:
            try:
                slug = str(it.get("slug") or "").strip()
                title = str(it.get("title") or "").strip()
                if not slug or not title or slug in seen:
                    continue
                seen.add(slug)
                total = it.get("total_episodes") or it.get("total_episode_count") or it.get("latest_episode_number") or ""
                status = it.get("serial_status") or it.get("status") or ""
                remarks = ""
                if total:
                    remarks = "共%s集" % total
                if status == "completed":
                    remarks = (remarks + " 已完结").strip()
                elif status == "ongoing":
                    remarks = (remarks + " 连载中").strip()
                out.append({
                    "vod_id": slug,
                    "vod_name": title,
                    "vod_pic": self._pic(it.get("cover"), it.get("cover_encrypted")),
                    "vod_remarks": remarks,
                })
            except Exception:
                continue
        return out

    def _list_page(self, url, page):
        html = self._get(url)
        for d in self._payload(html):
            if isinstance(d.get("items"), list):
                pag = d.get("pagination") or {}
                pagecount = pag.get("total_pages") or pag.get("pages") or page
                return {"list": self._items(d["items"]), "page": page, "pagecount": int(pagecount)}
        return {"list": [], "page": page, "pagecount": page}

    def homeContent(self, filter):
        result = self._list_page(self.host + "/browse", 1)
        return {"class": list(self.classes), "list": result["list"]}

    def homeVideoContent(self):
        return {"list": self._list_page(self.host + "/browse", 1)["list"]}

    def categoryContent(self, tid, pg, filter, extend):
        page = int(pg) if str(pg).isdigit() and int(pg) > 0 else 1
        tid = str(tid or "")
        if tid.startswith("tag:"):
            base = "%s/tag/%s" % (self.host, tid[4:])
        elif tid in ("yuanchuang", "aiduanju", "zhenren", "mogai", "manju"):
            base = "%s/%s" % (self.host, tid)
        else:
            base = self.host + "/browse"
        url = base if page == 1 else "%s/page-%d" % (base, page)
        return self._list_page(url, page)

    def detailContent(self, ids):
        slug = str(ids[0]).strip() if ids else ""
        if not slug:
            return {"list": []}
        html = self._get("%s/drama/%s" % (self.host, quote(slug)))
        for d in self._payload(html):
            if isinstance(d.get("episodes"), list) and d.get("slug"):
                eps = []
                for ep in d["episodes"]:
                    try:
                        num = ep.get("number")
                        if num is None:
                            continue
                        name = str(ep.get("title") or "").strip()
                        if not name or name.isdigit():
                            name = "第%s集" % num
                        eps.append("%s$%s/%s" % (name, slug, num))
                    except Exception:
                        continue
                tags = " ".join(t.get("name", "") for t in (d.get("tags") or []) if isinstance(t, dict))
                channel = (d.get("channel") or {}).get("name", "")
                return {"list": [{
                    "vod_id": slug,
                    "vod_name": d.get("title") or "",
                    "vod_pic": self._pic(d.get("cover")),
                    "vod_remarks": "共%s集" % (d.get("total_episode_count") or len(eps)),
                    "vod_year": str(d.get("published_at") or "")[:4],
                    "vod_area": "",
                    "vod_content": d.get("intro") or "",
                    "vod_actor": "",
                    "vod_director": "",
                    "type_name": channel,
                    "vod_tag": tags,
                    "vod_play_from": "橙果短剧",
                    "vod_play_url": "#".join(eps),
                }]}
        return {"list": []}

    def searchContent(self, key, quick, pg):
        page = int(pg) if str(pg).isdigit() and int(pg) > 0 else 1
        kw = str(key or "").strip()
        if not kw:
            return {"list": [], "page": page, "pagecount": page}
        url = "%s/search/%s" % (self.host, quote(kw))
        if page > 1:
            url += "/page-%d" % page
        html = self._get(url)
        for d in self._payload(html):
            if isinstance(d.get("dramas"), list):
                pag = d.get("pagination") or {}
                pagecount = page + 1 if pag.get("dramas_has_more") else page
                return {"list": self._items(d["dramas"]), "page": page, "pagecount": pagecount}
        return {"list": [], "page": page, "pagecount": page}

    def playerContent(self, flag, id, vipFlags):
        ep_id = str(id or "").strip().strip("/")
        play_page = "%s/play/%s" % (self.host, ep_id)
        html = self._get(play_page, timeout=8)
        text = (html or "").replace("\\u002F", "/").replace("\\/", "/")
        m = re.search(r'https?://[^\s"\'<>\\]+\.(?:m3u8|mp4)(?:\?[^\s"\'<>\\]*)?', text)
        if m:
            return {"parse": 0, "url": m.group(0), "header": dict(self.headers)}
        return {"parse": 1, "url": play_page, "header": dict(self.headers)}

    def _norm_param(self, param):
        # 宿主形状不一：Rocket 传 JSON 字符串 {k:[v]}，其他宿主传 dict 或 query 串
        p = param or {}
        if isinstance(p, str):
            t = p.strip()
            if t.startswith("{"):
                try:
                    p = json.loads(t)
                except Exception:
                    p = {}
            else:
                p = dict(parse_qsl(t.lstrip("?")))
        if isinstance(p, dict):
            return {k: (v[0] if isinstance(v, list) and v else "" if isinstance(v, list) else v)
                    for k, v in p.items()}
        return {}

    def localProxy(self, param):
        # 只做封面解密：限时拉取 + 原生 AES 解密 + 内存缓存，不堵串行锁
        p = self._norm_param(param)
        if str(p.get("type") or "") != "pic":
            return [404, "text/plain", "", {}]
        try:
            u = str(p.get("u") or "")
            url = base64.urlsafe_b64decode((u + "=" * (-len(u) % 4)).encode()).decode()
        except Exception:
            return [400, "text/plain", "", {}]
        if not url.startswith("http"):
            return [400, "text/plain", "", {}]
        hit = self._pic_cache.get(url)
        if hit:
            return [200, hit[0], hit[1],
                    {"Access-Control-Allow-Origin": "*", "Cache-Control": "public, max-age=86400"}]
        try:
            r = self.session.get(url, headers=self.headers, timeout=8)
            raw = r.content if r.status_code == 200 else b""
        except Exception:
            raw = b""
        if not raw:
            return [502, "text/plain", "cover fetch failed", {}]
        body = raw
        if len(raw) % 16 == 0 and _HAS_AES:
            try:
                dec = _aes_cbc_decrypt(raw)
                pad = dec[-1] if dec else 0
                if 1 <= pad <= 16 and dec[-pad:] == bytes([pad]) * pad:
                    dec = dec[:-pad]
                if dec[:3] == b"\xff\xd8\xff" or dec[:8] == b"\x89PNG\r\n\x1a\n" or dec[:4] == b"RIFF":
                    body = dec
            except Exception:
                pass
        if body[:3] == b"\xff\xd8\xff":
            ctype = "image/jpeg"
        elif body[:8] == b"\x89PNG\r\n\x1a\n":
            ctype = "image/png"
        elif body[:4] == b"RIFF":
            ctype = "image/webp"
        else:
            return [502, "text/plain", "cover decrypt failed", {}]
        if len(self._pic_cache) >= 60:
            self._pic_cache.clear()
        self._pic_cache[url] = (ctype, body)
        return [200, ctype, body,
                {"Access-Control-Allow-Origin": "*", "Cache-Control": "public, max-age=86400"}]

    def proxy(self, param):
        return self.localProxy(param)
