import sys
import json
import re
import base64
from urllib.parse import urljoin, quote
sys.path.append('..')
try:
    from base.spider import Spider
except ImportError:
    import requests as rq
    class Spider:
        def fetch(self, url, headers=None, **kw):
            kw.pop('timeout', None)
            r = rq.get(url, headers=headers, timeout=12, **kw)
            r.encoding = 'utf-8'
            return r
class Spider(Spider):
    def getName(self):
        return '太二追剧'
    def init(self, extend=''):
        self.extend = '' if isinstance(extend, list) else (extend or '')
        self.host = 'https://v.tai2.lol'
        self.header = {'User-Agent': 'Mozilla/5.0 (Linux; Android 13; SM-G998B) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Mobile Safari/537.36', 'Referer': self.host + '/', 'Accept-Language': 'zh-CN,zh;q=0.9', 'Accept-Encoding': 'gzip, deflate'}
    def _txt(self, url, referer=None, timeout=12):
        headers = dict(self.header)
        if referer:
            headers['Referer'] = referer
        try:
            rsp = self.fetch(url, headers=headers, timeout=timeout)
            try:
                rsp.encoding = 'utf-8'
            except Exception:
                pass
            return rsp.text
        except Exception:
            return ''
    def _api(self, params):
        url = self.host + '/api.php/provide/vod/?' + params
        text = self._txt(url)
        try:
            return json.loads(text)
        except Exception:
            return {}
    def _item(self, v):
        return {'vod_id': str(v.get('vod_id') or ''), 'vod_name': str(v.get('vod_name') or ''), 'vod_pic': str(v.get('vod_pic') or ''), 'vod_remarks': str(v.get('vod_remarks') or ''), 'vod_year': str(v.get('vod_year') or ''), 'type_name': str(v.get('type_name') or '')}
    def homeContent(self, filter=False):
        result = {'class': [{'type_id': '21', 'type_name': '剧集'}, {'type_id': '22', 'type_name': '综艺'}], 'filters': {'21': [], '22': []}}
        result['list'] = self.homeVideoContent().get('list', [])
        return result
    def homeVideoContent(self):
        j = self._api('ac=detail&t=21&pg=1')
        return {'list': [self._item(v) for v in (j.get('list') or []) if v.get('vod_id')]}
    def categoryContent(self, tid, pg, filter=False, extend=None):
        page = str(pg or '1')
        j = self._api('ac=detail&t=' + quote(str(tid)) + '&pg=' + quote(page))
        videos = [self._item(v) for v in (j.get('list') or []) if v.get('vod_id')]
        return {'list': videos, 'page': int(page), 'pagecount': int(j.get('pagecount') or 1), 'limit': int(j.get('limit') or 20), 'total': int(j.get('total') or len(videos))}
    def detailContent(self, ids):
        vod_id = str(ids[0] if isinstance(ids, (list, tuple)) else ids)
        j = self._api('ac=detail&ids=' + quote(vod_id))
        arr = j.get('list') or []
        if not arr:
            return {'list': []}
        v = arr[0]
        vod = self._item(v)
        vod.update({'vod_area': str(v.get('vod_area') or ''), 'vod_actor': str(v.get('vod_actor') or ''), 'vod_director': str(v.get('vod_director') or ''), 'vod_content': re.sub(r'<[^>]+>', '', str(v.get('vod_blurb') or v.get('vod_content') or '')).strip(), 'vod_play_from': str(v.get('vod_play_from') or '默认线路'), 'vod_play_url': str(v.get('vod_play_url') or '')})
        if not vod['vod_play_url']:
            vod['vod_play_url'] = '正片$' + self.host + '/index.php/vod/detail/id/' + vod_id + '.html'
        return {'list': [vod]}
    def searchContent(self, key, quick=False, pg='1'):
        j = self._api('ac=detail&wd=' + quote(str(key or '')) + '&pg=' + quote(str(pg or '1')))
        return {'list': [self._item(v) for v in (j.get('list') or []) if v.get('vod_id')], 'page': int(pg or 1), 'pagecount': int(j.get('pagecount') or 1), 'limit': int(j.get('limit') or 20), 'total': int(j.get('total') or 0)}
    def playerContent(self, flag, id, vipFlags=None):
        url = str(id or '')
        if re.search(r'\.(m3u8|mp4)(\?|#|$)', url, re.I):
            return {'parse': 0, 'playUrl': '', 'url': url, 'header': {'User-Agent': self.header['User-Agent'], 'Referer': self.host + '/'}}
        if url.startswith('http'):
            return {'parse': 1, 'playUrl': '', 'url': url, 'header': {'User-Agent': self.header['User-Agent'], 'Referer': self.host + '/'}}
        page = urljoin(self.host + '/', url)
        html = self._txt(page)
        real = ''
        m = re.search(r'player_aaaa=(\{.*?\})</script>', html, re.S)
        if m:
            try:
                data = json.loads(m.group(1))
                real = str(data.get('url') or '')
                if str(data.get('encrypt')) in ('1', '2') and real:
                    try:
                        real = base64.b64decode(real).decode('utf-8')
                    except Exception:
                        pass
            except Exception:
                real = ''
        if real and re.search(r'\.(m3u8|mp4)(\?|#|$)', real, re.I):
            return {'parse': 0, 'playUrl': '', 'url': real.replace('\\/', '/'), 'header': {'User-Agent': self.header['User-Agent'], 'Referer': page}}
        return {'parse': 1, 'playUrl': '', 'url': real.replace('\\/', '/') if real else page, 'header': {'User-Agent': self.header['User-Agent'], 'Referer': page}}
    def localProxy(self, param):
        return [200, 'video/MP2T', b'', '']
    def destroy(self):
        pass
    def close(self):
        self.destroy()
