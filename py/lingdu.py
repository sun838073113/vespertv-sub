import json
import random
import sys
from base64 import b64encode, b64decode
from concurrent.futures import ThreadPoolExecutor
sys.path.append('..')
try:
    from base.spider import Spider as _Base
except Exception:
    class _Base:
        def getCache(self, k):
            return None
        def setCache(self, k, v):
            pass
try:
    import requests
    import urllib3
    urllib3.disable_warnings()
except Exception:
    requests = None

class Spider(_Base):
    host = 'https://ldys.sq1005.top'
    headers = {'User-Agent': 'okhttp/4.12.0', 'client': 'app', 'deviceType': 'Android', 'Accept-Encoding': 'gzip, deflate'}
    def init(self, extend=""):
        self.headers = dict(self.headers)
        try:
            self.headers.update({'deviceId': self.getdid()})
        except Exception:
            self.headers.update({'deviceId': ''.join(random.choice('0123456789abcdef') for _ in range(16))})
        token = self.gettk()
        if token:
            self.headers.update({'token': token})
    def getName(self):
        return '灵度影视'
    def isVideoFormat(self, url=""):
        return bool(url) and any(x in str(url) for x in ('.m3u8', '.mp4', '.mkv', '.flv'))
    def manualVideoCheck(self):
        return False
    def destroy(self):
        return None
    def localProxy(self, param=None):
        return None
    def liveContent(self, url=""):
        return {'list': []}
    def _req(self, method, path, jdata=None, params=None):
        if requests is None:
            return {}
        try:
            r = requests.request(method, self.host + path, headers=self.headers, json=jdata, params=params, timeout=10, verify=False)
            if r.status_code != 200:
                return {}
            data = r.json()
            return data if isinstance(data, dict) else {}
        except Exception:
            return {}
    def _records(self, data):
        try:
            rec = data.get('data', {}).get('records', [])
            return rec if isinstance(rec, list) else []
        except Exception:
            return []
    def homeContent(self, filter=False):
        data = self._req('POST', '/api/v1/app/screen/screenType', {})
        cate = {'类型': 'classify', '地区': 'region', '年份': 'year'}
        sort = {'key': 'sreecnTypeEnum', 'name': '排序', 'value': [{'n': '最新', 'v': 'NEWEST'}, {'n': '人气', 'v': 'POPULARITY'}, {'n': '评分', 'v': 'COLLECT'}, {'n': '热搜', 'v': 'HOT'}]}
        classes = []
        filters = {}
        rows = data.get('data') if isinstance(data.get('data'), list) else []
        for k in rows:
            if not isinstance(k, dict) or k.get('id') is None:
                continue
            classes.append({'type_name': str(k.get('name') or ''), 'type_id': str(k.get('id'))})
            filters[str(k.get('id'))] = []
            for v in k.get('children') or []:
                if not isinstance(v, dict) or v.get('name') not in cate:
                    continue
                filters[str(k.get('id'))].append({'name': v.get('name'), 'key': cate[v.get('name')], 'value': [{'n': i.get('name'), 'v': i.get('name')} for i in (v.get('children') or []) if isinstance(i, dict)]})
            filters[str(k.get('id'))].append(sort)
        lst = []
        try:
            lst = self.homeVideoContent().get('list', [])
        except Exception:
            lst = []
        return {'class': classes, 'filters': filters, 'list': lst}
    def homeVideoContent(self):
        data = self._req('POST', '/api/v1/app/recommend/recommendSubList', {'condition': 64, 'pageNum': 1, 'pageSize': 40})
        return {'list': self.getlist(self._records(data))}
    def categoryContent(self, tid="", pg=1, filter=False, extend=None):
        try:
            page = int(pg or 1)
        except Exception:
            page = 1
        cond = {'sreecnTypeEnum': 'NEWEST', 'typeId': tid}
        if isinstance(extend, dict):
            cond.update({k: v for k, v in extend.items() if v})
        if isinstance(filter, dict):
            cond.update({k: v for k, v in filter.items() if v})
        data = self._req('POST', '/api/v1/app/screen/screenMovie', {'condition': cond, 'pageNum': page, 'pageSize': 40})
        lst = self.getlist(self._records(data))
        return {'list': lst, 'page': page, 'pagecount': page + 1 if lst else page, 'limit': 40, 'total': len(lst)}
    def detailContent(self, ids=None):
        try:
            raw = ids[0] if isinstance(ids, (list, tuple)) else ids
            parts = str(raw).split('@@')
            jdata = {'id': int(parts[0]), 'typeId': parts[-1]}
        except Exception:
            return {'list': []}
        v = self._req('POST', '/api/v1/app/play/movieDesc', jdata).get('data') or {}
        if not isinstance(v, dict):
            v = {}
        vod = {'vod_id': str(raw), 'vod_name': v.get('name') or '', 'vod_pic': v.get('cover') or '', 'type_name': v.get('classify') or '', 'vod_year': str(v.get('year') or ''), 'vod_area': v.get('area') or '', 'vod_actor': v.get('star') or '', 'vod_director': v.get('director') or '', 'vod_content': v.get('introduce') or '', 'vod_play_from': '', 'vod_play_url': ''}
        c = self._req('POST', '/api/v1/app/play/movieDetails', jdata).get('data') or {}
        if not isinstance(c, dict):
            c = {}
        lines = c.get('moviePlayerList') or []
        if not lines:
            return {'list': [vod]} if vod['vod_name'] else {'list': []}
        names = {str(i.get('id')): str(i.get('moviePlayerName') or '线路') for i in lines if isinstance(i, dict)}
        first = dict(jdata)
        first.update({'playerId': str(lines[0].get('id'))})
        pd = self.getv(first, c.get('episodeList') or [])
        rest = [i for i in lines[1:] if isinstance(i, dict)]
        if rest:
            with ThreadPoolExecutor(max_workers=min(len(rest), 4)) as executor:
                futures = [executor.submit(self.getd, jdata, player) for player in rest]
                for fut in futures:
                    try:
                        o, p = fut.result(timeout=12)
                        pd.update(self.getv(o, p))
                    except Exception:
                        pass
        w = []
        e = []
        for i, x in pd.items():
            if x:
                w.append(names.get(i, '线路'))
                e.append(x)
        vod['vod_play_from'] = '$$$'.join(w)
        vod['vod_play_url'] = '$$$'.join(e)
        return {'list': [vod]}
    def searchContent(self, key="", quick=False, pg="1"):
        try:
            page = int(pg or 1)
        except Exception:
            page = 1
        data = self._req('POST', '/api/v1/app/search/searchMovie', {'condition': {'value': key}, 'pageNum': page, 'pageSize': 40})
        return {'list': self.getlist(self._records(data)), 'page': page, 'pagecount': page, 'limit': 40, 'total': len(self._records(data))}
    def playerContent(self, flag="", id="", vipFlags=None):
        try:
            jdata = json.loads(self.d64(id))
        except Exception:
            return {'parse': 1, 'url': str(id or '')}
        data = self._req('POST', '/api/v1/app/play/movieDetails', jdata).get('data') or {}
        url = data.get('url') if isinstance(data, dict) else ''
        if url:
            pd = self._req('GET', '/api/v1/app/play/analysisMovieUrl', params={'playerUrl': url, 'playerId': jdata.get('playerId')})
            parsed = pd.get('data')
            if isinstance(parsed, str) and parsed.startswith('http'):
                url = parsed
        return {'parse': 0 if url and any(x in url for x in ('.m3u8', '.mp4')) else 1, 'url': url or '', 'header': {'User-Agent': 'okhttp/4.12.0', 'Accept-Encoding': 'gzip, deflate'}}
    def gettk(self):
        data = self._req('GET', '/api/v1/app/user/visitorInfo')
        try:
            return data.get('data', {}).get('token') or ''
        except Exception:
            return ''
    def getdid(self):
        did = None
        try:
            did = self.getCache('ldid')
        except Exception:
            did = None
        if not did:
            did = ''.join(random.choice('0123456789abcdef') for _ in range(16))
            try:
                self.setCache('ldid', did)
            except Exception:
                pass
        return did
    def getd(self, jdata, player):
        x = dict(jdata)
        x.update({'playerId': str(player.get('id'))})
        response = self._req('POST', '/api/v1/app/play/movieDetails', x).get('data') or {}
        return x, response.get('episodeList') or []
    def getv(self, d, c):
        g = []
        for i in c or []:
            if not isinstance(i, dict):
                continue
            j = dict(d)
            j.update({'episodeId': str(i.get('id'))})
            g.append(str(i.get('episode') or '播放') + '$' + self.e64(json.dumps(j)))
        return {d.get('playerId'): '#'.join(g)}
    def getlist(self, data):
        videos = []
        for i in data or []:
            if not isinstance(i, dict) or i.get('id') is None:
                continue
            videos.append({'vod_id': str(i.get('id')) + '@@' + str(i.get('typeId') or ''), 'vod_name': i.get('name') or '', 'vod_pic': i.get('cover') or '', 'vod_year': str(i.get('year') or ''), 'vod_remarks': str(i.get('totalEpisode') or '')})
        return videos
    def e64(self, text):
        try:
            return b64encode(str(text).encode('utf-8')).decode('utf-8')
        except Exception:
            return ''
    def d64(self, encoded_text):
        try:
            return b64decode(str(encoded_text).encode('utf-8')).decode('utf-8')
        except Exception:
            return ''
