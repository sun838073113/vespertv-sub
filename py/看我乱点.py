# -*- coding: utf-8 -*-
# 看我乱点 / kwldjck 四壳 Spider（含女优）
# 站点: https://www.kwldjck.com:2087/9003.html
# API: /v1/blist /v1/vod/likes /v1/vod/{id} /v1/vod/?name= /v1/tags
# 响应: RSA + AES-192-CBC 加密 data/key
# 仅供个人学习研究

import base64
import json
import re
import time
from urllib.parse import quote, unquote, urljoin

try:
    from cryptography.hazmat.backends import default_backend
    from cryptography.hazmat.primitives.asymmetric import padding as asy_padding
    from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
    from cryptography.hazmat.primitives.padding import PKCS7
    from cryptography.hazmat.primitives.serialization import load_der_private_key
except Exception:
    default_backend = None

try:
    from base.spider import Spider as BaseSpider
except Exception:
    class BaseSpider(object):
        def getName(self):
            return ""

        def init(self, extend=""):
            pass


HOSTS = [
    "https://www.kwldjck.com:2087",
    "https://kwldjck.com:2087",
]
UA = (
    "Mozilla/5.0 (Linux; Android 13; Mobile) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/131.0.0.0 Mobile Safari/537.36"
)
BRANCH = "t1"
RSA_DER_B64 = (
    "MIIBVgIBADANBgkqhkiG9w0BAQEFAASCAUAwggE8AgEAAkEA0rEKiXbkCWY/EQm6"
    "DwcV63B7euIlFsPPoCcyDJoD49qtgiLPyBprP3RIymcYQt/qRk1lx+djGynMDYkr"
    "ir8zBQIDAQABAkAMXujHeXuaMa6ySWfrSfc3g7s8U9rpo0WlmaeOpdxknG8Yf57k"
    "FympK1NK3oEqr5nvdoIc8NSoIxsyQOLqb58BAiEA8XdQYbfrcVmp13mPzveJkxLJ"
    "mD1QHTTlZbvkk1zqhskCIQDfX4f1iJiBl8EZFi08+VLW/1PMP1n2AFypBcuimjxc"
    "XQIhAOm+VziRAsCSTIBCs7xlEW8mw7G0wKXVO680qLsiOgFJAiEA1EvIPT0wrOJd"
    "PQmNv0i7SelrbFC9oIehiWcfrg/m1GUCIQDgbwV9afN3SGQUkhS2CF1FA/nDM87n"
    "jU4OJdpLWVH0NQ=="
)
MINOR_KW = (
    "幼女", "幼幼", "萝莉", "蘿莉", "正太", "underage", "loli", "shota",
    "小学生", "初中生", "儿童", "幼童", "炼铜", "練銅", "女高中生",
)


class Spider(BaseSpider):
    def __init__(self):
        self.host = HOSTS[0]
        self.timeout = 18
        self.headers = {
            "User-Agent": UA,
            "Accept": "application/json, text/plain, */*",
            "Accept-Language": "zh-CN,zh;q=0.9",
            "Referer": self.host + "/9003.html",
            "X-Requested-With": "XMLHttpRequest",
        }
        self._priv = None
        self._cates = None
        self._actress = None

    def getName(self, *args):
        return "看我乱点"

    def getDependence(self, *args):
        return []

    def init(self, extend="", *args):
        if isinstance(extend, str) and extend.strip().startswith("http"):
            u = extend.strip().rstrip("/")
            # 允许带 /9003.html
            if u.endswith(".html"):
                u = u.rsplit("/", 1)[0]
            self.host = u
        elif isinstance(extend, dict) and extend.get("host"):
            self.host = str(extend["host"]).rstrip("/")
        self.headers["Referer"] = self.host + "/9003.html"
        self._priv = None
        self._cates = None
        self._actress = None

    def homeContent(self, filter=False, *args):
        classes = [{"type_id": "hot", "type_name": "猜你喜欢"}]
        try:
            cates = self._get_cates()
            for c in cates:
                name = (c.get("name") or "").strip()
                tid = str(c.get("id") or "")
                if not tid or not name or self._is_minor(name):
                    continue
                classes.append({"type_id": tid, "type_name": name})
        except Exception:
            pass
        # 女优入口
        classes.append({"type_id": "actress", "type_name": "女优列表"})
        return {"class": classes, "filters": {}}

    def homeVideoContent(self, *args):
        try:
            data = self._api(
                "/v1/vod/likes?c=%s&page=1&limit=36" % BRANCH
            )
            videos = self._parse_videos((data.get("data") or {}).get("videos") or [])
            return {"list": self._filter_list(videos)[:36]}
        except Exception:
            return {"list": []}

    def categoryContent(self, tid, pg, filter, extend, *args):
        tid = str(tid or "hot")
        pg = str(pg or "1")
        page = int(pg) if pg.isdigit() else 1
        try:
            if tid == "actress":
                # 女优名录当卡片（点进后用搜索 name）
                names = self._get_actress()
                # 分页
                page_size = 40
                start = (page - 1) * page_size
                chunk = names[start : start + page_size]
                videos = [
                    {
                        "vod_id": "actress::" + n,
                        "vod_name": n,
                        "vod_pic": "",
                        "vod_remarks": "女优",
                        "vod_tag": "folder",
                    }
                    for n in chunk
                ]
                last = max(1, (len(names) + page_size - 1) // page_size)
                return {
                    "list": videos,
                    "page": page,
                    "pagecount": last,
                    "limit": page_size,
                    "total": len(names),
                }
            if tid.startswith("actress::"):
                name = tid.split("::", 1)[1]
                data = self._api(
                    "/v1/vod/?c=%s&name=%s&page=%s&limit=20"
                    % (BRANCH, quote(name), page)
                )
            elif tid == "hot":
                data = self._api(
                    "/v1/vod/likes?c=%s&page=%s&limit=20" % (BRANCH, page)
                )
            else:
                data = self._api(
                    "/v1/vod/likes?c=%s&cate_id=%s&page=%s&limit=20"
                    % (BRANCH, quote(tid), page)
                )
            d = data.get("data") or {}
            videos = self._parse_videos(d.get("videos") or [])
            last = int(d.get("last_page") or 1)
            total = int(d.get("total") or 0)
            return {
                "list": self._filter_list(videos),
                "page": page,
                "pagecount": last,
                "limit": 20,
                "total": total,
            }
        except Exception:
            return {
                "list": [],
                "page": page,
                "pagecount": 1,
                "limit": 20,
                "total": 0,
            }

    def detailContent(self, ids, *args):
        vid = ids[0] if isinstance(ids, list) and ids else str(ids or "")
        if str(vid).startswith("actress::"):
            name = str(vid).split("::", 1)[1]
            # 文件夹：返回可继续打开的提示——壳侧用 category 更好
            return {
                "list": [
                    {
                        "vod_id": vid,
                        "vod_name": name,
                        "vod_pic": "",
                        "type_name": "女优",
                        "vod_remarks": "女优",
                        "vod_content": name,
                        "vod_play_from": "",
                        "vod_play_url": "",
                        "vod_tag": "folder",
                    }
                ]
            }
        vid = re.sub(r"\D", "", str(vid))
        if not vid:
            return {"list": []}
        try:
            data = self._api("/v1/vod/%s" % vid)
            video = (data.get("data") or {}).get("video") or {}
        except Exception:
            return {"list": []}
        title = (video.get("name") or ("视频%s" % vid)).strip()
        if self._is_minor(title):
            return {"list": []}
        pic = video.get("enc_img") or video.get("pre_enc_img") or ""
        play = video.get("url") or ""
        actress = video.get("actress") or []
        if isinstance(actress, list):
            actress = ",".join([str(x) for x in actress if x])
        tags = video.get("tags") or []
        if isinstance(tags, list):
            tags = ",".join([str(x) for x in tags if x])
        return {
            "list": [
                {
                    "vod_id": str(video.get("id") or vid),
                    "vod_name": title,
                    "vod_pic": pic,
                    "type_name": actress or tags,
                    "vod_remarks": video.get("create_time") or "",
                    "vod_content": video.get("description") or title,
                    "vod_actor": actress,
                    "vod_play_from": "直连" if play else "无源",
                    "vod_play_url": ("正片$%s" % play) if play else "",
                }
            ]
        }

    def searchContent(self, key, quick, pg="1", *args):
        if not key or self._is_minor(str(key)):
            return {"list": [], "page": 1, "pagecount": 1, "limit": 20, "total": 0}
        page = int(pg) if str(pg).isdigit() else 1
        try:
            data = self._api(
                "/v1/vod/?c=%s&name=%s&page=%s&limit=20"
                % (BRANCH, quote(str(key)), page)
            )
            d = data.get("data") or {}
            videos = self._parse_videos(d.get("videos") or [])
            return {
                "list": self._filter_list(videos),
                "page": page,
                "pagecount": int(d.get("last_page") or 1),
                "limit": 20,
                "total": int(d.get("total") or 0),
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
        if not url.startswith("http"):
            # 传的是 vod_id
            try:
                data = self._api("/v1/vod/%s" % re.sub(r"\D", "", url))
                url = ((data.get("data") or {}).get("video") or {}).get("url") or ""
            except Exception:
                url = ""
        if url and ".m3u8" in url:
            try:
                p = self.getProxyUrl(True) or self.getProxyUrl() or ""
            except Exception:
                p = ""
            if p:
                url = p + "&do=kwld_m3u8&url=" + quote(url, safe="")
        return {"parse": 0, "jx": 0, "url": url or "", "header": headers}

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
                headers={"User-Agent": UA, "Referer": self.host + "/"},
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

    def _parse_videos(self, arr):
        out = []
        for v in arr or []:
            if not isinstance(v, dict):
                continue
            vid = str(v.get("id") or "")
            name = (v.get("name") or "").strip()
            if not vid or not name:
                continue
            out.append(
                {
                    "vod_id": vid,
                    "vod_name": name,
                    "vod_pic": v.get("enc_img") or "",
                    "vod_remarks": v.get("time") or v.get("create_time") or "",
                }
            )
        return out

    def _get_cates(self):
        if self._cates is not None:
            return self._cates
        data = self._api("/v1/blist?c=%s" % BRANCH)
        cates = ((data.get("data") or {}).get("shipin_cates")) or []
        self._cates = cates if isinstance(cates, list) else []
        return self._cates

    def _get_actress(self):
        if self._actress is not None:
            return self._actress
        names = []
        try:
            data = self._api("/v1/tags?c=%s&v=2" % BRANCH)
            hot = ((data.get("data") or {}).get("hot_tags") or {}).get("actress") or []
            if isinstance(hot, list):
                names.extend([str(x) for x in hot if x])
            others = (data.get("data") or {}).get("others") or []
            # 有些站把女优放 others
            for block in others:
                if not isinstance(block, dict):
                    continue
                if "女优" in str(block.get("name") or ""):
                    for x in block.get("list") or []:
                        if x and str(x) not in names:
                            names.append(str(x))
        except Exception:
            pass
        # 去重保序
        seen = set()
        out = []
        for n in names:
            if n in seen or self._is_minor(n):
                continue
            seen.add(n)
            out.append(n)
        self._actress = out
        return out

    def _rsa_priv(self):
        if self._priv is not None:
            return self._priv
        if default_backend is None:
            raise RuntimeError("cryptography not installed")
        self._priv = load_der_private_key(
            base64.b64decode(RSA_DER_B64),
            password=None,
            backend=default_backend(),
        )
        return self._priv

    def _decrypt_payload(self, j):
        priv = self._rsa_priv()
        aes_key_str = priv.decrypt(
            base64.b64decode(j["key"]), asy_padding.PKCS1v15()
        ).decode("utf-8")
        iv = "".join(reversed(aes_key_str))[:16]
        ct = base64.b64decode(j["data"])
        dec = Cipher(
            algorithms.AES(aes_key_str.encode("utf-8")),
            modes.CBC(iv.encode("utf-8")),
            backend=default_backend(),
        ).decryptor()
        raw = dec.update(ct) + dec.finalize()
        unpadder = PKCS7(128).unpadder()
        pt = unpadder.update(raw) + unpadder.finalize()
        return json.loads(pt.decode("utf-8"))

    def _api(self, path, retry=3):
        import urllib.request
        import ssl

        ctx = ssl._create_unverified_context()
        last = None
        for i in range(retry):
            try:
                url = path if str(path).startswith("http") else (self.host + path)
                req = urllib.request.Request(url, headers=self.headers)
                body = urllib.request.urlopen(
                    req, context=ctx, timeout=self.timeout
                ).read()
                j = json.loads(body.decode("utf-8", "ignore"))
                if isinstance(j, dict) and j.get("data") and j.get("key"):
                    return self._decrypt_payload(j)
                return j
            except Exception as e:
                last = e
                time.sleep(0.35 * (i + 1))
                try:
                    idx = HOSTS.index(self.host)
                except ValueError:
                    idx = 0
                self.host = HOSTS[(idx + 1) % len(HOSTS)]
                self.headers["Referer"] = self.host + "/9003.html"
        raise RuntimeError(str(last))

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
    print("class", [c["type_name"] for c in h.get("class") or []])
    hv = sp.homeVideoContent()
    print("home", len(hv.get("list") or []), (hv.get("list") or [{}])[0])
    c = sp.categoryContent("15", "1", False, {})
    print("cat15", len(c.get("list") or []), "pc", c.get("pagecount"))
    ca = sp.categoryContent("actress", "1", False, {})
    print("actress", len(ca.get("list") or []), [x["vod_name"] for x in ca["list"][:5]])
    if ca.get("list"):
        n = ca["list"][0]["vod_name"]
        cn = sp.categoryContent("actress::" + n, "1", False, {})
        print("actress works", n, len(cn.get("list") or []), (cn.get("list") or [{}])[0].get("vod_name", "")[:40])
    if hv.get("list"):
        vid = hv["list"][0]["vod_id"]
        d = sp.detailContent([vid])
        item = (d.get("list") or [{}])[0]
        print("detail", item.get("vod_name", "")[:40])
        print("play", (item.get("vod_play_url") or "")[:100])
