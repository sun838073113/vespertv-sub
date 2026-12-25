import sys
sys.path.append('..')
try:
    from base.spider import Spider
except ImportError:

    class Spider:
        pass
import requests
import re
import json
import hashlib
import time
import base64
from urllib.parse import quote
BASE_URL = 'https://zhuiying3.cc'
USER_AGENT = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
CATEGORY_MAP = {'电影': 'dianying', '电视剧': 'dianshiju', '动漫': 'dongman', '综艺': 'zongyi', '短剧': 'duanju'}
FILTER_CONFIG = {'dianying': {'类型': ['全部', '科幻', '剧情', '惊悚', '爱情', '古装', '动作', '悬疑', '犯罪', '谍战', '历史', '喜剧', '奇幻', '家庭', '青春', '冒险', '纪录', '动画', '人物', '文化', '其他'], '地区': ['全部', '中国大陆', '中国香港', '中国台湾', '美国', '日本', '韩国', '泰国', '英国', '法国', '德国', '意大利', '印度', '马来西亚'], '年份': ['全部', '2026', '2025', '2024', '2023', '2022', '2021', '2020', '2019', '2018', '2017', '2016', '2015', '2014', '2013', '2012', '2011', '2010', '2009', '2008'], '排序': ['综合排序', '热度最高', '最新上线', '最好评']}, 'dianshiju': {'类型': ['全部', '国产', '欧美', '日本', '韩国', '港台', '其他', '剧情', '爱情', '古装', '喜剧', '动作', '悬疑', '犯罪', '奇幻', '科幻', '家庭'], '地区': ['全部', '中国大陆', '中国香港', '中国台湾', '美国', '日本', '韩国', '泰国', '英国'], '年份': ['全部', '2026', '2025', '2024', '2023', '2022', '2021', '2020', '2019', '2018', '2017', '2016', '2015'], '排序': ['综合排序', '热度最高', '最新上线', '最好评']}, 'dongman': {'类型': ['全部', '日本动漫', '国产动漫', '欧美动漫', '其他动漫'], '地区': ['全部', '日本', '中国大陆', '美国', '韩国'], '年份': ['全部', '2026', '2025', '2024', '2023', '2022', '2021', '2020'], '排序': ['综合排序', '热度最高', '最新上线', '最好评']}, 'zongyi': {'类型': ['全部', '国产综艺', '日韩综艺', '欧美综艺', '港台综艺'], '地区': ['全部', '中国大陆', '韩国', '日本', '中国台湾', '中国香港', '美国'], '年份': ['全部', '2026', '2025', '2024', '2023', '2022', '2021', '2020'], '排序': ['综合排序', '热度最高', '最新上线', '最好评']}, 'duanju': {'类型': ['全部', '甜宠', '古装', '都市', '悬疑', '逆袭', '穿越', '其他'], '地区': ['全部', '中国大陆'], '年份': ['全部', '2026', '2025', '2024', '2023'], '排序': ['综合排序', '热度最高', '最新上线', '最好评']}}
SORT_MAP = {'综合排序': '', '热度最高': 'hits_week', '最新上线': 'id', '最好评': 'douban_score'}
VIDEO_EXTS = ('.m3u8', '.mp4', '.flv', '.mkv', '.avi', '.ts', '.mpg', '.m3u')

class SimpleCache:

    def __init__(self, max_size=50, ttl=300):
        self.cache = {}
        self.max_size = max_size
        self.ttl = ttl

    def get(self, key):
        if key in self.cache:
            entry = self.cache[key]
            if time.time() - entry['time'] < self.ttl:
                return entry['data']
            else:
                del self.cache[key]
        return None

    def set(self, key, data):
        if len(self.cache) >= self.max_size:
            oldest_key = min(self.cache.keys(), key=lambda k: self.cache[k]['time'])
            del self.cache[oldest_key]
        self.cache[key] = {'data': data, 'time': time.time()}

def _strip_html(text):
    text = re.sub('<[^>]+>', '', text)
    text = re.sub('\\s+', ' ', text).strip()
    return text

class Spider(Spider):
    _play_cache = SimpleCache(max_size=50, ttl=600)

    def init(self, extend=''):
        self.name = '追影_极速版'
        self.header = {'User-Agent': USER_AGENT, 'Referer': BASE_URL + '/', 'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8', 'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8', 'Accept-Encoding': 'gzip, deflate'}

    def getName(self):
        return '追影_极速版'

    def isVideoFormat(self, url):
        return any((ext in str(url or '').lower() for ext in VIDEO_EXTS))

    def manualVideoCheck(self):
        return False

    def localProxy(self, param=None):
        return [200, 'text/plain', {}, b'']

    def _get(self, url):
        rsp = requests.get(url, headers=self.header, timeout=10)
        rsp.encoding = 'utf-8'
        return rsp.text

    def _post(self, url, data, headers=None):
        merged_headers = dict(self.header)
        if headers:
            merged_headers.update(headers)
        merged_headers['Content-Type'] = 'application/x-www-form-urlencoded'
        rsp = requests.post(url, headers=merged_headers, data=data.encode(), timeout=10)
        rsp.encoding = 'utf-8'
        return rsp.text

    def _build_filter_url(self, category, type_name='', region='', year='', sort=''):
        params = [''] * 11
        params[0] = region if region and region != '全部' else ''
        params[1] = SORT_MAP.get(sort, '') if sort and sort != '综合排序' else ''
        params[2] = type_name if type_name and type_name != '全部' else ''
        params[10] = year if year and year != '全部' else ''
        url_path = '/vodshow/' + category + '-' + '-'.join(params) + '.html'
        return BASE_URL + url_path

    def _parse_video_cards(self, html):
        videos = []
        pattern = '<a[^>]*href="/video/([^"]+)\\.html"[^>]*class="card js-card-item"[^>]*>.*?<img[^>]*src="([^"]*)"[^>]*alt="([^"]*)"[^>]*>.*?<span[^>]*class="card-status"[^>]*>([^<]*)</span>.*?<div[^>]*class="card-title"[^>]*>([^<]*)</div>'
        items = re.findall(pattern, html, re.DOTALL)
        seen = set()
        for vid, pic, alt_title, status, title in items:
            if vid in seen:
                continue
            seen.add(vid)
            title = title.strip() if title.strip() else alt_title.strip()
            if not title:
                continue
            if pic and (not pic.startswith('http')):
                pic = BASE_URL + pic
            videos.append({'vod_id': vid, 'vod_name': title, 'vod_pic': pic, 'vod_remarks': status.strip() if status else ''})
        return videos

    def _parse_search_results(self, html):
        videos = []
        pattern = '<div[^>]*class="search-list-card[^"]*"[^>]*>.*?<a[^>]*href="/video/([^"]+)\\.html"[^>]*title="([^"]*)"[^>]*>.*?<img[^>]*src="([^"]*)"[^>]*>.*?<span[^>]*class="list-thumb-remark"[^>]*>([^<]*)</span>'
        items = re.findall(pattern, html, re.DOTALL)
        seen = set()
        for vid, title, pic, remark in items:
            if vid in seen:
                continue
            seen.add(vid)
            title = title.strip()
            if not title:
                continue
            if pic and (not pic.startswith('http')):
                pic = BASE_URL + pic
            videos.append({'vod_id': vid, 'vod_name': title, 'vod_pic': pic, 'vod_remarks': remark.strip() if remark else ''})
        return videos

    def homeContent(self, filter=False):
        result = {}
        classes = []
        for name, key in CATEGORY_MAP.items():
            classes.append({'type_name': name, 'type_id': key})
        result['class'] = classes
        if filter:
            result['filters'] = self._build_filters()
        try:
            result['list'] = self.homeVideoContent().get('list', [])[:30]
        except Exception:
            result['list'] = []
        return result

    def _build_filters(self):
        filters = {}
        key_map = {'类型': 'type', '地区': 'area', '年份': 'year', '排序': 'sort'}
        for cat_key, cat_filters in FILTER_CONFIG.items():
            filter_list = []
            for filter_name, filter_values in cat_filters.items():
                key = key_map.get(filter_name, filter_name)
                values = [{'n': v, 'v': v} for v in filter_values]
                filter_list.append({'key': key, 'name': filter_name, 'value': values})
            filters[cat_key] = filter_list
        return filters

    def homeVideoContent(self):
        try:
            vlist = self._parse_video_cards(self._get(BASE_URL + '/'))
            return {'list': vlist[:30]}
        except Exception as e:
            return {'list': []}

    def categoryContent(self, tid='dianying', pg=1, filter=False, extend=None):
        try:
            category = tid
            if isinstance(extend, str) and extend:
                try:
                    extend = json.loads(extend)
                except Exception:
                    extend = {}
            type_name = extend.get('type', '') if extend else ''
            region = extend.get('area', '') if extend else ''
            year = extend.get('year', '') if extend else ''
            sort = extend.get('sort', '') if extend else ''
            url = self._build_filter_url(category, type_name, region, year, sort)
            if int(pg) > 1:
                url += '?page=' + str(int(pg))
            vlist = self._parse_video_cards(self._get(url))
            total = len(vlist)
            pagecount = max(1, (total + 35) // 36) if total > 0 else 999
            return {'list': vlist, 'page': pg, 'pagecount': pagecount, 'limit': len(vlist), 'total': total}
        except Exception as e:
            return {'list': []}

    def detailContent(self, array=None):
        try:
            vid = str(array[0]) if array else ''
            url = BASE_URL + '/video/' + vid + '.html'
            html = self._get(url)
            title = ''
            title_match = re.search('<h1[^>]*class="[^"]*detail-title[^"]*"[^>]*>(.*?)</h1>', html, re.DOTALL)
            if title_match:
                title = _strip_html(title_match.group(1))
            if not title:
                title_match = re.search('<title>([^<]+)</title>', html)
                if title_match:
                    title = title_match.group(1).strip().split('-')[0].strip()
            pic = ''
            pic_match = re.search('<img[^>]*class="[^"]*detail-cover[^"]*"[^>]*src="([^"]*)"', html)
            if not pic_match:
                pic_match = re.search('class="detail-hero-bg"[^>]*style="[^"]*url\\(([^)]+)\\)', html)
            if pic_match:
                pic = pic_match.group(1).strip()
                if pic and (not pic.startswith('http')):
                    pic = BASE_URL + pic
            year = ''
            year_match = re.search('class="[^"]*detail-year[^"]*"[^>]*>([^<]+)<', html)
            if year_match:
                year = year_match.group(1).strip().strip('()')
            area = ''
            vod_type = ''
            matrix_items = re.findall('class="matrix-item[^"]*"[^>]*>(.*?)</div>', html, re.DOTALL)
            for item in matrix_items:
                text = _strip_html(item)
                if text and '类型' not in text and ('国家' not in text) and ('地区' not in text):
                    if not vod_type and text in ['电影', '电视剧', '动漫', '综艺', '短剧']:
                        vod_type = text
                    elif not area and len(text) <= 10:
                        area = text
            desc = ''
            desc_idx = html.find('剧情简介')
            if desc_idx > 0:
                desc_chunk = html[desc_idx:desc_idx + 2000]
                desc_match = re.search('剧情简介.*?<[^>]+>\\s*(.*?)\\s*</', desc_chunk, re.DOTALL)
                if desc_match:
                    desc = _strip_html(desc_match.group(1))
            if not desc:
                desc_match = re.search('<meta[^>]*name="description"[^>]*content="([^"]*)"', html, re.IGNORECASE)
                if desc_match:
                    desc = desc_match.group(1).strip()
            play_from = []
            play_url = []
            source_tabs = re.findall('<div[^>]*class="source-tab[^"]*"[^>]*data-target="([^"]*)"[^>]*>.*?<span[^>]*class="tab-name"[^>]*>([^<]+)</span>', html, re.DOTALL)
            for target_id, tab_name in source_tabs:
                tab_name = tab_name.strip()
                ep_match = re.search(f'<div[^>]*class="ep-square-list"[^>]*id="{re.escape(target_id)}"[^>]*>(.*?)</div>', html, re.DOTALL)
                if not ep_match:
                    ep_match = re.search(f'id="{re.escape(target_id)}"[^>]*>(.*?)</div>', html, re.DOTALL)
                if ep_match:
                    ep_html = ep_match.group(1)
                    ep_items = re.findall('<a[^>]*href="(/play/[^"]+\\.html)"[^>]*(?:class="ep-item-square"[^>]*)?data-name="([^"]*)"[^>]*>', ep_html, re.DOTALL)
                    if not ep_items:
                        ep_items = re.findall('<a[^>]*href="(/play/[^"]+\\.html)"[^>]*>([^<]+)</a>', ep_html, re.DOTALL)
                    eps = []
                    seen_eps = set()
                    for ep_href, ep_name in ep_items:
                        ep_clean = _strip_html(ep_name)
                        if not ep_clean or '全集' in ep_clean or '播放' in ep_clean:
                            continue
                        if ep_href in seen_eps:
                            continue
                        seen_eps.add(ep_href)
                        eps.append(ep_clean + '$' + ep_href)
                    if eps:
                        play_from.append(tab_name)
                        play_url.append('#'.join(eps))
            if not play_from:
                all_links = re.findall('<a[^>]*href="(/play/[^"]+\\.html)"[^>]*>([^<]+)</a>', html)
                if all_links:
                    eps = []
                    seen_eps = set()
                    for href, ep_name in all_links:
                        ep_clean = _strip_html(ep_name)
                        if not ep_clean or '全集' in ep_clean or '播放' in ep_clean:
                            continue
                        if href in seen_eps:
                            continue
                        seen_eps.add(href)
                        eps.append(ep_clean + '$' + href)
                    if eps:
                        play_from.append('默认线路')
                        play_url.append('#'.join(eps))
            if not play_from:
                play_from = ['默认线路']
                play_url = ['']
            vod = {'vod_id': vid, 'vod_name': title, 'vod_pic': pic, 'vod_year': year, 'vod_area': area, 'vod_content': desc, 'vod_play_from': '$$$'.join(play_from), 'vod_play_url': '$$$'.join(play_url)}
            return {'list': [vod]}
        except Exception as e:
            return {'list': []}

    def searchContent(self, key='', quick=False, pg='1'):
        try:
            url = BASE_URL + '/index.php/vod/search/wd/' + quote(str(key), safe='') + '.html'
            html = self._get(url)
            videos = self._parse_search_results(html)
            if not videos:
                videos = self._parse_video_cards(html)
            if not videos:
                loose_pattern = '<a[^>]*href="/video/([^"]+)\\.html"[^>]*title="([^"]*)"[^>]*>'
                items = re.findall(loose_pattern, html, re.DOTALL)
                seen = set()
                for vid, title in items:
                    if vid in seen:
                        continue
                    seen.add(vid)
                    videos.append({'vod_id': vid, 'vod_name': title.strip(), 'vod_pic': '', 'vod_remarks': ''})
            return {'list': videos}
        except Exception as e:
            return {'list': []}

    def playerContent(self, flag='', id='', vipFlags=None):
        play_url = ''
        try:
            if id.startswith('http') and any((ext in id.lower() for ext in VIDEO_EXTS)):
                return {'parse': 0, 'url': id}
            if id.startswith('/'):
                play_url = BASE_URL + id
            elif id.startswith('http'):
                play_url = id
            else:
                play_url = BASE_URL + '/play/' + id + '.html'
            cached = self._play_cache.get(play_url)
            if cached:
                return {'parse': 0, 'url': cached}
            html = self._get(play_url)
            config_match = re.search('MAC_PLAY_CONFIG\\s*=\\s*(\\{.*?\\});', html, re.DOTALL)
            if not config_match:
                return {'parse': 1, 'url': play_url}
            config_str = config_match.group(1)
            baseKey = self._extract_js_str(config_str, 'baseKey')
            requestUrl = self._extract_js_str(config_str, 'requestUrl')
            if not baseKey or not requestUrl:
                return {'parse': 1, 'url': play_url}
            video_url = self._decrypt_player_api(baseKey, requestUrl, play_url)
            if video_url and video_url.startswith('http'):
                self._play_cache.set(play_url, video_url)
                return {'parse': 0, 'url': video_url}
            return {'parse': 1, 'url': play_url}
        except Exception as e:
            if play_url:
                return {'parse': 1, 'url': play_url}
            return {'parse': 1, 'url': id}

    def _extract_js_str(self, js_obj, key):
        pattern = f"""{key}\\s*:\\s*["\\']([^"\\']+)["\\']"""
        match = re.search(pattern, js_obj)
        return match.group(1) if match else ''

    def _decrypt_player_api(self, baseKey, requestUrl, referer):
        try:
            timestamp = str(int(time.time()))
            token = hashlib.md5((baseKey + timestamp + USER_AGENT).encode()).hexdigest()
            api_url = BASE_URL + '/player_api.php'
            post_data = f'url={quote(requestUrl)}&timestamp={timestamp}&token={token}'
            headers = {'User-Agent': USER_AGENT, 'Referer': referer, 'Accept': 'application/json, text/javascript, */*; q=0.01', 'X-Requested-With': 'XMLHttpRequest'}
            resp_text = self._post(api_url, post_data, headers)
            result = json.loads(resp_text)
            if 'error' in result or 'data' not in result:
                return None
            encrypted = result['data']
            reversed_str = encrypted[::-1]
            decoded_bytes = base64.b64decode(reversed_str)
            try:
                decoded_str = decoded_bytes.decode('utf-8')
            except (UnicodeDecodeError, Exception):
                decoded_str = decoded_bytes.decode('latin1')
                decoded_str = decoded_str.encode('latin1').decode('utf-8', errors='replace')
            video_data = json.loads(decoded_str)
            jmurl = video_data.get('jmurl', '')
            return jmurl if jmurl and jmurl.startswith('http') else None
        except Exception as e:
            return None
    config = {'player': {}, 'filter': {}}

    def _init_config_filters(self):
        if not self.config.get('filter'):
            self.config['filter'] = self._build_filters()

def get_spider():
    spider = Spider()
    spider._init_config_filters()
    return spider
