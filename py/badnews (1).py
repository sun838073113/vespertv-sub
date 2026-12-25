                       
import re
import html as _html
from urllib.parse import quote
from base.spider import Spider

class Spider(Spider):

    def __init__(self):
        self.name = 'Bad.news'
        self.host = 'https://bad.news'
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Linux; Android 10; K) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Mobile Safari/537.36',
            'Referer': self.host + '/',
            'Origin': self.host,
            'Accept-Language': 'zh-CN,zh;q=0.9',
            'Accept-Encoding': 'gzip, deflate'
        }

    def getName(self):
        return self.name

    def init(self, extend=""):
        pass

                               
          
                               
    def homeContent(self, filter=False):
        try:
            lst=self.homeVideoContent().get('list',[])
        except Exception:
            lst=[]
        return {
            'list': lst,
            'filters': {},
            'class': [
                {'type_id': '/', 'type_name': '新出品'},
                {'type_id': '/dm', 'type_name': 'H动漫'},
                {'type_id': '/av/release', 'type_name': '日本AV'},
                {'type_id': '/tag/long-porn', 'type_name': '长视频'}
            ]
        }

    def homeVideoContent(self):
        return self.categoryContent('/', '1', False, {})

                               
          
                               
    def parse_list(self, html):
        videos = []
                  
        black_list = ['热点', '招聘', '20k', '工作制', '双休', '远程', '月薪']

                       
        p1 = re.findall(
            r'href="([^"]+)"[^>]*title="([^"]+)"[^>]*(?:data-echo-background|poster)="([^"]+)"',
            html, re.S
        )
        for path, title, pic in p1:
                                   
            if any(word in title for word in black_list):
                continue
                
            if path.startswith('/'):
                videos.append({
                    'vod_id': path,
                    'vod_name': _html.unescape(re.sub('<[^>]+>','',title)).strip(),
                    'vod_pic': ('https:'+pic if pic.startswith('//') else pic).split('?')[0],
                    'vod_remarks': ''
                })

                              
        p2 = re.findall(r'<table.*?>(.*?)</table>', html, re.S)
        for block in p2:
                        
            title_m = re.search(r'<h3.*?>(.*?)</h3>', block, re.S)
            raw_title = re.sub('<[^>]+>', '', title_m.group(1)).strip() if title_m else ''
            
                                 
            if not raw_title or any(word in raw_title for word in black_list):
                continue

            link = re.search(r'href="([^"]+)"', block)
            if not link:
                continue
            path = link.group(1)
            
            if not path.startswith('/') or any(v['vod_id'] == path for v in videos):
                continue

            pic_m = re.search(r'poster="([^"]+)"', block)

            videos.append({
                'vod_id': path,
                'vod_name': raw_title,
                'vod_pic': pic_m.group(1).split('?')[0] if pic_m else '',
                'vod_remarks': ''
            })

        return videos
        
                               
        
                               
    def categoryContent(self, tid='/', pg=1, filter=False, extend=None):
        try:
            pg = int(pg or 1)
        except Exception:
            pg = 1
        tid = str(tid or '/')
        if tid in ('/', ''):
            url = self.host + '/' if pg == 1 else f'{self.host}/page-{pg}'
        else:
            url = f'{self.host}{tid}' if pg == 1 else f'{self.host}{tid}/page-{pg}'
        try:
            res = self.fetch(url, headers=self.headers, timeout=10)
            return {'list': self.parse_list(res.text), 'page': pg, 'pagecount': 9999, 'limit': 30, 'total': 99999}
        except Exception:
            return {'list': [], 'page': pg, 'pagecount': 1, 'limit': 0, 'total': 0}

                               
                       
                               
    def detailContent(self, ids=None):
        if not ids:
            return {'list': []}
        path = str(ids[0])
        url = path if path.startswith('http') else self.host + path
        try:
            html = self.fetch(url, headers=self.headers, timeout=10).text
        except Exception:
            return {'list': []}

        title_m = re.search(r'<title>(.*?)</title>', html)
        title = title_m.group(1).split('-')[0].strip() if title_m else 'Bad.news'

                                
        if path.startswith('/dm'):
            iframe = re.search(r'<iframe[^>]+src="([^"]+)"', html)
            play_url = iframe.group(1) if iframe else url
            if play_url.startswith('/'):
                play_url = self.host + play_url

            return {'list': [{
                'vod_id': play_url,
                'vod_name': title,
                'vod_play_from': 'DM-Web',
                'vod_play_url': f'播放${play_url}'
            }]}

                                
        m = re.search(r'<video[^>]+data-source="([^"]+)"', html)
        if m:
            return {'list': [{
                'vod_id': path,
                'vod_name': title,
                'vod_play_from': 'HTML',
                'vod_play_url': f'播放${m.group(1)}'
            }]}

        m2 = re.search(r'(https?://[^\s"\'<>]+\.(?:m3u8|mp4)[^\s"\'<>]*)', html)
        if m2:
            return {'list': [{'vod_id': path, 'vod_name': title, 'vod_pic': '', 'vod_play_from': 'HTML', 'vod_play_url': f'播放${m2.group(1)}'}]}
        return {'list': [{'vod_id': path, 'vod_name': title, 'vod_pic': '', 'vod_play_from': 'HTML', 'vod_play_url': f'播放${url}'}]}

    def isVideoFormat(self, url=''):
        return bool(re.search(r'\.(m3u8|mp4|flv|m4v)(?:$|[?#])', str(url or ''), re.I))

    def manualVideoCheck(self):
        return False

    def localProxy(self, param=None):
        return [404, 'text/plain', b'']

    def destroy(self):
        pass
                               
    def playerContent(self, flag='', id='', vipFlags=None):
        headers = {
            'User-Agent': self.headers['User-Agent'],
            'Referer': self.host + '/',
            'Origin': self.host,
            'Range': 'bytes=0-',
            'Accept-Encoding': 'gzip, deflate'
        }

                         
        if flag == 'DM-Web':
            return {
                'parse': 1,
                'sniff': 1,
                'url': id,
                'header': headers,
                'sniff_include': ['.mp4', '.m3u8'],
                'sniff_exclude': [
                    '.html', '.js', '.css',
                    '.jpg', '.png', '.gif',
                    'google', 'facebook',
                    'doubleclick', 'analytics',
                    'ads', 'tracker'
                ]
            }

                 
        direct = bool(re.search(r'\.(m3u8|mp4|flv|m4v)(?:$|[?#])', str(id or ''), re.I))
        return {'parse': 0 if direct else 1, 'url': id, 'header': headers}

                               
        
                               
    def searchContent(self, key='', quick=False, pg='1'):
        url = f'{self.host}/search/q-{quote(str(key))}'
        try:
            res = self.fetch(url, headers=self.headers, timeout=10)
            return {'list': self.parse_list(res.text), 'page': pg}
        except Exception:
            return {'list': [], 'page': pg}
