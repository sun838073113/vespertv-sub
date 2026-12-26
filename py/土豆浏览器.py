import sys, json, urllib3
sys.path.append('..')
from base.spider import Spider
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
class Spider(Spider):
    host = 'https://tdxl1.tudd4.com'
    pic_host = 'https://hdjsfm8q.tudou8.xyz/'
    headers = {
        'User-Agent': "Mozilla/5.0 (Linux; Android 12; SM-S9080 Build/V417IR; wv) AppleWebKit/537.36 (KHTML, like Gecko) Version/4.0 Chrome/101.0.4951.61 Safari/537.36 uni-app Html5Plus/1.0 (Immersed/0.6666667)",
        'Connection': "Keep-Alive",
        'Accept-Encoding': "gzip, deflate",
        'Content-Type': "application/json",
        'token': "4DF7F118BAE48C3CB44C640D2C51E905640D2C51E905"
    }
    def init(self, extend=''):
        self._home_cache = None
        try:
            data = self._api('/apicms.php/video/appxianlu', {}, timeout=8).get('data') or []
        except Exception:
            data = []
        for i in data:
            try:
                payurl = str(i.get('payurl') or '').rstrip('/')
                if not payurl:
                    continue
                text = self.post(payurl + '/index.php/index/ceshu', headers=self.headers, timeout=6, verify=False).text
                if text == 'ok':
                    self.host = payurl
                    break
            except Exception:
                continue
    def _api(self, path, payload, timeout=10):
        try:
            data = self.post(self.host + path, data=json.dumps(payload), headers=self.headers, timeout=timeout, verify=False).json()
            return data if isinstance(data, dict) else {}
        except Exception:
            return {}
    def _pic(self, pic):
        pic = str(pic or '')
        if pic and not pic.startswith('http'):
            pic = self.pic_host + pic.lstrip('/')
        return pic
    def _card(self, i):
        vod_class = i.get('vod_class')
        if isinstance(vod_class, list):
            vod_class = ''.join(str(j.get('bq_class', '')) for j in vod_class if isinstance(j, dict))
        return {
            'vod_id': str(i.get('vod_id') or ''),
            'vod_name': str(i.get('vod_name') or ''),
            'vod_class': str(vod_class or ''),
            'vod_pic': self._pic(i.get('vod_pic_slide') or i.get('vod_pic')),
            'vod_remarks': str(i.get('vod_remarks') or ''),
            'vod_score': str(i.get('vod_score') or ''),
            'vod_year': str(i.get('vod_year') or '')
        }
    def _home_videos(self):
        if self._home_cache is not None:
            return self._home_cache
        response = self._api('/apicms.php/video/getindexvideofenleixs', {"type_id": -1, "current_index": 0})
        video = []
        video.extend(response.get('vodhenghots') or [])
        for i in response.get('vodlists') or []:
            if isinstance(i, dict):
                video.extend(i.get('list') or [])
        videos = [self._card(i) for i in video if isinstance(i, dict) and i.get('vod_id') is not None]
        for i in reversed(response.get('gglunbolists') or []):
            if isinstance(i, dict) and i.get('vod_id') is not None:
                videos.insert(0, self._card(i))
        self._home_cache = videos
        return videos
    def homeContent(self, filter):
        response = self._api('/apicms.php/video/gettypelists', {"is_index_shouye": 1})
        classes = []
        for i in response.get('data') or []:
            if isinstance(i, dict) and i.get('type_id') not in (-1, '-1', None):
                classes.append({'type_id': str(i.get('type_id')), 'type_name': str(i.get('type_name') or '')})
        return {'class': classes, 'filters': {}, 'list': self._home_videos()[:60]}
    def homeVideoContent(self):
        return {'list': self._home_videos()[:60]}
    def categoryContent(self, tid, pg, filter, extend):
        extend = extend or {}
        payload = {
            "page": pg,
            "type_id": tid,
            "area_name": extend.get('area', '全部地区'),
            "year_name": extend.get('year', '全部年份'),
            "leixin_name": extend.get('class', '全部类型'),
            "sort_id": extend.get('sort', 2)
        }
        response = self._api('/apicms.php/video/getsaixuanvideos', payload)
        data = [self._card(i) for i in (response.get('data') or []) if isinstance(i, dict)]
        page = int(pg) if str(pg).isdigit() else 1
        return {'list': data, 'page': page, 'pagecount': page + 1 if data else page, 'limit': 30, 'total': 9999 if data else 0}
    def searchContent(self, key, quick, pg="1"):
        response = self._api('/apicms.php/video/getsousuovideojieguo', {"page": pg, "video_name": key})
        data = [self._card(i) for i in (response.get('data') or []) if isinstance(i, dict)]
        page = int(pg) if str(pg).isdigit() else 1
        return {'list': data, 'page': page, 'pagecount': page + 1 if data else page, 'limit': 30, 'total': 9999 if data else 0}
    def detailContent(self, ids):
        if not ids:
            return {'list': []}
        response = self._api('/apicms.php/video/getplayxiangqingdata', {"vod_id": ids[0]})
        data = response.get('data') or {}
        if not data:
            return {'list': []}
        vod_actor = ''.join(str(i.get('bq_actor', '')) + ', ' for i in (data.get('vod_actor') or []) if isinstance(i, dict))
        vod_director = ''.join(str(i.get('bq_actor', '')) + ', ' for i in (data.get('vod_director') or []) if isinstance(i, dict))
        shows, play_urls = [], []
        for i in data.get('vod_play_list') or []:
            if not isinstance(i, dict):
                continue
            urls = []
            for j in i.get('urlsaz') or []:
                if not isinstance(j, dict):
                    continue
                title = str(j.get('index', j.get('title', '')))
                if j.get('ishdjx') == 1:
                    urls.append(title + '$' + str(j.get('vid', '')) + '@' + str(j.get('from', '')) + '@' + str(data.get('play_index', 0)) + '@' + str(j.get('url', '')))
                elif j.get('url'):
                    urls.append(title + '$' + str(j.get('url')))
            if urls:
                shows.append(str(i.get('xl_name') or '默认'))
                play_urls.append('#'.join(urls))
        return {'list': [{
            'vod_id': str(data.get('vod_id') or ids[0]),
            'vod_name': str(data.get('vod_name') or ''),
            'vod_pic': self._pic(data.get('vod_pic')),
            'vod_content': str(data.get('vod_content') or ''),
            'vod_blurb': str(data.get('vod_blurb') or ''),
            'vod_remarks': str(data.get('vod_remarks') or ''),
            'vod_director': vod_director.rstrip(', '),
            'vod_actor': vod_actor.rstrip(', '),
            'vod_year': str(data.get('vod_year') or ''),
            'vod_area': str(data.get('vod_area') or ''),
            'vod_play_from': '$$$'.join(shows),
            'vod_play_url': '$$$'.join(play_urls)
        }]}
    def playerContent(self, flag, id, vipflags):
        jx, ua = 0, 'io.dcloud.application.DCloudApplication/1.0.0.19 (Linux;Android 12) ExoPlayerLib/2.15.1'
        ua2 = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/138.0.0.0 Safari/537.36'
        url = str(id or '')
        if '@' in url:
            parts = url.split('@', 3)
            if len(parts) == 4:
                vod_id, playfrom, play_index, vodhhplayurl = parts
                url = vodhhplayurl
                try:
                    payload = {"vod_id": vod_id, "from": playfrom, "play_index": play_index, "vodhhplayurl": vodhhplayurl, "play_xuanlu": 0}
                    resolved = self._api('/apicms.php/video/gethuohuaurljiexi', payload).get('data')
                    if isinstance(resolved, str) and resolved.startswith('http'):
                        url = resolved
                    else:
                        jx, ua = 1, ua2
                except Exception:
                    jx, ua = 1, ua2
        return {'jx': jx, 'parse': 0, 'url': url, 'header': {'User-Agent': ua}}
    def getName(self):
        return '土豆浏览器'
    def isVideoFormat(self, url):
        return '.m3u8' in str(url) or '.mp4' in str(url)
    def manualVideoCheck(self):
        return False
    def destroy(self):
        pass
    def localProxy(self, param):
        return [404, 'text/plain', b'', '']
