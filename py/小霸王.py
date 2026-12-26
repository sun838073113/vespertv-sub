import gzip
import json
import re
import sys
import threading
import time
import urllib.parse
import urllib.request
try:
    sys.path.append('..')
    from base.spider import Spider as _BaseSpider
except Exception:
    _BaseSpider = None
_Base = _BaseSpider or object
HOST = 'https://www.yikm.net'
UA = 'Mozilla/5.0 (Linux; Android 8.0; Pixel 2 Build/OPD3.170816.012) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/86.0.4240.198 Mobile Safari/537.36'
TIMEOUT_PAGE = 6
TIMEOUT_API = 4
TTL_CAT = 300
TTL_SEARCH = 180
ACTION_HEADER = {'Upgrade-Insecure-Requests': '1', 'User-Agent': UA}
AD_BLOCK_JS = '(function () {\n  var SEL = \'ins.adsbygoogle,\'\n    + \'iframe[id^="aswift_"],\'\n    + \'iframe[src*="doubleclick"],\'\n    + \'iframe[src*="googlesyndication"],\'\n    + \'div[id^="google_ads_"],\'\n    + \'[data-ad-slot]\';\n  function clean() {\n    var nodes = document.querySelectorAll(SEL), i, el;\n    for (i = 0; i < nodes.length; i++) {\n      el = nodes[i];\n      if (el.parentNode) el.parentNode.removeChild(el);\n    }\n  }\n  clean();\n  setInterval(clean, 800);              /* 兜底：广告可能异步注入 */\n  if (window.MutationObserver) {        /* 监听 DOM 变动即时清理 */\n    new MutationObserver(clean).observe(\n      document.documentElement,\n      { childList: true, subtree: true }\n    );\n  }\n})();'
AD_BLOCK_URLS = ['pagead2.googlesyndication.com', 'googleads.g.doubleclick.net']
PLATFORMS = [{'id': '/nes?tag=0&page=', 'name': 'FC', 'e': '0', 'types': [('动作冒险', '2'), ('小游戏', '8'), ('飞行射击', '3'), ('格斗', '4'), ('棋牌', '5'), ('射击', '6'), ('运动比赛', '7'), ('角色扮演', '10')]}, {'id': '/nes?tag=9&page=', 'name': '街机', 'e': '1', 'types': [('动作冒险', '动作'), ('格斗', '格斗'), ('射击', '射击'), ('赛车', '赛车'), ('体育', '体育'), ('益智游戏', '益智'), ('其他', '其他')]}, {'id': '/nes?tag=11&page=', 'name': 'GBA', 'e': '2', 'types': [('动作', '动作'), ('冒险', '冒险'), ('角色扮演', '角色扮演'), ('运动', '运动'), ('策略', '策略'), ('格斗', '格斗'), ('射击', '射击'), ('赛车', '赛车'), ('体育', '体育'), ('益智游戏', '益智'), ('模拟', '模拟'), ('女孩', '女孩'), ('动漫', '动漫'), ('口袋妖怪', '口袋妖怪'), ('赛尔达传说', '赛尔达传说'), ('汉化游戏', '汉化')]}, {'id': '/nes?tag=13&page=', 'name': 'MD', 'e': '3', 'types': [('角色扮演', '角色扮演'), ('动作冒险', '动作冒险'), ('策略', '策略'), ('棋牌', '棋牌'), ('射击', '射击'), ('模拟经营', '模拟经营'), ('战棋', '战棋'), ('格斗', '格斗'), ('动作', '动作'), ('解谜', '解谜'), ('模拟', '模拟'), ('休闲益智', '休闲益智'), ('体育', '体育'), ('音乐', '音乐')]}, {'id': '/nes?e=5&tag=&page=', 'name': 'SFC', 'e': '', 'types': []}, {'id': '/nes?e=7&tag=&page=', 'name': 'NDS', 'e': '7', 'types': [('角色扮演', '角色扮演'), ('动作角色扮演', '动作角色扮演'), ('模拟角色扮演', '模拟角色扮演'), ('动作游戏', '动作游戏'), ('冒险游戏', '冒险游戏'), ('冒险解谜', '冒险解谜'), ('策略战棋', '策略战棋'), ('模拟经营', '模拟经营'), ('体育竞技', '体育竞技'), ('赛车竞速', '赛车竞速'), ('格斗游戏', '格斗游戏'), ('大乱斗游戏', '大乱斗游戏'), ('射击游戏', '射击游戏'), ('第一人称射击', '第一人称射击'), ('益智游戏', '益智游戏'), ('养成游戏', '养成游戏'), ('音乐游戏', '音乐游戏'), ('恋爱游戏', '恋爱游戏'), ('卡片游戏', '卡片游戏'), ('桌面游戏', '桌面游戏')]}, {'id': '/nes?e=6&tag=&page=', 'name': 'DOS', 'e': '', 'types': []}, {'id': '/nes?e=8&tag=&page=', 'name': 'Java', 'e': '8', 'types': [('角色扮演', '角色扮演'), ('益智休闲', '益智休闲'), ('飞行游戏', '飞行游戏'), ('动作游戏', '动作游戏'), ('冒险游戏', '冒险游戏'), ('策略战棋', '策略战棋'), ('模拟经营', '模拟经营'), ('体育运动', '体育运动'), ('赛车游戏', '赛车游戏'), ('格斗游戏', '格斗游戏'), ('射击游戏', '射击游戏'), ('棋牌游戏', '棋牌游戏'), ('养成游戏', '养成游戏'), ('音乐舞蹈', '音乐舞蹈')]}, {'id': '/nes?e=9&tag=&page=', 'name': 'Flash', 'e': '9', 'types': [('RPG冒险', 'RPG冒险'), ('动作', '动作'), ('射击', '射击'), ('放置点击类', '放置点击类'), ('益智解谜', '益智解谜'), ('策略防御', '策略防御'), ('经营模拟', '经营模拟'), ('运动竞速', '运动竞速'), ('音乐绘画', '音乐绘画')]}]

def _type_tpl(tag, e):
    return '/nes?tag=%s&e=%s&page=' % (urllib.parse.quote(tag, safe=''), e)

def _build_classes_filters():
    classes, filters = ([], {})
    for p in PLATFORMS:
        classes.append({'type_id': p['id'], 'type_name': p['name'], 'type_flag': '[CFS]2-00-S'})
        if p['types']:
            value = [{'n': '全部', 'v': ''}] + [{'n': n, 'v': _type_tpl(t, p['e'])} for n, t in p['types']]
            filters[p['id']] = [{'key': 'class', 'name': '类型', 'value': value}]
        else:
            filters[p['id']] = []
    return (classes, filters)
ALL_CLASSES, ALL_FILTERS = _build_classes_filters()
_TYPE_ALIAS = {str(_t): _type_tpl(_t, '0') for _n, _t in PLATFORMS[0]['types']}

def _browser_vod(url, name, pic='', adblock=False):
    action = {'actionId': 'browser', 'type': 'browser', 'title': '小游戏', 'url': url, 'textZoom': 100, 'header': ACTION_HEADER}
    if adblock:
        action['js'] = AD_BLOCK_JS
        action['blockUrls'] = AD_BLOCK_URLS
    return {'vod_id': json.dumps(action, ensure_ascii=False), 'vod_name': name, 'vod_pic': pic, 'vod_tag': 'action'}

class Spider(_Base):
    siteUrl = HOST
    searchable = 1
    filterable = 1
    quickSearch = 1
    title = '小霸王游戏(点开即玩)'
    lang = 'zh'
    headers = {'User-Agent': UA, 'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8', 'Accept-Language': 'zh-CN,zh;q=0.9', 'Referer': HOST + '/', 'Accept-Encoding': 'gzip, deflate'}

    def __init__(self):
        self.extend = ''
        self._lock = threading.Lock()
        self._cat_cache = {}
        self._search_cache = {}

    def init(self, extend=''):
        self.extend = extend or ''

    def _get(self, url, referer='', timeout=TIMEOUT_PAGE):
        req = urllib.request.Request(url, headers={'User-Agent': UA, 'Accept-Encoding': 'gzip, deflate', 'Accept-Language': 'zh-CN,zh;q=0.9'})
        if referer:
            req.add_header('Referer', referer)
        for attempt in (0, 1):
            try:
                with urllib.request.urlopen(req, timeout=timeout) as r:
                    raw = r.read()
                    if raw[:2] == b'\x1f\x8b':
                        raw = gzip.decompress(raw)
                    return raw.decode('utf-8', 'replace')
            except Exception:
                if attempt == 0:
                    time.sleep(0.2)
        return ''

    def _cache_get(self, cache, key, ttl):
        with self._lock:
            item = cache.get(key)
        if item and time.time() - item[0] < ttl:
            return item[1]
        return None

    def _cache_set(self, cache, key, value, ttl):
        with self._lock:
            if len(cache) > 512:
                cache.clear()
            cache[key] = (time.time(), value, ttl)

    @staticmethod
    def _abs(u):
        u = (u or '').strip()
        if not u:
            return ''
        if u.startswith('//'):
            return 'https:' + u
        if u.startswith('/'):
            return HOST + u
        if not u.startswith('http'):
            return HOST + '/' + u
        return u

    def _parse_cards(self, html, limit=40, adblock=False):
        out = []
        for seg in re.split('class="card\\s+card-blog"', html)[1:]:
            m = re.search('<h4[^>]*>\\s*<a[^>]*href="([^"]+)"[^>]*>(.*?)</a>', seg, re.S)
            if not m:
                continue
            name = re.sub('\\s+', ' ', m.group(2)).strip()
            url = self._abs(m.group(1))
            if not name or not url or 'javascript' in url:
                continue
            pic = ''
            mi = re.search('<img[^>]*src="([^"]+)"', seg, re.S)
            if mi:
                pic = self._abs(mi.group(1))
            out.append(_browser_vod(url, name, pic, adblock))
            if len(out) >= limit:
                break
        return out

    def homeContent(self, filter=False):
        return {'class': ALL_CLASSES, 'filters': ALL_FILTERS, 'list': self._home_list()}

    def _home_list(self):
        try:
            return self.categoryContent(PLATFORMS[0]['id'], 1, None, {})['list'][:20]
        except Exception:
            return []

    def homeVod(self):
        return {'list': self._home_list()}

    def homeVideoContent(self):
        return {'list': self._home_list()}

    def categoryContent(self, tid, pg, filter, extend):
        try:
            page = max(1, int(pg or 1))
        except Exception:
            page = 1
        path = ''
        if isinstance(extend, dict):
            path = (extend.get('class') or '').strip()
        elif isinstance(extend, str):
            try:
                path = (json.loads(extend).get('class') or '').strip()
            except Exception:
                path = ''
        if not path:
            raw = str(tid).strip()
            if raw.startswith(HOST):
                raw = raw[len(HOST):]
            if raw.startswith('/nes?'):
                path = raw
            else:
                path = _TYPE_ALIAS.get(raw, raw)
        elif path.startswith(HOST):
            path = path[len(HOST):]
        url = HOST + path + str(page)
        ckey = url + '|p' + str(page)
        cached = self._cache_get(self._cat_cache, ckey, TTL_CAT)
        if cached is not None:
            return cached
        html = self._get(url)
        result = {'list': self._parse_cards(html) if html else []}
        self._cache_set(self._cat_cache, ckey, result, TTL_CAT)
        return result

    def detailContent(self, ids):
        if isinstance(ids, str):
            ids = [ids]
        vid = str(ids[0]) if ids else ''
        try:
            action = json.loads(vid)
            url = action.get('url') or ''
            name = action.get('title') or '小游戏'
        except Exception:
            url, name = (vid, vid)
        if not url:
            return {'list': []}
        detail = {'vod_id': vid, 'vod_name': name, 'vod_pic': '', 'type_name': '小游戏', 'vod_remarks': '点开即玩', 'vod_year': '', 'vod_area': '', 'vod_lang': '', 'vod_director': '', 'vod_actor': '', 'vod_content': '%s 点开即用浏览器打开游玩' % name, 'vod_play_from': '在线玩', 'vod_play_url': '在线玩$%s' % url}
        return {'list': [detail]}

    def playerContent(self, flag, id, vipFlags):
        url = str(id or '').strip()
        if not url:
            return {'parse': 0, 'playUrl': '', 'url': ''}
        if not url.startswith('http'):
            url = self._abs(url)
        return {'parse': 0, 'playUrl': '', 'url': url, 'header': ACTION_HEADER}

    def searchContent(self, keyword, quick=False, pg=1):
        kw = (keyword or '').strip()
        if not kw:
            return {'list': [], 'msg': '请输入搜索关键词', 'page': 1}
        try:
            page = max(1, int(pg or 1))
        except Exception:
            page = 1
        ckey = '%d|%s' % (page, kw.lower())
        cached = self._cache_get(self._search_cache, ckey, TTL_SEARCH)
        if cached is not None:
            return cached
        url = '%s/search?name=%s' % (HOST, urllib.parse.quote(kw))
        html = self._get(url, referer=HOST + '/', timeout=TIMEOUT_API)
        videos = self._parse_cards(html, adblock=True) if html else []
        result = {'list': videos, 'page': page}
        if not videos:
            result['msg'] = '未找到相关游戏，请尝试其他关键词或通过分类浏览'
        self._cache_set(self._search_cache, ckey, result, TTL_SEARCH)
        return result

    def destroy(self):
        self._cat_cache = {}
        self._search_cache = {}

    def close(self):
        self.destroy()
