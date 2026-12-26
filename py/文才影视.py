import json
import sys
import threading
import time
import uuid
import requests
sys.path.append('..')
from base.spider import Spider
from Crypto.Hash import MD5, SHA1

UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.6478.61 Safari/537.36'


class Spider(Spider):
    def init(self, extend=""):
        hosts = 'https://www.jiabaide.cn'
        try:
            if extend:
                data = json.loads(extend) if isinstance(extend, str) else extend
                if isinstance(data, dict) and data.get('site'):
                    hosts = data['site']
        except Exception:
            pass
        self.host = self.host_late(hosts)

    def getName(self):
        return '文才影视'

    def isVideoFormat(self, url):
        return False

    def manualVideoCheck(self):
        return False

    def action(self, action):
        pass

    def destroy(self):
        pass

    def _get(self, path, param=None):
        try:
            r = requests.get(self.host + path, headers=self.getheaders(param), timeout=8, verify=False)
            r.encoding = 'utf-8'
            return r.json()
        except Exception:
            return {}

    def homeContent(self, filter):
        cdata = self._get('/api/mw-movie/anonymous/get/filer/type')
        fdata = self._get('/api/mw-movie/anonymous/v1/get/filer/list')
        classes = []
        for k in cdata.get('data') or []:
            classes.append({'type_name': k.get('typeName', ''), 'type_id': str(k.get('typeId', ''))})
        filters = {}
        sort_values = [{"n": "最近更新", "v": "2"}, {"n": "人气高低", "v": "3"}, {"n": "评分高低", "v": "4"}]
        for tid, d in (fdata.get('data') or {}).items():
            cur = sort_values.copy()
            if tid == '1':
                del cur[0]
            groups = [{"key": "type", "name": "类型", "value": [{"n": i.get("itemText", ""), "v": i.get("itemValue", "")} for i in d.get("typeList") or []]}]
            if d.get("plotList"):
                groups.append({"key": "v_class", "name": "剧情", "value": [{"n": i.get("itemText", ""), "v": i.get("itemText", "")} for i in d["plotList"]]})
            groups.append({"key": "area", "name": "地区", "value": [{"n": i.get("itemText", ""), "v": i.get("itemText", "")} for i in d.get("districtList") or []]})
            groups.append({"key": "year", "name": "年份", "value": [{"n": i.get("itemText", ""), "v": i.get("itemText", "")} for i in d.get("yearList") or []]})
            groups.append({"key": "lang", "name": "语言", "value": [{"n": i.get("itemText", ""), "v": i.get("itemText", "")} for i in d.get("languageList") or []]})
            groups.append({"key": "sort", "name": "排序", "value": cur})
            filters[str(tid)] = groups
        lst = []
        try:
            lst = self.homeVideoContent().get('list', [])
        except Exception:
            lst = []
        return {'class': classes, 'filters': filters, 'list': lst}

    def homeVideoContent(self):
        data1 = self._get('/api/mw-movie/anonymous/v1/home/all/list')
        data2 = self._get('/api/mw-movie/anonymous/home/hotSearch')
        data = []
        for i in (data1.get('data') or {}).values():
            if isinstance(i, dict):
                data.extend(i.get('list') or [])
        data.extend(data2.get('data') or [])
        return {'list': self.getvod(data)}

    def categoryContent(self, tid, pg, filter, extend):
        extend = extend if isinstance(extend, dict) else {}
        params = {
            "area": extend.get('area', ''),
            "filterStatus": "1",
            "lang": extend.get('lang', ''),
            "pageNum": str(pg or '1'),
            "pageSize": "30",
            "sort": extend.get('sort', '1'),
            "sortBy": "1",
            "type": extend.get('type', ''),
            "type1": str(tid),
            "v_class": extend.get('v_class', ''),
            "year": extend.get('year', '')
        }
        data = self._get('/api/mw-movie/anonymous/video/list?' + self.js(params), params)
        lst = ((data.get('data') or {}).get('list')) or []
        return {'list': self.getvod(lst), 'page': str(pg or '1'), 'pagecount': 9999, 'limit': 30, 'total': 999999}

    def detailContent(self, ids):
        vid = str(ids[0]) if ids else ''
        data = self._get('/api/mw-movie/anonymous/video/detail?id=' + vid, {'id': vid})
        item = data.get('data') or {}
        if not item:
            return {'list': []}
        vod = self.getvod([item])[0]
        eps = vod.pop('episodelist', None) or []
        vod['vod_id'] = vid
        vod['vod_play_from'] = '拾光有文才'
        vod['vod_play_url'] = '#'.join('%s$%s@@%s' % (i.get('name', '') if len(eps) > 1 else vod.get('vod_name', ''), vid, i.get('nid', '')) for i in eps)
        return {'list': [vod]}

    def searchContent(self, key, quick, pg="1"):
        params = {"keyword": key, "pageNum": str(pg or '1'), "pageSize": "8", "sourceCode": "1"}
        data = self._get('/api/mw-movie/anonymous/video/searchByWord?' + self.js(params), params)
        lst = (((data.get('data') or {}).get('result') or {}).get('list')) or []
        return {'list': self.getvod(lst), 'page': str(pg or '1'), 'pagecount': 9999, 'limit': 8, 'total': 999999}

    def playerContent(self, flag, id, vipFlags):
        header = {'User-Agent': UA, 'Accept-Encoding': 'gzip, deflate', 'Origin': self.host, 'Referer': self.host + '/'}
        ids = str(id).split('@@')
        if len(ids) < 2:
            return {'parse': 0, 'url': '', 'header': header}
        pdata = self._get('/api/mw-movie/anonymous/v2/video/episode/url?clientType=1&id=%s&nid=%s' % (ids[0], ids[1]), {'clientType': '1', 'id': ids[0], 'nid': ids[1]})
        vlist = []
        for i in (pdata.get('data') or {}).get('list') or []:
            vlist.extend([i.get('resolutionName', ''), i.get('url', '')])
        return {'parse': 0, 'url': vlist, 'header': header}

    def localProxy(self, param):
        return [404, 'text/plain', '']

    def host_late(self, url_list):
        if isinstance(url_list, str):
            urls = [u.strip() for u in url_list.split(',') if u.strip() and u.strip().startswith('http')]
        else:
            urls = [u for u in url_list if isinstance(u, str) and u.startswith('http')]
        if not urls:
            return 'https://www.jiabaide.cn'
        if len(urls) <= 1:
            return urls[0].rstrip('/')
        results = {}

        def test_host(url):
            try:
                start = time.time()
                requests.head(url, timeout=2, allow_redirects=False, verify=False)
                results[url] = (time.time() - start) * 1000
            except Exception:
                results[url] = float('inf')

        threads = []
        for url in urls:
            t = threading.Thread(target=test_host, args=(url,))
            threads.append(t)
            t.start()
        for t in threads:
            t.join(timeout=3)
        if not results:
            return urls[0].rstrip('/')
        return min(results.items(), key=lambda x: x[1])[0].rstrip('/')

    def md5(self, sign_key):
        h = MD5.new()
        h.update(sign_key.encode('utf-8'))
        return h.hexdigest()

    def js(self, param):
        return '&'.join('%s=%s' % (k, v) for k, v in param.items())

    def getheaders(self, param=None):
        param = dict(param) if isinstance(param, dict) else {}
        t = str(int(time.time() * 1000))
        param['key'] = 'cb808529bae6b6be45ecfab29a4889bc'
        param['t'] = t
        sha1_hash = SHA1.new()
        sha1_hash.update(self.md5(self.js(param)).encode('utf-8'))
        return {
            'User-Agent': UA,
            'Accept': 'application/json, text/plain, */*',
            'Accept-Encoding': 'gzip, deflate',
            'sign': sha1_hash.hexdigest(),
            't': t,
            'deviceid': str(uuid.uuid4())
        }

    def convert_field_name(self, field):
        field = field.lower()
        if field.startswith('vod') and len(field) > 3:
            field = field.replace('vod', 'vod_')
        if field.startswith('type') and len(field) > 4:
            field = field.replace('type', 'type_')
        return field

    def getvod(self, array):
        out = []
        for item in array or []:
            if not isinstance(item, dict):
                continue
            vod = {self.convert_field_name(k): v for k, v in item.items()}
            if 'vod_id' in vod:
                vod['vod_id'] = str(vod['vod_id'])
            elif 'id' in vod:
                vod['vod_id'] = str(vod['id'])
            out.append(vod)
        return out
