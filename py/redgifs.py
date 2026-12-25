import requests
from urllib.parse import quote
try:
    from base.spider import Spider
except Exception:
    class Spider:
        pass
class Spider(Spider):
    def getName(self):
        return "RedGifs"
    def init(self, extend=""):
        self.api_base = "https://api.redgifs.com/v2"
        self.token = ""
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36',
            'Accept': 'application/json, text/plain, */*',
            'Accept-Encoding': 'gzip, deflate',
            'Origin': 'https://www.redgifs.com',
            'Referer': 'https://www.redgifs.com/'
        }
        self.session = requests.Session()
        self.session.headers.update(self.headers)
    def isVideoFormat(self, url=''):
        return bool(url) and any(x in url.lower() for x in ('.mp4', '.m3u8', '.webm'))
    def manualVideoCheck(self):
        return False
    def fetch_token(self):
        if self.token:
            return self.token
        try:
            r = self.session.get(f"{self.api_base}/auth/temporary", timeout=10)
            if r.status_code == 200:
                self.token = r.json().get('token') or ""
        except Exception:
            self.token = ""
        return self.token
    def _get(self, path, params=None):
        token = self.fetch_token()
        if not token:
            return {}
        try:
            r = self.session.get(f"{self.api_base}/{path}", params=params, headers={"Authorization": f"Bearer {token}"}, timeout=10)
            if r.status_code == 401:
                self.token = ""
                token = self.fetch_token()
                if not token:
                    return {}
                r = self.session.get(f"{self.api_base}/{path}", params=params, headers={"Authorization": f"Bearer {token}"}, timeout=10)
            if r.status_code == 200:
                return r.json()
        except Exception:
            pass
        return {}
    def _list(self, data, pg):
        videos = []
        for item in data.get('gifs', []) or []:
            urls = item.get('urls', {}) or {}
            videos.append({
                "vod_id": item.get('id', ''),
                "vod_name": item.get('title') or item.get('id', ''),
                "vod_pic": urls.get('thumbnail', ''),
                "vod_remarks": str(item.get('views', ''))
            })
        total = data.get('total', len(videos))
        pages = data.get('pages', int(pg) if videos else int(pg))
        return {"list": videos, "page": int(pg), "pagecount": pages, "limit": 20, "total": total}
    def homeContent(self, filter=False):
        result = {"class": [
            {"type_id": "trending", "type_name": "Trending"},
            {"type_id": "top", "type_name": "Top"},
            {"type_id": "latest", "type_name": "New"}
        ], "list": []}
        result["list"] = self.categoryContent("trending", "1", False, {}).get("list", [])
        return result
    def homeVideoContent(self):
        return {"list": self.categoryContent("trending", "1", False, {}).get("list", [])}
    def categoryContent(self, tid='trending', pg=1, filter=False, extend=None):
        order = tid if tid in ('trending', 'top', 'latest') else 'trending'
        data = self._get('gifs/search', {'search_text': 'trending', 'order': order, 'count': 20, 'page': int(pg)})
        return self._list(data, pg)
    def detailContent(self, ids=None):
        if not ids:
            return {"list": []}
        gif = self._get(f"gifs/{quote(str(ids[0]))}").get('gif', {}) or {}
        if not gif:
            return {"list": []}
        urls = gif.get('urls', {}) or {}
        play = []
        if urls.get('hd'):
            play.append(f"HD${urls['hd']}")
        if urls.get('sd'):
            play.append(f"SD${urls['sd']}")
        return {"list": [{
            "vod_id": gif.get('id', ''),
            "vod_name": gif.get('title') or gif.get('id', ''),
            "vod_pic": urls.get('thumbnail', ''),
            "vod_play_from": "RedGifs" if play else "",
            "vod_play_url": "#".join(play),
            "vod_content": ",".join(gif.get('tags', []) or [])
        }]}
    def playerContent(self, flag='', id='', vipFlags=None):
        return {"parse": 0, "playUrl": "", "url": id, "header": dict(self.headers)}
    def searchContent(self, key='', quick=False, pg=1):
        data = self._get('gifs/search', {'search_text': key, 'order': 'trending', 'count': 20, 'page': int(pg)})
        return self._list(data, pg)
    def localProxy(self, param=None):
        return [404, "text/plain", b""]
