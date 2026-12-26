import json
import re
import sys
import threading
import time
from base64 import b64decode, b64encode
import requests
from Crypto.Cipher import AES
from Crypto.Hash import MD5
from Crypto.Util.Padding import unpad
sys.path.append('..')
from base.spider import Spider


class Spider(Spider):
    token = ''
    phost = ''
    bhost = []
    names = []
    aid = ''
    did = ''

    def __init__(self):
        self.token = ''
        self.phost = ''
        self.bhost = []
        self.names = []
        self.aid = ''
        self.did = ''

    def init(self, extend=""):
        try:
            self.did = self.getdid()
        except Exception:
            self.did = self.md5(str(int(time.time() * 1000)))
        try:
            self.token = self.gettoken()
        except Exception:
            self.token = ''
        try:
            domain = self.domain() or {}
            self.phost = self.host_late(domain.get('domain_preview') or [])
            self.bhost = domain.get('domain_original') or []
            self.names = domain.get('name_original') or []
        except Exception:
            pass

    def fetch(self, url, headers=None, **kw):
        kw.pop('timeout', None)
        return requests.get(url, headers=headers or self.headers, timeout=10, **kw)

    def post(self, url, headers=None, **kw):
        kw.pop('timeout', None)
        return requests.post(url, headers=headers or self.headers, timeout=10, **kw)

    def getName(self):
        return "浴火社"

    def isVideoFormat(self, url):
        return bool(url) and ('.m3u8' in str(url).lower() or '.mp4' in str(url).lower())

    def manualVideoCheck(self):
        return False

    def destroy(self):
        pass

    host = 'https://lulu-api-92mizw.jcdwn.com'

    headers = {
        'User-Agent': 'okhttp/4.11.0',
        'referer': 'https://app.nova-traffic-1688.com',
        'Accept-Encoding': 'gzip, deflate',
    }

    def homeContent(self, filter=False):
        BASE_CATEGORIES = [
            {'type_name': '片商', 'type_id': 'makers'},
            {'type_name': '演员', 'type_id': 'actor'}
        ]

        SORT_OPTIONS = {
            'key': 'sortby',
            'name': 'sortby',
            'value': [
                {'n': '最新', 'v': 'on_shelf_at'},
                {'n': '最热', 'v': 'hot'}
            ]
        }

        try:
            tags = self.getdata('/api/v1/video/tag?current=1&pageSize=100&level=1') or {}
        except Exception:
            tags = {}
        try:
            producers = self.getdata('/api/v1/video/producer?current=1&pageSize=100&status=1') or {}
        except Exception:
            producers = {}
        try:
            regions = self.getdata('/api/v1/video/region?current=1&pageSize=100') or {}
        except Exception:
            regions = {}
        result = {'class': [], 'filters': {}}
        result['class'].extend(BASE_CATEGORIES)
        for category in BASE_CATEGORIES:
            result['filters'][category['type_id']] = [SORT_OPTIONS]
        if isinstance(tags.get('data'), list) and tags.get('data'):
            main_tag = tags['data'][0]
            result['class'].append({
                'type_name': '发现',
                'type_id': f'{main_tag["id"]}_tag'
            })
            tag_values = [
                {'n': tag['name'], 'v': f"{tag['id']}_tag"}
                for tag in tags['data'][1:]
                if tag.get('id')
            ]
            result['filters'][f'{main_tag["id"]}_tag'] = [
                {'key': 'tagtype', 'name': 'tagtype', 'value': tag_values},
                SORT_OPTIONS
            ]

        region_filter = {
            'key': 'region_ids',
            'name': 'region_ids',
            'value': [
                {'n': region['name'], 'v': region['id']}
                for region in (regions.get('data') if isinstance(regions.get('data'), list) else [])[1:]
                if region.get('id')
            ]
        }
        self.aid = regions['data'][0].get('id', '') if isinstance(regions.get('data'), list) and regions.get('data') and isinstance(regions['data'][0], dict) else ''
        result['filters']['actor'].append({
            'key': 'region_id',
            'name': 'region_id',
            'value': region_filter['value'][:2]
        })
        complex_sort = {
            'key': 'sortby',
            'name': 'sortby',
            'value': [
                {'n': '综合', 'v': 'complex'},
                *SORT_OPTIONS['value']
            ]
        }
        producer_filters = [region_filter, complex_sort]
        for producer in producers.get('data') if isinstance(producers.get('data'), list) else []:
            result['class'].append({
                'type_name': producer['name'],
                'type_id': f'{producer["id"]}_sx'
            })
            result['filters'][f'{producer["id"]}_sx'] = producer_filters
        result['list'] = self.homeVideoContent()['list']
        return result

    def homeVideoContent(self):
        try:
            data = self.getdata('/api/v1/video?current=1&pageSize=60&region_ids=&sortby=complex')
            return {'list': self.getlist(data)}
        except Exception:
            return {'list': []}

    def categoryContent(self, tid, pg=1, filter=False, extend=None):
        tid = str(tid)
        extend = extend if isinstance(extend, dict) else {}
        data = []
        try:
            data = self._category(tid, pg, filter, extend) or []
        except Exception:
            data = []
        result = {}
        result['list'] = data
        result['page'] = int(pg) if str(pg).isdigit() else 1
        result['pagecount'] = 9999
        result['limit'] = 90
        result['total'] = 999999
        return result

    def _category(self, tid, pg, filter, extend):
        if 'act' in tid:
            data=self.getact(tid, pg, filter, extend)
        elif 'tag' in tid:
            data=self.gettag(tid, pg, filter, extend)
        elif 'sx' in tid:
            data=self.getsx(tid, pg, filter, extend)
        elif 'make' in tid:
            data=self.getmake(tid, pg, filter, extend)
        return data or []

    def detailContent(self, ids):
        try:
            v = self.getdata(f'/api/v1/video?current=1&pageSize=1&id={ids[0]}&detail=1')
            v = v['data'][0]
        except Exception:
            return {'list': []}
        vod = {
            'vod_id': str(ids[0]),
            'vod_name': str(v.get('title') or ''),
            'vod_pic': self.getimg(v.get('coverphoto_h') or v.get('coverphoto_v')),
            'vod_remarks': str(v.get('remarks') or ''),
            'vod_content': str(v.get('description') or v.get('intro') or ''),
            'type_name': '/'.join([str(x) for x in (v.get('tag_names') or [])]),
            'vod_play_from': '浴火社',
            'vod_play_url': ''
        }
        p=[]
        for i, j in enumerate(self.bhost or []):
            name = self.names[i] if i < len(self.names or []) else str(i + 1)
            path = v.get('highres_url') or v.get('preview_url') or ''
            if path:
                p.append(f'{name}${j}{path}@@@{v.get("id", ids[0])}')
        vod['vod_play_url'] = '#'.join(p)
        return {'list':[vod]}

    def searchContent(self, key, quick, pg="1"):
        try:
            from urllib.parse import quote as _q
            data = self.getdata(f'/api/v1/video?current={pg}&pageSize=30&title={_q(str(key))}')
            return {'list': self.getlist(data), 'page': int(pg) if str(pg).isdigit() else 1}
        except Exception:
            return {'list': [], 'page': 1}

    def playerContent(self, flag, id, vipFlags=None):
        proxy = ''
        try:
            proxy = self.getProxyUrl() if hasattr(self, 'getProxyUrl') else ''
        except Exception:
            proxy = ''
        if proxy:
            url = f'{proxy}&url={self.e64(str(id))}&type=m3u8'
        else:
            url = str(id).split('@@@')[0]
        return {'parse': 0, 'url': url, 'header': self.headers}

    def localProxy(self, param):
        if not isinstance(param, dict):
            return [200, 'text/plain', 'OK']
        if param.get('type')=='image':
            data=self.fetch(param.get('url'), headers=self.headers).text
            content=b64decode(data.encode('utf-8'))
            return [200, 'image/png', content]
        if param.get('type')=='m3u8':
            ids=self.d64(param.get('url')).split('@@@')
            data=self.fetch(ids[0], headers=self.headers).text
            lines = data.strip().split('\n')
            for index, string in enumerate(lines):
                if 'URI=' in string:
                    proxy = self.getProxyUrl() if hasattr(self, 'getProxyUrl') else ''
                    replacement = f'URI="{proxy}&id={ids[1]}&type=mkey"'
                    lines[index]=re.sub(r'URI="[^"]+"', replacement, string)
                    continue
                if '#EXT' not in string and 'http' not in string:
                    last_slash_index = ids[0].rfind('/')
                    lpath = ids[0][:last_slash_index + 1]
                    lines[index] = f'{lpath}{string}'
            data = '\n'.join(lines)
            return [200, 'audio/x-mpegurl', data]
        if param.get('type')=='mkey':
            id=param.get('id')
            headers = {
                'User-Agent': 'Mozilla/5.0 (Linux; Android 11; M2012K10C Build/RP1A.200720.011; wv) AppleWebKit/537.36 (KHTML, like Gecko) Version/4.0 Chrome/87.0.4280.141 Mobile Safari/537.36',
                'authdog': self.token,
                'Accept-Encoding': 'gzip, deflate'
            }
            response = self.fetch(f'{self.host}/api/v1/video/key/{id}', headers=headers)
            type=response.headers.get('Content-Type')
            return [200, type, response.content]

    def e64(self, text):
        try:
            text_bytes = text.encode('utf-8')
            encoded_bytes = b64encode(text_bytes)
            return encoded_bytes.decode('utf-8')
        except Exception as e:
            print(f"Base64编码错误: {str(e)}")
            return ""

    def d64(self,encoded_text):
        try:
            encoded_bytes = encoded_text.encode('utf-8')
            decoded_bytes = b64decode(encoded_bytes)
            return decoded_bytes.decode('utf-8')
        except Exception as e:
            print(f"Base64解码错误: {str(e)}")
            return ""

    def getdid(self):
        did = self.md5(str(int(time.time() * 1000)))
        try:
            cached = self.getCache('did')
            if cached:
                return cached
        except Exception:
            pass
        try:
            self.setCache('did', did)
        except Exception:
            pass
        return did

    def host_late(self, url_list):
        if isinstance(url_list, str):
            urls = [u.strip() for u in url_list.split(',')]
        else:
            urls = url_list
        if len(urls) <= 1:
            return urls[0] if urls else ''
        results = {}
        threads = []

        def test_host(url):
            try:
                start_time = time.time()
                response = requests.head(url, timeout=1.0, allow_redirects=False)
                delay = (time.time() - start_time) * 1000
                results[url] = delay
            except Exception as e:
                results[url] = float('inf')

        for url in urls:
            t = threading.Thread(target=test_host, args=(url,))
            threads.append(t)
            t.start()
        for t in threads:
            t.join()
        return min(results.items(), key=lambda x: x[1])[0]

    def domain(self):
        headers = {
            'User-Agent': 'Mozilla/5.0 (Linux; Android 11; M2012K10C Build/RP1A.200720.011; wv) AppleWebKit/537.36 (KHTML, like Gecko) Version/4.0 Chrome/87.0.4280.141 Mobile Safari/537.36',
            'Accept-Encoding': 'gzip, deflate',
        }
        response = self.fetch(f'{self.host}/api/v1/system/domain', headers=headers)
        return self.aes(response.content)

    def aes(self, word):
        key = b64decode("amtvaWc5ZnJ2Ym5taml1eQ==")
        iv = b64decode("AAEFAwQFCQcICQoLDA0ODw==")
        cipher = AES.new(key, AES.MODE_CBC, iv)
        decrypted = unpad(cipher.decrypt(word), AES.block_size)
        return json.loads(decrypted.decode('utf-8'))

    def md5(self, text):
        h = MD5.new()
        h.update(text.encode('utf-8'))
        return h.hexdigest()

    def gettoken(self):
        headers = {
            'User-Agent': 'Mozilla/5.0 (Linux; Android 11; M2012K10C Build/RP1A.200720.011; wv) AppleWebKit/537.36 (KHTML, like Gecko) Version/4.0 Chrome/87.0.4280.141 Mobile Safari/537.36',
            'cookei': self.md5(f'{self.did}+android'),
            'siteid': '11',
            'siteauthority': 'lls888.tv',
            'Accept-Encoding': 'gzip, deflate'
        }

        json_data = {
            'app_id': 'jukjoe.zqgpi.hfzvde.sdot',
            'phone_device': 'Redmi M2012K10C',
            'device_id': self.did,
            'device_type': 'android',
            'invite_code': 'oi1o',
            'is_first': 1,
            'os_version': '11',
            'version': '8.59',
        }
        response = self.post(f'{self.host}/api/v1/member/device', headers=headers, json=json_data)
        tdata = self.aes(response.content)
        return f'{tdata["token_type"]} {tdata["access_token"]}'

    def getdata(self, path):
        headers = {
            'User-Agent': 'Mozilla/5.0 (Linux; Android 11; M2012K10C Build/RP1A.200720.011; wv) AppleWebKit/537.36 (KHTML, like Gecko) Version/4.0 Chrome/87.0.4280.141 Mobile Safari/537.36',
            'authdog': self.token,
            'Accept-Encoding': 'gzip, deflate'
        }
        response = self.fetch(f'{self.host}{path}', headers=headers)
        return self.aes(response.content)

    def getimg(self, path):
        if not path:
            return ''
        path = str(path)
        if path.startswith('http'):
            return path
        if not path.startswith('/'):
            path = f'/{path}'
        proxy = ''
        try:
            proxy = self.getProxyUrl() if hasattr(self, 'getProxyUrl') else ''
        except Exception:
            proxy = ''
        if proxy and self.phost:
            return f'{proxy}&url={self.phost}{path}&type=image'
        return f'{self.phost}{path}' if self.phost else ''

    def getlist(self,data):
        videos = []
        for i in (data or {}).get('data') if isinstance((data or {}).get('data'), list) else []:
            if not isinstance(i, dict) or not i.get('id'):
                continue
            videos.append({
                'vod_id': str(i['id']),
                'vod_name': str(i.get('title') or ''),
                'vod_pic': self.getimg(i.get('coverphoto_h') or i.get('coverphoto_v')),
                'style': {"type": "rect", "ratio": 1.33}})
        return videos

    def geticon(self, data, st='',style=None):
        if style is None:style = {"type": "oval"}
        videos = []
        for i in (data or {}).get('data') if isinstance((data or {}).get('data'), list) else []:
            if not isinstance(i, dict) or not i.get('id'):
                continue
            videos.append({
                'vod_id': f'{i["id"]}{st}',
                'vod_name': str(i.get('name') or ''),
                'vod_pic': self.getimg(i.get('icon_path')),
                'vod_tag': 'folder',
                'style': style})
        return videos

    def getact(self, tid, pg, filter, extend):
        if tid == 'actor' and pg=='1':
            data = self.getdata(f'/api/v1/video/actor?current=1&pageSize=999&region_id={extend.get("region_id",self.aid)}&discover_page={pg}')
            return self.geticon(data, '_act')
        elif '_act' in tid:
            data = self.getdata(f'/api/v1/video?current={pg}&pageSize=50&actor_ids={tid.split("_")[0]}&sortby={extend.get("sortby","on_shelf_at")}')
            return self.getlist(data)

    def gettag(self, tid, pg, filter, extend):
        if '_tag' in tid:
            tid=extend.get('tagtype',tid)
            data=self.getdata(f'/api/v1/video/tag?current={pg}&pageSize=100&level=2&parent_id={tid.split("_")[0]}')
            return self.geticon(data, '_stag',{"type": "rect", "ratio": 1.33})
        elif '_stag' in tid:
            data = self.getdata(f'/api/v1/video?current={pg}&pageSize=50&tag_ids={tid.split("_")[0]}&sortby={extend.get("sortby","on_shelf_at")}')
            return self.getlist(data)

    def getsx(self, tid, pg, filter, extend):
        data=self.getdata(f'/api/v1/video?current={pg}&pageSize=20&producer_ids={tid.split("_")[0]}&region_ids={extend.get("region_ids","")}&sortby={extend.get("sortby","complex")}')
        return self.getlist(data)

    def getmake(self, tid, pg, filter, extend):
        if pg=='1':
            data=self.getdata('/api/v1/video/producer?current=1&pageSize=100&status=1')
            return self.geticon(data, '_sx',{"type": "rect", "ratio": 1.33})

