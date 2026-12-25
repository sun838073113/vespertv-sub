import re
import requests
try:
    from base.spider import Spider
except ImportError:
    class Spider:
        pass
class Spider(Spider):
    creators_cache = []
    img_exts = {"jpg", "jpeg", "png", "gif", "webp", "bmp", "avif"}
    vid_exts = {"mp4", "mkv", "mov", "webm", "m4v", "avi", "flv"}
    services = [("Patreon", "patreon"), ("Pixiv Fanbox", "fanbox"), ("Fantia", "fantia"), ("Discord", "discord"), ("Gumroad", "gumroad"), ("SubscribeStar", "subscribestar"), ("Afdian", "afdian"), ("Boosty", "boosty"), ("DLsite", "dlsite")]
    def getName(self):
        return "Kemono"
    def init(self, extend=""):
        self.base_url = "https://kemono.cr"
        self.api_url = "https://kemono.cr/api/v1"
        self.img_base = "https://kemono.cr/data"
        self.headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36", "Referer": "https://kemono.cr/", "Accept": "text/css", "Accept-Encoding": "gzip, deflate", "Accept-Language": "en-US,en;q=0.9"}
        self._home_list = []
    def isVideoFormat(self, url):
        return bool(re.search(r"\.(?:m3u8|mp4|mkv|mov|webm)(?:\?|$)", str(url or ""), re.I))
    def manualVideoCheck(self):
        return False
    def _json(self, url):
        try:
            r = requests.get(url, headers=self.headers, timeout=10, verify=False)
            if r.status_code != 200:
                return None
            return r.json()
        except Exception:
            return None
    def _cover(self, post):
        files = [post.get("file") or {}] + list(post.get("attachments") or [])
        for f in files:
            path = f.get("path") if isinstance(f, dict) else ""
            if path and path.split(".")[-1].lower() in self.img_exts:
                return "https://img.kemono.cr/thumbnail/data" + path
        return "https://kemono.cr/static/kemono-logo.svg"
    def _post_vod(self, post, service=""):
        service = service or post.get("service", "")
        user = post.get("user", "")
        files = [post.get("file") or {}] + list(post.get("attachments") or [])
        has_video = bool(post.get("videos")) or any(isinstance(f, dict) and f.get("path", "").split(".")[-1].lower() in self.vid_exts for f in files)
        return {"vod_id": f"video###{service}###{user}###{post.get('id')}", "vod_name": post.get("title") or "Untitled", "vod_pic": self._cover(post), "vod_remarks": "▶ Video" if has_video else str(post.get("published", ""))[:10], "style": {"type": "list", "ratio": "1.1"}}
    def _has_video(self, post):
        files = [post.get("file") or {}] + list(post.get("attachments") or [])
        return bool(post.get("videos")) or any(isinstance(f, dict) and f.get("path", "").split(".")[-1].lower() in self.vid_exts for f in files)
    def homeContent(self, filter=False):
        posts = []
        for offset in (0, 50, 100):
            data = self._json(f"{self.api_url}/posts?o={offset}")
            page = data.get("posts", []) if isinstance(data, dict) else []
            posts += [p for p in page if isinstance(p, dict)]
            if sum(1 for p in posts if self._has_video(p)) >= 20:
                break
        posts.sort(key=lambda p: 0 if self._has_video(p) else 1)
        self._home_list = [self._post_vod(p) for p in posts[:20]]
        return {"class": [{"type_name": n, "type_id": i} for n, i in self.services], "list": self._home_list}
    def homeVideoContent(self):
        if self._home_list:
            return {"list": self._home_list}
        return {"list": self.homeContent(False).get("list", [])}
    def _load_creators(self):
        if not self.creators_cache:
            data = self._json(f"{self.api_url}/creators")
            if isinstance(data, list):
                Spider.creators_cache = data
        return self.creators_cache
    def categoryContent(self, tid, pg=1, filter=False, extend=None):
        try:
            pg = max(int(pg), 1)
        except Exception:
            pg = 1
        tid = str(tid or "")
        if tid.startswith("creator###"):
            return self._get_post_list(tid, pg)
        if tid.startswith("post###") or tid.startswith("video###"):
            return {"list": [], "page": pg, "pagecount": pg, "limit": 0, "total": 0}
        creators = [c for c in self._load_creators() if isinstance(c, dict) and c.get("service") == tid]
        creators.sort(key=lambda x: x.get("favorited", 0), reverse=True)
        limit = 20
        start = (pg - 1) * limit
        vlist = [{"vod_id": f"creator###{tid}###{c.get('id')}", "vod_name": c.get("name") or "", "vod_pic": f"https://img.kemono.cr/icons/{tid}/{c.get('id')}", "vod_tag": "folder", "vod_remarks": f"♥ {c.get('favorited', 0)}", "style": {"type": "list", "ratio": "1.1"}} for c in creators[start:start + limit]]
        return {"list": vlist, "page": pg, "pagecount": max(1, (len(creators) + limit - 1) // limit), "limit": limit, "total": len(creators)}
    def _get_post_list(self, tid, pg):
        try:
            _, service, user_id = tid.split("###")
        except Exception:
            return {"list": [], "page": pg, "pagecount": pg, "limit": 0, "total": 0}
        data = self._json(f"{self.api_url}/{service}/user/{user_id}/posts?o={(pg - 1) * 50}")
        posts = [p for p in data if isinstance(p, dict)] if isinstance(data, list) else []
        posts.sort(key=lambda p: 0 if self._has_video(p) else 1)
        vlist = []
        for p in posts:
            if isinstance(p, dict):
                vod = self._post_vod(p, service)
                vod["vod_id"] = f"video###{service}###{user_id}###{p.get('id')}"
                vlist.append(vod)
        return {"list": vlist, "page": pg, "pagecount": pg + 1 if len(vlist) >= 50 else pg, "limit": 50, "total": 99999 if len(vlist) >= 50 else len(vlist)}
    def detailContent(self, ids=None):
        tid = ids[0] if isinstance(ids, (list, tuple)) and ids else str(ids or "")
        parts = str(tid).split("###")
        if len(parts) == 3 and parts[0] == "creator":
            data = self._json(f"{self.api_url}/{parts[1]}/user/{parts[2]}/posts?o=0")
            posts = [x for x in data if isinstance(x, dict)] if isinstance(data, list) else []
            posts.sort(key=lambda x: 0 if self._has_video(x) else 1)
            if posts:
                return self.detailContent([f"video###{parts[1]}###{parts[2]}###{posts[0].get('id')}"])
            return {"list": []}
        if len(parts) != 4:
            return {"list": []}
        _, service, user_id, post_id = parts
        data = self._json(f"{self.api_url}/{service}/user/{user_id}/post/{post_id}")
        if not isinstance(data, dict):
            return {"list": []}
        post = data.get("post", data)
        play_list = []
        for v in post.get("videos") or []:
            if isinstance(v, dict) and v.get("path"):
                path = v["path"] if v["path"].startswith("/data") else "/data" + v["path"]
                play_list.append(f"{v.get('name') or 'Video'}${v.get('server') or 'https://kemono.cr'}{path}")
        if not play_list:
            for idx, f in enumerate([post.get("file") or {}] + list(post.get("attachments") or [])):
                if isinstance(f, dict) and f.get("path") and f["path"].split(".")[-1].lower() in self.vid_exts:
                    full = f["path"] if f["path"].startswith("http") else self.img_base + f["path"]
                    play_list.append(f"{f.get('name') or 'Part ' + str(idx + 1)}${full}")
        vod = {"vod_id": str(tid), "vod_name": post.get("title") or "Untitled", "vod_pic": self._cover(post), "type_name": service, "vod_year": str(post.get("published", ""))[:4], "vod_pubdate": str(post.get("published", ""))[:10], "vod_area": "Kemono", "vod_remarks": f"♥ {post.get('favorited', 0)}", "vod_content": re.sub(r"<[^>]+>", "", post.get("content", "") or "").strip()[:500], "vod_play_from": "KemonoPlayer", "vod_play_url": "#".join(play_list)}
        return {"list": [vod]}
    def playerContent(self, flag, id, vipFlags=None):
        return {"parse": 0, "url": str(id or ""), "header": {"User-Agent": self.headers["User-Agent"], "Referer": "https://kemono.cr/", "Accept-Encoding": "gzip, deflate"}}
    def searchContent(self, key, quick=False, pg=1):
        try:
            pg = max(int(pg), 1)
        except Exception:
            pg = 1
        key_lower = str(key or "").lower()
        results = [c for c in self._load_creators() if isinstance(c, dict) and key_lower in str(c.get("name", "")).lower()]
        results.sort(key=lambda x: x.get("favorited", 0), reverse=True)
        limit = 20
        start = (pg - 1) * limit
        vlist = [{"vod_id": f"creator###{c.get('service')}###{c.get('id')}", "vod_name": c.get("name") or "", "vod_pic": f"https://img.kemono.cr/icons/{c.get('service')}/{c.get('id')}", "vod_tag": "folder", "vod_remarks": c.get("service") or "", "style": {"type": "list", "ratio": "1.1"}} for c in results[start:start + limit]]
        return {"list": vlist, "page": pg, "pagecount": max(1, (len(results) + limit - 1) // limit), "limit": limit, "total": len(results)}
    def localProxy(self, param=None):
        return None
