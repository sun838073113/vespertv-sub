import base64
import concurrent.futures
import hashlib
import json
import sys
import time
from urllib.parse import quote
import requests
import urllib3
try:
    sys.path.append('..')
    from base.spider import Spider as _Base
except Exception:
    _Base = object
try:
    from Crypto.PublicKey import RSA
    from Crypto.Cipher import PKCS1_v1_5
except Exception:
    RSA = None
    PKCS1_v1_5 = None
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

class Spider(_Base):
    host = 'http://qkys.qukanwh.com'
    userid = ''
    PUB_KEY_B64 = "MIGfMA0GCSqGSIb3DQEBAQUAA4GNADCBiQKBgQCoYt0BP77U+DM08BiI/QbSRIfxijXo85BTPqIM1Ow8BNwhLETzRIZ+dEwdWDbydG/PspgBAfRpGaYVdJYtvaC2JnoO8+Ik6qMWojfEJxSFLa0Pb0A892tun4gsxoEMjcreZ+YGyaBxAfqX0BSMfdrOgIYaZQjYrw9TRLlUT31QoQIDAQAB"
    PRIV_KEY_B64 = "MIIEvAIBADANBgkqhkiG9w0BAQEFAASCBKYwggSiAgEAAoIBAQCquQQ5r6+yJI8CDFkXRp8vUsdD45ov8EP12ooLs56ca2DQXaSNGS9910bAPVA9chkp0mKIvKqjAsHz5Tl9EeNPblarGEeJUIxpxZtiSqNTpvtiD/TjhpzuHYic7RAfQ/h7p/ypE8ymU42pYjsB5t26Mv6XgkLV+jzrSf73HlCuS0iMyLmt6zz3Mw9izM13EpB8iFLtfbbYymycKTx4RAmPQLwhNGex/AlUIYxXP4R2yyaa4W6mEtc6aME2QuzJFxPgP3HJ9NBx/LWVn4skxWjZ7zg+VRQRHnjyVaSLu3Z5gN5ITWCyE32qaHJa6WBahZj5jWhRyAG1bQ+xKJa8lBL5AgMBAAECggEAUwv9SjJ0PSwbhNuM2w23kcWquROWhYtTA91zGY4esehqB/IFgb2mpIh8Gje5OKqwIu/8jpd4SiOlRYdUF8sD0DfUYRZGdj2AkFNX6tBz8tVfo6wvbB6naA1lzzBij1L5JO3qsjS3cJFkb+kg2yP66AC2Z+0tpfk8eRhdtshAZwfcd1DEGt1uAvYL1eaUK9HRvpt9lPeGcHERDl2hBd4uyaF0K1O+zF9y59nYbTySWPxRZq3sFEE85xRMlstD7YZi7W2gKvMFRD4/FKmrZ3m7aKJRITtyKOyyPcYmepNv3Qv7kk59Pg38n2WWQ0Ra/bCH3E48YNCnQvZMpitkTfJhoQKBgQDbnROOYTP8OTJ6f/qhoGjxeO3x1VOaOp8l0x7b0SCfoqNGS0Cyiqj72BmJtPMPqSTjn6MmNzqbg1KOdhXyzNozs+i5ccW1M56j96mr5I/Z0FpE3oyIHNfDDBlf9M8YQqEF9oYxniYYft9oapO7cRQkHER6qpvnHTavwlv4m78CXwKBgQDHAjs2YlpKDdI1lcbZJCc7TwtH+Pd2bUki8YXafWNcPhITQHbOZjr310eK1QJC6GJncjkOqbX7yv3ivvTO35FZTQhuA1xEG1P00FG8bE0tHYPIwQHi9y0eA5cieMdo8E6XYria1mw/3fqSQEsfZyJlR32JQIoGAipM8iO1X2nZpwKBgDkMFIhnt5lNQk+P7wsNIDWZtDWdtJnboHuy29E+Abt2A/O+mI/IdRz2hau/1WO8DFkUnszOi+rZshhPlGP90rCbi1igtTrcrdjp/KkqNjPea5R4OwkgdOu1uOG0NheXNzzVTQaWjk7Opjn5dWa7eP/oV+GFb/oZHJuLYVizHGsBAoGADA7rjZEKDYCm4w5PPSr+oY5ZjaPdQrS+gLqHtMRyN82fBMGcMUdqfUfzEstzVqCEDeaS5HuOBlK3bXzKkppjUTjksN3NQmcxgBz7RuJ9DqXCLXDcb2cwuafYCYOt+YLOEEgwDVm+t2P44dG5e46hO+fICH/7nP+WlpD5buz4GfMCgYB57r3g/6hi9WUDnfc7ZAzWMqR0EhJVYKYy+KFEtdIPzhkkIHq5RASe88E9kzoGoZFdb3tIjvGZWcHerirrqWkMsuQtP/Qi0zjieid5tAPj+r4kbiCVTw0E0jnmPBzGInQi7lpeTTKnG1fbyS5lBS+WmHfIuzpECgCkxhaT+LJJkg=="
    APP_SIGN_SHA1 = "09a8dc51639a31801af5f6418caebfabc695eb24"
    DEVICE_ID = "2d590b9842d064a1"
    headers = {'User-Agent': 'okhttp/4.12.0', 'Connection': 'Keep-Alive', 'Accept-Encoding': 'gzip, deflate', 'Content-Type': 'application/json;charset=UTF-8', 'Cache-Control': 'no-cache', 'token': '', 'deviceId': DEVICE_ID, 'client': 'app', 'deviceType': 'Android'}

    def __init__(self):
        self.host = 'http://qkys.qukanwh.com'
        self.userid = ''
        self.headers = dict(type(self).headers)
        self._fail_until = 0

    def rsa_encrypt(self, data):
        key = RSA.import_key(base64.b64decode(self.PUB_KEY_B64))
        return base64.b64encode(PKCS1_v1_5.new(key).encrypt(data.encode('utf-8'))).decode('utf-8')

    def rsa_decrypt(self, encrypted_b64):
        key = RSA.import_key(base64.b64decode(self.PRIV_KEY_B64))
        cipher = PKCS1_v1_5.new(key)
        raw = base64.b64decode(encrypted_b64)
        parts = [cipher.decrypt(raw[i:i + 256], None) for i in range(0, len(raw), 256)]
        return b''.join(parts).decode('utf-8')

    def build_params_string(self, episode_id='', episode_index='', vid='', player_id='', type_id='', user_id=''):
        return f'episodeId{episode_id}episodeIndex{episode_index}id{vid}playerId{player_id}source0typeId{type_id}userId{user_id}'

    def generate_sign(self, timestamp, params_str, device_id):
        raw = f'SaltLSFBTimestamp{timestamp}Params{params_str}ClientappDeviceId{device_id}'
        return hashlib.md5(base64.b64encode(raw.encode('utf-8')).decode('utf-8').encode('utf-8')).hexdigest().upper()

    def build_encrypted_headers(self, body_json, params_str):
        timestamp = str(int(time.time()))
        headers = {'snjm': self.rsa_encrypt('113'), 'appsign': self.rsa_encrypt(self.APP_SIGN_SHA1), 'timestamp': timestamp, 'sign': self.generate_sign(timestamp, params_str, self.DEVICE_ID), 'deviceId': self.DEVICE_ID, 'token': self.headers.get('token', ''), 'client': 'app', 'deviceType': 'Android', 'Content-Type': 'application/json;charset=UTF-8', 'Cache-Control': 'no-cache', 'Accept-Encoding': 'gzip, deflate', 'User-Agent': 'okhttp/4.12.0'}
        return headers, {'key': self.rsa_encrypt(body_json)}

    def _req(self, method, path, data=None, headers=None):
        if time.time() < self._fail_until:
            return {}
        try:
            r = requests.request(method, self.host + path, data=data, headers=headers or self.headers, timeout=10, verify=False)
            return r.json() if r.content else {}
        except Exception:
            self._fail_until = time.time() + 60
            return {}

    def _ensure(self):
        if self.userid:
            return True
        resp = self._req('GET', '/api/v1/app/user/visitorInfo')
        data = resp.get('data') or {}
        if data.get('id') is not None:
            self.userid = data.get('id')
            self.headers['token'] = data.get('token') or ''
            return True
        return False

    def init(self, extend=''):
        self.headers['deviceId'] = self.DEVICE_ID
        self._ensure()

    def homeContent(self, filter=False):
        if not self._ensure():
            return {'class': [], 'filters': {}, 'list': []}
        resp = self._req('POST', '/api/v1/app/screen/screenType')
        classes = [{'type_id': str(i.get('id', '')), 'type_name': i.get('name', '')} for i in (resp.get('data') or [])]
        return {'class': classes, 'filters': {}, 'list': self.homeVideoContent().get('list', []) if classes else []}

    def homeVideoContent(self):
        if not self._ensure():
            return {'list': []}
        resp = self._req('POST', '/api/v1/app/recommend/recommendList')
        items = resp.get('data') or []
        videos = []
        def fetch(item):
            body = json.dumps({'condition': item.get('id'), 'pageNum': 1, 'pageSize': 6})
            r = self._req('POST', '/api/v1/app/recommend/recommendSubList', data=body)
            return ((r.get('data') or {}).get('records') or [])
        with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex:
            for records in ex.map(fetch, items):
                for v in records:
                    videos.append({'vod_id': str(v.get('id', '')), 'vod_name': v.get('name', ''), 'vod_pic': v.get('cover', ''), 'vod_remarks': v.get('area', '')})
        return {'list': videos}

    def categoryContent(self, tid, pg, filter, extend):
        if not self._ensure():
            return {'list': [], 'page': int(pg or 1)}
        try:
            page = int(pg or 1)
        except Exception:
            page = 1
        payload = {'condition': {'classify': '', 'region': '', 'sreecnTypeEnum': 'NEWEST', 'typeId': tid, 'year': ''}, 'pageNum': page, 'pageSize': 40}
        resp = self._req('POST', '/api/v1/app/screen/screenMovie', data=json.dumps(payload))
        records = ((resp.get('data') or {}).get('records') or [])
        videos = [{'vod_id': str(i.get('id', '')), 'vod_name': i.get('name', ''), 'vod_pic': i.get('cover', ''), 'vod_remarks': i.get('area', ''), 'vod_year': str(i.get('year', ''))} for i in records]
        return {'list': videos, 'page': page, 'pagecount': page + (1 if videos else 0), 'limit': 40, 'total': len(videos)}

    def searchContent(self, key, quick=False, pg='1'):
        if not self._ensure():
            return {'list': [], 'page': 1}
        try:
            page = int(pg or 1)
        except Exception:
            page = 1
        payload = {'condition': {'value': key}, 'pageNum': page, 'pageSize': 40}
        resp = self._req('POST', '/api/v1/app/search/searchMovie', data=json.dumps(payload))
        records = ((resp.get('data') or {}).get('records') or [])
        videos = [{'vod_id': str(i.get('id', '')), 'vod_name': i.get('name', ''), 'vod_pic': i.get('cover', ''), 'vod_remarks': i.get('area', ''), 'vod_year': str(i.get('year', '')), 'vod_area': i.get('area', ''), 'vod_content': i.get('desc', '')} for i in records]
        return {'list': videos, 'page': page}

    def _details(self, payload):
        body_json = json.dumps(payload, separators=(',', ':'))
        params = self.build_params_string(episode_id=payload.get('episodeId', ''), episode_index=payload.get('episodeIndex', ''), vid=str(payload.get('id', '')), player_id=str(payload.get('playerId', '')), type_id=payload.get('typeId', ''), user_id=str(payload.get('userId', '')))
        headers, enc = self.build_encrypted_headers(body_json, params)
        resp = self._req('POST', '/api/v1/app/play/movieDetails', data=json.dumps(enc), headers=headers)
        data = resp.get('data')
        if not data:
            return {}
        return json.loads(self.rsa_decrypt(data))

    def detailContent(self, ids):
        if not self._ensure():
            return {'list': []}
        vid = str(ids[0]) if isinstance(ids, (list, tuple)) and ids else str(ids)
        try:
            data = self._details({'id': vid, 'source': 0, 'typeId': 'M15', 'userId': self.userid, 'episodeId': '', 'episodeIndex': '', 'playerId': ''})
        except Exception:
            return {'list': []}
        if not data:
            return {'list': []}
        current = data.get('playerId')
        play_urls = ['#'.join(f"{i.get('episode')}${vid}@{current}@{i.get('id')}@episode" for i in (data.get('episodeList') or []))]
        show = []
        for j in (data.get('moviePlayerList') or []):
            if j.get('id') == current:
                show.append(j.get('moviePlayerName', ''))
                continue
            total = j.get('episodeTotal')
            if total is None:
                continue
            play_urls.append('#'.join(f"第{k}集${k}@{j.get('id')}@{vid}@virtual" for k in range(1, int(total) + 1)))
            if j.get('moviePlayerName') not in show:
                show.append(j.get('moviePlayerName', ''))
        resp = self._req('POST', '/api/v1/app/play/movieDesc', data=json.dumps({'id': vid, 'typeId': 'M15'}))
        d2 = resp.get('data') or {}
        video = {'vod_id': str(d2.get('id', vid)), 'vod_name': d2.get('name', ''), 'vod_pic': d2.get('cover', ''), 'vod_content': d2.get('introduce', ''), 'vod_year': str(d2.get('year', '')), 'vod_area': d2.get('area', ''), 'vod_remarks': '', 'vod_score': str(d2.get('score', '')), 'type_name': d2.get('classify', ''), 'vod_director': d2.get('director', ''), 'vod_actor': d2.get('star', ''), 'vod_play_from': '$$$'.join(show), 'vod_play_url': '$$$'.join(play_urls)}
        return {'list': [video]}

    def playerContent(self, flag, id, vipFlags):
        if not self._ensure():
            return {'parse': 0, 'playUrl': '', 'url': ''}
        try:
            param, playerid, param2, param3 = str(id).split('@')
            if param3 == 'virtual':
                payload = {'episodeIndex': str(int(param) - 1), 'id': int(param2), 'playerId': playerid, 'source': 0, 'typeId': 'M15', 'userId': self.userid, 'episodeId': ''}
            else:
                payload = {'episodeId': param2, 'id': int(param), 'playerId': playerid, 'source': 0, 'typeId': 'M15', 'userId': self.userid, 'episodeIndex': ''}
            data = self._details(payload)
            parse_url = data.get('url', '')
            pid = data.get('playerId', playerid)
            resp = self._req('GET', f"/api/v1/app/play/analysisMovieUrl?playerUrl={quote(str(parse_url), safe='')}&playerId={pid}")
            url = resp.get('data') or ''
        except Exception:
            url = ''
        return {'jx': 0, 'parse': 0, 'playUrl': '', 'url': url, 'header': {'User-Agent': 'Mozilla/5.0 (iPhone; CPU iPhone OS 13_2_3 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/13.0.3 Mobile/15E148 Safari/604.1', 'Accept-Encoding': 'gzip, deflate'}}

    def getName(self):
        return '山楂影视'

    def isVideoFormat(self, url):
        return False

    def manualVideoCheck(self):
        return False

    def destroy(self):
        return None

    def localProxy(self, param):
        return [404, 'text/plain', '']
