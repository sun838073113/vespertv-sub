#!/usr/bin/python
# coding=utf-8
# PikPak解析-pikpak - PikPak 网盘（登录）+ 分享链接解析
# v1.1.0 - 2026-12-12
# 导入即用，不用先填 ext：
#   1. 首页点「点这里填分享链接/登录」：贴分享链接直接出列表，
#      或分开填账号密码登录看自己网盘；填完存本机，下次打开还在。
#   2. 也可以去搜索框直接粘贴分享链接（带提取码一起贴，或贴含
#      「提取码: xxxx」的分享文案），搜出来就是文件列表。
# ext 只是备用（源设置里分开填分享链接/账号/密码，宿主组装）：
#   分享链接字符串，或 JSON {"username","password","share"}；
#   ext 非空时以 ext 为准，清空 ext 后用脚本内保存的那份。
# 接口（网页客户端官方接口，沙箱实探 captcha 签名与分享状态）：
#   shield/captcha/init 换匿名/登录 captcha_token（md5 盐链签名）；
#   auth/signin 登录拿 access_token；drive/v1/files 列网盘；
#   drive/v1/files/<id>?usage=FETCH 取网盘文件直链；
#   drive/v1/share + share/detail 列分享；share/file_info 取分享直链。
# 免登录实情：分享只给视频直链，音频往往不给——拿不到明说，
# 不假装能播；登录网盘里的音频有直链，进音乐播放器续播。
# 文件夹条目 vod_tag=folder，宿主点开走 categoryContent 逐层展开。
# 凭据与 token 只在内存里用，绝不打印、不进日志；失败只说原因，
# 不回显密码。
import hashlib
import json
import re
import time
from urllib.parse import quote, unquote

import requests
from base.spider import Spider

CLIENT_ID = "YUMx5nI8ZU8Ap8pm"
CLIENT_SECRET = "dbw2OtmVEeuUvIptb1Coyg"
CLIENT_VERSION = "2.0.0"
PACKAGE_NAME = "mypikpak.com"
API_HOST = "https://api-drive.mypikpak.com"
USER_HOST = "https://user.mypikpak.com"
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/117.0.0.0 Safari/537.36")
SALTS = [
    "C9qPpZLN8ucRTaTiUMWYS9cQvWOE", "+r6CQVxjzJV6LCV", "F", "pFJRC",
    "9WXYIDGrwTCz2OiVlgZa90qpECPD6olt", "/750aCr4lm/Sly/c", "RB+DT/gZCrbV",
    "", "CyLsf7hdkIRxRm215hl", "7xHvLi2tOYP0Y92b", "ZGTXXxu8E/MIWaEDB+Sm/",
    "1UI3", "E7fP5Pfijd+7K+t6Tg/NhuLq0eEUVChpJSkrKxpO",
    "ihtqpG6FMt65+Xk+tWUH2", "NhXXU9rg4XXdzo7u5o",
]
AUDIO_EXTS = (".mp3", ".flac", ".ogg", ".oga", ".m4a", ".m4b", ".wav",
              ".aac", ".opus", ".wma", ".ape", ".aiff", ".aif", ".alac")
VIDEO_EXTS = (".mp4", ".mkv", ".mov", ".webm", ".avi", ".m4v", ".ts",
              ".m2ts", ".flv", ".wmv", ".mpg", ".mpeg", ".3gp", ".rmvb",
              ".ogv", ".f4v", ".vob")


def _md5(s):
    return hashlib.md5(s.encode("utf-8")).hexdigest()


def _kind_of(name, drive_kind=""):
    if drive_kind == "drive#folder":
        return "folder"
    low = (name or "").lower()
    if low.endswith(AUDIO_EXTS):
        return "audio"
    if low.endswith(VIDEO_EXTS):
        return "video"
    return "other"


def _size_text(n):
    try:
        n = int(n or 0)
    except Exception:
        return ""
    if n <= 0:
        return ""
    if n < 1024 * 1024:
        return "%.0f KB" % (n / 1024.0)
    if n < 1024 * 1024 * 1024:
        return "%.1f MB" % (n / 1048576.0)
    return "%.2f GB" % (n / 1073741824.0)


def _parse_share(raw):
    """分享链接/文案 -> (share_id, parent_id, pass_code)，认不出回空 id。"""
    s = (raw or "").strip()
    if not s:
        return "", "", ""
    m = re.search(r"pass_code=([A-Za-z0-9]{4,16})", s)
    pass_code = m.group(1) if m else ""
    if not pass_code:
        m = re.search(r"(?:提取码|密码|口令)[:：\s]*([A-Za-z0-9]{4})", s)
        pass_code = m.group(1) if m else ""
    m = re.search(r"(?:mypikpak\.(?:com|net)|pikpak\.com)/s/([A-Za-z0-9_-]{6,64})"
                  r"(?:/([A-Za-z0-9_-]{6,64}))?", s, re.I)
    if m:
        return m.group(1), m.group(2) or "", pass_code
    bare = s.split()[0].strip() if s.split() else ""
    if re.fullmatch(r"[A-Za-z0-9_-]{6,64}", bare):
        return bare, "", pass_code
    return "", "", pass_code


class Spider(Spider):
    def __init__(self):
        super().__init__()
        self.name = "PikPak解析"
        self.username = ""
        self.password = ""
        self.share_id = ""
        self.share_parent = ""
        self.share_raw = ""
        self.pass_code = ""
        self._ext_set = False
        self.pass_code_token = ""
        self.share_title = ""
        self.captcha_token = ""
        self.access_token = ""
        self.refresh_token = ""
        self.user_id = ""
        self.device_id = _md5("rocket-pikpak-device")
        self._session = None
        self._login_error = ""
        self._cache = {}  # (scope,parent) -> entries

    def getName(self):
        return self.name

    # ---------- 状态：脚本内输入保存 / ext 备用 ----------
    def _store_get(self, key):
        try:
            local = getattr(self, "local", None)
            if local is not None and hasattr(local, "get"):
                return local.get(key, "") or ""
        except Exception:
            pass
        return ""

    def _store_set(self, key, value):
        try:
            local = getattr(self, "local", None)
            if local is not None and hasattr(local, "set"):
                local.set(key, value)
        except Exception:
            pass

    def _store_delete(self, key):
        try:
            local = getattr(self, "local", None)
            if local is not None and hasattr(local, "delete"):
                local.delete(key)
        except Exception:
            pass

    def _save_state(self):
        # 只存本机（宿主每源独立 local KV，删源连目录一起清）；
        # 凭据不打印、不进日志。
        self._store_set("pikpak_share", self.share_raw)
        self._store_set("pikpak_username", self.username)
        self._store_set("pikpak_password", self.password)

    def _reset_session(self):
        self.captcha_token = ""
        self.access_token = ""
        self.refresh_token = ""
        self.pass_code_token = ""
        self.user_id = ""
        self._login_error = ""
        self._cache = {}

    def _apply_share(self, raw):
        sid, parent, code = _parse_share(raw)
        if not sid:
            return False
        self.share_id, self.share_parent, self.pass_code = sid, parent, code
        self.share_raw = (raw or "").strip()
        self.pass_code_token = ""
        self._cache = {k: v for k, v in self._cache.items()
                       if k[0] != "share"}
        return True

    def _apply_account(self, username, password):
        self.username = (username or "").strip()
        self.password = password or ""
        if self.username:
            self.device_id = _md5("rocket-pikpak-" + self.username)
        self._reset_session()

    def init(self, extend=""):
        ext = (extend or "").strip()
        self._ext_set = bool(ext)
        if ext.startswith("{"):
            try:
                cfg = json.loads(ext)
            except Exception:
                cfg = {}
            if isinstance(cfg, dict):
                self.username = str(cfg.get("username") or "").strip()
                self.password = str(cfg.get("password") or "")
                share = str(cfg.get("share") or cfg.get("share_url") or "")
                self.share_id, self.share_parent, self.pass_code = _parse_share(share)
                self.share_raw = share.strip()
                if not self.pass_code:
                    self.pass_code = str(cfg.get("pass_code") or "")
        elif ext:
            self.share_id, self.share_parent, self.pass_code = _parse_share(ext)
            self.share_raw = ext
        else:
            # 没填 ext：用脚本内输入保存的那份（导入即用、关掉重开还在）
            self.username = str(self._store_get("pikpak_username") or "").strip()
            self.password = str(self._store_get("pikpak_password") or "")
            raw = str(self._store_get("pikpak_share") or "")
            if raw:
                self.share_id, self.share_parent, self.pass_code = _parse_share(raw)
                self.share_raw = raw
        if self.username:
            # 设备号跟账号走（只取 md5，不落明文）
            self.device_id = _md5("rocket-pikpak-" + self.username)
        return True

    def isVideoFormat(self, url):
        low = (url or "").lower()
        return any(e in low for e in VIDEO_EXTS + AUDIO_EXTS + (".m3u8",))

    def manualVideoCheck(self):
        return False

    # ---------- HTTP 基础 ----------
    def _sess(self):
        if self._session is None:
            self._session = requests.Session()
        return self._session

    def _headers(self, auth=False):
        h = {
            "User-Agent": UA,
            "X-Client-ID": CLIENT_ID,
            "X-Device-ID": self.device_id,
            "X-Captcha-Token": self.captcha_token,
            "Accept": "application/json",
        }
        if auth and self.access_token:
            h["Authorization"] = "Bearer " + self.access_token
        return h

    def _req(self, method, url, body=None, auth=False):
        """回 (json_dict, error_text)。错误只带服务端原话，不带凭据。"""
        try:
            resp = self._sess().request(
                method, url, json=body, headers=self._headers(auth),
                timeout=25)
        except Exception as e:
            return None, "连不上 PikPak（%s），开 VPN 或选个节点再试" % type(e).__name__
        try:
            data = resp.json()
        except Exception:
            return None, "PikPak 回了认不出的数据（HTTP %d）" % resp.status_code
        return data, ""

    def _captcha_sign(self, ts):
        cur = CLIENT_ID + CLIENT_VERSION + PACKAGE_NAME + self.device_id + str(ts)
        for salt in SALTS:
            cur = _md5(cur + salt)
        return "1." + cur

    def _refresh_captcha(self, action, meta_extra=None):
        ts = int(time.time() * 1000)
        meta = {
            "client_version": CLIENT_VERSION,
            "package_name": PACKAGE_NAME,
            "user_id": self.user_id or "",
            "timestamp": str(ts),
            "captcha_sign": self._captcha_sign(ts),
        }
        if meta_extra:
            meta = dict(meta_extra)
        body = {
            "action": action,
            "captcha_token": self.captcha_token,
            "client_id": CLIENT_ID,
            "device_id": self.device_id,
            "meta": meta,
            "redirect_uri": "",
        }
        data, err = self._req(
            "POST", USER_HOST + "/v1/shield/captcha/init?client_id=" + CLIENT_ID,
            body)
        if err:
            return err
        token = (data or {}).get("captcha_token") or ""
        if not token:
            if (data or {}).get("url"):
                return "PikPak 要求人机验证，这次被拦。换个节点或稍后再试"
            return "PikPak 没发验证令牌：" + self._err_text(data)
        self.captcha_token = token
        return ""

    def _err_text(self, data):
        if not isinstance(data, dict):
            return "未知原因"
        text = str(data.get("error_description") or data.get("error")
                   or "未知原因")
        # 服务端错误可能回显账号标识，一律脱敏，凭据不进界面与日志
        for secret in (self.username, self.password):
            if secret:
                text = text.replace(secret, "***")
        return text[:200]

    def _authed_get(self, url, action, auth=False):
        """带 captcha 的 GET：error_code 9 刷令牌重试一次，10 明说频繁。"""
        if not self.captcha_token:
            err = self._refresh_captcha(action)
            if err:
                return None, err
        data, err = self._req("GET", url, auth=auth)
        if err:
            return None, err
        code = (data or {}).get("error_code") or 0
        if code == 9:
            err = self._refresh_captcha(action)
            if err:
                return None, err
            data, err = self._req("GET", url, auth=auth)
            if err:
                return None, err
            code = (data or {}).get("error_code") or 0
        if code == 10:
            return None, "PikPak 说操作太频繁，稍等一会儿再试"
        if code:
            return None, "PikPak 拒绝了这次请求：" + self._err_text(data)
        return data, ""

    # ---------- 登录 ----------
    def _login(self):
        if self.access_token:
            return ""
        if self._login_error:
            return self._login_error
        if not self.username or not self.password:
            self._login_error = ("还没登录：点「点这里填分享链接/登录」"
                                 "填账号密码，或贴分享链接看分享")
            return self._login_error
        # 登录 captcha 的 meta 带账号标识（邮箱/手机号/用户名三选一）
        if re.fullmatch(r"\w+([-+.]\w+)*@\w+([-.]\w+)*\.\w+([-.]\w+)*",
                        self.username):
            meta = {"email": self.username}
        elif 11 <= len(self.username) <= 18 and self.username.replace("+", "").isdigit():
            meta = {"phone_number": self.username}
        else:
            meta = {"username": self.username}
        ts = int(time.time() * 1000)
        meta.update({
            "client_version": CLIENT_VERSION,
            "package_name": PACKAGE_NAME,
            "user_id": "",
            "timestamp": str(ts),
            "captcha_sign": self._captcha_sign(ts),
        })
        err = self._refresh_captcha("POST:/v1/auth/signin", meta_extra=meta)
        if err:
            self._login_error = err
            return err
        body = {
            "captcha_token": self.captcha_token,
            "client_id": CLIENT_ID,
            "client_secret": CLIENT_SECRET,
            "username": self.username,
            "password": self.password,
        }
        data, err = self._req(
            "POST", USER_HOST + "/v1/auth/signin?client_id=" + CLIENT_ID, body)
        if err:
            self._login_error = err
            return err
        if (data or {}).get("error_code"):
            # 只说归类后的原因：服务端原文是调试转储且可能回显账号，
            # 不原样上屏、不回显密码
            raw = self._err_text(data).lower()
            if "review" in raw or "captcha" in raw or "verify" in raw:
                why = "PikPak 要求人机验证或触发风控，换个节点/网络或稍后再试"
            elif "password" in raw or "credential" in raw or "invalid" in raw:
                why = "账号或密码不对，点「换链接/账号」重填"
            elif "not found" in raw or "not exist" in raw:
                why = "账号不存在，点「换链接/账号」核对账号"
            else:
                why = "PikPak 拒绝登录（error_code %s）" % data.get("error_code")
            self._login_error = "登录失败：" + why
            return self._login_error
        self.access_token = (data or {}).get("access_token") or ""
        self.refresh_token = (data or {}).get("refresh_token") or ""
        self.user_id = str((data or {}).get("sub") or "")
        if not self.access_token:
            self._login_error = "登录失败：PikPak 没回登录令牌"
            return self._login_error
        return ""

    def _refresh_access(self):
        if not self.refresh_token:
            self.access_token = ""
            self._login_error = ""
            return self._login()
        body = {
            "client_id": CLIENT_ID,
            "client_secret": CLIENT_SECRET,
            "grant_type": "refresh_token",
            "refresh_token": self.refresh_token,
        }
        data, err = self._req(
            "POST", USER_HOST + "/v1/auth/token?client_id=" + CLIENT_ID, body)
        if err or (data or {}).get("error_code"):
            self.access_token = ""
            self.refresh_token = ""
            self._login_error = ""
            return self._login()
        self.access_token = (data or {}).get("access_token") or ""
        self.refresh_token = (data or {}).get("refresh_token") or self.refresh_token
        self.user_id = str((data or {}).get("sub") or self.user_id)
        return "" if self.access_token else "登录令牌刷新失败"

    # ---------- 列表 ----------
    @staticmethod
    def _entries(files):
        out = []
        for f in files or []:
            fid = str(f.get("id") or "")
            name = str(f.get("name") or "")
            if not fid or not name:
                continue
            out.append({
                "id": fid,
                "name": name,
                "kind": _kind_of(name, str(f.get("kind") or "")),
                "size": f.get("size") or 0,
                "thumb": str(f.get("thumbnail_link") or ""),
            })
        out.sort(key=lambda e: (0 if e["kind"] == "folder" else 1,
                                e["name"].lower()))
        return out

    def _list_drive(self, parent_id):
        err = self._login()
        if err:
            return None, err
        entries = []
        page_token = ""
        for _ in range(10):
            q = ("parent_id=%s&thumbnail_size=SIZE_LARGE&with_audit=true"
                 "&limit=100&filters=%s&page_token=%s" % (
                     quote(parent_id, safe=""),
                     quote('{"phase":{"eq":"PHASE_TYPE_COMPLETE"},'
                           '"trashed":{"eq":false}}', safe=""),
                     quote(page_token, safe="")))
            data, err = self._authed_get(
                API_HOST + "/drive/v1/files?" + q, "GET:/drive/v1/files",
                auth=True)
            if err:
                return None, err
            if (data or {}).get("error_code") in (4121, 4122, 16):
                err = self._refresh_access()
                if err:
                    return None, err
                continue
            entries.extend(self._entries((data or {}).get("files")))
            page_token = str((data or {}).get("next_page_token") or "")
            if not page_token:
                break
        return entries, ""

    def _share_status_error(self, data):
        status = str((data or {}).get("share_status") or "")
        text = str((data or {}).get("share_status_text") or "")
        if status in ("OK", ""):
            return ""
        known = {
            "NOT_FOUND": "这个分享不存在或已被删除，检查链接是不是贴全了",
            "PASS_CODE_EMPTY": "这个分享要提取码：重新粘贴带提取码的分享链接",
            "PASS_CODE_ERROR": "提取码不对，核对后再填",
            "EXPIRED": "这个分享已过期，让分享的人重新发一条",
            "SHARE_EXPIRED": "这个分享已过期，让分享的人重新发一条",
            "DELETED": "这个分享已被删除",
            "SHARE_DELETED": "这个分享已被删除",
            "FORBIDDEN": "这个分享被 PikPak 限制访问，免登录解析不了",
            "BANNED": "这个分享被 PikPak 限制访问，免登录解析不了",
        }
        if status in known:
            return known[status]
        return "PikPak 回了状态 %s%s，这个分享现在解析不了" % (
            status, "（%s）" % text if text else "")

    def _open_share(self):
        """打开分享拿 pass_code_token 与标题；回 (根目录 entries, error)。"""
        if not self.share_id:
            return None, ("还没填分享链接：点「点这里填分享链接/登录」"
                          "粘贴，或去搜索框直接粘贴分享链接")
        q = ("share_id=%s&pass_code=%s&thumbnail_size=SIZE_LARGE&limit=100"
             % (quote(self.share_id, safe=""), quote(self.pass_code, safe="")))
        data, err = self._authed_get(
            API_HOST + "/drive/v1/share?" + q, "GET:/drive/v1/share")
        if err:
            return None, err
        err = self._share_status_error(data)
        if err:
            return None, err
        if (data or {}).get("pass_code_token"):
            self.pass_code_token = str(data["pass_code_token"])
        self.share_title = str((data or {}).get("title") or "") or "PikPak 分享"
        return self._entries((data or {}).get("files")), ""

    def _list_share(self, parent_id):
        if not parent_id:
            entries, err = self._open_share()
            if err:
                return None, err
            if not self.share_parent:
                return entries, ""
            parent_id = self.share_parent
        if not self.pass_code_token:
            _, err = self._open_share()
            if err:
                return None, err
        entries = []
        page_token = ""
        for _ in range(10):
            q = ("parent_id=%s&share_id=%s&thumbnail_size=SIZE_LARGE"
                 "&with_audit=true&limit=100&filters=%s&page_token=%s"
                 "&pass_code_token=%s" % (
                     quote(parent_id, safe=""),
                     quote(self.share_id, safe=""),
                     quote('{"phase":{"eq":"PHASE_TYPE_COMPLETE"},'
                           '"trashed":{"eq":false}}', safe=""),
                     quote(page_token, safe=""),
                     quote(self.pass_code_token, safe="")))
            data, err = self._authed_get(
                API_HOST + "/drive/v1/share/detail?" + q,
                "GET:/drive/v1/share/detail")
            if err:
                return None, err
            err = self._share_status_error(data)
            if err:
                return None, err
            if (data or {}).get("pass_code_token"):
                self.pass_code_token = str(data["pass_code_token"])
            entries.extend(self._entries((data or {}).get("files")))
            page_token = str((data or {}).get("next_page_token") or "")
            if not page_token:
                break
        return entries, ""

    def _scope_fp(self, scope):
        if scope == "share":
            return self.share_id
        return _md5(self.username)[:8] if self.username else ""

    def _list(self, scope, parent_id):
        key = (scope, self._scope_fp(scope), parent_id)
        if key in self._cache:
            return self._cache[key], ""
        if scope == "drive":
            entries, err = self._list_drive(parent_id)
        else:
            entries, err = self._list_share(parent_id)
        if not err and entries is not None:
            self._cache[key] = entries
        return entries, err

    # ---------- 宿主契约 ----------
    def _tid(self, scope, parent_id):
        # 分类 id 带状态指纹：换了分享/账号，宿主列表缓存不会串旧的
        return "%s|%s|%s" % (scope, self._scope_fp(scope), parent_id or "")

    def _root_parent(self, scope):
        return self.share_parent if scope == "share" else ""

    def homeContent(self, filter=False):
        classes = []
        if self.username:
            classes.append({"type_id": self._tid("drive", ""),
                            "type_name": "我的网盘"})
        if self.share_id:
            classes.append({"type_id": self._tid("share", ""),
                            "type_name": "分享文件"})
        if classes:
            classes.append({"type_id": "input|", "type_name": "换链接/账号"})
        else:
            classes.append({"type_id": "input|",
                            "type_name": "点这里填分享链接/登录"})
        return {"class": classes}

    def homeVideoContent(self):
        if not self.username and not self.share_id:
            return {"list": self._input_items()}
        scope = "drive" if self.username else "share"
        result = self.categoryContent(self._tid(scope, ""), 1, False, {})
        return {"list": result.get("list", [])}

    @staticmethod
    def _error_item(text):
        return {"vod_id": "error|" + quote(text, safe=""),
                "vod_name": "⚠ " + text, "vod_pic": "",
                "vod_remarks": "PikPak解析"}

    @staticmethod
    def _info_item(text):
        return {"vod_id": "error|" + quote(text, safe=""),
                "vod_name": text, "vod_pic": "",
                "vod_remarks": "PikPak解析"}

    def _input_items(self):
        """脚本内输入入口（宿主 action 输入卡）：点开弹输入框，
        填完走 action() 保存并直接出列表，不依赖 ext 设置。"""
        share_cfg = {
            "actionId": "pikpak_share", "type": "input",
            "title": "粘贴 PikPak 分享链接",
            "msg": "贴分享链接或整段分享文案（带提取码一起贴），填完直接出文件列表，并存本机下次还在。",
            "tip": "https://mypikpak.com/s/...",
            "id": "share",
            "input": [{"id": "share", "name": "分享链接",
                       "tip": "贴分享链接或整段分享文案", "value": ""}],
        }
        login_cfg = {
            "actionId": "pikpak_login", "type": "multiInput",
            "title": "登录我的 PikPak 网盘",
            "msg": "账号密码分开填，只存本机、不进日志；填完直接出网盘文件。",
            "input": [
                {"id": "username", "name": "账号（邮箱/手机号）",
                 "tip": "PikPak 账号", "value": self.username},
                {"id": "password", "name": "密码",
                 "tip": "PikPak 密码", "value": ""},
            ],
        }
        items = [
            {"vod_id": json.dumps(share_cfg, ensure_ascii=False),
             "vod_name": "🔗 粘贴分享链接解析", "vod_pic": "",
             "vod_remarks": "点这里填 · 填完直接出列表", "vod_tag": "action"},
            {"vod_id": json.dumps(login_cfg, ensure_ascii=False),
             "vod_name": "👤 登录我的网盘", "vod_pic": "",
             "vod_remarks": "账号密码分开填 · 只存本机", "vod_tag": "action"},
        ]
        if self.username or self.share_id:
            what = []
            if self.username:
                what.append("已登录网盘")
            if self.share_id:
                what.append("已保存分享链接")
            items.append(self._info_item("当前：" + " · ".join(what)
                                         + "（点上面两条可换）"))
            clear_cfg = {"actionId": "pikpak_clear"}
            items.append(
                {"vod_id": json.dumps(clear_cfg, ensure_ascii=False),
                 "vod_name": "🗑 清除已保存的链接/账号", "vod_pic": "",
                 "vod_remarks": "清掉本机保存，回到未填状态",
                 "vod_tag": "action"})
        items.append(self._info_item(
            "也可以去搜索框直接粘贴分享链接，搜出来就是文件列表"))
        return items

    def _items(self, scope, parent_id, entries):
        items = []
        for e in entries:
            if e["kind"] == "folder":
                items.append({
                    "vod_id": self._tid(scope, e["id"]),
                    "vod_name": "📁 " + e["name"],
                    "vod_pic": e["thumb"],
                    "vod_remarks": "文件夹",
                    "vod_tag": "folder",
                })
            elif e["kind"] in ("video", "audio"):
                items.append({
                    "vod_id": "file|%s|%s|%s|%s|%s" % (
                        scope, self._scope_fp(scope), parent_id,
                        e["id"], e["kind"]),
                    "vod_name": e["name"],
                    "vod_pic": e["thumb"],
                    "vod_remarks": ("音乐 · " if e["kind"] == "audio"
                                    else "视频 · ") + _size_text(e["size"]),
                    "vod_tag": e["kind"],
                })
            else:
                items.append({
                    "vod_id": "other|" + quote(e["name"], safe=""),
                    "vod_name": e["name"],
                    "vod_pic": e["thumb"],
                    "vod_remarks": "文件 · " + _size_text(e["size"]),
                })
        return items

    def _page(self, items):
        return {"list": items, "page": 1, "pagecount": 1,
                "limit": len(items), "total": len(items)}

    def _scope_page(self, scope, parent_id):
        entries, err = self._list(scope, parent_id)
        if err:
            return self._page([self._error_item(err)] + self._input_items())
        items = self._items(scope, parent_id, entries)
        if not items:
            items = [self._error_item("这个文件夹是空的")]
        return self._page(items)

    def categoryContent(self, tid, pg, filter, extend):
        tid = str(tid or "")
        if tid.startswith("input") or tid.startswith("help"):
            return self._page(self._input_items())
        parts = tid.split("|")
        scope = parts[0] if parts else ""
        if scope not in ("drive", "share"):
            if not self.username and not self.share_id:
                return self._page(self._input_items())
            scope = "drive" if self.username else "share"
            parent_id = ""
        elif len(parts) >= 3:
            # 新格式 scope|指纹|parent；指纹对不上（换过链接/账号）
            # 就回当前根目录，不拿旧 parent 串新状态
            parent_id = parts[2] if parts[1] == self._scope_fp(scope) else ""
        elif len(parts) == 2:
            parent_id = parts[1]  # 旧格式 scope|parent
        else:
            parent_id = ""
        return self._scope_page(scope, parent_id)

    def action(self, command):
        """脚本内输入回传（宿主输入框填完调这里）：保存并直接出列表。
        凭据只进本机保存，绝不回显、不进日志。"""
        action_id = ""
        values = {}
        raw = str(command or "").strip()
        if raw.startswith("{"):
            try:
                payload = json.loads(raw)
            except Exception:
                payload = {}
            if isinstance(payload, dict):
                action_id = str(payload.get("actionId") or "")
                for entry in payload.get("input") or []:
                    if isinstance(entry, dict) and entry.get("id"):
                        values[str(entry["id"])] = str(entry.get("value") or "")
                val = payload.get("value")
                if isinstance(val, dict):
                    for k, v in val.items():
                        values.setdefault(str(k), str(v or ""))
                elif isinstance(val, str) and val:
                    values.setdefault(str(payload.get("id") or "text"), val)
        else:
            action_id = raw
        if action_id == "pikpak_share":
            share = values.get("share") or values.get("text") or ""
            if not self._apply_share(share):
                return {"list": [self._error_item(
                    "没认出分享链接：贴 mypikpak.com/s/... 整条链接，"
                    "带提取码一起贴")] + self._input_items()}
            self._save_state()
            return {"list": self._scope_page("share", "")["list"]}
        if action_id == "pikpak_login":
            username = values.get("username") or ""
            password = values.get("password") or ""
            if not username.strip() or not password:
                return {"list": [self._error_item(
                    "账号和密码都要填")] + self._input_items()}
            self._apply_account(username, password)
            self._save_state()
            return {"list": self._scope_page("drive", "")["list"]}
        if action_id == "pikpak_clear":
            self._store_delete("pikpak_share")
            self._store_delete("pikpak_username")
            self._store_delete("pikpak_password")
            if self._ext_set:
                return {"list": [self._info_item(
                    "脚本内保存已清；但源设置 ext 里还填着，"
                    "现在仍以 ext 为准，要彻底清去源设置里清空 ext")]
                    + self._input_items()}
            self.username = ""
            self.password = ""
            self.share_id = ""
            self.share_parent = ""
            self.share_raw = ""
            self.pass_code = ""
            self._reset_session()
            return {"list": []}
        return {"toast": ""}

    def detailContent(self, ids):
        raw = str(ids[0]).strip() if ids else ""
        if raw.startswith("error|") or raw.startswith("other|"):
            text = unquote(raw.split("|", 1)[1])
            vod = {"vod_id": raw, "vod_name": text, "vod_pic": "",
                   "vod_content": text, "vod_play_from": "PikPak解析",
                   "vod_play_url": ""}
            return {"list": [vod]}
        parts = raw.split("|")
        if len(parts) == 6 and parts[0] == "file":
            _, scope, _fp, parent_id, file_id, kind = parts
        elif len(parts) == 5 and parts[0] == "file":
            _, scope, parent_id, file_id, kind = parts
        else:
            vod = {"vod_id": raw, "vod_name": "PikPak解析", "vod_pic": "",
                   "vod_content": "条目认不出，返回列表重新打开",
                   "vod_play_from": "PikPak解析", "vod_play_url": ""}
            return {"list": [vod]}
        entries, err = self._list(scope, parent_id)
        if err:
            vod = {"vod_id": raw, "vod_name": "⚠ " + err, "vod_pic": "",
                   "vod_content": err, "vod_play_from": "PikPak解析",
                   "vod_play_url": ""}
            return {"list": [vod]}
        # 同文件夹同类文件做选集/队列（音乐续播、视频连播）
        siblings = [e for e in entries if e["kind"] == kind]
        current = next((e for e in siblings if e["id"] == file_id), None)
        if current is None:
            siblings = [e for e in entries if e["id"] == file_id] or siblings
            current = siblings[0] if siblings else None
        if current is None:
            vod = {"vod_id": raw, "vod_name": "文件不在了", "vod_pic": "",
                   "vod_content": "这个文件可能已被删除或移动",
                   "vod_play_from": "PikPak解析", "vod_play_url": ""}
            return {"list": [vod]}
        # 点选的那条排第一，队列从它开始续播
        siblings.sort(key=lambda e: 0 if e["id"] == file_id else 1)
        eps = []
        for e in siblings:
            nm = e["name"].replace("#", " ").replace("$", " ")
            eps.append("%s$play|%s|%s|%s" % (nm, scope, e["id"], e["kind"]))
        title = current["name"]
        if kind == "audio":
            title = re.sub(r"\.[A-Za-z0-9]+$", "", title)
        vod = {
            "vod_id": raw,
            "vod_name": title,
            "vod_pic": current["thumb"],
            "type_name": "音乐" if kind == "audio" else "视频",
            "vod_remarks": ("音乐" if kind == "audio" else "视频")
                           + " · " + _size_text(current["size"]),
            "vod_content": ("来源：PikPak %s\n%s" % (
                "网盘" if scope == "drive" else "分享",
                "进音乐播放器后台续播" if kind == "audio" else "在线播放")),
            "vod_play_from": "PikPak" + ("音乐" if kind == "audio" else ""),
            "vod_play_url": "#".join(eps),
        }
        return {"list": [vod]}

    def searchContent(self, key, quick, pg="1"):
        raw = str(key or "").strip()
        if not raw:
            return self._page([])
        # 搜索框直接粘贴分享链接：认出就保存并出文件列表（导入即用）
        if "/s/" in raw and _parse_share(raw)[0]:
            if self._apply_share(raw):
                self._save_state()
                return self._scope_page("share", "")
        if not self.username and not self.share_id:
            return self._page(self._input_items())
        needle = raw.lower()
        items = []
        scopes = []
        if self.username:
            scopes.append("drive")
        if self.share_id:
            scopes.append("share")
        for scope in scopes:
            parent_id = self._root_parent(scope)
            entries, err = self._list(scope, parent_id)
            if err:
                continue
            matched = [e for e in entries if needle in e["name"].lower()]
            items.extend(self._items(scope, parent_id, matched))
        return self._page(items)

    # ---------- 取链播放 ----------
    @staticmethod
    def _pick_link(info):
        direct = str((info or {}).get("web_content_link") or "")
        if direct.startswith("http"):
            return direct
        best, best_h = "", -1
        for m in (info or {}).get("medias") or []:
            url = str(((m or {}).get("link") or {}).get("url") or "")
            if not url.startswith("http"):
                continue
            h = int(((m or {}).get("video") or {}).get("height") or 0)
            if h > best_h:
                best, best_h = url, h
        return best

    def _file_link(self, scope, file_id, kind):
        if scope == "drive":
            err = self._login()
            if err:
                return "", err
            url = (API_HOST + "/drive/v1/files/" + quote(file_id, safe="")
                   + "?usage=FETCH")
            data, err = self._authed_get(url, "GET:/drive/v1/files", auth=True)
            if err:
                return "", err
            link = self._pick_link(data)
        else:
            if not self.pass_code_token:
                _, err = self._open_share()
                if err:
                    return "", err
            q = ("share_id=%s&file_id=%s&pass_code_token=%s" % (
                quote(self.share_id, safe=""), quote(file_id, safe=""),
                quote(self.pass_code_token, safe="")))
            data, err = self._authed_get(
                API_HOST + "/drive/v1/share/file_info?" + q,
                "GET:/drive/v1/share/file_info")
            if err:
                return "", err
            link = self._pick_link((data or {}).get("file_info") or {})
        if link:
            return link, ""
        if scope == "share" and kind == "audio":
            return "", ("PikPak 免登录不给音频直链（只给视频），这首播不了；"
                        "登录网盘里的音频可以播")
        if kind == "video":
            return "", "这个视频 PikPak 没给直链（可能还在转码或被限制）"
        return "", "这个文件拿不到直链，播不了"

    def playerContent(self, flag, id, vipFlags):
        raw = str(id or "").strip()
        parts = raw.split("|")
        if len(parts) != 4 or parts[0] != "play":
            return {"parse": 0, "url": "", "header": ""}
        _, scope, file_id, kind = parts
        link, err = self._file_link(scope, file_id, kind)
        if not link:
            # 取不到直链不假装：url 空，原因进 msg（宿主不认也不影响）
            return {"parse": 0, "url": "", "header": "", "msg": err}
        return {
            "parse": 0,
            "url": link,
            "header": "User-Agent: %s\nReferer: https://mypikpak.com/" % UA,
        }
