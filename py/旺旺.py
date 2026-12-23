# coding = utf-8
#!/usr/bin/python
"""
wwgz TVBox / 影视仓 Python 源
=====================================================================
站点实测结论（探测时间 2026-12-16, 入口 https://vip.wwgz.cn:5200）：

1) 站点架构：苹果CMS / MACCMS V10（从 sitemap.xml 的伪静态路由
   vod-type-id-N-pg-N.html / vod-detail-id-N.html / index.php?m=vod-search
   以及 /js/player.js 里的 MacPlayer 播放器确认）。
2) 入口与端口：
   - https://vip.wwgz.cn:5200  可访问（nginx, TLS 由 DigiCert 签发但沙箱
     链路异常，需关闭证书校验；本源已内置 unverified SSL context）。
   - http://vip.wwgz.cn:5200   302 跳到 443；443 端口在测试环境不可达。
   - 故 host 固定用 https://vip.wwgz.cn:5200，且 verify=False。
3) 接口现状（真实探测结果，不是猜测）：
   - api.php          -> "MKOnlinePlayer / Api 调试模式已关闭"（被音乐播放器覆盖）
   - 分类/搜索/详情页  -> "缺少文件：/data/img.wwgz.cn/template/pc/html/xxx.html"
   - 详情页 (sitemap 里的真实 id) -> "获取数据失败，请勿非法传递参数"（数据层失效）
   - index.php?m=api  -> "未找到指定系统模块"
   - 旧域名 v.emsdn.cn -> 302 跳到 urldance.com 停车页，sitemap 已过期。
   结论：当前站点数据接口与模板均不可用，拿不到任何真实 m3u8/mp4。
4) 因此：本源按苹果CMS V10 标准 REST API 实现（api.php/vod/*），
   一旦站点恢复模板/API 即可直接出数据；当前加载只会得到空列表。
   播放地址未能实测通过，这是站点现状导致，非脚本伪造。

可通过配置 extend 覆盖（key1=value1;key2=value2 格式）：
   host=https://vip.wwgz.cn:5200
   api_path=api.php/vod    (苹果CMS V10 API 根路径)
   proxy_key=自定义key
"""
import re
import ssl
import json
import urllib.parse
import urllib.request
from base.spider import Spider

# 关闭证书校验，兼容 SSL 异常链路
_SSL_CTX = ssl._create_unverified_context() if hasattr(ssl, "_create_unverified_context") else None


class Spider(Spider):

    def getName(self):
        return "wwgz"

    def init(self, extend=""):
        self.host = "https://vip.wwgz.cn:5200"
        self.api_path = "api.php/vod"
        self.proxy_key = "wwgz"
        self.timeout = 15
        self._parse_extend(extend)
        self.host = self.host.rstrip("/")
        self.header = {
            "User-Agent": "Mozilla/5.0 (Linux; Android 12) AppleWebKit/537.36 "
                          "(KHTML, like Gecko) Chrome/120 Mobile Safari/537.36",
            "Accept": "application/json, text/plain, */*",
            "Referer": self.host + "/",
        }

    # ------------------------------------------------------------------
    # 基础设施
    # ------------------------------------------------------------------
    def _parse_extend(self, extend):
        if not extend:
            return
        for item in str(extend).split(";"):
            if "=" not in item:
                continue
            k, v = item.split("=", 1)
            k, v = k.strip(), v.strip()
            if k == "host":
                self.host = v
            elif k == "api_path":
                self.api_path = v.strip("/")
            elif k == "proxy_key":
                self.proxy_key = v

    def fetch(self, url, headers=None, timeout=None):
        """自带 unverified SSL 的请求，返回 (text, final_url)。"""
        hdr = dict(self.header)
        if headers:
            hdr.update(headers)
        req = urllib.request.Request(url, headers=hdr)
        try:
            with urllib.request.urlopen(req, timeout=timeout or self.timeout,
                                        context=_SSL_CTX) as resp:
                data = resp.read()
                return data.decode("utf-8", "ignore"), resp.geturl()
        except Exception:
            return "", url

    def _api(self, method, **params):
        """调用苹果CMS V10 API，失败返回 None。"""
        url = "%s/%s/%s.html" % (self.host, self.api_path.strip("/"), method)
        if params:
            url += "?" + urllib.parse.urlencode(params)
        text, _ = self.fetch(url)
        if not text:
            return None
        try:
            obj = json.loads(text)
            return obj if isinstance(obj, dict) else None
        except Exception:
            return None

    def fix_pic(self, pic):
        """处理封面相对地址 / 协议地址。"""
        if not pic:
            return ""
        pic = str(pic).strip()
        if pic.startswith("http://") or pic.startswith("https://"):
            return pic
        if pic.startswith("//"):
            return "https:" + pic
        if pic.startswith("/"):
            return self.host + pic
        return self.host + "/" + pic

    # ------------------------------------------------------------------
    # 首页 / 分类
    # ------------------------------------------------------------------
    def home(self, ext):
        return self.homeContent(True, ext)

    def homeContent(self, filter_flag, ext=None):
        result = {"class": [], "filters": {}, "list": []}
        obj = self._api("type")
        if obj and isinstance(obj.get("types"), list):
            for t in obj["types"]:
                tid = str(t.get("type_id", ""))
                name = t.get("type_name", "")
                if not tid:
                    continue
                result["class"].append({"type_id": tid, "type_name": name})
                result["filters"][tid] = []
        # 首页用第一个分类兜底出列表
        if result["class"]:
            first = result["class"][0]["type_id"]
            result["list"] = self._list_by_type(first, 1)["list"]
        return result

    def homeVideoContent(self):
        return {"list": []}

    def categoryContent(self, tid, pg, filter_flag, extend):
        return self._list_by_type(tid, pg)

    def _list_by_type(self, tid, pg):
        result = {"list": [], "pagecount": 1, "limit": 20, "total": 0}
        obj = self._api("list", type_id=tid, pg=pg)
        if not obj:
            return result
        for v in (obj.get("list") or []):
            result["list"].append({
                "vod_id": str(v.get("vod_id", "")),
                "vod_name": v.get("vod_name", v.get("vod_title", "")),
                "vod_pic": self.fix_pic(v.get("vod_pic", "")),
                "type_name": v.get("type_name", ""),
                "vod_year": v.get("vod_year", ""),
                "vod_remarks": v.get("vod_remarks", v.get("vod_actor", "")),
            })
        result["pagecount"] = int(obj.get("pagecount", 1) or 1)
        result["limit"] = int(obj.get("limit", 20) or 20)
        result["total"] = int(obj.get("total", 0) or 0)
        return result

    # ------------------------------------------------------------------
    # 搜索
    # ------------------------------------------------------------------
    def searchContent(self, key, quick, pg=1):
        result = {"list": []}
        if not key:
            return result
        obj = self._api("search", wd=key, pg=pg)
        if not obj:
            return result
        for v in (obj.get("list") or []):
            result["list"].append({
                "vod_id": str(v.get("vod_id", "")),
                "vod_name": v.get("vod_name", ""),
                "vod_pic": self.fix_pic(v.get("vod_pic", "")),
                "type_name": v.get("type_name", ""),
                "vod_year": v.get("vod_year", ""),
                "vod_remarks": v.get("vod_remarks", ""),
            })
        return result

    def searchContentPage(self, key, quick, pg):
        return self.searchContent(key, quick, pg)

    # ------------------------------------------------------------------
    # 详情
    # ------------------------------------------------------------------
    def detailContent(self, ids):
        vod_id = str(ids[0]) if isinstance(ids, list) and ids else str(ids)
        obj = self._api("detail", id=vod_id)
        v = {}
        if obj and isinstance(obj.get("list"), list) and obj["list"]:
            v = obj["list"][0]
        play_flags, play_urls = self._parse_play(v.get("vod_play_url", ""))
        detail = {
            "vod_id": vod_id,
            "vod_name": v.get("vod_name", ""),
            "vod_pic": self.fix_pic(v.get("vod_pic", "")),
            "type_name": v.get("type_name", ""),
            "vod_year": v.get("vod_year", ""),
            "vod_area": v.get("vod_area", ""),
            "vod_remarks": v.get("vod_remarks", ""),
            "vod_actor": v.get("vod_actor", ""),
            "vod_director": v.get("vod_director", ""),
            "vod_content": re.sub(r"<[^>]+>", "", v.get("vod_content", "")),
            "vod_play_from": "$$$".join(play_flags),
            "vod_play_url": "$$$".join(play_urls),
        }
        return {"list": [detail]}

    def _parse_play(self, play_url):
        """苹果CMS vod_play_url: 播放器$$$播放器 用 $$$ 分隔，
        集数#地址 用 # 分隔，集名与地址用 $ 分隔。"""
        flags, urls = [], []
        if not play_url:
            return flags, urls
        groups = str(play_url).split("$$$")
        for g in groups:
            if not g:
                continue
            parts = []
            for seg in g.split("#"):
                seg = seg.strip()
                if not seg:
                    continue
                if "$" in seg:
                    name, url = seg.split("$", 1)
                else:
                    name, url = "正片", seg
                parts.append(name + "$" + url.strip())
            if parts:
                flags.append("播放")
                urls.append("#".join(parts))
        return flags, urls

    # ------------------------------------------------------------------
    # 播放
    # ------------------------------------------------------------------
    def playerContent(self, flag, id, vipFlags):
        url = ""
        if id.startswith("http://") or id.startswith("https://"):
            url = id
        elif id.startswith("//"):
            url = "https:" + id
        else:
            url = self.host + "/" + id.lstrip("/")
        return {
            "parse": 0,
            "playUrl": "",
            "url": url,
            "header": {"User-Agent": self.header["User-Agent"], "Referer": self.host + "/"},
        }

    # ------------------------------------------------------------------
    # 标准方法占位
    # ------------------------------------------------------------------
    def isVideoFormat(self, url):
        return bool(re.search(r"\.(m3u8|mp4|flv|ts)(\?|$)", url or "", re.I))

    def manualVideoCheck(self):
        return False

    def localProxy(self, param):
        return [200, "video/MP2T", "", ""]
