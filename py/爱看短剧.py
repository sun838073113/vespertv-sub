import base64
import binascii
import json
import random
import sys
import time
import uuid
from base64 import b64decode, b64encode
import requests
try:
    from Crypto.Cipher import AES
    from Crypto.Hash import MD5
    from Crypto.Util.Padding import unpad, pad
except ImportError:
    from Cryptodome.Cipher import AES
    from Cryptodome.Hash import MD5
    from Cryptodome.Util.Padding import unpad, pad
sys.path.append('..')
try:
    from base.spider import Spider
except ImportError:
    class Spider:
        pass


class Spider(Spider):
    host = 'http://192.151.245.34:8089'

    def init(self, extend=""):
        self.ut = False
        self.did, self.ntid = 'e59eb2465f61b9ca', '65a0de19b3a2ec93fa479ad6'
        self.token, self.uid = '', ''
        self.phost, self.phz, self.mphost = 'https://dbtp.tgydy.com', '.log', 'https://dplay.nbzsmc.com'
        self._pic_ready = False
        self._token_failed = False
        self.session = requests.Session()
        return True

    def getName(self):
        return "爱看短剧"

    def isVideoFormat(self, url):
        return bool(url) and str(url).split('?')[0].lower().endswith(('.mp4', '.m3u8', '.flv', '.mkv'))

    def manualVideoCheck(self):
        return False

    def destroy(self):
        return None

    def md5(self, text):
        h = MD5.new()
        h.update(text.encode('utf-8'))
        return h.hexdigest()

    def uuid(self):
        return str(uuid.uuid4())

    def aes(self, text, encrypt=True):
        key = b64decode('c0k4N1RfKTY1U1cjJERFRA==')
        iv = b64decode('VzIjQWRDVkdZSGFzSEdEVA==')
        if encrypt:
            cipher = AES.new(key, AES.MODE_CBC, iv)
            return b64encode(cipher.encrypt(pad(text.encode("utf-8"), AES.block_size))).decode("utf-8")
        cipher = AES.new(key, AES.MODE_CBC, iv)
        return json.loads(unpad(cipher.decrypt(b64decode(text)), AES.block_size).decode("utf-8"))

    def _ensure_token(self):
        if self.token:
            return True
        if self._token_failed:
            return False
        try:
            params = {"deviceId": self.did, "deviceModel": "8848钛晶手机", "devicePlatform": "1", "tenantId": self.ntid}
            data = self.getdata('/supports/anonyLogin', params)
            self.token = str(data['data']['token'])
            self.uid = str(data['data']['userId'])
            self.ut = True
            return True
        except Exception:
            self.token, self.uid, self.ut = '', '', False
            self._token_failed = True
            return False

    def _ensure_pic(self):
        if self._pic_ready:
            return
        self._pic_ready = True
        if self._ensure_token():
            self.phost, self.phz, self.mphost = self.getpic()

    def getdata(self, path, params=None):
        if path != '/supports/anonyLogin' and not self._ensure_token():
            return {}
        t = int(time.time() * 1000)
        n = self.md5(f'{self.uuid()}{t}')
        ct = self.aes(json.dumps(params)) if params else f'{t}{n}'
        headers = {
            'User-Agent': 'okhttp-okgo/jeasonlzy',
            'Connection': 'Keep-Alive',
            'Accept-Language': 'zh-CN,zh;q=0.8',
            'Accept-Encoding': 'gzip, deflate',
            'tenantId': self.ntid,
            'n': n,
            't': str(int(t / 1000)),
            's': self.md5(f'{ct}8j@78m.367HGDF'),
        }
        if self.ut and self.token:
            headers['ta-token'] = self.token
            headers['userId'] = self.uid
        try:
            if params:
                response = self.session.post(f'{self.host}{path}', headers=headers, json={'ct': ct}, timeout=10)
            else:
                response = self.session.get(f'{self.host}{path}', headers=headers, timeout=10)
            text = response.text.strip()
            if len(text) < 3:
                return {}
            return self.aes(text[1:-1], False)
        except Exception:
            return {}

    def getpic(self):
        try:
            at = int(time.time() * 1000)
            t = str(int(at / 1000))
            n = self.md5(f'{self.uuid()}{at}')
            headers = {
                'Host': '192.151.245.34:8089',
                'User-Agent': 'okhttp-okgo/jeasonlzy',
                'Connection': 'Keep-Alive',
                'Accept-Language': 'zh-CN,zh;q=0.8',
                'Accept-Encoding': 'gzip, deflate',
                'tenantId': self.ntid,
                'userId': self.uid,
                'ta-token': self.token,
                'n': n,
                't': t,
                's': self.md5(f'{t}{n}8j@78m.367HGDF'),
            }
            response = self.session.get(f'{self.host}/supports/configs', params={'tenantId': self.ntid}, headers=headers, timeout=10)
            data = self.aes(response.text.strip()[1:-1], False)
            config = {'image_cdn': '', 'image_cdn_path': '', 'cdn-domain': ''}
            for item in data.get('data', []) or []:
                name = item.get('name')
                records = item.get('records', [])
                if name in config and records:
                    value = records[0].get('value', '')
                    config[name] = value.split('#')[0] if name == 'cdn-domain' else value
            return (config['image_cdn'] or self.phost, config['image_cdn_path'] or self.phz,
                    config['cdn-domain'] or self.mphost)
        except Exception:
            return 'https://dbtp.tgydy.com', '.log', 'https://dplay.nbzsmc.com'

    def _proxy_base(self):
        if not hasattr(self, 'getProxyUrl'):
            return ''
        try:
            url = self.getProxyUrl() or ''
        except Exception:
            url = ''
        return url if str(url).startswith('http') else ''

    def getlist(self, data):
        self._ensure_pic()
        base = self._proxy_base()
        vod = []
        for i in data or []:
            thumb = i.get('thumbnail') or ''
            pic = ''
            if thumb and base:
                sep = '&' if '?' in base else '?'
                pic = base + sep + ('' if 'do=' in base else 'do=py&') + 'path=' + str(thumb)
            vod.append({
                'vod_id': f'{i.get("movieId")}@{i.get("entryNum")}',
                'vod_name': str(i.get('title') or ''),
                'vod_pic': pic,
                'vod_year': str(i.get('score') or ''),
                'vod_remarks': f'{i.get("entryNum")}集',
            })
        return [v for v in vod if v['vod_name']]

    def _records(self, data):
        try:
            return data['data']['records'] or []
        except Exception:
            return []

    def homeContent(self, filter):
        cateManual = {
            "榜单": "ranking/getTodayHotRank",
            "专辑": "getTMovieFolderPage",
            "剧场": "getClassMoviePage2",
            "演员": "follow/getRecommendActorPage",
        }
        classes = [{'type_name': k, 'type_id': v} for k, v in cateManual.items()]
        filters = {}
        data = self.getdata('/movies/classifies')
        if data.get('data'):
            filters["getClassMoviePage2"] = [{
                "key": "type", "name": "分类",
                "value": [{"n": "全部", "v": "-1"}] + [
                    {"n": item["name"], "v": str(item["classifyId"])} for item in data["data"] if item.get("name")],
            }]
        filters["ranking/getTodayHotRank"] = [{
            "key": "type", "name": "榜单",
            "value": [
                {"n": "播放榜", "v": "getWeekHotPlayRank"},
                {"n": "高赞榜", "v": "getWeekStarRank"},
                {"n": "追剧榜", "v": "getSubTMoviePage"},
                {"n": "高分榜", "v": "ranking/getScoreRank"},
            ],
        }]
        filters["follow/getRecommendActorPage"] = [{
            "key": "type", "name": "性别",
            "value": [{"n": "男", "v": "0"}, {"n": "女", "v": "1"}],
        }]
        return {'class': classes, 'filters': filters, 'list': self.homeVideoContent()['list']}

    def homeVideoContent(self):
        params = {"pageNo": "1", "pageSize": "30", "platform": "1", "deviceId": self.did, "tenantId": self.ntid}
        return {'list': self.getlist(self._records(self.getdata('/news/getRecommendTMoviePage', params)))}

    def categoryContent(self, tid, pg, filter, extend):
        extend = extend if isinstance(extend, dict) else {}
        page = int(pg) if str(pg).isdigit() and int(pg) > 0 else 1
        path = f'/news/{tid}'
        parama = {"pageNo": str(page), "pageSize": "30"}
        if tid == 'getClassMoviePage2':
            parama = {"pageNo": str(page), "pageSize": "30", "orderFlag": "0", "haveActor": "-1",
                      "classifyId": extend.get('type', '-1'), "tagId": ""}
        elif 'rank' in str(tid):
            path = f'/news/{extend.get("type") or tid}'
        elif 'follow' in str(tid):
            parama = {"pageNo": str(page), "pageSize": "20"}
            if extend.get('type'):
                path = '/news/getActorPage'
                parama = {"pageNo": str(page), "pageSize": "50", "sex": extend.get('type')}
        elif tid == 'getTMovieFolderPage':
            parama = {"pageNo": str(page), "pageSize": "20"}
        elif '@' in str(tid):
            path = '/news/getActorTMoviePage'
            parama = {"id": str(tid).split('@')[0], "pageNo": str(page), "pageSize": "30"}
        parama.update({'platform': '1', 'deviceId': self.did, 'tenantId': self.ntid})
        records = self._records(self.getdata(path, parama))
        if 'follow' in str(tid):
            self._ensure_pic()
            vods = [{
                'vod_id': f'{i.get("id")}@',
                'vod_name': str(i.get('name') or ''),
                'vod_pic': str(i.get('avatar') or ''),
                'vod_tag': 'folder',
                'vod_remarks': f'作品{i.get("movieNum")}',
                'style': {"type": "oval"},
            } for i in records if i.get('name')]
        else:
            if tid == 'getTMovieFolderPage':
                records = [j for i in records for j in (i.get('movieList') or [])]
            vods = self.getlist(records)
        return {'list': vods, 'page': page, 'pagecount': 9999, 'limit': 90, 'total': 999999}

    def detailContent(self, ids):
        raw = str(ids[0]) if ids else ''
        parts = raw.split('@')
        movie_id = parts[0]
        total = parts[1] if len(parts) > 1 and parts[1].isdigit() else '200'
        params = {"pageNo": "1", "pageSize": total, "movieId": movie_id, "platform": "1",
                  "deviceId": self.did, "tenantId": self.ntid}
        records = self._records(self.getdata('/news/getEntryPage', params))
        plist = []
        for i in records:
            addr = i.get("mp4PlayAddress") or i.get("playAddress")
            if addr:
                plist.append(f'第{i.get("entryNum")}集${addr}')
        vod = {
            'vod_id': raw,
            'vod_name': str((records[0].get('title') if records else '') or ''),
            'vod_pic': '',
            'vod_remarks': f'{len(plist)}集' if plist else '',
            'vod_content': '',
            'vod_play_from': '爱看短剧',
            'vod_play_url': '#'.join(plist),
        }
        return {'list': [vod] if plist else []}

    def searchContent(self, key, quick, pg="1"):
        page = int(pg) if str(pg).isdigit() and int(pg) > 0 else 1
        params = {"pageNo": str(page), "pageSize": "20", "keyWord": key, "orderFlag": "0",
                  "platform": "1", "deviceId": self.did, "tenantId": self.ntid}
        vod = self.getlist(self._records(self.getdata('/news/searchTMoviePage', params)))
        return {'list': vod, 'page': page, 'pagecount': page, 'limit': 20, 'total': len(vod)}

    def playerContent(self, flag, id, vipFlags):
        self._ensure_pic()
        url = str(id)
        if not url.startswith('http'):
            url = f'{self.mphost}{url}'
        return {'parse': 0, 'url': url,
                'header': {'User-Agent': 'Dalvik/2.1.0 (Linux; U; Android 11; M2012K10C Build/RP1A.200720.011)',
                           'Accept-Encoding': 'gzip, deflate'}}

    def localProxy(self, param):
        p = param if isinstance(param, dict) else {}
        path = p.get('path')
        if isinstance(path, list):
            path = path[0] if path else ''
        if not path:
            return [404, 'text/plain', '', {}]
        self._ensure_pic()
        ext = str(path).split('.')[-1].split('?')[0]
        try:
            data = self.session.get(f'{self.phost}{path}{self.phz}',
                                    headers={'User-Agent': 'Dalvik/2.1.0 (Linux; U; Android 11; M2012K10C Build/RP1A.200720.011)',
                                             'Accept-Encoding': 'gzip, deflate'}, timeout=10)
            raw = data.content
        except Exception:
            return [502, 'text/plain', '', {}]
        try:
            key = base64.urlsafe_b64decode("iM41VipvCFtToAFFRExEXw==")
            iv = base64.urlsafe_b64decode("0AXRTXzmMSrlRSemWb4sVQ==")
            decrypted = unpad(AES.new(key, AES.MODE_CBC, iv).decrypt(raw), AES.block_size)
        except (binascii.Error, ValueError):
            return [502, 'text/plain', '', {}]
        return [200, f'image/{ext}', decrypted, {}]
