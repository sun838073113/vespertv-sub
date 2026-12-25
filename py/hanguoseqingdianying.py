import sys
sys.path.append('..')
from base.spider import Spider
import json
import time
import urllib.parse
import re
import requests
from lxml import etree
import base64

class Spider(Spider):

    def getName(self):
        return '韩国色情电影'

    def init(self, extend=''):
        self.host = 'https://koreanpornmovie.com'
        self.headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36', 'Referer': self.host + '/', 'Accept-Encoding': 'gzip, deflate', 'Accept-Language': 'zh-CN,zh;q=0.9'}
        self.session = requests.Session()
        self.session.headers.update(self.headers)

    def homeContent(self, filter=False):
        result = {}
        cateManual = {'最新视频': 'latest', '最长的视频': 'longest', '随机视频': 'random'}
        classes = []
        for k in cateManual:
            classes.append({'type_name': k, 'type_id': cateManual[k]})
        result['class'] = classes
        result['filters'] = {}
        result['list'] = self.homeVideoContent().get('list', [])
        return result

    def homeVideoContent(self):
        result = {}
        videos = self.getVideos('https://koreanpornmovie.com/', 1)
        result['list'] = videos
        return result

    def categoryContent(self, tid='latest', pg='1', filter=False, extend=None):
        result = {}
        try:
            page_num = int(pg)
        except (ValueError, TypeError):
            page_num = 1
        url = 'https://koreanpornmovie.com/'
        if page_num > 1:
            url = url + 'page/{0}/'.format(page_num)
        url = url + '?filter=' + (tid if tid in ('latest', 'longest', 'random') else 'latest')
        videos = self.getVideos(url, page_num)
        result['list'] = videos
        result['page'] = page_num
        result['pagecount'] = max(page_num, getattr(self, '_pagecount', page_num))
        result['limit'] = 90
        result['total'] = result['pagecount'] * len(videos)
        return result

    def detailContent(self, array=None):
        if not array:
            return {'list': []}
        tid = str(array[0]).strip('/')
        url = 'https://koreanpornmovie.com/{0}/'.format(tid)
        rsp = self.fetch(url)
        html = rsp.text
        video = self.getDetail(html, url)
        play_url = self.getPlayUrl(html, url)
        playFrom = ['韩国色情电影']
        playList = ['播放$' + play_url] if play_url else []
        result = {'list': [{'vod_id': tid, 'vod_name': video['title'], 'vod_pic': video['pic'], 'type_name': video['type'], 'vod_year': video['year'], 'vod_area': '韩国', 'vod_remarks': video['remarks'], 'vod_actor': video['actor'], 'vod_director': video['director'], 'vod_content': video['content'], 'vod_play_from': '$$$'.join(playFrom), 'vod_play_url': '$$$'.join(playList)}]}
        return result

    def searchContent(self, key='', quick=False, page='1'):
        result = {}
        pg = int(page) if str(page).isdigit() else 1
        url = 'https://koreanpornmovie.com/' + ('page/{0}/'.format(pg) if pg > 1 else '') + '?s={0}'.format(urllib.parse.quote(str(key or '')))
        videos = self.getVideos(url, 1)
        result['list'] = videos
        return result

    def playerContent(self, flag='', id='', vipFlags=None):
        result = {}
        result['parse'] = 0
        result['playUrl'] = ''
        result['url'] = id
        result['header'] = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/94.0.4606.71 Safari/537.36', 'Referer': 'https://koreanpornmovie.com/', 'Accept-Encoding': 'gzip, deflate'}
        return result

    def fetch(self, url, headers=None):
        if not hasattr(self, 'session'):
            self.init('')
        hdrs = dict(self.headers)
        if headers:
            hdrs.update(headers)
        hdrs['Accept-Encoding'] = 'gzip, deflate'
        return self.session.get(url, headers=hdrs, timeout=10)

    def getVideos(self, url, pg=1):
        videos = []
        try:
            rsp = self.fetch(url)
            html = rsp.text
            root = etree.HTML(html)
            pages = [int(x) for x in re.findall(r'/page/(\d+)/', html)]
            self._pagecount = max(pages) if pages else pg
            video_list = root.xpath('//article[contains(@class, "thumb-block")]')
            for item in video_list:
                try:
                    link = item.xpath('.//a/@href')[0]
                    vid = link.split('/')[-2] if link.endswith('/') else link.split('/')[-1]
                    img = item.xpath('.//img[@class="video-main-thumb"]/@src')[0]
                    title_nodes = item.xpath('.//header[@class="entry-header"]/span/text()') or item.xpath('.//a/@title') or item.xpath('.//img[@class="video-main-thumb"]/@alt')
                    title = title_nodes[0].strip() if title_nodes else ''
                    duration = item.xpath('.//span[@class="duration"]/text()')
                    remarks = duration[0].strip() if duration else ''
                    videos.append({'vod_id': vid, 'vod_name': title, 'vod_pic': img, 'vod_remarks': remarks})
                except Exception as e:
                    print(f'解析视频项时出错: {e}')
                    continue
        except Exception as e:
            print(f'获取视频列表时出错: {e}')
        return videos

    def getDetail(self, html, url):
        root = etree.HTML(html)
        detail = {'title': '', 'pic': '', 'type': '韩国情色', 'year': '', 'actor': '', 'director': '', 'content': '', 'remarks': ''}
        try:
            title_elem = root.xpath('//h1[@class="entry-title"]/text()') or root.xpath('//h1/text()') or root.xpath('//meta[@property="og:title"]/@content')
            if title_elem:
                detail['title'] = title_elem[0].strip()
            pic_elem = root.xpath('//meta[@property="og:image"]/@content')
            if pic_elem:
                detail['pic'] = pic_elem[0]
            actors = root.xpath('//div[@id="video-actors"]//a/text()')
            if actors:
                detail['actor'] = ' / '.join(actors)
            content_elem = root.xpath('//div[@class="video-description"]//p/text()')
            if content_elem:
                detail['content'] = content_elem[0].strip()
            duration_elem = root.xpath('//span[@class="duration"]/text()')
            if duration_elem:
                detail['remarks'] = duration_elem[0].strip()
        except Exception as e:
            print(f'获取详情时出错: {e}')
        return detail

    def getPlayUrl(self, html, url):
        play_url = ''
        meta_pattern = '<meta\\s+itemprop="contentURL"\\s+content="([^"]+)"'
        meta_match = re.search(meta_pattern, html)
        if meta_match:
            play_url = meta_match.group(1)
            print(f'从meta标签找到播放链接: {play_url}')
            return play_url
        if not play_url:
            iframe_pattern = '<iframe[^>]+src="[^"]*\\?q=([^"]+)"[^>]*>'
            iframe_match = re.search(iframe_pattern, html)
            if iframe_match:
                base64_str = iframe_match.group(1)
                try:
                    decoded = base64.b64decode(base64_str).decode('utf-8')
                    mp4_pattern = 'src="([^"]+\\.mp4)"'
                    mp4_match = re.search(mp4_pattern, decoded)
                    if mp4_match:
                        play_url = mp4_match.group(1)
                        print(f'从iframe解码找到播放链接: {play_url}')
                except Exception as e:
                    print(f'解码base64时出错: {e}')
        if not play_url:
            mp4_pattern = 'https?://[^\\s"\\\']+\\.mp4'
            mp4_matches = re.findall(mp4_pattern, html)
            if mp4_matches:
                for mp4_url in mp4_matches:
                    if 'koreanporn.stream' in mp4_url:
                        play_url = mp4_url
                        break
                if not play_url and mp4_matches:
                    play_url = mp4_matches[0]
                print(f'直接搜索找到播放链接: {play_url}')
        if not play_url:
            js_patterns = ['file\\s*:\\s*["\\\']([^"\\\']+\\.mp4)["\\\']', 'src\\s*:\\s*["\\\']([^"\\\']+\\.mp4)["\\\']', 'videoSrc\\s*:\\s*["\\\']([^"\\\']+\\.mp4)["\\\']']
            for pattern in js_patterns:
                js_match = re.search(pattern, html)
                if js_match:
                    play_url = js_match.group(1)
                    print(f'从JS变量找到播放链接: {play_url}')
                    break
        if play_url and (not play_url.startswith('http')):
            if play_url.startswith('//'):
                play_url = 'https:' + play_url
            else:
                from urllib.parse import urljoin
                play_url = urljoin(url, play_url)
        return play_url

    def isVideoFormat(self, url=''):
        if not url or not isinstance(url, str):
            return False
        video_formats = ['.mp4', '.m3u8', '.avi', '.mov', '.wmv', '.flv', '.mkv']
        return any((format in url.lower() for format in video_formats))

    def manualVideoCheck(self):
        return True

    def localProxy(self, param=None):
        return None
