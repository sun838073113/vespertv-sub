import sys
import json
import re
import base64
from urllib.parse import quote, urlencode

sys.path.append('..')

try:
    from base.spider import Spider
except ImportError:
    import requests as rq

    class Spider:
        def fetch(self, url, headers=None, **kw):
            kw.pop('timeout', None)
            r = rq.get(url, headers=headers, timeout=10, **kw)
            r.encoding = 'utf-8'
            return r


class Spider(Spider):


    host = 'http://www.dgpengcheng.com'

    header = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 '
                      '(KHTML, like Gecko) Chrome/120.0 Safari/537.36',
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
        'Accept-Language': 'zh-CN,zh;q=0.9',
        'Accept-Encoding': 'gzip, deflate',
        'Referer': 'http://www.dgpengcheng.com/',
    }


    classes = [
        {'type_name': '电影', 'type_id': '1'},
        {'type_name': '连续剧', 'type_id': '2'},
        {'type_name': '综艺', 'type_id': '3'},
        {'type_name': '动漫', 'type_id': '4'},
        {'type_name': '纪录片', 'type_id': '28'},
        {'type_name': '动作片', 'type_id': '6'},
        {'type_name': '喜剧片', 'type_id': '7'},
        {'type_name': '爱情片', 'type_id': '8'},
        {'type_name': '科幻片', 'type_id': '9'},
        {'type_name': '恐怖片', 'type_id': '10'},
        {'type_name': '战争片', 'type_id': '12'},
        {'type_name': '国产剧', 'type_id': '13'},
        {'type_name': '港台剧', 'type_id': '14'},
        {'type_name': '韩剧', 'type_id': '15'},
        {'type_name': '美剧', 'type_id': '16'},
        {'type_name': '日剧', 'type_id': '26'},
        {'type_name': '海外剧', 'type_id': '27'},
        {'type_name': '短视频', 'type_id': '36'},
    ]


    _speed_priority = {
        'hnm3u8': 1,   
        'sdm3u8': 2,   
        'wjm3u8': 3,   
        'gsm3u8': 4,   
        'mtm3u8': 5,   
    }


    _source_names = {
        'hnm3u8': '国内云播',
        'gsm3u8': '国内光速',
        'mtm3u8': '推荐线路',
        'sdm3u8': '闪电播放',
        'wjm3u8': '高速1',
    }


    _filter_area = [
        {'n': '全部', 'v': ''},
        {'n': '大陆', 'v': '大陆'},
        {'n': '内地', 'v': '内地'},
        {'n': '香港', 'v': '香港'},
        {'n': '台湾', 'v': '台湾'},
        {'n': '美国', 'v': '美国'},
        {'n': '日本', 'v': '日本'},
        {'n': '韩国', 'v': '韩国'},
        {'n': '泰国', 'v': '泰国'},
        {'n': '英国', 'v': '英国'},
        {'n': '法国', 'v': '法国'},
        {'n': '德国', 'v': '德国'},
        {'n': '印度', 'v': '印度'},
        {'n': '意大利', 'v': '意大利'},
        {'n': '西班牙', 'v': '西班牙'},
        {'n': '新加坡', 'v': '新加坡'},
        {'n': '其他', 'v': '其他'},
    ]


    _filter_year = [
        {'n': '全部', 'v': ''},
        {'n': '2025', 'v': '2025'},
        {'n': '2024', 'v': '2024'},
        {'n': '2023', 'v': '2023'},
        {'n': '2022', 'v': '2022'},
        {'n': '2021', 'v': '2021'},
        {'n': '2020', 'v': '2020'},
        {'n': '2019', 'v': '2019'},
        {'n': '2018', 'v': '2018'},
        {'n': '2017', 'v': '2017'},
        {'n': '2016', 'v': '2016'},
        {'n': '2015', 'v': '2015'},
        {'n': '2014', 'v': '2014'},
        {'n': '2013', 'v': '2013'},
        {'n': '2012', 'v': '2012'},
        {'n': '2011', 'v': '2011'},
        {'n': '2010', 'v': '2010'},
        {'n': '2009', 'v': '2009'},
    ]


    def getName(self):
        return '星辰影院'

    def init(self, extend=''):
        if isinstance(extend, list):
            self.extend = ''
        else:
            self.extend = extend or ''

    def isVideoFormat(self, url):
        return any(x in (url or '') for x in ['.m3u8', '.mp4', '.flv', '.avi', '.mkv'])

    def manualVideoCheck(self):
        return False

    def destroy(self):
        pass


    def _fetch_html(self, path):

        url = path if path.startswith('http') else self.host + path
        try:
            r = self.fetch(url, headers=self.header, timeout=10)
        except Exception:
            return ''
        return r.text if hasattr(r, 'text') else r.content.decode('utf-8', errors='ignore')


    def _wrap_pic(self, pic_url):

        if not pic_url:
            return ''
        if '127.0.0.1' in pic_url or 'proxy' in pic_url:
            return pic_url
        if pic_url.startswith('//'):
            pic_url = 'http:' + pic_url
        if pic_url.startswith('/'):
            pic_url = self.host + pic_url
        try:
            if hasattr(self, 'getProxyUrl'):
                base = self.getProxyUrl()
                if base:
                    encoded = base64.urlsafe_b64encode(pic_url.encode('utf-8')).decode('utf-8')
                    sep = '&' if '?' in base else '?'
                    return base + sep + 'do=img&url=' + encoded
        except Exception:
            pass
        return pic_url


    def homeContent(self, filter):

        filters = {}
        for c in self.classes:
            tid = c['type_id']
            filters[tid] = [
                {'key': 'area', 'name': '地区', 'value': self._filter_area},
                {'key': 'year', 'name': '年份', 'value': self._filter_year},
            ]
        return {'class': self.classes, 'filters': filters, 'list': self.homeVideoContent().get('list', [])}

    def homeVideoContent(self):
        try:
            html = self._fetch_html('/')
            vod_list = self._parse_cards(html)
            return {'list': vod_list[:30]}
        except Exception:
            return {'list': []}


    def categoryContent(self, tid, pg=1, filter=False, extend=''):
        try:
            pg = int(pg or 1)


            ext = {}
            if extend:
                if isinstance(extend, dict):
                    ext = extend
                elif isinstance(extend, str):
                    try:
                        ext = json.loads(extend)
                    except Exception:
                        ext = {}

            area = ext.get('area', '')
            year = ext.get('year', '')


            if not area and not year:
                if pg == 1:
                    url = '/vtype/%s.html' % tid
                else:
                    url = '/vtype/%s-%d.html' % (tid, pg)
            else:


                area_enc = quote(area) if area else ''
                page_str = str(pg) if pg > 1 else ''
                fields = [str(tid), area_enc, '', '', '', '', '', '', page_str, '', '', str(year)]
                url = '/vodshow/' + '-'.join(fields) + '.html'

            html = self._fetch_html(url)
            vod_list = self._parse_cards(html)
            pagecount = self._parse_pagecount(html)

            return {
                'page': pg,
                'pagecount': pagecount,
                'limit': len(vod_list),
                'total': pagecount * 30 if pagecount < 999 else 99999,
                'list': vod_list,
            }
        except Exception:
            return {'page': pg, 'pagecount': 1, 'limit': 20, 'total': 0, 'list': []}

    def _parse_pagecount(self, html):

        try:

            nums = re.findall(r'/vtype/\d+-(\d+)\.html', html)
            if nums:
                return max(int(n) for n in nums)

            nums2 = re.findall(r'/vodshow/\d+[^"]*--------(\d+)---', html)
            if nums2:
                return max(int(n) for n in nums2)

            info = re.search(r'共\s*(\d+)\s*页', html)
            if info:
                return int(info.group(1))

            if '下一页' in html or 'nextpage' in html.lower():
                return 999
        except Exception:
            pass
        return 1


    def detailContent(self, ids):
        try:
            vod_id = ids[0] if isinstance(ids, list) else str(ids)
            html = self._fetch_html('/varticle/%s.html' % vod_id)


            vod_name = ''
            title_match = re.search(r'<title>(.*?)</title>', html, re.S)
            if title_match:
                vod_name = title_match.group(1).strip()
                vod_name = re.sub(r'详情介绍.*$', '', vod_name)
                vod_name = re.sub(r'\s*-\s*星辰.*$', '', vod_name)
                vod_name = re.sub(r'\s*在线观看.*$', '', vod_name)


            vod_content = ''

            desc_m = re.search(r'class="detail-content"[^>]*>(.*?)</span>', html, re.S)
            if desc_m:
                vod_content = re.sub(r'<[^>]+>', '', desc_m.group(1)).strip()
            if not vod_content:
                desc_m2 = re.search(r'<meta\s+name="description"\s+content="([^"]*)"', html)
                if desc_m2:
                    vod_content = desc_m2.group(1)


            vod_pic = ''
            og = re.search(r'<meta\s+property="og:image"\s+content="([^"]*)"', html)
            if og:
                vod_pic = og.group(1)
            if not vod_pic:

                bg = re.search(r'class="stui-vodlist__thumb[^"]*"[^>]*style="background:\s*url\(([^)]+)\)', html)
                if bg:
                    vod_pic = bg.group(1)
            if not vod_pic:
                pic_m = re.search(r'<img[^>]*data-original="([^"]*)"', html)
                if pic_m:
                    vod_pic = pic_m.group(1)
            if not vod_pic:
                pic_m2 = re.search(r'<img[^>]*src="([^"]*\.(?:jpg|png|webp)[^"]*)"', html)
                if pic_m2:
                    vod_pic = pic_m2.group(1)
            vod_pic = self._wrap_pic(vod_pic)


            vod_year = ''
            year_m = re.search(r'年份：\s*</span>\s*<a[^>]*>(\d{4})', html)
            if year_m:
                vod_year = year_m.group(1)
            if not vod_year:
                year_m2 = re.search(r'/vodsearch/[^"]*-(\d{4})\.html', html)
                if year_m2:
                    vod_year = year_m2.group(1)


            vod_class = ''
            class_m = re.search(r'类型：\s*</span>\s*(.*?)(?:</p>|<br|</div)', html, re.S)
            if class_m:
                class_raw = class_m.group(1)

                class_links = re.findall(r'<a[^>]*>([^<]+)</a>', class_raw)
                if class_links:
                    vod_class = ' '.join(c.strip() for c in class_links[:3])


            vod_area = ''
            area_m = re.search(r'地区：\s*</span>\s*<a[^>]*>([^<]+)', html)
            if area_m:
                vod_area = area_m.group(1).strip()
            if not vod_area:
                area_m2 = re.search(r'地区：\s*</span>\s*(.*?)(?:</p>|<br|</div)', html, re.S)
                if area_m2:
                    vod_area = re.sub(r'<[^>]+>', '', area_m2.group(1)).strip()


            vod_actor = ''
            actor_m = re.search(r'主演：\s*</span>\s*(.*?)(?:</p>|<br|</div)', html, re.S)
            if actor_m:
                vod_actor = re.sub(r'<[^>]+>', '', actor_m.group(1)).strip()
                vod_actor = vod_actor.replace('&nbsp;', ' ').strip()


            vod_director = ''
            director_m = re.search(r'导演：\s*</span>\s*(.*?)(?:</p>|<br|</div)', html, re.S)
            if director_m:
                vod_director = re.sub(r'<[^>]+>', '', director_m.group(1)).strip()
                vod_director = vod_director.replace('&nbsp;', ' ').strip()


            play_from_list = []
            play_url_list = []
            source_from_map = {}  

            sections = html.split('stui-pannel__head')
            for sec in sections[1:]:

                h3_m = re.search(r'<h3[^>]*>(.*?)</h3>', sec[:300], re.S)
                if not h3_m:
                    continue
                source_display_name = re.sub(r'<[^>]+>', '', h3_m.group(1)).strip()

                if '猜你' in source_display_name or '推荐' in source_display_name and '线路' not in source_display_name:
                    continue


                ep_links = re.findall(
                    r"href='?/vplay/(\d+)-(\d+)-(\d+)\.html'?[^\>]*>([^<]*)",
                    sec
                )
                if not ep_links:
                    ep_links = re.findall(
                        r'href="?/vplay/(\d+)-(\d+)-(\d+)\.html"?[^>]*>([^<]*)',
                        sec
                    )

                if not ep_links:
                    continue

                episodes = []
                seen_eps = set()
                sid = ''
                for vid, ep_sid, ep_num, ep_name in ep_links:
                    clean_name = ep_name.strip()
                    if not clean_name or clean_name in seen_eps:
                        continue
                    seen_eps.add(clean_name)
                    sid = ep_sid

                    play_id = '%s-%s-%s' % (vid, sid, ep_num)
                    episodes.append('%s$%s' % (clean_name, play_id))

                if episodes:
                    play_from_list.append(source_display_name)
                    play_url_list.append('#'.join(episodes))

                    source_from_map[source_display_name] = sid


            if not play_from_list:
                all_play_links = re.findall(
                    r"href='?/vplay/(\d+)-(\d+)-(\d+)\.html'?[^\>]*>([^<]*)",
                    html
                )
                if all_play_links:

                    sid_groups = {}
                    for vid, sid, ep, name in all_play_links:
                        if sid not in sid_groups:
                            sid_groups[sid] = []
                        clean_name = name.strip()
                        if clean_name:
                            sid_groups[sid].append('%s$%s-%s-%s' % (clean_name, vid, sid, ep))

                    for sid, eps in sid_groups.items():
                        play_from_list.append('线路%s' % sid)
                        play_url_list.append('#'.join(eps))


            if play_from_list:
                paired = list(zip(play_from_list, play_url_list))

                paired.sort(key=lambda x: self._get_source_priority(x[0]))
                play_from_list = [p[0] for p in paired]
                play_url_list = [p[1] for p in paired]

            vod = {
                'vod_id': vod_id,
                'vod_name': vod_name,
                'vod_pic': vod_pic,
                'type_name': vod_class or '星辰',
                'vod_year': vod_year,
                'vod_area': vod_area,
                'vod_actor': vod_actor,
                'vod_director': vod_director,
                'vod_content': vod_content,
                'vod_remarks': '',
                'vod_play_from': '$$$'.join(play_from_list) if play_from_list else '星辰',
                'vod_play_url': '$$$'.join(play_url_list) if play_url_list else '',
            }
            return {'list': [vod]}
        except Exception:
            return {'list': []}

    def _get_source_priority(self, source_name):

        name_lower = source_name.lower()
        for key, priority in self._speed_priority.items():
            display = self._source_names.get(key, '')
            if display and display in source_name:
                return priority
            if key in name_lower:
                return priority

        return 999


    def searchContent(self, key, quick=False, pg=1):
        try:
            pg = int(pg or 1)
            encoded_key = quote(key)


            if pg == 1:
                search_path = '/vodsearch/%s-------------.html' % encoded_key
            else:
                search_path = '/vodsearch/%s----------%d---.html' % (encoded_key, pg)
            html = self._fetch_html(search_path)
            vod_list = self._parse_cards(html)

            return {
                'list': vod_list[:30],
                'page': pg,
            }
        except Exception:
            return {'list': [], 'page': 1}

    def searchContentPage(self, key, quick=False, pg=1):
        return self.searchContent(key, quick, pg)


    def playerContent(self, flag, id, vipFlags=None):
        try:
            play_id = str(id or '')


            parts = play_id.split('-')
            if len(parts) >= 3:
                vid, sid, ep = parts[0], parts[1], parts[2]
            elif len(parts) == 2:
                vid, sid, ep = parts[0], '1', parts[1]
            else:
                return {'parse': 1, 'url': play_id}


            play_url = '/vplay/%s-%s-%s.html' % (vid, sid, ep)
            html = self._fetch_html(play_url)


            pa = re.search(r'player_aaaa\s*=\s*(\{.*?\})\s*</', html, re.S)
            if pa:
                try:
                    data = json.loads(pa.group(1))
                    m3u8_url = data.get('url', '') or ''
                    if m3u8_url and str(data.get('encrypt', 0)) in ('1', '2'):
                        try:
                            from urllib.parse import unquote
                            m3u8_url = base64.b64decode(unquote(m3u8_url)).decode('utf-8', 'ignore')
                        except Exception:
                            pass
                    m3u8_url = m3u8_url.replace('\\/', '/')
                    if m3u8_url and ('.m3u8' in m3u8_url or '.mp4' in m3u8_url):
                        return {
                            'parse': 0,
                            'url': m3u8_url,
                            'header': {
                                'User-Agent': self.header['User-Agent'],
                                'Referer': self.host + '/',
                            },
                        }
                except Exception:
                    pass


            m3u8 = re.search(r'"url"\s*:\s*"(https?:[^"]*\.(?:m3u8|mp4)[^"]*)"', html)
            if m3u8:
                m3u8_url = m3u8.group(1).replace('\\/', '/')
                return {
                    'parse': 0,
                    'url': m3u8_url,
                    'header': {
                        'User-Agent': self.header['User-Agent'],
                        'Referer': self.host + '/',
                    },
                }


            return {
                'parse': 1,
                'url': self.host + play_url,
                'header': {'User-Agent': self.header['User-Agent']},
            }
        except Exception:
            return {}


    def localProxy(self, param=None):

        try:
            if isinstance(param, str):
                from urllib.parse import parse_qs
                param_dict = parse_qs(param)
            else:
                param_dict = param

            do = param_dict.get('do', '')
            if isinstance(do, list):
                do = do[0] if do else ''

            if do == 'img':
                url = param_dict.get('url', '')
                if isinstance(url, list):
                    url = url[0] if url else ''

                if url:
                    try:
                        url = base64.urlsafe_b64decode(url).decode('utf-8')
                    except Exception:
                        pass

                    if url:
                        headers = {
                            'User-Agent': self.header['User-Agent'],
                            'Referer': self.host + '/',
                            'Accept': 'image/webp,image/apng,image/*,*/*;q=0.8',
                        }
                        r = self.fetch(url, headers=headers, timeout=10)
                        content_type = ''
                        if hasattr(r, 'headers'):
                            ct = r.headers.get('Content-Type', '')
                            if ct and 'image' in ct:
                                content_type = ct
                        if not content_type:
                            if '.png' in url:
                                content_type = 'image/png'
                            elif '.webp' in url:
                                content_type = 'image/webp'
                            elif '.gif' in url:
                                content_type = 'image/gif'
                            else:
                                content_type = 'image/jpeg'
                        content = r.content if hasattr(r, 'content') else r.text.encode('utf-8')
                        return [200, content_type, content, {}]
        except Exception:
            pass
        return [404, 'text/plain', '', {}]


    def _parse_cards(self, html):

        vod_list = []


        pattern = (
            r'<a[^>]*class="stui-vodlist__thumb[^"]*"[^>]*'
            r'href="/varticle/(\d+)\.html"[^>]*'
            r'title="([^"]*)"[^>]*>(.*?)</a>'
        )
        matches = re.findall(pattern, html, re.S)

        seen = set()
        for vid, name, inner in matches:
            if vid in seen:
                continue
            seen.add(vid)


            pic_url = ''
            img_m = re.search(r'<img[^>]*src="([^"]*)"', inner)
            if img_m:
                pic_url = img_m.group(1)
            if not pic_url:
                bg_m = re.search(r'background:\s*url\(([^)]+)\)', inner)
                if bg_m:
                    pic_url = bg_m.group(1)
            if not pic_url:
                img_m2 = re.search(r'data-original="([^"]*)"', inner)
                if img_m2:
                    pic_url = img_m2.group(1)
            pic_url = self._wrap_pic(pic_url)


            remark = ''
            note_m = re.search(r'class="pic-text[^"]*"[^>]*>([^<]+)', inner)
            if note_m:
                remark = note_m.group(1).strip()
            if not remark:
                note_m2 = re.search(r'class="[^"]*text-bg[^"]*"[^>]*>([^<]+)', inner)
                if note_m2:
                    remark = note_m2.group(1).strip()

            vod_list.append({
                'vod_id': vid,
                'vod_name': name.strip(),
                'vod_pic': pic_url,
                'vod_remarks': remark,
            })


        if not vod_list:
            pattern2 = (
                r'href="/varticle/(\d+)\.html"[^>]*title="([^"]*)"[^>]*>.*?'
                r'(?:src="([^"]*)"|background:\s*url\(([^)]+)\))'
            )
            matches2 = re.findall(pattern2, html, re.S)
            for vid, name, src, bg in matches2:
                if vid in seen:
                    continue
                seen.add(vid)
                pic_url = src or bg or ''
                pic_url = self._wrap_pic(pic_url)
                vod_list.append({
                    'vod_id': vid,
                    'vod_name': name.strip(),
                    'vod_pic': pic_url,
                    'vod_remarks': '',
                })

        return vod_list
