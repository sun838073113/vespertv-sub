# -*- coding: utf-8 -*-
# ====================== 蜜果盒子 (l98.cn) 专用源 ======================
# 站点: https://l98.cn/  (蜜果盒子 - 想看就看)
# 特点: SPA + 接口签名站, XBPQ/普通苹果CMS规则无法使用, 只能走专用 py 源
#
# 逆向结论 (2026-11-03 实测):
#   1) 配置接口  GET  /api/info                      响应为 enc_ 编码, 需两层解码:
#        enc_xxx_时间戳base36 → 取中间段 base64 解码
#        → 每个字符 chr(ord(c) - index%5) → decodeURIComponent → JSON
#   2) 列表接口  POST /api/hot   {type:分类ID, page:页码, api_url:采集接口}
#        无需签名, 返回 {id,title,cover,rate,vod_remarks}
#   3) 搜索接口  POST /api/search {api:采集接口, wd:关键词}      需签名
#   4) 详情接口  POST /api/detail {api:采集接口, ids:影片ID}     需签名
#        返回标准苹果CMS字段, vod_play_url 为 "集名$m3u8#集名$m3u8" 直链
#   5) 签名算法 (api-guard-client.js):
#        SALT = 'mfys-api-guard-v1'
#        sign = FNV-1a-32( "mfys-api-guard-v1|POST|/api/detail|毫秒时间戳" ) 转36进制
#        请求头: X-MF-TS: 毫秒时间戳
#                X-MF-Sign: sign
#                X-MF-Client: web
#   6) 分类与采集接口来自 /api/info 的 hot_db 字段(自动解析, 不写死)
# =====================================================================

import re
import json
import time
import base64
import urllib.parse
import hashlib  # noqa: F401  (保留给扩展用)

try:
    from base.spider import Spider as BaseSpider
except Exception:  # 本地测试兜底
    BaseSpider = object


# ---------------------------------------------------------------- 基础工具
SALT = 'mfys-api-guard-v1'
SITE = 'https://l98.cn'
UA = ('Mozilla/5.0 (Linux; Android 13; Pixel 7) AppleWebKit/537.36 '
      '(KHTML, like Gecko) Chrome/131.0.0.0 Mobile Safari/537.36')
TIMEOUT = 20


def _fnv1a_36(s):
    """FNV-1a 32位 → 36进制字符串 (与 api-guard-client.js 一致)"""
    h = 2166136261
    for c in str(s).encode('utf-8'):
        h = ((h ^ c) * 16777619) & 0xFFFFFFFF
    if h == 0:
        return '0'
    a = '0123456789abcdefghijklmnopqrstuvwxyz'
    r = ''
    while h:
        r = a[h % 36] + r
        h //= 36
    return r


def _guard_headers(path):
    ts = str(int(time.time() * 1000))
    sign = _fnv1a_36('%s|POST|%s|%s' % (SALT, path, ts))
    return {
        'User-Agent': UA,
        'Content-Type': 'application/json',
        'Accept': 'application/json, text/plain, */*',
        'Origin': SITE,
        'Referer': SITE + '/',
        'X-MF-TS': ts,
        'X-MF-Sign': sign,
        'X-MF-Client': 'web',
    }


def _plain_headers():
    return {
        'User-Agent': UA,
        'Content-Type': 'application/json',
        'Origin': SITE,
        'Referer': SITE + '/',
    }


def _post_json(url, data, signed_path=None):
    """POST 并解析 JSON, 自动重试 (沙箱/弱网 SSL 抖动)"""
    import requests
    headers = _guard_headers(signed_path) if signed_path else _plain_headers()
    last = None
    for i in range(3):
        try:
            r = requests.post(url, json=data, headers=headers, timeout=TIMEOUT)
            if r.status_code != 200:
                last = Exception('http %s' % r.status_code)
                continue
            return r.json()
        except Exception as e:
            last = e
            time.sleep(0.5 * (i + 1))
    raise last if last else Exception('request failed')


def _get_json(url):
    import requests
    last = None
    for i in range(3):
        try:
            r = requests.get(url, headers={'User-Agent': UA}, timeout=TIMEOUT)
            if r.status_code != 200:
                last = Exception('http %s' % r.status_code)
                continue
            return r.json()
        except Exception as e:
            last = e
            time.sleep(0.5 * (i + 1))
    raise last if last else Exception('request failed')


def _decode_enc_text(text):
    """解码 enc_ 响应: enc_<b64>_<时间戳base36> → base64 → 每字符-下标%5 → urldecode"""
    t = str(text).strip().strip('"')
    if not t.startswith('enc_'):
        return t
    body = t[4:].rsplit('_', 1)[0]
    s = base64.b64decode(body + '=' * (-len(body) % 4)).decode('utf-8', 'ignore')
    out = ''.join(chr(ord(c) - i % 5) for i, c in enumerate(s))
    return urllib.parse.unquote(out)


def _get_info():
    """拉取站点配置 (含分类表 hot_db), 带 10 分钟缓存"""
    global _INFO_CACHE, _INFO_TS
    now = time.time()
    if _INFO_CACHE is not None and now - _INFO_TS < 600:
        return _INFO_CACHE
    r = _get_json(SITE + '/api/info')
    raw = r.get('data', r)
    # info 也可能是 enc_ 字符串而非 JSON
    if isinstance(raw, str) and raw.startswith('enc_'):
        raw = json.loads(_decode_enc_text(raw)).get('data', {})
    _INFO_CACHE = raw or {}
    _INFO_TS = now
    return _INFO_CACHE


_INFO_CACHE = None
_INFO_TS = 0.0


def _parse_hot_db(info):
    """解析 hot_db: 第一行=采集接口, 第二行=分类名,id,id,...|分类名,id,..."""
    db = str(info.get('hot_db') or '')
    lines = [l.strip() for l in db.split('\n') if l.strip()]
    if not lines:
        return 'https://api.wsyzy.net/api.php/provide/vod', []
    api_url = lines[0].strip()
    cats = []
    for seg in lines[1:]:
        seg = seg.strip()
        if '|' in seg:
            parts = [p.strip() for p in seg.split('|')]
        else:
            parts = [seg]
        head = parts[0].split(',')
        if len(head) < 2:
            continue
        name = head[0]
        ids = head[1:]
        if len(ids) == 1:
            cats.append({'id': ids[0], 'name': name})
        else:
            # 多个 id 合并为一个分类, categoryContent 用第一个 id, 其余补充
            cats.append({'id': ','.join(ids), 'name': name})
    return api_url, cats


def _pic_proxy(url):
    """海报图代理: 图床 img*.wsyzy.org 国内手机常打不开, 统一走 wsrv.nl 图片中转

    可用中转(实测 2026-11-03):
      https://wsrv.nl/?url=          ← 默认, 最快 0.8s
      https://images.weserv.nl/?url=  ← 备用, 1.4s
    如需关闭(手机能直连图床), 把 PIC_PROXY 设为空字符串即可
    """
    u = str(url or '').strip()
    if not u.startswith('http'):
        return u
    if not PIC_PROXY:
        return u
    if 'wsrv.nl' in u or 'weserv.nl' in u or 'baidu.com' in u:
        return u
    bare = re.sub(r'^https?://', '', u)   # wsrv 要求不带协议头
    return PIC_PROXY + urllib.parse.quote(bare, safe='')


# 图片中转前缀, 置空字符串则关闭图片代理
PIC_PROXY = 'https://wsrv.nl/?url='


# ---------------------------------------------------------------- Spider
class Spider(BaseSpider):

    def init(self, extend=''):
        try:
            self._api_url, self._cats = _parse_hot_db(_get_info())
        except Exception:
            self._api_url = 'https://api.wsyzy.net/api.php/provide/vod'
            self._cats = [
                {'id': '6,7,8,9,10,11,12', 'name': '电影'},
                {'id': '13,14,15,16,17,18,23', 'name': '电视剧'},
                {'id': '25,26,27,28', 'name': '综艺'},
                {'id': '29,30,31,44,45', 'name': '动漫'},
                {'id': '54,64,65,66,67,68,69,73', 'name': '短剧'},
            ]
        self._cat_index = {c['name']: c['id'] for c in self._cats}

    def getName(self):
        return '蜜果盒子2'

    def isVideoFormat(self, url):
        return True

    def isTextFormat(self, url):
        return False

    def homeContent(self, filter):
        cats = [{'type_id': c['id'], 'type_name': c['name']} for c in self._cats]
        # 首页推荐: 取第一个分类第1页
        vids = self._hot_list(self._cats[0]['id'], 1) if self._cats else []
        return {'class': cats, 'list': vids}

    def homeVideoContent(self):
        try:
            vids = self._hot_list(self._cats[0]['id'], 1) if self._cats else []
        except Exception:
            vids = []
        return {'list': vids}

    def categoryContent(self, tid, pg, filter, extend):
        try:
            pg = int(pg)
        except Exception:
            pg = 1
        vids = self._hot_list(tid, pg)
        # /api/hot 空页说明到底, 用 flag 标记
        return {'list': vids, 'page': pg,
                'pagecount': pg if not vids else pg + 1, 'limit': 20, 'total': pg * 20}

    def detailContent(self, ids):
        did = ids[0] if isinstance(ids, list) else ids
        d = _post_json(SITE + '/api/detail',
                       {'api': self._api_url, 'ids': did},
                       signed_path='/api/detail')
        data = (d.get('data') or {}) if isinstance(d, dict) else {}
        if not data.get('vod_id'):
            raise Exception('detail empty')
        vod = {
            'vod_id': str(data.get('vod_id', did)),
            'vod_name': data.get('vod_name') or data.get('vod_sub') or '',
            'vod_pic': _pic_proxy(data.get('vod_pic') or ''),
            'type_name': data.get('vod_class') or '',
            'vod_year': data.get('vod_year') or '',
            'vod_area': data.get('vod_area') or '',
            'vod_remarks': data.get('vod_remarks') or '',
            'vod_actor': data.get('vod_actor') or '',
            'vod_director': data.get('vod_director') or '',
            'vod_content': re.sub(r'<[^>]+>', '', data.get('vod_content') or
                                  data.get('vod_blurb') or ''),
        }
        # 播放源: vod_play_from 可能多组, vod_play_url 多组用 $$$ 分隔
        play_from = (data.get('vod_play_from') or '蜜果').split('$$$')
        play_url = (data.get('vod_play_url') or '').split('$$$')
        vod_play_from = []
        vod_play_url = []
        for i, pu in enumerate(play_url):
            fname = play_from[i].strip() if i < len(play_from) else '线路%d' % (i + 1)
            eps = []
            for seg in pu.split('#'):
                seg = seg.strip()
                if not seg or '$' not in seg:
                    continue
                ep_name, ep_url = seg.split('$', 1)
                eps.append(ep_name.strip() + '$' + ep_url.strip())
            if eps:
                vod_play_from.append(fname)
                vod_play_url.append('#'.join(eps))
        vod['vod_play_from'] = '$$$'.join(vod_play_from)
        vod['vod_play_url'] = '$$$'.join(vod_play_url)
        return {'list': [vod]}

    def searchContent(self, key, quick, pg='1'):
        if str(pg) not in ('1', 1):
            return {'list': [], 'page': 1}
        d = _post_json(SITE + '/api/search',
                       {'api': self._api_url, 'wd': key},
                       signed_path='/api/search')
        data = d.get('data') or []
        vids = [self._cms_item(v) for v in data if isinstance(v, dict)]
        return {'list': vids, 'page': 1}

    def playerContent(self, flag, id, vipFlags):
        return {'parse': 0, 'playUrl': '', 'url': id,
                'header': {'User-Agent': UA}}

    # ------------------------------------------------------------ 内部
    def _hot_list(self, tid, pg):
        """POST /api/hot 拉列表, tid 支持逗号多分类 (逐个取首个非空)"""
        tids = [t.strip() for t in str(tid).split(',') if t.strip()]
        raw = []
        for t in tids:
            d = _post_json(SITE + '/api/hot',
                           {'type': t, 'page': pg, 'api_url': self._api_url})
            if isinstance(d, dict) and d.get('success') and d.get('data'):
                raw = d['data']
                break
        return [self._hot_item(v) for v in raw if isinstance(v, dict)]

    @staticmethod
    def _hot_item(v):
        return {
            'vod_id': str(v.get('id') or v.get('vod_id') or ''),
            'vod_name': str(v.get('title') or v.get('vod_name') or ''),
            'vod_pic': _pic_proxy(v.get('cover') or v.get('vod_pic') or ''),
            'vod_remarks': v.get('vod_remarks') or v.get('rate') or '',
        }

    _cms_item = _hot_item
