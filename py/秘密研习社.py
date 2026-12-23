# coding=utf-8
# !/usr/bin/python
import sys
import re
import urllib.parse
from base64 import b64decode, b64encode
from requests import Session, packages
from pyquery import PyQuery as pq

sys.path.append('..')
from base.spider import Spider

packages.urllib3.disable_warnings()

class Spider(Spider):
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
    }

    def init(self, extend=""):
        self.host = "https://mimi1222.top"
        self.session = Session()
        self.session.headers.update(self.headers)
        self.session.verify = False

    def getName(self):
        return "秘密研习社"

    def homeContent(self, filter):
        cateManual = {
            "精品推荐": "1", "主播秀色": "2", "日本有码": "3", "日本无码": "4",
            "中文字幕": "5", "童颜巨乳": "6", "性感人妻": "7", "强奸乱伦": "8",
            "欧美情色": "9", "三级伦理": "10", "卡通动漫": "11", "丝袜OL": "12",
            "自拍偷拍": "13", "日本片商": "14", "剧情介绍": "15", "网曝系列": "16",
            "同性恋": "17", "探花嫖娼": "18", "国产人妻": "19", "国产SM": "20",
            "国产丝袜": "21", "麻豆传媒": "22", "国产乱伦": "23", "明星换脸": "24",
            "主奴调教": "25", "凌辱快感": "26", "多人群交": "27", "角色剧情": "28",
            "港台辣妹": "29", "重口性癖": "30", "变性伪娘": "31", "VR视角": "32"
        }
        classes = [{'type_name': k, 'type_id': v} for k, v in cateManual.items()]
        return {'class': classes}

    def homeVideoContent(self):
        return {'list': self.getlist(self.getpq("/").find(".video"))}

    def categoryContent(self, tid, pg, filter, extend):
        path = f"/?m=video_list*{tid}*{pg}"
        vdata = self.getlist(self.getpq(path).find(".video"))
        return {'list': vdata, 'page': pg, 'pagecount': 999, 'limit': len(vdata), 'total': 9999}

    def detailContent(self, ids):
        detail_url = f"{self.host}{ids[0]}"
        play_url = ""
        vn = "视频播放"
        try:
            res1 = self.session.get(detail_url, timeout=10)
            res1.encoding = 'utf-8'
            res1_text = res1.text
            
            # 动态提取标题 [file:4]
            title_match = re.search(r'<title>(.*?)</title>', res1_text)
            if title_match:
                vn = title_match.group(1).split('-')[-1].strip()

            match_conter = re.search(r'href="([^"]+video_conter[^"]+)"', res1_text)
            if match_conter:
                conter_path = match_conter.group(1)
                res2 = self.session.get(f"{self.host}{conter_path}", timeout=10)
                res2.encoding = 'utf-8'
                play_html = res2.text
                m3u8_list = re.findall(r'(https?://[^\s"\'<>]+?\.m3u8)', play_html)
                if m3u8_list:
                    play_url = m3u8_list[0]
                else:
                    match_play = re.search(r'Play=(http[^&"\']+)', play_html)
                    if match_play:
                        play_url = match_play.group(1)
            
            if play_url:
                play_url = urllib.parse.unquote(play_url).split('&')[0]
        except Exception:
            pass
            
        vod = {
            'vod_id': ids[0],
            'vod_name': vn,
            'vod_remarks': '直连资源' if play_url else '解析失败',
            'vod_play_from': 'MimiCloud',
            'vod_play_url': f"点击播放${self.e64('0@@@@' + play_url)}" if play_url else ""
        }
        return {'list': [vod]}

    def playerContent(self, flag, id, vipFlags):
        try:
            url = self.d64(id).split('@@@@')[1]
            return {'parse': 0, 'url': url, 'header': {'User-Agent': self.headers['User-Agent']}}
        except:
            return {'parse': 0, 'url': ""}

    def searchContent(self, key, quick, pg="1"):
        path = f"/?search={key}&m=video_list*0*{pg}"
        return {'list': self.getlist(self.getpq(path).find(".video")), 'page': pg}

    def getlist(self, items):
        vlist = []
        for i in items.items():
            href = i('a.thumb').attr('href')
            if href:
                vlist.append({
                    'vod_id': href,
                    'vod_name': i('.video-titulo').text(),
                    'vod_pic': i('img').attr('data-src') or i('img').attr('src'),
                    'vod_remarks': '高清',
                    'style': {'ratio': 1.33, 'type': 'rect'}
                })
        return vlist

    def getpq(self, path=''):
        url = f"{self.host}{path}" if not path.startswith('http') else path
        try:
            res = self.session.get(url, timeout=10)
            res.encoding = 'utf-8'
            return pq(res.text)
        except:
            return pq("<html></html>")

    def e64(self, text):
        return b64encode(text.encode('utf-8')).decode('utf-8')

    def d64(self, encoded_text):
        try:
            return b64decode(encoded_text.encode('utf-8')).decode('utf-8')
        except:
            return ""