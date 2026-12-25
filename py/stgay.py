import requests
from requests import Session
from pyquery import PyQuery as pq
from urllib.parse import quote, unquote
from Crypto.Cipher import AES
from Crypto.Util.Padding import unpad
try:
    from base.spider import Spider
except Exception:
    class Spider:
        pass
class Spider(Spider):
    def init(self, extend="{}"):
        self.host = "https://52soutong.com"
        self.headers = {
            'Referer': self.host + '/',
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:144.0) Gecko/20100101 Firefox/144.0',
            'Accept-Encoding': 'gzip, deflate'
        }
        self.session = Session()
        self.session.headers.update(self.headers)
        self._home_cache = None
    def getName(self):
        return "搜同社区"
    def isVideoFormat(self, url=''):
        return bool(url) and any(x in url.lower() for x in ('.m3u8', '.mp4', '.flv', '.mkv'))
    def manualVideoCheck(self):
        return False
    def destroy(self):
        pass
    def _pic(self, url):
        if not url:
            return ''
        if hasattr(self, 'getProxyUrl'):
            try:
                proxy = self.getProxyUrl()
                if proxy and proxy.startswith('http'):
                    return f"{proxy}&type=img&url={quote(url, safe='')}"
            except Exception:
                pass
        return url
    def _videos(self, rsp):
        videos = []
        for item in rsp('.video-item').items():
            link = item.find('a.line-clamp-1')
            href = (link.attr('href') or '').rstrip('/')
            if not href:
                continue
            videos.append({
                "vod_id": href.split('/')[-1],
                "vod_name": link.text().strip(),
                "vod_pic": self._pic(item.find('img').attr('data-src') or ''),
                "vod_remarks": item.find('.flex.justify-end .text-white').text().strip()
            })
        return videos
    def _page(self, rsp, videos, pg):
        pager = rsp('ul.pager.dx-pager')
        try:
            limit = int(pager.attr('data-rec-per-page'))
            total = int(pager.attr('data-rec-total'))
        except Exception:
            limit = len(videos)
            total = len(videos)
        return {
            "list": videos,
            "page": int(pg),
            "pagecount": (total + limit - 1) // limit if limit else int(pg),
            "limit": limit,
            "total": total
        }
    def homeContent(self, filter=False):
        rsp = self.getpq('all/play/1')
        classes = [{'type_name': '搜同视频', 'type_id': 'play'}]
        filters = []
        if rsp is not None:
            for a in rsp('#app-nav a.app-nav-item').items():
                href = (a.attr('href') or '').rstrip('/')
                if '/videos/category/' in href:
                    classes.append({'type_name': a.text().strip(), 'type_id': href.split('/')[-1]})
            for a in rsp('.dx-line-tab-item a').items():
                href = (a.attr('href') or '').rstrip('/')
                tag = href.split('/')[-1]
                if tag and tag != 'play':
                    filters.append({'n': a.text().strip(), 'v': tag})
        videos = self._videos(rsp) if rsp is not None else []
        self._home_cache = videos
        return {'class': classes, 'filters': {'play': [{'key': 'tag', 'value': filters}]}, 'list': videos}
    def homeVideoContent(self):
        if self._home_cache is None:
            rsp = self.getpq('all/play/1')
            self._home_cache = self._videos(rsp) if rsp is not None else []
        return {'list': self._home_cache}
    def categoryContent(self, tid='play', pg=1, filter=False, extend=None):
        extend = extend or {}
        if tid == 'play':
            tag = extend.get('tag') or 'play'
            rsp = self.getpq(f'all/{tag}/{pg}')
        else:
            rsp = self.getpq(f'category/{tid}/{pg}')
        if rsp is None:
            return {"list": [], "page": int(pg), "pagecount": int(pg), "limit": 0, "total": 0}
        return self._page(rsp, self._videos(rsp), pg)
    def detailContent(self, array=None):
        if not array:
            return {'list': []}
        rsp = self.getpq(str(array[0]).strip('/'))
        if rsp is None:
            return {'list': []}
        mse = rsp('#mse')
        vid = mse.attr('data-video') or str(array[0]).strip('/')
        pic = mse.attr('data-poster') or ''
        name = mse.attr('data-video_title') or rsp('h1.detail-summary__title').text().strip() or rsp('h1.dx-title').text().strip()
        vod = {
            "vod_id": str(array[0]).strip('/'),
            "vod_name": name,
            "vod_pic": self._pic(pic),
            'vod_play_from': '搜同社区',
            'vod_play_url': f"播放${vid}"
        }
        return {'list': [vod]}
    def searchContent(self, key='', quick=False, pg="1"):
        rsp = self.getpq(f'search/{quote(key)}/{pg}')
        if rsp is None:
            return {"list": [], "page": int(pg), "pagecount": int(pg), "limit": 0, "total": 0}
        return self._page(rsp, self._videos(rsp), pg)
    def playerContent(self, flag='', id='', vipFlags=None):
        vid = unquote(str(id)).strip()
        if vid.startswith('http'):
            return {"url": vid, "parse": 0, "playUrl": "", "header": dict(self.headers)}
        try:
            r = self.session.post(f'{self.host}/videos/{vid}/playback', json={}, headers={'Content-Type': 'application/json', 'Accept': 'application/json'}, timeout=10)
            data = r.json().get('data', {}) if r.status_code == 200 else {}
            streams = data.get('streams', {}) or {}
            url = streams.get('main') or streams.get('hevc') or streams.get('preview') or ''
            if url:
                return {"url": url, "parse": 0, "playUrl": "", "header": dict(self.headers)}
        except Exception:
            pass
        return {"url": f'{self.host}/videos/{vid}/', "parse": 1, "playUrl": "", "header": dict(self.headers)}
    def localProxy(self, param=None):
        param = param or {}
        if param.get('type') == 'img' and param.get('url'):
            try:
                return [200, "image/jpeg", self.decrypt_img(unquote(param['url']))]
            except Exception:
                return [502, "text/plain", b""]
        return [404, "text/plain", b""]
    def getpq(self, path):
        try:
            rsp = self.session.get(f'{self.host}/videos/{path}', timeout=10)
            if rsp.status_code != 200:
                return None
            rsp.encoding = 'utf-8'
            return pq(rsp.text)
        except Exception:
            return None
    def decrypt_img(self, url):
        key = 'f5d965df75336270'.encode('utf-8')
        iv = '97b60394abc2fbe1'.encode('utf-8')
        data = self.session.get(url, timeout=10).content
        cipher = AES.new(key, AES.MODE_CBC, iv)
        return unpad(cipher.decrypt(data), AES.block_size)
