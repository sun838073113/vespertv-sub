import sys
import re
import urllib.parse
import requests
from lxml import etree
sys.path.append('..')
from base.spider import Spider

class Spider(Spider):
    def getName(self):
        return "两个BT"

    def init(self, extend=""):
        self.host = "https://www.bttwoo.com"
        self.headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36', 'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8', 'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8', 'Accept-Encoding': 'gzip, deflate', 'Referer': self.host + '/'}

    def isVideoFormat(self, url):
        return '.m3u8' in url or '.mp4' in url

    def manualVideoCheck(self):
        return False

    def localProxy(self, param):
        return None

    def _doc(self, url):
        try:
            r = requests.get(url, headers=self.headers, timeout=8)
            r.encoding = 'utf-8'
            return etree.HTML(r.text)
        except Exception:
            return None

    def _cards(self, doc):
        videos = []
        seen = set()
        if doc is None:
            return videos
        for card in doc.xpath('//div[contains(@class,"movie-card")]'):
            vid = card.get('data-vod-id') or ''
            if not vid or vid in seen:
                continue
            names = card.xpath('.//h3/text()') or card.xpath('.//img/@alt')
            pics = card.xpath('.//img/@data-src') or card.xpath('.//img/@src')
            name = names[0].strip() if names else ''
            if not name:
                continue
            pic = pics[0] if pics else ''
            if pic.startswith('//'):
                pic = 'https:' + pic
            elif pic.startswith('/'):
                pic = self.host + pic
            seen.add(vid)
            videos.append({'vod_id': vid, 'vod_name': name, 'vod_pic': pic, 'vod_remarks': ''})
        if videos:
            return videos
        for a in doc.xpath('//a[starts-with(@href,"/play/")]'):
            vid = a.get('href', '').split('/play/')[-1].split('/')[0].split('?')[0]
            if not vid or vid in seen:
                continue
            names = a.xpath('.//img/@alt') or a.xpath('.//h3/text()') or a.xpath('./text()')
            pics = a.xpath('.//img/@data-src') or a.xpath('.//img/@src')
            name = names[0].strip() if names else ''
            if not name or re.fullmatch(r'[0-9.]+', name):
                continue
            pic = pics[0] if pics else ''
            if pic.startswith('//'):
                pic = 'https:' + pic
            elif pic.startswith('/'):
                pic = self.host + pic
            seen.add(vid)
            videos.append({'vod_id': vid, 'vod_name': name, 'vod_pic': pic, 'vod_remarks': ''})
        return videos

    def homeContent(self, filter=False):
        classes = [{'type_id': 'movie', 'type_name': '电影'}, {'type_id': 'tv', 'type_name': '电视剧'}, {'type_id': 'anime', 'type_name': '动漫'}, {'type_id': 'playlists', 'type_name': '片单'}]
        return {'class': classes, 'list': self._cards(self._doc(self.host + '/'))}

    def homeVideoContent(self):
        return {'list': self._cards(self._doc(self.host + '/'))}

    def categoryContent(self, tid, pg=1, filter=False, extend=None):
        pn = max(int(pg), 1)
        url = f"{self.host}/{tid}" + (f"?page={pn}" if pn > 1 else "")
        return {'list': self._cards(self._doc(url)), 'page': pn, 'pagecount': 999, 'limit': 56, 'total': 99999}

    def searchContent(self, key, quick=False, pg="1"):
        url = f"{self.host}/search?q={urllib.parse.quote(key)}"
        return {'list': self._cards(self._doc(url))}

    def detailContent(self, ids):
        vid = str(ids[0]).split('/')[-1] if ids else ''
        doc = self._doc(f"{self.host}/play/{vid}")
        if doc is None:
            return {'list': []}
        names = doc.xpath('//h1//text()')
        name = names[0].strip() if names else vid
        pics = doc.xpath('//meta[@property="og:image"]/@content')
        pic = pics[0] if pics else ''
        descs = doc.xpath('//meta[@name="description"]/@content')
        lines = re.findall(r"lineName:\s*'([^']+)'", etree.tostring(doc, encoding='unicode'))
        episodes = {}
        for a in doc.xpath('//a[@data-line and @data-episode]'):
            line = a.get('data-line')
            ep = a.get('data-episode')
            episodes.setdefault(line, []).append(f"第{ep}集${vid}|{line}|{ep}")
        if not episodes:
            episodes = {'1': [f"播放${vid}|1|1"]}
        pf = []
        pu = []
        for idx, line in enumerate(sorted(episodes, key=lambda x: int(x))):
            pf.append(lines[idx] if idx < len(lines) else f"线路{line}")
            pu.append('#'.join(episodes[line]))
        vod = {'vod_id': vid, 'vod_name': name, 'vod_pic': pic, 'vod_remarks': '', 'vod_content': descs[0] if descs else '', 'vod_play_from': '$$$'.join(pf), 'vod_play_url': '$$$'.join(pu)}
        return {'list': [vod]}

    def playerContent(self, flag, id, vipFlags=None):
        vid = str(id).split('|')[0]
        return {'parse': 1, 'playUrl': '', 'url': f"{self.host}/play/{vid}", 'header': self.headers}
