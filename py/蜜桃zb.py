#!/usr/bin/python
# coding=utf-8
# 蜜桃视频（honeypeach.cc）TVBox 蜘蛛框架版
# 站点：自研 JSON API + HMAC 签名；7 个模块（蜜桃直播/短剧/擦边/视频/动漫/国产/黑料）。
# 鉴权（已按站方 /web/hpsign.js 复现）：/api/handshake 先过 PoW 人机挑战（FNV-1a 变体，
#   解出 chal.nonce 后同连接提交换 sid/skey，24h 有效）-> 后续接口 HMAC-SHA256 签名
#   （canon = "GET\\npath\\nquery\\nbodyHash\\nts\\nnonce\\nsid"）。
# 接口：/api/home 取模块；/api/cats?key=&v=4 取分类；/api/module 取列表；
#   /api/detail/{key}/{id} 取详情分集；/api/play/{key}/{id}/{ep} 取播放票据（180s 有效）；
#   /api/search 搜索。封面 /cover/ 与播放 /hls/ 均为票据直链。
import re, json, time, base64, hashlib, random, string, threading
try:
    from urllib.parse import quote as _quote, unquote as _unquote
except ImportError:
    from urllib import quote as _quote, unquote as _unquote
try:
    import requests as _rq
except Exception:
    _rq = None
try:
    from concurrent.futures import ThreadPoolExecutor as _Pool
except Exception:
    _Pool = None

_BASE = "https://honeypeach.cc"
_UA = "Mozilla/5.0 (Linux; Android 13) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Mobile Safari/537.36"
_TIMEOUT = 8

_FALLBACK_MODS = [['live', '蜜桃直播'], ['duanju', '蜜桃短剧'], ['hongtao', '红桃短剧'], ['video', '蜜桃视频'], ['shortv', '蜜桃动漫'], ['guochan', '国产精品'], ['heiliao', '黑料吃瓜'], ['demosaic', '无码中字'], ['joy', 'JOY精品'], ['eyny', '伊莉中字'], ['japthai', '泰語字幕'], ['japindo', '印尼語字幕']]
_FALLBACK_CATS = {'live': [{'code': 'girls', 'name': 'Girls', 'src': '', 'sub': None}, {'code': 'couples', 'name': 'Couples', 'src': '', 'sub': None}, {'code': 'men', 'name': 'Guys', 'src': '', 'sub': None}, {'code': 'trans', 'name': 'Trans', 'src': '', 'sub': None}, {'code': 'cn', 'name': 'China', 'src': '', 'sub': None}, {'code': 'jp', 'name': 'Japan', 'src': '', 'sub': None}, {'code': 'kr', 'name': 'South Korea', 'src': '', 'sub': None}, {'code': 'us', 'name': 'United States', 'src': '', 'sub': None}, {'code': 'th', 'name': 'Thailand', 'src': '', 'sub': None}, {'code': 'vn', 'name': 'Vietnam', 'src': '', 'sub': None}, {'code': 'ru', 'name': 'Russian Federation', 'src': '', 'sub': None}, {'code': 'ua', 'name': 'Ukraine', 'src': '', 'sub': None}, {'code': 'gb', 'name': 'United Kingdom', 'src': '', 'sub': None}, {'code': 'de', 'name': 'Germany', 'src': '', 'sub': None}, {'code': 'fr', 'name': 'France', 'src': '', 'sub': None}, {'code': 'br', 'name': 'Brazil', 'src': '', 'sub': None}, {'code': 'tr', 'name': 'Turkey', 'src': '', 'sub': None}, {'code': 'mx', 'name': 'Mexico', 'src': '', 'sub': None}, {'code': 'id', 'name': 'Indonesia', 'src': '', 'sub': None}, {'code': 'in', 'name': 'India', 'src': '', 'sub': None}, {'code': 'other', 'name': 'Other countries', 'src': '', 'sub': None}], 'duanju': [{'code': 'huangtao', 'name': '黄桃短剧', 'src': 'duoju86', 'sub': 0}, {'code': 'huangguo', 'name': '黄果短剧', 'src': 'huangguo', 'sub': 0}, {'code': 'yeguo', 'name': '野果短剧', 'src': 'duoju86', 'sub': 0}, {'code': 'chengguo', 'name': '橙果短剧', 'src': 'duoju86', 'sub': 0}, {'code': 'yizk', 'name': '一直看短剧', 'src': 'duoju86', 'sub': 0}, {'code': 'huangdou', 'name': '黄豆短剧', 'src': 'huangdou', 'sub': 0}, {'code': 'chiguo', 'name': '赤果短剧', 'src': 'chiguo', 'sub': 0}, {'code': 'pengran', 'name': '怦然心动', 'src': 'pengran', 'sub': 0}, {'code': 'erciyuan', 'name': '动漫', 'src': 'huangdou', 'sub': 0}, {'code': 'huiyuan', 'name': '会员', 'src': 'huangdou', 'sub': 0}], 'hongtao': [{'code': 'tc', 'name': '甜宠言情', 'src': 'duoju89', 'sub': 0}, {'code': 'nx', 'name': '逆袭爽剧', 'src': 'duoju89', 'sub': 0}, {'code': 'gz', 'name': '古装传奇', 'src': 'duoju89', 'sub': 0}, {'code': 'ds', 'name': '都市生活', 'src': 'duoju89', 'sub': 0}, {'code': 'xh', 'name': '玄幻奇幻', 'src': 'duoju89', 'sub': 0}, {'code': 'xy', 'name': '悬疑热血', 'src': 'duoju89', 'sub': 0}, {'code': 'manju', 'name': '正经漫剧', 'src': 'huangdou', 'sub': 0}, {'code': 'unclassified', 'name': '未分类短剧', 'src': 'duoju89', 'sub': 0}], 'video': [{'code': 'new', 'name': 'New', 'src': 'missav', 'sub': None}, {'code': 'release', 'name': 'Release', 'src': 'missav', 'sub': None}, {'code': 'chinese-subtitle', 'name': 'Chinese Subtitle', 'src': 'missav', 'sub': None}, {'code': 'jap-zhsub', 'name': 'JAP中字', 'src': 'jap', 'sub': None}, {'code': 'jap-ensub', 'name': '英文字幕', 'src': 'jap', 'sub': None}, {'code': 'madou', 'name': 'Madou', 'src': 'missav', 'sub': None}, {'code': 'uncensored-leak', 'name': 'Uncensored', 'src': 'missav', 'sub': None}, {'code': 'jap-decensored', 'name': '無碼破解', 'src': 'jap', 'sub': None}, {'code': 'fc2', 'name': 'FC2', 'src': 'missav', 'sub': None}, {'code': 'genres', 'name': 'Genres', 'src': 'missav', 'sub': None}, {'code': 'monthly-hot', 'name': 'Monthly Hot', 'src': 'missav', 'sub': None}, {'code': 'makers', 'name': 'Makers', 'src': 'missav', 'sub': None}, {'code': 'genres/VR', 'name': 'VR', 'src': 'missav', 'sub': None}, {'code': 'heyzo', 'name': 'HEYZO', 'src': 'missav', 'sub': None}, {'code': 'tokyohot', 'name': 'Tokyo Hot', 'src': 'missav', 'sub': None}, {'code': '1pondo', 'name': '1Pondo', 'src': 'missav', 'sub': None}, {'code': 'caribbeancom', 'name': 'Caribbeancom', 'src': 'missav', 'sub': None}, {'code': 'caribbeancompr', 'name': 'Caribbeancompr', 'src': 'missav', 'sub': None}, {'code': 'siro', 'name': 'SIRO', 'src': 'missav', 'sub': None}, {'code': 'luxu', 'name': 'LUXU', 'src': 'missav', 'sub': None}, {'code': 'twav', 'name': 'TWAV', 'src': 'missav', 'sub': None}, {'code': 'furuke', 'name': 'Furuke', 'src': 'missav', 'sub': None}, {'code': 'klive', 'name': 'K Live', 'src': 'missav', 'sub': None}, {'code': 'clive', 'name': 'C Live', 'src': 'missav', 'sub': None}, {'code': 'today-hot', 'name': 'Today Hot', 'src': 'missav', 'sub': None}, {'code': 'weekly-hot', 'name': 'Weekly Hot', 'src': 'missav', 'sub': None}, {'code': 'monthly-hot', 'name': 'Monthly Hot', 'src': 'missav', 'sub': None}], 'shortv': [{'code': 'all', 'name': '全部（7249）', 'src': 'dongman', 'sub': 0}, {'code': 'Hanime', 'name': 'Hanime（3029）', 'src': 'dongman', 'sub': 0}, {'code': 'NaughtyMachinima', 'name': 'NaughtyMachinima（2679）', 'src': 'dongman', 'sub': 0}, {'code': 'HS日本4K动漫', 'name': 'HS日本4K动漫（1541）', 'src': 'dongman', 'sub': 0}], 'guochan': [], 'heiliao': [{'code': '0', 'name': '最新', 'src': 'huangdou', 'sub': 0}, {'code': '1', 'name': '推荐', 'src': 'huangdou', 'sub': 1}], 'demosaic': [{'code': '1', 'name': '最新更新', 'src': 'demosaic', 'sub': None}, {'code': '2', 'name': '最多人看', 'src': 'demosaic', 'sub': None}, {'code': '3', 'name': '最高评分', 'src': 'demosaic', 'sub': None}, {'code': '4', 'name': '上市新片', 'src': 'demosaic', 'sub': None}], 'joy': [{'code': 'crack', 'name': '中文字幕破解', 'src': 'joy', 'sub': None}, {'code': 'nocode', 'name': '无码中文字幕', 'src': 'joy', 'sub': None}], 'eyny': [{'code': 'free', 'name': '免费', 'src': 'eyny', 'sub': None}, {'code': 'hd', 'name': '高清中字', 'src': 'eyny', 'sub': None}, {'code': 'wm', 'name': '无码中字', 'src': 'eyny', 'sub': None}], 'japthai': [], 'japindo': []}
_G_LOCK = threading.Lock()
_G = {"sid": None, "skey": None, "exp": 0.0, "mods": None, "cats": {}}


def _hmac_sha256(key, msg):
    if not isinstance(key, bytes):
        key = key.encode()
    if not isinstance(msg, bytes):
        msg = msg.encode()
    block = 64
    if len(key) > block:
        key = hashlib.sha256(key).digest()
    key = key + b"\x00" * (block - len(key))
    o = bytes(x ^ 0x5c for x in key)
    i = bytes(x ^ 0x36 for x in key)
    return hashlib.sha256(o + hashlib.sha256(i + msg).digest()).hexdigest()


def _hp_hash(s):
    h = 0x811c9dc5
    for ch in s:
        h ^= ord(ch)
        h = (h * 0x01000193) & 0xFFFFFFFF
    return h


def _hp_pow(chal, nonce):
    h = _hp_hash(chal + ":" + nonce)
    for _ in range(4):
        h = _hp_hash("%08x" % h + chal)
    return "%08x" % h


def _hp_solve(chal, bits):
    try:
        bits = int(bits)
    except Exception:
        bits = 16
    want = "0" * (bits >> 2)
    n = 0
    while n < 20000000:
        nx = "%x" % n
        if _hp_pow(chal, nx).startswith(want):
            return chal + "." + nx
        n += 1
    return ""


def _b64e(s):
    return base64.urlsafe_b64encode(str(s).encode("utf-8")).decode().rstrip("=")


def _b64d(s):
    try:
        k = str(s or "")
        return base64.urlsafe_b64decode((k + "=" * (-len(k) % 4)).encode()).decode("utf-8", "replace")
    except Exception:
        return str(s or "")


class Spider:
    def __init__(self):
        self.site = _BASE
        self.name = "蜜桃视频"
        self.header = {"User-Agent": _UA, "Accept": "application/json"}
        self.s = self.session = self.sess = _rq.Session() if _rq else None
        self._extend = {}
        self.cat_scope = None
        self.cat_href_re = None
        self.list_scope = None
        self.detail_tpl = None
        self.play_tpl = None
        self.m3u8_var = None
        self.search_tpl = None
        self.page_mode = None
        self._dev = None
        self._mods = []
        self._mods_at = 0.0

    def getDependence(self):
        return []

    def manualVideoCheck(self):
        return False

    def isVideoFormat(self, url):
        return bool(url) and re.search(r"(?i)\.(mp4|m3u8|flv|mkv|avi|ts|mov|mpd)(\?.*)?$", str(url)) is not None

    def destroy(self):
        pass

    def action(self, action):
        return {}

    def _dev_id(self):
        if not self._dev:
            self._dev = "".join(random.choice(string.ascii_lowercase + string.digits) for _ in range(12)) \
                + format(int(time.time() * 1000), "x")
        return self._dev

    def _shake_done(self, d):
        if d and d.get("sid") and d.get("skey"):
            _G["sid"] = d["sid"]
            _G["skey"] = d["skey"]
            _G["exp"] = float(d.get("exp") or 0)
            return True
        return False

    def _shake_once(self):
        if _rq is None:
            return self._shake_urllib()
        s = None
        try:
            s = _rq.Session()
            url0 = _BASE + "/api/handshake?dev=" + _quote(self._dev_id())
            h = {"User-Agent": _UA, "Accept": "application/json"}
            kw = {"headers": h, "timeout": _TIMEOUT}
            r = s.get(url0, **kw)
            if r.status_code != 200:
                return False
            try:
                d = r.json()
            except Exception:
                return False
            if not d.get("need_chal"):
                return self._shake_done(d)
            tok = _hp_solve(str(d["need_chal"]), d.get("bits") or 16)
            if not tok:
                return False
            r = s.get(url0 + "&c=" + _quote(tok), **kw)
            if r.status_code != 200:
                return False
            try:
                d = r.json()
            except Exception:
                return False
            return self._shake_done(d)
        except Exception:
            return False
        finally:
            try:
                if s is not None:
                    s.close()
            except Exception:
                pass

    def _shake_urllib(self):
        # 映匣 py 环境可能没有 requests；握手要求同连接，用 http.client 复用一条连接
        conn = None
        try:
            import http.client, ssl
            ctx = ssl.create_default_context()
            ctx.check_hostname = False
            ctx.verify_mode = ssl.CERT_NONE
            import os
            from urllib.parse import urlparse as _up
            _px = os.environ.get("https_proxy") or os.environ.get("HTTPS_PROXY") or ""
            if _px:
                _u = _up(_px)
                conn = http.client.HTTPSConnection(_u.hostname, _u.port or 3128, timeout=_TIMEOUT, context=ctx)
                _auth = {}
                if _u.username:
                    _auth["Proxy-Authorization"] = "Basic " + base64.b64encode(
                        ("%s:%s" % (_u.username, _u.password or "")).encode()).decode()
                conn.set_tunnel("honeypeach.cc", 443, headers=_auth)
            else:
                conn = http.client.HTTPSConnection("honeypeach.cc", 443, timeout=_TIMEOUT, context=ctx)
            path0 = "/api/handshake?dev=" + _quote(self._dev_id())
            h = {"User-Agent": _UA, "Accept": "application/json", "Connection": "keep-alive"}
            def get(path):
                conn.request("GET", path, headers=h)
                resp = conn.getresponse()
                data = resp.read()
                if resp.status != 200:
                    return {}
                return json.loads(data.decode("utf-8", "replace"))
            d = get(path0)
            if not d.get("need_chal"):
                return self._shake_done(d)
            tok = _hp_solve(str(d["need_chal"]), d.get("bits") or 16)
            if not tok:
                return False
            d = get(path0 + "&c=" + _quote(tok))
            return self._shake_done(d)
        except Exception:
            return False
        finally:
            try:
                if conn is not None:
                    conn.close()
            except Exception:
                pass

    def _ensure_auth(self):
        now = time.time()
        if _G["sid"] and _G["skey"] and now < _G["exp"] - 60:
            return True
        with _G_LOCK:
            now = time.time()
            if _G["sid"] and _G["skey"] and now < _G["exp"] - 60:
                return True
            for _ in range(2):
                if self._shake_once():
                    return True
            return False

    def _raw_get(self, url, headers=None, timeout=_TIMEOUT):
        h = dict(self.header)
        if headers:
            h.update(headers)
        if self.s is None:
            h["Accept-Encoding"] = "identity"
        if self.s is not None:
            try:
                r = self.s.get(url, headers=h, timeout=timeout)
                return r.status_code, r.text
            except Exception:
                pass
        # 无 requests 时用 http.client（urllib 读大响应会 IncompleteRead 截断 JSON）
        conn = None
        try:
            import http.client, ssl, os
            from urllib.parse import urlparse as _up
            u = _up(url)
            ctx = ssl.create_default_context()
            ctx.check_hostname = False
            ctx.verify_mode = ssl.CERT_NONE
            px = os.environ.get("https_proxy") or os.environ.get("HTTPS_PROXY") or ""
            if px and u.scheme == "https":
                pu = _up(px)
                conn = http.client.HTTPSConnection(pu.hostname, pu.port or 3128, timeout=timeout, context=ctx)
                auth = {}
                if pu.username:
                    auth["Proxy-Authorization"] = "Basic " + base64.b64encode(
                        ("%s:%s" % (pu.username, pu.password or "")).encode()).decode()
                conn.set_tunnel(u.hostname, u.port or 443, headers=auth)
            elif u.scheme == "https":
                conn = http.client.HTTPSConnection(u.hostname, u.port or 443, timeout=timeout, context=ctx)
            else:
                conn = http.client.HTTPConnection(u.hostname, u.port or 80, timeout=timeout)
            path = u.path + (("?" + u.query) if u.query else "")
            conn.request("GET", path, headers=h)
            resp = conn.getresponse()
            return resp.status, resp.read().decode("utf-8", "replace")
        except Exception:
            return 0, ""
        finally:
            try:
                if conn is not None:
                    conn.close()
            except Exception:
                pass

    def _api(self, path, query=""):
        try:
            self._ensure_auth()
            url = _BASE + path + (("?" + query) if query else "")
            h = {}
            sid, skey = _G["sid"], _G["skey"]
            if sid and skey:
                ts = str(int(time.time()))
                nonce = "".join(random.choice(string.ascii_lowercase + string.digits) for _ in range(8)) \
                    + format(int(time.time() * 1000), "x")
                bh = hashlib.sha256(b"").hexdigest()
                canon = "GET\n%s\n%s\n%s\n%s\n%s\n%s" % (path, query, bh, ts, nonce, sid)
                h = {"X-Hp-Sid": sid, "X-Hp-Ts": ts, "X-Hp-Nonce": nonce,
                     "X-Hp-Sign": _hmac_sha256(bytes.fromhex(skey), canon.encode())}
            st, txt = self._raw_get(url, h)
            if st == 401:
                with _G_LOCK:
                    _G["sid"] = _G["skey"] = None
                    _G["exp"] = 0.0
                self._ensure_auth()
                st, txt = self._raw_get(url, h)
            try:
                return st, json.loads(txt) if txt else {}
            except Exception:
                return st, {}
        except Exception:
            return 0, {}

    def _full(self, u):
        if not u:
            return ""
        u = str(u)
        return u if u.startswith("http") else _BASE + u

    def _enc_id(self, key, iid, src="", sub=""):
        return _b64e("|".join([str(key), str(iid), str(src or ""), str(sub or "")]))

    def _dec_id(self, vid):
        p = (_b64d(vid).split("|") + ["", "", "", ""])[:4]
        return p[0], p[1], p[2], p[3]

    def _enc_play(self, key, iid, ep, src="", sub=""):
        return _b64e("|".join([str(key), str(iid), str(ep), str(src or ""), str(sub or "")]))

    def _dec_play(self, vid):
        p = (_b64d(vid).split("|") + ["", "", "", "", ""])[:5]
        return p[0], p[1], p[2], p[3], p[4]

    def _vod(self, it, key, src="", sub=""):
        iid = it.get("id")
        if iid is None:
            return None
        return {"vod_id": self._enc_id(key, iid, it.get("src") or src, sub),
                "vod_name": str(it.get("title") or ""),
                "vod_pic": self._full(it.get("cover") or ""),
                "vod_remarks": str(it.get("remark") or "")}

    def _get_modules(self):
        now = time.time()
        if _G.get("mods") and now - _G.get("mods_at", 0) < 3600:
            return _G["mods"]
        if self._mods and now - self._mods_at < 3600:
            return self._mods
        st, d = self._api("/api/home", "")
        mods = []
        if isinstance(d, dict):
            for m in d.get("modules") or []:
                if isinstance(m, dict) and m.get("key"):
                    mods.append((str(m["key"]), str(m.get("name") or m["key"])))
        if mods:
            self._mods, self._mods_at = mods, now
            _G["mods"], _G["mods_at"] = mods, now
        return self._mods or mods

    def _cats(self, key):
        if key in _G["cats"]:
            return _G["cats"][key]
        st, d = self._api("/api/cats", "key=%s&v=4" % key)
        cats = []
        if isinstance(d, dict):
            for c in d.get("cats") or []:
                if not isinstance(c, dict):
                    continue
                if (c.get("kind") or "vod") not in ("vod", "tags"):
                    continue
                cats.append({"code": str(c.get("code") or ""), "name": str(c.get("name") or c.get("code") or ""),
                             "src": str(c.get("src") or ""), "sub": c.get("sub")})
        if cats:
            _G["cats"][key] = cats
        return cats

    def init(self, extend=""):
        self._extend = {}
        if isinstance(extend, dict):
            self._extend = extend
        elif isinstance(extend, str) and extend.strip():
            try:
                e = json.loads(extend)
                if isinstance(e, dict):
                    self._extend = e
            except Exception:
                pass

    def homeContent(self, filter=None):
        try:
            # 分类用内置快照秒回，避免握手+12模块分类请求超时；列表/详情仍走实时接口
            mods = _G.get("mods") or _FALLBACK_MODS
            if not _G["cats"]:
                _G["cats"].update(_FALLBACK_CATS)
            classes = []

            def one(km):
                key, mname = km
                out = []
                for c in self._cats(key):
                    if not c["code"]:
                        continue
                    out.append({"type_id": self._enc_id(key, c["code"], c["src"], c["sub"] or ""),
                                "type_name": mname + "·" + c["name"]})
                return out

            if _Pool is not None and len(mods) > 1:
                try:
                    with _Pool(max_workers=min(7, len(mods))) as ex:
                        for out in ex.map(one, mods):
                            classes.extend(out)
                except Exception:
                    for km in mods:
                        classes.extend(one(km))
            else:
                for km in mods:
                    classes.extend(one(km))
            return {"class": classes, "filters": {}}
        except Exception:
            return {"class": [], "filters": {}}

    def homeVideoContent(self):
        try:
            self._ensure_auth()
            for key, _ in self._get_modules():
                st, d = self._api("/api/module", "key=%s&page=1" % key)
                if isinstance(d, dict) and d.get("list"):
                    return {"list": [v for v in
                                     (self._vod(it, key) for it in d["list"][:12]) if v]}
            return {"list": []}
        except Exception:
            return {"list": []}

    def categoryContent(self, tid, pg=1, filter=None, extend=None):
        try:
            pg = int(pg or 1)
        except Exception:
            pg = 1
        try:
            key, cat, src, sub = self._dec_id(tid)
            if not key or not cat:
                return {"list": [], "page": pg, "pagecount": 1, "limit": 20, "total": 0}
            q = "key=%s&cat=%s&page=%d" % (key, _quote(cat), pg)
            if src:
                q += "&src=" + _quote(src)
            if sub not in ("", None):
                q += "&sub=" + _quote(str(sub))
            st, d = self._api("/api/module", q)
            lst = []
            if isinstance(d, dict):
                for it in d.get("list") or []:
                    v = self._vod(it, key, src, sub)
                    if v:
                        lst.append(v)
                pc = int(d.get("pages") or 1)
            else:
                pc = 1
            return {"list": lst, "page": pg, "pagecount": pc, "limit": 20, "total": len(lst)}
        except Exception:
            return {"list": [], "page": pg, "pagecount": 1, "limit": 20, "total": 0}

    def detailContent(self, ids):
        try:
            vid = ids[0] if isinstance(ids, (list, tuple)) and ids else ids
            vid = str(vid or "").strip()
            if vid.startswith("["):
                try:
                    vid = str(json.loads(vid)[0])
                except Exception:
                    vid = vid.split(",")[0].strip("[]\"' ")
            if "$" in vid:
                vid = vid.split("$")[-1].strip()
            key, iid, src, sub = self._dec_id(_unquote(vid))
            if not key or not iid:
                return {"list": []}
            q = ""
            if src:
                q += "src=" + _quote(src)
            if sub not in ("", None):
                q += ("&" if q else "") + "sub=" + _quote(str(sub))
            st, d = self._api("/api/detail/%s/%s" % (key, _quote(str(iid))), q)
            det = (d.get("detail") or {}) if isinstance(d, dict) else {}
            if not det:
                return {"list": []}
            eps = det.get("episodes") or [{"ep": 1, "name": "正片"}]
            lines = []
            for e in eps:
                if not isinstance(e, dict):
                    continue
                ep = e.get("ep", 1)
                name = re.sub(r"[$#]", " ", str(e.get("name") or "第%s集" % ep)).strip() or str(ep)
                lines.append("%s$%s" % (name, self._enc_play(key, iid, ep, src, sub)))
            return {"list": [{"vod_id": vid, "vod_name": str(det.get("title") or ""),
                               "vod_pic": self._full(det.get("cover") or ""),
                               "vod_year": str(det.get("date") or ""),
                               "vod_remarks": ("共%s集" % det.get("ep_count")) if det.get("ep_count") else "",
                               "vod_content": str(det.get("desc") or ""),
                               "type_name": str(det.get("code") or ""),
                               "vod_play_from": "蜜桃",
                               "vod_play_url": "#".join(lines)}]}
        except Exception:
            return {"list": []}

    def searchContent(self, key, quick=False, pg="1"):
        try:
            pg = int(pg or 1)
        except Exception:
            pg = 1
        try:
            kw = str(key or "").strip()
            if not kw:
                return {"list": [], "page": pg}
            mods = [k for k, _ in self._get_modules() if k != "live"] or \
                ["video", "duanju", "caibian", "shortv", "guochan"]

            def one(k):
                st, d = self._api("/api/search", "key=%s&kw=%s&page=%d" % (k, _quote(kw), pg))
                out = []
                if isinstance(d, dict):
                    for it in d.get("list") or []:
                        v = self._vod(it, k)
                        if v:
                            out.append(v)
                return out

            items, seen = [], set()
            if _Pool is not None and len(mods) > 1:
                try:
                    with _Pool(max_workers=min(6, len(mods))) as ex:
                        results = list(ex.map(one, mods))
                except Exception:
                    results = [one(k) for k in mods]
            else:
                results = [one(k) for k in mods]
            for rs in results:
                for v in rs:
                    if v["vod_id"] not in seen:
                        seen.add(v["vod_id"])
                        items.append(v)
            return {"list": items, "page": pg, "pagecount": 1, "limit": len(items), "total": len(items)}
        except Exception:
            return {"list": [], "page": pg}

    def playerContent(self, flag, ids, vipFlags=None):
        try:
            u = ids[0] if isinstance(ids, (list, tuple)) and ids else ids
            u = str(u or "").strip()
            if "$" in u:
                u = u.split("$")[-1].strip()
            key, iid, ep, src, sub = self._dec_play(_unquote(u))
            if not key or not iid:
                return {"parse": 0, "url": "", "header": {}}
            q = ""
            if src:
                q += "src=" + _quote(src)
            if sub not in ("", None):
                q += ("&" if q else "") + "sub=" + _quote(str(sub))
            st, d = self._api("/api/play/%s/%s/%s" % (key, _quote(str(iid)), _quote(str(ep))), q)
            pl = (d.get("play") or {}) if isinstance(d, dict) else {}
            url = str(pl.get("src") or "")
            if not url or pl.get("locked"):
                return {"parse": 0, "url": "", "header": {}}
            return {"parse": 0, "url": self._full(url), "header": {"User-Agent": _UA, "Referer": _BASE + "/"}}
        except Exception:
            return {"parse": 0, "url": "", "header": {}}

    def localProxy(self, param):
        try:
            p = json.loads(param) if isinstance(param, str) else (param or {})
            u = _unquote(p.get("url", ""))
            if not u:
                return [502, "text/plain", b"", {}]
            code, txt = self._raw_get(u if u.startswith("http") else self._full(u),
                                      dict(p.get("header") or {}), 20)
            body = txt.encode("utf-8", "replace") if isinstance(txt, str) else b""
            if code != 200:
                return [502, "text/plain", b"", {}]
            return [200, "application/octet-stream", body, {"Content-Length": str(len(body))}]
        except Exception:
            return [502, "text/plain", b"", {}]
