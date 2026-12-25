import sys
sys.path.append('..')
try:
    from base.spider import Spider
except ImportError:
    class Spider:
        def fetch(self, url, headers=None, **kw):
            import requests as rq
            kw.pop('timeout', None)
            r = rq.get(url, headers=headers, timeout=12, **kw)
            r.encoding = 'utf-8'
            return r
import re
from urllib.parse import quote
class Spider(Spider):
    host = 'http://asp.xpgtv.com'
    headers = {"User-Agent": "okhttp/3.12.11", "Accept-Encoding": "gzip, deflate"}
    def init(self, extend=""):
        pass
    def _json(self, url, params=None):
        try:
            return self.fetch(url, headers=self.headers, params=params).json() or {}
        except Exception:
            return {}
    def homeContent(self, filter=False):
        data = self._json(f"{self.host}/api.php/v2.vod/androidtypes")
        dy = {"classes": "类型", "areas": "地区", "years": "年份", "sortby": "排序"}
        filters = {}
        classes = []
        for item in data.get('data') or []:
            tid = str(item.get("type_id"))
            classes.append({"type_name": item.get("type_name"), "type_id": tid})
            item['sortby'] = ['updatetime', 'hits', 'score']
            demos = ['时间', '人气', '评分']
            groups = []
            for dkey in dy:
                values = [str(v).strip() for v in (item.get(dkey) or []) if str(v).strip()]
                if len(values) > 1:
                    groups.append({"key": dkey, "name": dy[dkey], "value": [{"n": "全部", "v": ""}] + [{"n": demos[i] if dkey == "sortby" else v, "v": v} for i, v in enumerate(values)]})
            if groups:
                filters[tid] = groups
        return {"class": classes, "filters": filters, "list": self.homeVideoContent().get('list', [])}
    def homeVideoContent(self):
        rsp = self._json(f"{self.host}/api.php/v2.main/androidhome")
        videos = []
        for i in ((rsp.get('data') or {}).get('list') or []):
            videos.extend(self.getlist(i.get('list') or []))
        return {'list': videos[:60]}
    def categoryContent(self, tid, pg=1, filter=False, extend=None):
        extend = extend if isinstance(extend, dict) else {}
        params = {"page": pg, "type": tid, "area": extend.get('areas', ''), "year": extend.get('years', ''), "sortby": extend.get('sortby', ''), "class": extend.get('classes', '')}
        params = {k: v for k, v in params.items() if v}
        rsp = self._json(f'{self.host}/api.php/v2.vod/androidfilter10086', params=params)
        items = self.getlist(rsp.get('data') or [])
        return {'list': items, 'page': int(pg) if str(pg).isdigit() else 1, 'pagecount': 9999 if items else 1, 'limit': 90, 'total': 999999 if items else 0}
    def detailContent(self, ids):
        vid = ids[0] if isinstance(ids, list) and ids else str(ids)
        rsp = self._json(f'{self.host}/api.php/v3.vod/androiddetail2?vod_id={vid}')
        v = rsp.get('data') or {}
        play_items = []
        for i in v.get('urls') or []:
            key = str(i.get('key') or i.get('name') or '正片').strip().replace('$', '-').replace('#', '-')
            url = str(i.get('url') or '').strip()
            if url:
                play_items.append(f"{key or '正片'}${url}")
        vod = {'vod_id': str(v.get('id') or vid), 'vod_name': v.get('name') or '', 'vod_pic': v.get('pic') or '', 'vod_year': str(v.get('year') or ''), 'vod_area': v.get('area') or '', 'vod_lang': v.get('lang') or '', 'type_name': v.get('className') or '', 'vod_actor': v.get('actor') or '', 'vod_director': v.get('director') or '', 'vod_content': v.get('content') or '', 'vod_remarks': str(v.get('state') or v.get('updateInfo') or ''), 'vod_play_from': 'E佬出品，必属精品', 'vod_play_url': '#'.join(play_items)}
        return {'list': [vod] if v else []}
    def searchContent(self, key, quick=False, pg='1'):
        rsp = self._json(f'{self.host}/api.php/v2.vod/androidsearch10086?page={pg}&wd={quote(str(key))}')
        return {'list': self.getlist(rsp.get('data') or []), 'page': pg}
    def playerContent(self, flag, id, vipFlags=None):
        header = {
            'user_id': 'XPGBOX',
            'token2': 'SnAXiSW8vScXE0Z9aDOnK5xffbO75w1+uPom3WjnYfVEA1oWtUdi2Ihy1N8=',
            'version': 'XPGBOX com.phoenix.tv1.5.7',
            'hash': 'd78a',
            'screenx': '2345',
            'user-agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/117.0.0.0 Safari/537.36',
            'token': 'ElEDlwCVgXcFHFhddiq2JKteHofExRBUrfNlmHrWetU3VVkxnzJAodl52N9EUFS+Dig2A/fBa/V9RuoOZRBjYvI+GW8kx3+xMlRecaZuECdb/3AdGkYpkjW3wCnpMQxf8vVeCz5zQLDr8l8bUChJiLLJLGsI+yiNskiJTZz9HiGBZhZuWh1mV1QgYah5CLTbSz8=',
            'timestamp': '1743060300',
            'screeny': '1065',
        }
        pid = str(id)
        if 'http' not in pid:
            pid = f"http://c.xpgtv.net/m3u8/{pid}.m3u8"
        return {"parse": 0, "url": pid, "header": header}
    def localProxy(self, param):
        pass
    def isVideoFormat(self, url):
        return bool(re.search(r'\.(m3u8|mp4)(\?|$)', str(url), re.I))
    def manualVideoCheck(self):
        return False
    def destroy(self):
        pass
    def getlist(self, data):
        videos = []
        for vod in data or []:
            if not isinstance(vod, dict):
                continue
            remarks = f"更新至{vod.get('updateInfo')}" if vod.get('updateInfo') else str(vod.get('score') or '')
            videos.append({"vod_id": str(vod.get('id')), "vod_name": vod.get('name') or '', "vod_pic": vod.get('pic') or '', "vod_remarks": remarks})
        return videos
