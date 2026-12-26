import sys
import json
import requests
sys.path.append('..')
from base.spider import Spider

class Spider(Spider):
    def init(self, extend=""):
        self.host = "https://beeg.com"
        self.api_host = "https://store.externulls.com"
        self.headers = {'User-Agent': 'Mozilla/5.0 (Linux; Android 10; Pixel 4) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Mobile Safari/537.36', 'Referer': self.host + '/', 'Origin': self.host, 'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8', 'Accept-Encoding': 'gzip, deflate'}

    def getName(self):
        return "Beeg"

    def isVideoFormat(self, url):
        return '.m3u8' in url or '.mp4' in url

    def manualVideoCheck(self):
        return False

    def destroy(self):
        pass

    def localProxy(self, param):
        return None

    def _get_json(self, url):
        try:
            r = requests.get(url, headers=self.headers, timeout=8, verify=False)
            r.encoding = 'utf-8'
            return json.loads(r.text)
        except Exception:
            return None

    def _videos(self, slug, pg):
        limit = 48
        offset = (max(int(pg), 1) - 1) * limit
        data = self._get_json(f"{self.api_host}/tag/videos/{slug}?limit={limit}&offset={offset}")
        videos = []
        if isinstance(data, list):
            for elem in data:
                try:
                    file_info = elem.get("file", {})
                    video_id = file_info.get("id")
                    if not video_id:
                        continue
                    title = str(video_id)
                    for val in file_info.get("data", []):
                        if val.get("cd_value"):
                            title = val["cd_value"]
                            break
                    videos.append({"vod_id": str(video_id), "vod_name": title, "vod_pic": f"https://thumbs.externulls.com/videos/{video_id}/0.webp?size=480x270", "vod_remarks": str(file_info.get("fl_duration", ""))})
                except Exception:
                    continue
        return videos

    def homeContent(self, filter=False):
        return {'class': [{"type_id": "index", "type_name": "Latest Updates"}], 'list': self._videos("index", 1)}

    def homeVideoContent(self):
        return {'list': self._videos("index", 1)}

    def categoryContent(self, tid, pg=1, filter=False, extend=None):
        slug = str(tid or "index").lower()
        return {'list': self._videos(slug, pg), 'page': int(pg), 'pagecount': 9999, 'limit': 48, 'total': 999999}

    def searchContent(self, key, quick=False, pg="1"):
        return {'list': []}

    def detailContent(self, ids):
        video_id = str(ids[0]).rstrip('/').split('/')[-1] if ids else ""
        title = f"Beeg Video {video_id}"
        desc = ""
        data = self._get_json(f"{self.api_host}/facts/file/{video_id}")
        if isinstance(data, dict):
            for val in data.get('file', {}).get('data', []):
                if val.get('cd_value'):
                    title = val['cd_value']
                    break
            for tag in data.get('tags', []):
                for val in tag.get('data', []):
                    if val.get('td_column') == 'tg_caption':
                        desc = val.get('td_value', '')
                        break
        vod = {"vod_id": video_id, "vod_name": title, "vod_pic": f"https://thumbs.externulls.com/videos/{video_id}/0.webp?size=480x270", "vod_remarks": "", "vod_content": desc, "vod_play_from": "Beeg", "vod_play_url": f"播放${video_id}"}
        return {'list': [vod]}

    def playerContent(self, flag, id, vipFlags=None):
        video_id = str(id).rstrip('/').split('/')[-1]
        try:
            r = requests.get(f"{self.api_host}/video/play_url/{video_id}", headers=self.headers, timeout=8, verify=False)
            path = r.text.strip()
            if path and '.m3u8' in path:
                return {"parse": 0, "url": f"https://video.beeg.com/{path}", "header": {'User-Agent': self.headers['User-Agent'], 'Referer': 'https://beeg.com/', 'Origin': 'https://beeg.com'}}
        except Exception:
            pass
        return {"parse": 1, "url": f"https://beeg.com/{video_id}", "header": self.headers}
