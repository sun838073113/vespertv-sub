# -*- coding: utf-8 -*-
# 绿果短剧 (https://lvguo.site) TVBox / CatVod Python 源
# 接口实测于 2026-12-15：
#   GET /api/categories
#   GET /api/albums?page=&size=&categoryId=&sort=latest|hot&keyword=
#   GET /api/albums/{id}
#   GET /api/albums/{id}/videos?page=&size=
#   GET /api/videos/{videoId}  -> playUrl=/api/videos/{videoId}/play (MP4)
# 注意：部分剧集为付费集（paid=true），本源只做标注，播放仍走站点官方接口，
#       未购买时能否完整播放由站点决定，本源不做任何绕过处理。
import json
import sys
from urllib.parse import urlencode, urljoin

sys.path.append("..")
try:
    from base.spider import Spider as BaseSpider
except Exception:  # 本地调试时无 base.spider 的兜底
    class BaseSpider(object):
        def fetch(self, url, headers=None, **kwargs):
            raise RuntimeError("no fetch available")


class Spider(BaseSpider):
    HOST = "https://lvguo.site"
    UA = ("Mozilla/5.0 (Linux; Android 13; Pixel 7) AppleWebKit/537.36 "
          "(KHTML, like Gecko) Chrome/120.0.0.0 Mobile Safari/537.36")

    def getName(self):
        return "绿果短剧"

    def init(self, extend=""):
        self.headers = {
            "User-Agent": self.UA,
            "Referer": self.HOST + "/",
            "Accept": "application/json, text/plain, */*",
        }

    def isVideoFormat(self, url):
        return ".mp4" in url or "/play" in url

    def manualVideoCheck(self):
        return False

    # ---------- 基础请求 ----------
    def _get_json(self, path, params=None):
        url = self.HOST + path
        if params:
            url += "?" + urlencode(params)
        headers = getattr(self, "headers", None) or {
            "User-Agent": self.UA, "Referer": self.HOST + "/"}
        try:
            rsp = self.fetch(url, headers=headers)
            if hasattr(rsp, "json"):
                return rsp.json()
            return json.loads(rsp.text)
        except Exception:
            pass
        # 兜底：标准库请求（部分环境 self.fetch 不可用时）
        from urllib.request import Request, urlopen
        req = Request(url, headers=headers)
        with urlopen(req, timeout=15) as resp:
            return json.loads(resp.read().decode("utf-8", "ignore"))

    def _data(self, path, params=None):
        try:
            payload = self._get_json(path, params)
        except Exception:
            return {}
        if isinstance(payload, dict):
            return payload.get("data") or {}
        return {}

    def _abs(self, url):
        if not url:
            return ""
        return urljoin(self.HOST + "/", url)

    # ---------- 数据转换 ----------
    def _album_to_vod(self, item):
        count = item.get("videoCount") or 0
        free = item.get("freeEpisodeCount")
        remarks = "{}集".format(count) if count else ""
        if free is not None and count:
            remarks = "共{}集·免费{}集".format(count, free)
        created = str(item.get("createTime") or "")
        return {
            "vod_id": str(item.get("id", "")),
            "vod_name": item.get("name") or "",
            "vod_pic": self._abs(item.get("coverUrl") or ""),
            "vod_remarks": remarks,
            "vod_year": created[:4],
            "vod_actor": item.get("author") or "绿果短剧",
            "vod_director": "",
            "vod_content": item.get("description") or "",
            "type_name": item.get("categoryName") or "",
        }

    def _album_list(self, page, size=24, category_id=None,
                    sort="latest", keyword=None):
        params = {"page": page, "size": size, "sort": sort}
        if category_id:
            params["categoryId"] = category_id
        if keyword:
            params["keyword"] = keyword
        data = self._data("/api/albums", params)
        records = data.get("records") or []
        return {
            "list": [self._album_to_vod(x) for x in records],
            "page": int(data.get("page") or page),
            "pagecount": int(data.get("pages") or 1),
            "limit": int(data.get("size") or size),
            "total": int(data.get("total") or len(records)),
        }

    # ---------- TVBox 接口 ----------
    def homeContent(self, filter):
        classes = [{"type_id": "0", "type_name": "全部"}]
        cats = self._data("/api/categories")
        if isinstance(cats, list) and cats:
            for cat in cats:
                classes.append({
                    "type_id": str(cat.get("id", "")),
                    "type_name": cat.get("name") or "",
                })
        else:  # 接口异常时的实测兜底分类
            classes += [
                {"type_id": "11", "type_name": "AI短剧"},
                {"type_id": "3", "type_name": "动漫"},
            ]
        sort_filter = [{
            "key": "sort",
            "name": "排序",
            "value": [
                {"n": "最新", "v": "latest"},
                {"n": "最热", "v": "hot"},
            ],
        }]
        result = {
            "class": classes,
            "filters": {c["type_id"]: sort_filter for c in classes},
        }
        try:
            result["list"] = self._album_list(1, sort="hot")["list"]
        except Exception:
            result["list"] = []
        return result

    def homeVideoContent(self):
        return self._album_list(1, sort="hot")

    def categoryContent(self, tid, pg, filter, extend):
        extend = extend or {}
        sort = extend.get("sort") or "latest"
        if sort not in ("latest", "hot"):
            sort = "latest"
        category_id = None if str(tid) in ("0", "", "None") else tid
        return self._album_list(int(pg or 1), category_id=category_id,
                                sort=sort)

    def detailContent(self, ids):
        album_id = str(ids[0]) if ids else ""
        album = self._data("/api/albums/{}".format(album_id))
        if not album:
            return {"list": []}
        vod = self._album_to_vod(album)

        episodes = []
        page = 1
        while True:
            data = self._data(
                "/api/albums/{}/videos".format(album_id),
                {"page": page, "size": 100})
            records = data.get("records") or []
            for ep in records:
                no = ep.get("episodeNo") or (len(episodes) + 1)
                name = "第{}集".format(no)
                if ep.get("paid") and not ep.get("purchased"):
                    name += "🔒付费"
                episodes.append("{}${}".format(name, ep.get("id", "")))
            pages = int(data.get("pages") or 1)
            if page >= pages or not records:
                break
            page += 1

        vod.update({
            "vod_play_from": "绿果短剧",
            "vod_play_url": "#".join(episodes),
        })
        return {"list": [vod]}

    def searchContent(self, key, quick, pg="1"):
        return self._album_list(int(pg or 1), keyword=key)

    def playerContent(self, flag, id, vipFlags):
        video_id = str(id).strip()
        return {
            "parse": 0,
            "playUrl": "",
            "url": "{}/api/videos/{}/play".format(self.HOST, video_id),
            "header": {
                "User-Agent": self.UA,
                "Referer": self.HOST + "/",
            },
        }

    def localProxy(self, param):
        return None

    def destroy(self):
        pass
