import sys
import time
import uuid
import hashlib
import requests
sys.path.append('..')
from base.spider import Spider


class Spider(Spider):
    host = 'https://tvapi211.magicetech.com'
    headers = {'User-Agent': 'okhttp/3.11.0', 'Accept-Encoding': 'gzip, deflate'}

    def init(self, extend=""):
        self.uid = ''
        self.token = ''
        self.code = ''
        self._home_cache = None
        self._items = {}
        try:
            self.uid = self.getCache('uid') or ''
        except Exception:
            self.uid = ''
        if not self.uid:
            self.uid = str(uuid.uuid4())
            try:
                self.setCache('uid', self.uid)
            except Exception:
                pass
        self._login()

    def getName(self):
        return '爱瓜影视'

    def isVideoFormat(self, url):
        return False

    def manualVideoCheck(self):
        return False

    def destroy(self):
        pass

    def _login(self):
        for _ in range(2):
            try:
                data = self._post('/hr_1_1_0/apptvapi/web/index.php/user/auth-login', {}, auth=False)
                v = (data or {}).get('data') or {}
                if v.get('user_token'):
                    self.token = v.get('user_token') or ''
                    self.code = v.get('authcode') or ''
                    return True
            except Exception:
                pass
        return False

    def _ensure(self):
        if not getattr(self, 'uid', ''):
            self.uid = str(uuid.uuid4())
        if not getattr(self, 'token', ''):
            self._login()

    def _post(self, path, body, auth=True):
        payload = dict(body or {})
        if auth:
            payload.setdefault('token', getattr(self, 'token', ''))
            payload.setdefault('authcode', getattr(self, 'code', ''))
        payload.update({"product": "4", "ver": "1.1.0", "debug": "1", "appId": "1", "osType": "3", "marketChannel": "tv", "sysVer": "11", "time": str(int(time.time())), "packageName": "com.gzsptv.gztvvideo", "udid": getattr(self, 'uid', '') or str(uuid.uuid4())})
        text = '&'.join(f"{k}={v}" for k, v in sorted(payload.items()) if v != '')
        payload['sign'] = hashlib.md5(f"jI7POOBbmiUZ0lmi{text}D9ShYdN51ksWptpkTu11yenAJu7Zu3cR".encode('utf-8')).hexdigest().upper()
        r = requests.post(self.host + path, json=payload, headers=self.headers, timeout=8)
        r.encoding = 'utf-8'
        return r.json()

    def _api(self, path, body=None):
        self._ensure()
        try:
            return self._post(path, body or {})
        except Exception:
            self.token = ''
            self.code = ''
            if self._login():
                try:
                    return self._post(path, body or {})
                except Exception:
                    return {}
            return {}

    def homeContent(self, filter):
        data = self._api('/hr_1_1_0/apptvapi/web/index.php/video/filter-header')
        classes = []
        filters = {}
        for k in (data or {}).get('data') or []:
            tid = str(k.get('channel_id'))
            classes.append({'type_name': k.get('channel_name'), 'type_id': tid})
            filters[tid] = []
            for i in k.get('search_box') or []:
                vals = [{'n': j.get('display'), 'v': str(j.get('value'))} for j in i.get('list') or [] if str(j.get('value')) not in ('', 'None')]
                if vals:
                    if not any(v['v'] in ('0', 'hot') for v in vals):
                        vals = [{'n': '全部', 'v': ''}] + vals
                    filters[tid].append({'key': i.get('field'), 'name': i.get('label'), 'value': vals})
        videos = self.homeVideoContent().get('list') or []
        return {'class': classes, 'filters': filters, 'list': videos}

    def homeVideoContent(self):
        if getattr(self, '_home_cache', None):
            return {'list': self._home_cache}
        data = self._api('/hr_1_1_0/apptvapi/web/index.php/video/index-tv')
        videos = []
        for block in (data or {}).get('data') or []:
            videos.extend(self.getlist(block.get('banner') or []))
            if len(videos) >= 24:
                break
        videos = [v for v in videos if v.get('vod_name') and v.get('vod_id')][:24]
        if videos:
            self._home_cache = videos
        return {'list': videos}

    def categoryContent(self, tid, pg, filter, extend):
        extend = extend if isinstance(extend, dict) else {}
        body = {'channel_id': tid, 'area': extend.get('area') or '0', 'year': extend.get('year') or '0', 'sort': extend.get('sort') or '0', 'tag': extend.get('tag') or 'hot', 'status': extend.get('status') or '0', 'page_num': pg, 'page_size': '24'}
        data = self._api('/hr_1_1_0/apptvapi/web/index.php/video/filter-video', body)
        videos = self.getlist(((data or {}).get('data') or {}).get('list') or [])
        return {'list': videos, 'page': int(pg or 1), 'pagecount': 9999 if videos else int(pg or 1), 'limit': 24, 'total': 999999}

    def detailContent(self, ids):
        raw = str(ids[0]) if ids else ''
        parts = raw.split('@')
        channel_id = parts[0] if parts else ''
        video_id = parts[1] if len(parts) > 1 else ''
        data = self._api('/hr_1_1_0/apptvapi/web/index.php/video/detail', {'channel_id': channel_id, 'video_id': video_id})
        info = (data or {}).get('data') or {}
        cached = getattr(self, '_items', {}).get(raw) or {}
        vdata = {}
        for k in info.get('chapters') or []:
            for j in k.get('sourcelist') or []:
                name = j.get('source_name') or '线路'
                vdata.setdefault(name, []).append(f"{k.get('title') or '正片'}${j.get('source_url') or ''}")
        names = list(vdata.keys())
        vod = {'vod_id': raw, 'vod_name': info.get('video_name') or cached.get('vod_name') or '', 'vod_pic': info.get('cover') or cached.get('vod_pic') or '', 'vod_remarks': info.get('flag') or cached.get('vod_remarks') or '', 'vod_content': info.get('intro') or cached.get('vod_content') or '', 'vod_play_from': '$$$'.join(names), 'vod_play_url': '$$$'.join('#'.join(vdata[n]) for n in names)}
        return {'list': [vod]}

    def searchContent(self, key, quick, pg="1"):
        data = self._api('/hr_1_1_0/apptvapi/web/index.php/search/letter-result', {'keyword': key, 'page_num': pg})
        videos = self.getlist(((data or {}).get('data') or {}).get('list') or [])
        return {'list': videos, 'page': int(pg or 1), 'pagecount': 9999 if videos else 1, 'limit': 24, 'total': 999999}

    def playerContent(self, flag, id, vipFlags):
        return {"parse": 0, "url": id, "header": {"User-Agent": "Dalvik/2.1.0 (Linux; U; Android 11; M2012K10C Build/RP1A.200720.011)", "Origin": "https://aigua.tv", "Referer": "https://aigua.tv/"}}

    def localProxy(self, param):
        return None

    def getlist(self, data):
        videos = []
        for i in data or []:
            if not isinstance(i, dict):
                continue
            v = i.get('video') if isinstance(i.get('video'), dict) else i
            name = v.get('video_name') or i.get('title') or v.get('title') or ''
            pic = v.get('cover') or i.get('image') or v.get('pic') or ''
            cid = v.get('channel_id')
            vid = v.get('video_id')
            if vid is None and i.get('content'):
                vid = str(i.get('content')).split('video_id=')[-1].split('&')[0]
            if not name or vid is None:
                continue
            item = {'vod_id': f"{cid}@{vid}", 'vod_name': name, 'vod_pic': pic, 'vod_year': str(v.get('score') or v.get('year') or ''), 'vod_remarks': v.get('flag') or i.get('stitle') or '', 'vod_content': v.get('intro') or ''}
            videos.append(item)
            if not hasattr(self, '_items'):
                self._items = {}
            self._items[item['vod_id']] = item
        return videos
