import re
import json
import urllib.parse
import requests
from lxml import etree
try:
    from base.spider import Spider
except ImportError:
    class Spider:
        def init(self, extend=''):
            pass

class Spider(Spider):

    def __init__(self):
        self.name = 'dhys'
        self.host = 'https://dhvideo.cc'
        self.cdn = 'https://pic2.tupian.click'
        self.sion_id = ''
        self.session = requests.Session()
        self.header = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36', 'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8', 'Accept-Language': 'zh-CN,zh;q=0.9', 'Referer': self.host, 'Accept-Encoding': 'gzip, deflate'}
        self._cat_map = {'1': 'dianying', '2': 'dianshiju', '3': 'zongyi', '4': 'dongman', '5': 'duanju'}
        self._cat_rev = {v: k for k, v in self._cat_map.items()}

    def getName(self):
        return self.name

    def init(self, extend=''):
        pass

    def _get(self, url, params=None, allow_redirects=True):
        r = self.session.get(url, headers=self.header, params=params, timeout=10, allow_redirects=allow_redirects)
        if r.cookies.get('sion_id'):
            self.sion_id = r.cookies.get('sion_id')
        r.encoding = 'utf-8'
        return r.text

    def _post(self, url, data=None):
        r = self.session.post(url, headers=self.header, data=data, timeout=10)
        r.encoding = 'utf-8'
        return r.text

    def _fix_url(self, url):
        if not url:
            return ''
        if url.startswith('//'):
            return 'https:' + url
        if url.startswith('/'):
            return self.host + url
        return url

    def _fix_pic(self, url):
        if not url:
            return ''
        if url.startswith('//'):
            return 'https:' + url
        if url.startswith('/'):
            return self.cdn + url
        return url

    def _parse_text(self, elem):
        if elem is None:
            return ''
        if isinstance(elem, list):
            if not elem:
                return ''
            elem = elem[0]
        return ''.join(elem.itertext()).strip()

    def _build_url(self, cat_en, **params):
        base = f'{self.host}/{cat_en}.html'
        qs = {'sion_id': self.sion_id} if self.sion_id else {}
        for k, v in params.items():
            if v:
                qs[k] = v
        qs_str = urllib.parse.urlencode(qs)
        return f'{base}?{qs_str}'

    def _parse_video_card(self, card):
        try:
            a = card.xpath('.//a[contains(@class, "aspect-")]')
            if not a:
                if card.tag == 'a':
                    a = [card]
                else:
                    a = card.xpath('.//a')
            if not a:
                return None
            a = a[0]
            href = a.get('href', '')
            if not href:
                return None
            vod_id = href
            m = re.search('/(?:movie|tv)/([^/]+?)\\.html', href)
            if m:
                vod_id = m.group(1)
            img = a.xpath('.//img')
            vod_pic = ''
            if img:
                vod_pic = img[0].get('data-src') or img[0].get('src', '')
            if not vod_pic:
                img = card.xpath('.//img')
                if img:
                    vod_pic = img[0].get('data-src') or img[0].get('src', '')
            vod_pic = self._fix_pic(vod_pic)
            vod_name = ''
            title_h3 = card.xpath('.//h3/a/text()')
            if title_h3:
                vod_name = title_h3[0].strip()
            if not vod_name:
                title_a = card.xpath('.//h3//text()')
                if title_a:
                    vod_name = ''.join(title_a).strip()
            if not vod_name:
                img_alt = a.xpath('.//img/@alt')
                if img_alt:
                    vod_name = img_alt[0].strip()
            vod_remarks = ''
            badge = card.xpath('.//span[contains(@class, "bg-black/60")]/text()')
            if badge:
                vod_remarks = badge[0].strip()
            vod_type = ''
            type_text = card.xpath('.//div[contains(@class, "truncate")]/text()')
            if type_text:
                vod_type = type_text[0].strip()
            year = ''
            year_text = card.xpath('.//div[contains(@class, "justify-between")]//span/text()')
            if year_text:
                for yt in year_text:
                    yt = yt.strip()
                    if yt.isdigit() and len(yt) == 4:
                        year = yt
                        break
            return {'vod_id': vod_id, 'vod_name': vod_name, 'vod_pic': vod_pic, 'vod_remarks': vod_remarks, 'type_name': vod_type, 'vod_year': year}
        except Exception:
            return None

    def _parse_video_list(self, html):
        videos = []
        try:
            root = etree.HTML(html)
            cards = root.xpath('//div[contains(@class, "grid-cols")]/div[contains(@class, "flex flex-col") and contains(@class, "group")]')
            if not cards:
                img_links = root.xpath('//a[contains(@class, "aspect-")]/..')
                cards = [link.getparent() if link.tag == 'a' else link for link in img_links]
                seen = set()
                unique_cards = []
                for c in cards:
                    cid = id(c)
                    if cid not in seen:
                        seen.add(cid)
                        unique_cards.append(c)
                cards = unique_cards
            for card in cards:
                try:
                    video = self._parse_video_card(card)
                    if video and video.get('vod_name'):
                        videos.append(video)
                except Exception:
                    pass
        except Exception:
            pass
        return videos

    def _parse_pagecount(self, html):
        total = 1
        try:
            root = etree.HTML(html)
            page_links = root.xpath('//section[contains(@class, "mt-12")]//a[contains(@href, "page=")]')
            for link in page_links:
                m = re.search('page=(\\d+)', link.get('href', ''))
                if m:
                    page_num = int(m.group(1)) + 1
                    total = max(total, page_num)
        except Exception:
            pass
        return total

    def homeContent(self, filter=False):
        result = {'class': []}
        classes = [{'type_name': '电影', 'type_id': '1'}, {'type_name': '电视剧', 'type_id': '2'}, {'type_name': '综艺', 'type_id': '3'}, {'type_name': '动漫', 'type_id': '4'}, {'type_name': '短剧', 'type_id': '5'}]
        result['class'] = classes
        area_vals = [{'n': '全部', 'v': ''}, {'n': '中国大陆', 'v': '中国大陆'}, {'n': '中国香港', 'v': '中国香港'}, {'n': '中国台湾', 'v': '中国台湾'}, {'n': '美国', 'v': '美国'}, {'n': '日本', 'v': '日本'}, {'n': '韩国', 'v': '韩国'}, {'n': '英国', 'v': '英国'}, {'n': '法国', 'v': '法国'}, {'n': '德国', 'v': '德国'}, {'n': '意大利', 'v': '意大利'}, {'n': '印度', 'v': '印度'}, {'n': '泰国', 'v': '泰国'}, {'n': '加拿大', 'v': '加拿大'}, {'n': '西班牙', 'v': '西班牙'}, {'n': '俄罗斯', 'v': '俄罗斯'}, {'n': '澳大利亚', 'v': '澳大利亚'}, {'n': '菲律宾', 'v': '菲律宾'}, {'n': '其他', 'v': '其他'}]
        class_vals = [{'n': '全部', 'v': ''}, {'n': '剧情', 'v': '剧情'}, {'n': '喜剧', 'v': '喜剧'}, {'n': '动作', 'v': '动作'}, {'n': '爱情', 'v': '爱情'}, {'n': '惊悚', 'v': '惊悚'}, {'n': '犯罪', 'v': '犯罪'}, {'n': '恐怖', 'v': '恐怖'}, {'n': '悬疑', 'v': '悬疑'}, {'n': '冒险', 'v': '冒险'}, {'n': '奇幻', 'v': '奇幻'}, {'n': '科幻', 'v': '科幻'}, {'n': '院线', 'v': '院线'}, {'n': '家庭', 'v': '家庭'}, {'n': '历史', 'v': '历史'}, {'n': '战争', 'v': '战争'}, {'n': '纪录片', 'v': '纪录片'}, {'n': '古装', 'v': '古装'}, {'n': '音乐', 'v': '音乐'}, {'n': '动画', 'v': '动画'}, {'n': '传记', 'v': '传记'}, {'n': '武侠', 'v': '武侠'}, {'n': '运动', 'v': '运动'}, {'n': '短片', 'v': '短片'}]
        year_vals = [{'n': '全部', 'v': ''}]
        for y in range(2026, 2002, -1):
            year_vals.append({'n': str(y), 'v': str(y)})
        order_vals = [{'n': '默认', 'v': ''}, {'n': '最新', 'v': 'time'}, {'n': '最热', 'v': 'play_hot'}]
        filters = {}
        for c in classes:
            filters[c['type_id']] = [{'key': 'area', 'name': '地区', 'value': area_vals}, {'key': 'class', 'name': '分类', 'value': class_vals}, {'key': 'year', 'name': '年份', 'value': year_vals}, {'key': 'order', 'name': '排序', 'value': order_vals}]
        result['filters'] = filters
        try:
            result['list'] = self.homeVideoContent().get('list', [])[:30]
        except Exception:
            result['list'] = []
        return result

    def homeVideoContent(self):
        videos = []
        try:
            url = f'{self.host}/'
            html = self._get(url)
            videos = self._parse_video_list(html)
        except Exception:
            pass
        return {'list': videos}

    def categoryContent(self, tid='1', pg=1, filter=False, extend=None):
        videos = []
        try:
            if isinstance(extend, str) and extend:
                try:
                    extend = json.loads(extend)
                except Exception:
                    extend = {}
            elif not extend:
                extend = {}
            cat_en = self._cat_map.get(str(tid), 'dianying')
            area = extend.get('area', '')
            cls = extend.get('class', '')
            year = extend.get('year', '')
            order = extend.get('order', '')
            page = max(int(pg) - 1, 0)
            params = {'sion_id': self.sion_id or None, 'page': str(page) if page > 0 else None, 'area': area if area else None, 'class': cls if cls else None, 'year': year if year else None, 'sort_field': order if order else None}
            params = {k: v for k, v in params.items() if v is not None}
            url = self._build_url(cat_en, **{k: v for k, v in params.items() if k != 'sion_id'})
            base = f'{self.host}/{cat_en}.html'
            qs = {'sion_id': self.sion_id} if self.sion_id else {}
            for k, v in params.items():
                if k != 'sion_id' and v:
                    qs[k] = v
            qs_str = urllib.parse.urlencode(qs)
            url = f'{base}?{qs_str}'
            html = self._get(url)
            videos = self._parse_video_list(html)
            total_pages = self._parse_pagecount(html)
            return {'list': videos, 'page': int(pg), 'pagecount': total_pages, 'limit': len(videos), 'total': total_pages * len(videos) if videos else 0}
        except Exception:
            return {'list': [], 'page': 1, 'pagecount': 0, 'limit': 0, 'total': 0}

    def detailContent(self, ids=None):
        try:
            vod_id = str(ids[0]) if ids else ''
            if not self.sion_id:
                try:
                    self._get(f'{self.host}/')
                except Exception:
                    pass
            params = {'sion_id': self.sion_id} if self.sion_id else None
            html = ''
            for prefix in ['movie', 'tv']:
                try:
                    html = self._get(f'{self.host}/{prefix}/{vod_id}.html', params=params)
                except Exception:
                    html = ''
                if 'episode-list' in html:
                    break
            root = etree.HTML(html)
            vod_name = ''
            title_h1 = root.xpath('//h1/text()')
            if title_h1:
                vod_name = title_h1[0].strip()
            if not vod_name:
                title_tag = root.xpath('//title/text()')
                if title_tag:
                    vod_name = title_tag[0].split('_')[0].strip()
            vod_year = ''
            year_span = root.xpath('//h1/following-sibling::span/text()')
            if year_span:
                m = re.search('(\\d{4})', year_span[0])
                if m:
                    vod_year = m.group(1)
            if not vod_year:
                year_span2 = root.xpath('//div[contains(@class, "text-lg")]//span/text()')
                for s in year_span2:
                    m = re.search('(\\d{4})', s)
                    if m:
                        vod_year = m.group(1)
                        break
            vod_pic = ''
            pic_img = root.xpath('//div[contains(@class, "vk-card")]//img')
            if pic_img:
                vod_pic = pic_img[0].get('src', '') or pic_img[0].get('data-src', '')
            vod_pic = self._fix_pic(vod_pic)
            vod_type = ''
            type_link = root.xpath('//div[contains(@class, "flex flex-wrap")]//a[contains(@class, "vk-link")]/text()')
            if type_link:
                vod_type = type_link[0].strip()
            vod_area = ''
            area_link = root.xpath('//a[contains(@href, "area=")]/text()')
            if area_link:
                vod_area = area_link[0].strip()
            vod_class = ''
            class_links = root.xpath('//span[contains(@class, "text-[#666]")]//a[contains(@href, "class=")]/text()')
            if class_links:
                vod_class = ', '.join([c.strip() for c in class_links])
            vod_director = ''
            director_links = root.xpath('//div[contains(., "导演")]//a[contains(@href, "director=")]/text()')
            if director_links:
                vod_director = ', '.join([d.strip() for d in director_links])
            vod_actor = ''
            actor_links = root.xpath('//div[contains(., "主演")]//a[contains(@href, "actor=")]/text()')
            if actor_links:
                vod_actor = ', '.join([a.strip() for a in actor_links])
            vod_content = ''
            desc_elem = root.xpath('//div[contains(@class, "reset-style")]//p/text()')
            if desc_elem:
                vod_content = '\n'.join([d.strip() for d in desc_elem if d.strip()])
            if not vod_content:
                desc_elem2 = root.xpath('//div[contains(@class, "reset-style")]/text()')
                if desc_elem2:
                    vod_content = '\n'.join([d.strip() for d in desc_elem2 if d.strip()])
            vod_play_from = []
            vod_play_url = []
            episode_lists = root.xpath('//div[contains(@class, "episode-list")]')
            for idx, ep_list in enumerate(episode_lists):
                ep_links = ep_list.xpath('.//a[contains(@class, "episode-button")]')
                source_name = ''
                if ep_links:
                    origin = (ep_links[0].get('data-origin') or '').strip()
                    if origin.endswith('m3u8'):
                        origin = origin[:-4]
                    source_name = origin
                if not source_name:
                    source_name = f'线路{idx + 1}'
                play_list = []
                for a in ep_links:
                    ep_name = (a.get('data-title') or '').strip()
                    if not ep_name:
                        btn = a.xpath('.//button/text()')
                        if btn:
                            ep_name = btn[0].strip()
                    if not ep_name:
                        ep_name = (a.get('title') or '').strip()
                    if not ep_name:
                        alt = a.xpath('.//img/@alt')
                        if alt:
                            ep_name = (alt[0] or '').strip()
                    href = a.get('href', '')
                    if not ep_name or not href:
                        continue
                    play_url = self._fix_url(href)
                    play_list.append(f'{ep_name}${play_url}')
                if play_list:
                    vod_play_from.append(source_name)
                    vod_play_url.append('#'.join(play_list))
            if vod_play_from:
                vod_play_from_str = '$$$'.join(vod_play_from)
                vod_play_url_str = '$$$'.join(vod_play_url)
            else:
                vod_play_from_str = '默认'
                vod_play_url_str = ''
            detail = {'vod_id': vod_id, 'vod_name': vod_name, 'vod_pic': vod_pic, 'vod_type': vod_type, 'vod_area': vod_area, 'vod_year': vod_year, 'vod_class': vod_class, 'vod_actor': vod_actor, 'vod_director': vod_director, 'vod_content': vod_content, 'vod_play_from': vod_play_from_str, 'vod_play_url': vod_play_url_str}
            return {'list': [detail]}
        except Exception as e:
            return {'list': []}

    def _extract_aa_url(self, html):
        for pat in ("aa\\s*:\\s*JSON\\.parse\\s*\\(\\s*'(\\{.*?\\})'\\s*\\)", 'aa\\s*:\\s*JSON\\.parse\\s*\\(\\s*"(\\{.*?\\})"\\s*\\)'):
            m = re.search(pat, html, re.DOTALL)
            if not m:
                continue
            aa_json = m.group(1)
            aa_json = re.sub('\\\\\\\\u([0-9a-fA-F]{4})', lambda mm: chr(int(mm.group(1), 16)), aa_json)
            aa_json = aa_json.replace('\\u0022', '"').replace('\\/', '/')
            try:
                aa_data = json.loads(aa_json)
                url = (aa_data.get('url') or '').strip()
                if url:
                    return url
            except Exception:
                pass
        return None

    def _resolve_play_url(self, url):
        visited = set()
        current = self._fix_url(url)
        for _ in range(10):
            if current in visited:
                break
            visited.add(current)
            try:
                r = requests.get(current, headers=self.header, timeout=10, allow_redirects=True)
            except Exception:
                return current
            final_url = r.url or current
            text = r.text or ''
            if '#EXT-X-STREAM-INF' in text:
                sub_urls = []
                for line in text.splitlines():
                    line = line.strip()
                    if line and (not line.startswith('#')):
                        sub_urls.append(urllib.parse.urljoin(final_url, line))
                if not sub_urls:
                    return final_url
                fallback = None
                for sub_url in sub_urls:
                    if sub_url in visited:
                        continue
                    try:
                        sr = requests.get(sub_url, headers=self.header, timeout=8, allow_redirects=True)
                        sub_final = sr.url or sub_url
                        sub_text = sr.text or ''
                        if '.m3u8' in sub_final.lower() and '#EXTINF' in sub_text:
                            return sub_final
                        if fallback is None and '#EXTINF' in sub_text:
                            fallback = sub_final
                    except Exception:
                        continue
                if fallback:
                    return fallback
                current = sub_urls[0]
                continue
            if '#EXTINF' in text or self.isVideoFormat(final_url):
                return final_url
            return final_url
        return current

    def playerContent(self, flag='', id='', vipFlags=None):
        try:
            play_url = id if id.startswith('http') else self._fix_url(id)
            html = self._get(play_url)
            real_url = self._extract_aa_url(html)
            if real_url:
                real_url = self._resolve_play_url(real_url)
                if real_url:
                    return {'parse': 0, 'playUrl': '', 'url': real_url, 'header': json.dumps({'User-Agent': 'Mozilla/5.0', 'Referer': self.host})}
            m3u8_match = re.search('["\\\'](https?://[^"\\\'\\s<>]+\\.m3u8[^"\\\'\\s<>]*)["\\\']', html)
            if m3u8_match:
                real_url = m3u8_match.group(1)
                return {'parse': 0, 'playUrl': '', 'url': real_url, 'header': json.dumps({'User-Agent': 'Mozilla/5.0', 'Referer': self.host})}
            mp4_match = re.search('["\\\'](https?://[^"\\\'\\s<>]+\\.(?:mp4|flv|ts|mkv)[^"\\\'\\s<>]*)["\\\']', html)
            if mp4_match:
                real_url = mp4_match.group(1)
                return {'parse': 0, 'playUrl': '', 'url': real_url, 'header': json.dumps({'User-Agent': 'Mozilla/5.0', 'Referer': self.host})}
            return {'parse': 1, 'playUrl': '', 'url': play_url, 'header': json.dumps(self.header)}
        except Exception:
            return {'parse': 0, 'playUrl': '', 'url': ''}

    def searchContent(self, key='', quick=False, pg='1'):
        videos = []
        try:
            page = max(int(pg) - 1, 0)
            url = f'{self.host}/s.html'
            params = {'name': key, 'page': str(page) if page > 0 else '0', 'sort_field': '_id', 'sion_id': self.sion_id or None}
            html = self._get(url, params=params)
            videos = self._parse_video_list(html)
            total_pages = self._parse_pagecount(html)
            return {'list': videos, 'page': int(pg), 'pagecount': total_pages, 'limit': len(videos), 'total': len(videos)}
        except Exception:
            return {'list': [], 'page': 1, 'pagecount': 0, 'limit': 0, 'total': 0}

    def isVideoFormat(self, url):
        return any((str(url or '').lower().split('?')[0].endswith(fmt) for fmt in ['.m3u8', '.mp4', '.flv', '.ts', '.mkv', '.avi', '.mov']))

    def manualVideoCheck(self):
        return False

    def localProxy(self, params=None):
        return [200, 'text/plain', {}, b'']

    def destroy(self):
        pass
