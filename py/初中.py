import sys
sys.path.append('..')
from base.spider import Spider
import json
import re
import time
import requests
from urllib.parse import quote

class Spider(Spider):
    def getName(self):
        return "初中"
    def init(self, extend=""):
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Referer': 'https://www.bilibili.com/',
            'Accept-Encoding': 'gzip, deflate'
        })
        self.buvid_ready = False
    def isVideoFormat(self, url):
        return '.mp4' in url or '.m3u8' in url
    def manualVideoCheck(self):
        return False
    def ensure_buvid(self):
        if getattr(self, 'buvid_ready', False):
            return
        if not hasattr(self, 'session'):
            self.init()
        try:
            r = self.session.get('https://api.bilibili.com/x/frontend/finger/spi', timeout=10)
            data = (r.json() or {}).get('data') or {}
            if data.get('b_3'):
                self.session.cookies.set('buvid3', data['b_3'], domain='.bilibili.com')
            if data.get('b_4'):
                self.session.cookies.set('buvid4', data['b_4'], domain='.bilibili.com')
        except Exception:
            pass
        self.buvid_ready = True
    def api_get(self, url):
        self.ensure_buvid()
        last = None
        for i in range(3):
            try:
                r = self.session.get(url, timeout=15)
                if r.status_code == 412:
                    self.buvid_ready = False
                    self.ensure_buvid()
                    time.sleep(1)
                    continue
                return r.json()
            except Exception as e:
                last = e
                time.sleep(1)
        if last:
            raise last
        return {}
    def clean_title(self, title):
        return re.sub(r'<[^>]+>', '', title or '').strip()
    def homeContent(self, filter):
        cateManual = ["7年级地理", "7年级生物", "7年级物理", "7年级化学", "8年级语文", "8年级数学", "8年级英语", "8年级历史", "8年级地理", "8年级生物", "8年级物理", "8年级化学", "9年级语文", "9年级数学", "9年级英语", "9年级历史", "9年级地理", "9年级生物", "9年级物理", "9年级化学"]
        result = {'class': [{'type_name': k, 'type_id': k} for k in cateManual], 'filters': {}, 'list': []}
        try:
            result['list'] = self.categoryContent(cateManual[0], 1, False, {}).get('list', [])[:20]
        except Exception:
            result['list'] = []
        return result
    def homeVideoContent(self):
        try:
            return {'list': self.categoryContent("7年级地理", 1, False, {}).get('list', [])[:20]}
        except Exception:
            return {'list': []}
    def get_hot(self, pg):
        jo = self.api_get('https://api.bilibili.com/x/web-interface/popular?ps=20&pn={0}'.format(pg))
        videos = []
        if jo.get('code') == 0:
            for vod in (jo.get('data') or {}).get('list') or []:
                videos.append({"vod_id": str(vod.get('aid') or ''), "vod_name": self.clean_title(vod.get('title')), "vod_pic": vod.get('pic') or '', "vod_remarks": str(vod.get('duration') or '')})
        return {'list': videos, 'page': int(pg), 'pagecount': 9999, 'limit': 90, 'total': 999999}
    def categoryContent(self, tid, pg, filter=False, extend=None):
        if tid == "热门":
            return self.get_hot(pg)
        url = 'https://api.bilibili.com/x/web-interface/search/type?search_type=video&keyword={0}&page={1}'.format(quote(str(tid)), pg)
        jo = self.api_get(url)
        videos = []
        if jo.get('code') == 0:
            for vod in (jo.get('data') or {}).get('result') or []:
                if not vod.get('aid'):
                    continue
                pic = vod.get('pic') or ''
                if pic.startswith('//'):
                    pic = 'https:' + pic
                videos.append({"vod_id": str(vod['aid']), "vod_name": self.clean_title(vod.get('title')), "vod_pic": pic, "vod_remarks": str(vod.get('duration') or '')})
        return {'list': videos, 'page': int(pg), 'pagecount': 9999, 'limit': 90, 'total': 999999}
    def detailContent(self, array):
        aid = str(array[0])
        jo = self.api_get('https://api.bilibili.com/x/web-interface/view?aid={0}'.format(aid))
        data = jo.get('data') or {}
        play_parts = []
        for page in data.get('pages') or []:
            part = str(page.get('part') or '正片').replace('$', ' ').replace('#', ' ')
            play_parts.append('{0}${1}_{2}'.format(part, aid, page.get('cid')))
        vod = {
            "vod_id": aid,
            "vod_name": self.clean_title(data.get('title')),
            "vod_pic": data.get('pic') or '',
            "type_name": data.get('tname') or '',
            "vod_year": "",
            "vod_area": "",
            "vod_remarks": "",
            "vod_actor": (data.get('owner') or {}).get('name') or '',
            "vod_director": (data.get('owner') or {}).get('name') or '',
            "vod_content": data.get('desc') or '',
            "vod_play_from": 'B站',
            "vod_play_url": '#'.join(play_parts)
        }
        return {'list': [vod]}
    def searchContent(self, key, quick, pg='1'):
        result = self.categoryContent(key, pg, False, {})
        return {'list': result.get('list', []), 'page': int(pg), 'pagecount': 9999, 'limit': 90, 'total': 999999}
    def playerContent(self, flag, id, vipFlags):
        ids = str(id).split('_')
        url = 'https://api.bilibili.com/x/player/playurl?avid={0}&cid={1}&qn=112&fnval=1&platform=html5'.format(ids[0], ids[1] if len(ids) > 1 else '')
        jo = self.api_get(url)
        durl = (jo.get('data') or {}).get('durl') or []
        play_url = ''
        if durl:
            play_url = max(durl, key=lambda x: int(x.get('size') or 0)).get('url') or ''
        return {"parse": 0, "playUrl": '', "url": play_url, "header": {"Referer": "https://www.bilibili.com", "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36", "Accept-Encoding": "gzip, deflate"}}
    def localProxy(self, param):
        return [200, "video/MP2T", {}, ""]
