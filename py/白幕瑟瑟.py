# coding: utf-8
import json
import re
import threading
from urllib.parse import quote

from base.spider import Spider as BaseSpider


class Spider(BaseSpider):
    """白幕 · WHITESCREEN —— 三通道 MacCMS 直连源

    性能要点：
      * 列表接口一次即返回完整条目（含 vod_play_url 全集），故列表页写入缓存，
        详情页命中缓存时零请求。
      * 播放方法不做任何联网，直接把详情里的 m3u8 直链交给播放器。
    """

    # 通道：0=/api/(片库：AI短剧+成人)  1=/api2/(备用)  2=/api3/(影视)
    APIS = {0: "/api/", 1: "/api2/", 2: "/api3/"}
    # 每页真实条数（/api3/ 服务端固定 20，pagesize 无效；/api/ 可指定）
    LIMIT = {2: 20, 0: 24, 1: 24}

    # (type_id, 名称)  —— 分类 ID 各源不通用，前缀数字即源索引
    CATS = [
        ("2_", "影视·最新"),
        ("2_6", "动作片"),
        ("2_7", "喜剧片"),
        ("2_8", "爱情片"),
        ("2_9", "科幻片"),
        ("2_10", "恐怖片"),
        ("2_11", "剧情片"),
        ("2_41", "短剧"),
        ("2_63", "漫剧"),
        ("2_62", "擦边短剧"),
        ("2_40", "影视解说"),
        ("2_39", "篮球"),
        ("2_47", "港台三级"),
        ("2_48", "韩国伦理"),
        ("2_50", "日本伦理"),
        ("2_20", "伦理片"),
        ("0_122", "AI短剧"),
        ("0_88", "AI换脸"),
        ("0_120", "AI漫剧"),
        ("0_", "成人·全部"),
        ("0_31", "国产-自拍"),
        ("0_33", "国产-探花"),
        ("0_34", "国产-主播"),
        ("0_87", "国产-吃瓜"),
        ("0_36", "欧美-无码"),
        ("0_38", "日本-中文字幕"),
        ("0_39", "日本-无码流出"),
        ("0_40", "日本-高清有码"),
        ("0_102", "日本-素人"),
        ("0_90", "日本-一本道"),
        ("0_78", "动漫-黄漫"),
        ("0_67", "糖心传媒"),
        ("0_73", "学生校园"),
        ("0_84", "NTR绿帽"),
        ("0_83", "SM虐待"),
        ("0_82", "短视频"),
        ("0_91", "国产-台湾JVID"),
        ("0_93", "韩国-主播"),
    ]

    def init(self, extend=""):
        self.extend = extend or ""
        self.host = "https://whitescreen-brxn.web.zaka.live"
        self.headers = {
            "User-Agent": ("Mozilla/5.0 (Linux; Android 12; SM-G975F) AppleWebKit/537.36"
                           " (KHTML, like Gecko) Chrome/120.0.0.0 Mobile Safari/537.36"),
            "Accept": "application/json,text/plain,*/*",
            "Referer": self.host + "/",
        }
        # 切片在跨域 CDN（v2.adfg8.vip / sm4.tsbfzy.com 等），实测 UA-only 最优
        self.play_header = {"User-Agent": self.headers["User-Agent"]}
        self._cache = {}

    def getName(self):
        return "白幕"

    def getDependence(self):
        return []

    def setExtendInfo(self, extend):
        return None

    # ------------------------------------------------------------ 网络层
    def _url(self, src, **params):
        qs = ["ac=detail"]
        for k, v in params.items():
            if v is None or v == "":
                continue
            qs.append("%s=%s" % (k, quote(str(v))))
        return self.host + self.APIS.get(src, "/api3/") + "?" + "&".join(qs)

    def _api(self, src, **params):
        """取数据；主通道异常时自动降级到备用通道。"""
        order = [src]
        if src == 0:
            order.append(1)
        for s in order:
            try:
                r = self.fetch(self._url(s, **params), headers=self.headers, timeout=12)
                txt = r.text if hasattr(r, "text") else str(r)
                if not txt:
                    continue
                data = json.loads(txt)
                if isinstance(data, dict) and data.get("list") is not None:
                    self._remember(s, data.get("list") or [])
                    return data
            except Exception:
                continue
        return {}

    # ------------------------------------------------------------ 缓存
    def _remember(self, src, items):
        for it in items:
            vid = it.get("vod_id")
            if vid:
                self._cache["%d_%s" % (src, vid)] = it
        if len(self._cache) > 800:
            keep = list(self._cache.keys())[-400:]
            self._cache = dict((k, self._cache[k]) for k in keep)

    def _recall(self, tid):
        return self._cache.get(str(tid))

    # ------------------------------------------------------------ 工具
    @staticmethod
    def _split_tid(tid):
        tid = str(tid or "2_")
        if "_" in tid:
            s, t = tid.split("_", 1)
            try:
                return int(s), t
            except Exception:
                return 2, ""
        return 2, ""

    def _brief(self, src, it):
        vid = it.get("vod_id")
        name = it.get("vod_name")
        if not vid or not name:
            return None
        return {
            "vod_id": "%d_%s" % (src, vid),
            "vod_name": name,
            "vod_pic": it.get("vod_pic") or "",
            "vod_remarks": it.get("vod_remarks") or it.get("type_name") or "",
        }

    def _detail(self, src, it):
        content = it.get("vod_content") or ""
        content = re.sub(r"<[^>]+>", "", content).replace("&nbsp;", " ").strip()
        head = []
        for k, label in (("type_name", "类型"), ("vod_year", "年份"),
                         ("vod_area", "地区"), ("vod_lang", "语言"),
                         ("vod_director", "导演"), ("vod_actor", "主演")):
            v = (it.get(k) or "").strip()
            if v:
                head.append("%s：%s" % (label, v))
        if head:
            content = "\n".join(head) + ("\n\n" + content if content else "")
        return {
            "vod_id": "%d_%s" % (src, it.get("vod_id")),
            "vod_name": it.get("vod_name") or "",
            "vod_pic": it.get("vod_pic") or "",
            "type_name": it.get("type_name") or "",
            "vod_year": it.get("vod_year") or "",
            "vod_area": it.get("vod_area") or "",
            "vod_remarks": it.get("vod_remarks") or "",
            "vod_actor": it.get("vod_actor") or "",
            "vod_director": it.get("vod_director") or "",
            "vod_content": content,
            "vod_play_from": it.get("vod_play_from") or "白幕",
            "vod_play_url": it.get("vod_play_url") or "",
        }

    # ------------------------------------------------------------ 接口
    def homeContent(self, filter):
        classes = [{"type_id": c[0], "type_name": c[1]} for c in self.CATS]
        filters = {}
        for c in self.CATS:
            src, _t = self._split_tid(c[0])
            if src == 0:
                filters[c[0]] = [{
                    "key": "year",
                    "name": "年份",
                    "value": [
                        {"n": "全部", "v": ""},
                        {"n": "2026", "v": "2026"},
                        {"n": "2025", "v": "2025"},
                        {"n": "2024", "v": "2024"},
                    ],
                }]
        return {"class": classes, "filters": filters if filter else {}}

    def homeVideoContent(self):
        data = self._api(2, pg=1, pagesize=24)
        lst = []
        for it in (data or {}).get("list") or []:
            b = self._brief(2, it)
            if b:
                lst.append(b)
        return {"list": lst}

    def categoryContent(self, tid, pg, filter, extend):
        src, t = self._split_tid(tid)
        page = int(pg) if str(pg).isdigit() else 1
        ext = extend if isinstance(extend, dict) else {}
        year = (ext.get("year") or "").strip()
        limit = self.LIMIT.get(src, 24)
        data = self._api(src, pg=page, t=t, year=year, pagesize=limit)

        out = []
        for it in (data or {}).get("list") or []:
            b = self._brief(src, it)
            if b:
                out.append(b)

        try:
            total = int((data or {}).get("total") or 0)
        except Exception:
            total = 0
        # /api/ 默认 pagecount 会等于 total，一律按 total/limit 自算
        pc = (total + limit - 1) // limit if total else (page if out else 1)
        return {"list": out, "page": page, "pagecount": pc,
                "limit": limit, "total": total}

    def detailContent(self, ids):
        tid = str(ids[0]) if ids else ""
        src, vid = self._split_tid(tid)

        # 命中列表缓存 -> 零请求
        it = self._recall(tid)
        if not it or not it.get("vod_play_url"):
            data = self._api(src, ids=vid)
            lst = (data or {}).get("list") or []
            it = lst[0] if lst else None
        if not it:
            return {"list": []}
        return {"list": [self._detail(src, it)]}

    def searchContent(self, key, quick, pg="1"):
        page = int(pg) if str(pg).isdigit() else 1
        limit = 24
        box = {}

        def work(src):
            try:
                box[src] = self._api(src, pg=page, wd=key, pagesize=limit)
            except Exception:
                box[src] = {}

        threads = [threading.Thread(target=work, args=(s,)) for s in (2, 0)]
        for th in threads:
            th.start()
        for th in threads:
            th.join()
        if not box and page == 1:
            # threading 不可用时退回串行
            box[2] = self._api(2, pg=page, wd=key, pagesize=limit)
            box[0] = self._api(0, pg=page, wd=key, pagesize=limit)

        out = []
        seen = set()
        for src in (2, 0):
            for it in (box.get(src) or {}).get("list") or []:
                b = self._brief(src, it)
                if not b or b["vod_id"] in seen:
                    continue
                seen.add(b["vod_id"])
                out.append(b)
        return {"list": out, "page": page}

    def playerContent(self, flag, id, vipFlags):
        # 详情已带完整 m3u8 直链，此处零请求直出
        url = (id or "").strip()
        low = url.lower()
        if low.startswith(("http://", "https://")):
            if any(x in low for x in (".m3u8", ".mp4", ".flv", ".mkv", ".avi")):
                return {"parse": 0, "playUrl": "", "url": url, "header": self.play_header}
            return {"parse": 1, "playUrl": "", "url": url, "header": self.play_header}
        return {"parse": 1, "playUrl": "", "url": url, "header": self.play_header}

    def localProxy(self, param):
        return [404, "text/plain", "", {}]

    def isVideoFormat(self, url):
        if not url:
            return False
        low = str(url).lower()
        return any(x in low for x in (".m3u8", ".mp4", ".ts", ".mkv", ".flv", ".avi"))

    def manualVideoCheck(self):
        return False

    def destroy(self):
        return None
