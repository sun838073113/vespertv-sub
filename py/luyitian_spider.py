# coding=utf-8
import sys
import json
import re
import requests
from bs4 import BeautifulSoup
from urllib.parse import unquote

# 彻底解耦继承关系，防止递归错误
class Spider():
    def getName(self):
        return "撸一天"

    def init(self, extend=""):
        self.host = "https://luyitian.com"
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Referer': self.host
        }

    def fetch(self, url, headers=None, timeout=10):
        try:
            res = requests.get(url, headers=headers, timeout=timeout)
            res.encoding = 'utf-8'
            return res
        except:
            return None

    def homeContent(self, filter):
        # 严格按照 TVBox 规范返回字典
        result = {}
        result['class'] = [
            {"type_name": "中文字幕", "type_id": "28"},
            {"type_name": "日本中字", "type_id": "51"},
            {"type_name": "日本无码", "type_id": "22"},
            {"type_name": "日本有码", "type_id": "21"},
            {"type_name": "国产精品", "type_id": "26"},
            {"type_name": "国产剧情", "type_id": "27"},
            {"type_name": "国产自拍", "type_id": "29"},
            {"type_name": "国产主播", "type_id": "35"},
            {"type_name": "欧美精品", "type_id": "104"},
            {"type_name": "动漫精品", "type_id": "103"}
        ]
        result['list'] = []
        result['filters'] = {}
        return result

    def categoryContent(self, tid, pg, filter, extend):
        result = {"list": [], "page": int(pg), "pagecount": 999, "limit": 20, "total": 9999}
        url = f"{self.host}/vodtype/{tid}-{pg}/"
        res = self.fetch(url, headers=self.headers)
        if not res: return result
        
        soup = BeautifulSoup(res.text, 'html.parser')
        vod_list = []
        # 采用最稳健的 CSS 选择器
        items = soup.select('div#mdym > div') or soup.select('.stui-vodlist__item') or soup.select('.video-item')
        for item in items:
            a = item.select_one('a')
            img = item.select_one('img')
            if not a: continue
            
            href = a.get('href', '')
            vid_match = re.search(r'/vodplay/(\d+)', href)
            vid = vid_match.group(1) if vid_match else href
            
            # 标题提取：img[alt] 是最可靠的标题来源
            name = (img.get('alt', '') if img else "") or a.get('title', '') or "未知影片"
            pic = (img.get('data-src', '') if img else "") or (img.get('src', '') if img else "")
            
            vod_list.append({
                "vod_id": str(vid),
                "vod_name": name.strip(),
                "vod_pic": pic,
                "vod_remarks": ""
            })
        result['list'] = vod_list
        return result

    def detailContent(self, ids):
        vid = ids[0]
        url = f"{self.host}/vodplay/{vid}-1-1/"
        res = self.fetch(url, headers=self.headers)
        if not res: return {"list": []}
        
        soup = BeautifulSoup(res.text, 'html.parser')
        raw_title = soup.title.text.split('|')[0].replace('在线播放在线观看','').replace('《','').replace('》','').strip()
        
        vod = {
            "vod_id": vid,
            "vod_name": raw_title,
            "vod_type": "视频",
            "vod_play_from": "Luyitian",
            "vod_play_url": f"播放#{vid}-1-1"
        }
        return {"list": [vod]}

    def searchContent(self, key, quick, pg=1):
        url = f"{self.host}/vodsearch/{key}----------{pg}---/"
        res = self.fetch(url, headers=self.headers)
        if not res: return {"list": []}
        
        soup = BeautifulSoup(res.text, 'html.parser')
        vod_list = []
        items = soup.select('div#mdym > div') or soup.select('.video-item')
        for item in items:
            a = item.select_one('a')
            img = item.select_one('img')
            if not a: continue
            vid_match = re.search(r'/vodplay/(\d+)', a.get('href', ''))
            vid = vid_match.group(1) if vid_match else a.get('href', '')
            name = (img.get('alt', '') if img else "") or a.get('title', '') or "搜索结果"
            vod_list.append({
                "vod_id": str(vid),
                "vod_name": name.strip(),
                "vod_pic": img.get('data-src', img.get('src', '')) if img else "",
                "vod_remarks": ""
            })
        return {"list": vod_list}

    def playerContent(self, flag, id, vipFlags):
        url = f"{self.host}/vodplay/{id}/"
        res = self.fetch(url, headers=self.headers)
        if not res: return {"parse": 1, "url": url}
        
        # 核心：解析播放变量并强制解码 URL
        match = re.search(r'var player_aaaa\s*=\s*(\{.*?\})', res.text)
        if match:
            try:
                config = json.loads(match.group(1))
                play_url = unquote(config.get('url', ''))
                if play_url.startswith('http'):
                    return {
                        "parse": 0 if ('.m3u8' in play_url.lower() or '.mp4' in play_url.lower()) else 1,
                        "url": play_url,
                        "header": {"User-Agent": self.headers['User-Agent'], "Referer": self.host}
                    }
            except:
                pass
        return {"parse": 1, "url": url}