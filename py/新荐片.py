import concurrent.futures
import json
import sys
import time
import requests
sys.path.append('..')
from base.spider import Spider
class Spider(Spider):
    host = 'https://api.ubj83.com'
    headers = {'User-Agent': 'Mozilla/5.0 (Linux; Android 11; M2012K10C Build/RP1A.200720.011; wv) AppleWebKit/537.36 (KHTML, like Gecko) Version/4.0 Chrome/87.0.4280.141 Mobile Safari/537.36;webank/h5face;webank/1.0;netType:NETWORK_WIFI;appVersion:416;packageName:com.jp3.xg3', 'Accept': 'application/json, text/plain, */*', 'Accept-Encoding': 'gzip, deflate', 'x-requested-with': 'com.jp3.xg3', 'accept-language': 'zh-CN,zh;q=0.9,en-US;q=0.8,en;q=0.7'}
    def init(self, extend=''):
        self.ihost = ''
        self._dead_until = 0
        self._home_list = []
        try:
            data = self._get('/api/appAuthConfig')
            host = str((data.get('data') or {}).get('imgDomain') or '')
            if host:
                self.ihost = host if host.startswith('http') else 'https://' + host
        except Exception:
            pass
    def getName(self):
        return '新荐片'
    def isVideoFormat(self, url):
        return bool(url) and any(x in str(url).lower() for x in ('.m3u8', '.mp4', '.flv'))
    def manualVideoCheck(self):
        return False
    def destroy(self):
        pass
    def _get(self, path, params=None):
        if time.time() < getattr(self, '_dead_until', 0):
            return {}
        try:
            r = requests.get(self.host + path, params=params, headers=self.headers, timeout=8)
            r.encoding = 'utf-8'
            data = r.json()
            return data if isinstance(data, dict) else {}
        except Exception:
            self._dead_until = time.time() + 60
            return {}
    def getfts(self, id):
        data = self._get('/api/crumb/filterOptions', {'fcate_pid': id})
        fts = []
        for i in data.get('data') or []:
            if isinstance(i, dict) and i.get('key'):
                fts.append({'key': str(i['key']), 'name': str(i['key']), 'value': [{'n': str(j.get('name') or ''), 'v': str(j.get('id') or '')} for j in i.get('data') or [] if isinstance(j, dict)]})
        return str(id), fts
    def build_cl(self, data, tid=''):
        videos = []
        for i in data or []:
            if not isinstance(i, dict) or i.get('id') is None:
                continue
            text = json.dumps(i.get('res_categories', []), ensure_ascii=False)
            pic = str(i.get('path') or i.get('cover_image') or i.get('thumbnail') or '')
            if pic and not pic.startswith('http'):
                pic = getattr(self, 'ihost', '') + pic
            videos.append({'vod_id': '%s@%s' % (i.get('id'), '67' if '短剧' in text and '67' in text else tid), 'vod_name': str(i.get('title') or ''), 'vod_pic': pic, 'vod_remarks': str(i.get('mask') or ''), 'vod_year': str(i.get('score') or '')})
        return videos
    def homeContent(self, filter):
        cdata = self._get('/api/term/home_fenlei')
        rows = [k for k in cdata.get('data') or [] if isinstance(k, dict) and 'abbr' in k and k.get('id') is not None]
        classes = [{'type_name': str(k.get('name') or ''), 'type_id': str(k['id'])} for k in rows]
        filters = {}
        if classes:
            with concurrent.futures.ThreadPoolExecutor(max_workers=min(len(classes), 6)) as executor:
                futures = {executor.submit(self.getfts, a['type_id']): a['type_id'] for a in classes}
                for future in concurrent.futures.as_completed(futures):
                    try:
                        aid, fts = future.result()
                        if fts:
                            filters[aid] = fts
                    except Exception:
                        pass
        lst = []
        if rows:
            hdata = self._get('/api/dyTag/hand_data', {'category_id': rows[0]['id']})
            vals = hdata.get('data') or {}
            if isinstance(vals, dict):
                lst = [item for v in vals.values() if isinstance(v, list) for item in self.build_cl(v)]
            elif isinstance(vals, list):
                lst = self.build_cl(vals)
        self._home_list = lst
        return {'class': classes, 'filters': filters, 'list': lst}
    def homeVideoContent(self):
        if getattr(self, '_home_list', None):
            return {'list': self._home_list}
        return {'list': self.homeContent(False).get('list', [])}
    def categoryContent(self, tid, pg, filter, extend):
        tid = str(tid)
        try:
            page = max(int(pg), 1)
        except Exception:
            page = 1
        params = {'fcate_pid': tid, 'page': page}
        if isinstance(extend, dict):
            params.update(extend)
        data = self._get('/api/crumb/shortList' if tid == '67' else '/api/crumb/list', params)
        lst = self.build_cl(data.get('data') if isinstance(data.get('data'), list) else [], tid)
        return {'list': lst, 'page': page, 'pagecount': 9999 if lst else page, 'limit': 90, 'total': 999999 if lst else 0}
    def detailContent(self, ids):
        raw = str(ids[0] if isinstance(ids, list) and ids else ids or '')
        parts = raw.split('@')
        path, ikey = ('/api/detail', 'vid') if parts[-1] == '67' else ('/api/video/detailv2', 'id')
        data = self._get(path, {ikey: parts[0]})
        v = data.get('data') or {}
        if not isinstance(v, dict) or not v:
            return {'list': []}
        n, p = [], []
        if parts[-1] == '67':
            pdata = [i for i in v.get('playlist') or [] if isinstance(i, dict) and i.get('url')]
            if pdata:
                n = [str(pdata[0].get('source_config_name') or '线路1')]
                p = ['#'.join('%s$%s' % (i.get('title') or '正片', i['url']) for i in pdata)]
        else:
            for i in v.get('source_list_source') or []:
                if not isinstance(i, dict):
                    continue
                eps = [j for j in i.get('source_list') or [] if isinstance(j, dict) and j.get('url')]
                if eps:
                    n.append(str(i.get('name') or '线路%d' % (len(n) + 1)))
                    p.append('#'.join('%s$%s' % (j.get('source_name') or j.get('weight') or '正片', j['url']) for j in eps))
        pic = str(v.get('path') or v.get('cover_image') or v.get('thumbnail') or v.get('pic') or '')
        if pic and not pic.startswith('http'):
            pic = getattr(self, 'ihost', '') + pic
        vod = {'vod_id': raw, 'vod_name': str(v.get('title') or v.get('name') or ''), 'vod_pic': pic, 'type_name': '/'.join(str(i.get('name') or '') for i in v.get('types') or [] if isinstance(i, dict)), 'vod_year': str(v.get('year') or ''), 'vod_area': str(v.get('area') or ''), 'vod_remarks': str(v.get('update_cycle') or ''), 'vod_actor': '/'.join(str(i.get('name') or '') for i in v.get('actors') or [] if isinstance(i, dict)), 'vod_director': '', 'vod_content': str(v.get('description') or ''), 'vod_play_from': '$$$'.join(n), 'vod_play_url': '$$$'.join(p)}
        return {'list': [vod]}
    def searchContent(self, key, quick, pg='1'):
        try:
            page = max(int(pg), 1)
        except Exception:
            page = 1
        data = self._get('/api/v2/search/videoV2', {'key': key, 'page': page, 'pageSize': 20})
        return {'list': self.build_cl(data.get('data') if isinstance(data.get('data'), list) else []), 'page': page, 'pagecount': page, 'limit': 20, 'total': 0}
    def playerContent(self, flag, id, vipFlags):
        return {'parse': 0, 'url': str(id or ''), 'header': {'User-Agent': self.headers['User-Agent'], 'Accept-Encoding': 'gzip, deflate'}}
    def localProxy(self, param):
        return {'code': 404, 'content': b'', 'headers': {}}
    def liveContent(self, url):
        return {'list': []}
