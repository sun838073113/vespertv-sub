# coding=utf-8
# !/usr/bin/python
import re
import sys
from pyquery import PyQuery as pq
from requests import Session
import urllib3

# 禁用 SSL 警告
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

sys.path.append('..')
from base.spider import Spider

class Spider(Spider):
    
    def init(self, extend=""):
        self.host = "https://www.px8x.vip" 
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8',
            'Referer': f'{self.host}/',
        }
        self.session = Session()
        self.session.headers.update(self.headers)

    def getName(self):
        return "Px8x"

    def isVideoFormat(self, url):
        return url.lower().endswith('.m3u8') or url.lower().endswith('.mp4')

    def manualVideoCheck(self):
        pass

    def destroy(self):
        pass

    def homeContent(self, filter):
        result = {}
        classes = []
        filters = {}

        cate_config = {
            "国产影片": {
                "id": "1",
                "subs": [{"n": "全部", "v": "1"}, {"n": "传媒出品", "v": "9"}, {"n": "国产自拍", "v": "10"}, {"n": "主播诱惑", "v": "11"}, {"n": "探花约炮", "v": "12"}, {"n": "偷窥自拍", "v": "13"}, {"n": "网曝热门", "v": "14"}]
            },
            "精品日韩": {
                "id": "2",
                "subs": [{"n": "全部", "v": "2"}, {"n": "日韩无码", "v": "18"}, {"n": "中文字幕", "v": "19"}, {"n": "女优明星", "v": "20"}, {"n": "强奸乱伦", "v": "21"}, {"n": "女女同性", "v": "24"}]
            },
            "欧美影片": {
                "id": "3",
                "subs": [{"n": "全部", "v": "3"}, {"n": "欧美精品", "v": "25"}]
            },
            "成人动漫": {
                "id": "4",
                "subs": [{"n": "全部", "v": "4"}, {"n": "动漫剧情", "v": "26"}]
            },
            "精品综合": {
                "id": "5",
                "subs": [{"n": "全部", "v": "5"}, {"n": "三级伦理", "v": "28"}, {"n": "重口激情", "v": "29"}, {"n": "换脸明星", "v": "30"}, {"n": "SM调教", "v": "31"}, {"n": "AV解说", "v": "32"}, {"n": "VR视角", "v": "33"}]
            }
        }

        for name, conf in cate_config.items():
            classes.append({'type_name': name, 'type_id': conf['id']})
            filters[conf['id']] = [{'key': 'sub_id', 'name': '类型', 'value': conf['subs']}]

        result['class'] = classes
        result['filters'] = filters
        return result

    def homeVideoContent(self):
        data = self.getpq('/')
        return {'list': self.getlist(data(".thumbnail.group"))}

    def categoryContent(self, tid, pg, filter, extend):
        result = {}
        target_id = extend.get('sub_id', tid)
        url = f'/index.php/vod/type/id/{target_id}/page/{pg}.html'
        data = self.getpq(url)
        
        result['list'] = self.getlist(data(".thumbnail.group"))
        result['page'] = int(pg)
        result['pagecount'] = 9999
        result['limit'] = 20
        result['total'] = 999999
        return result

    def detailContent(self, ids):
        # 1. 链接处理
        url = ids[0] if ids[0].startswith('http') else f'/index.php/vod/play/id/{ids[0]}/sid/1/nid/1.html'
        data = self.getpq(url)
        
        # 2. 基础信息
        title = data('h1.text-base').text()
        desc = data('.mb-1.text-secondary.break-all').text().replace('简介：', '')
        
        # 3. 提取播放链接 - 简单粗暴法
        # 直接把 HTML 当作纯文本，正则匹配 "url":"http..." 这样的结构
        html = data.html() if data.html() else ""
        play_url = ""
        
        # 匹配 JS 变量中的 "url":"https:\/\/..." (处理转义符)
        # 不管它在哪个变量里，只要是这个格式的，大概率就是播放地址
        match = re.search(r'"url"\s*:\s*"(http[^"]+)"', html)
        if match:
            # 将 https:\/\/ 替换回 https://
            play_url = match.group(1).replace('\\/', '/')
        
        # 如果上面没找到，再匹配 iframe 里的 url=http...
        if not play_url:
            match_iframe = re.search(r'url=(http[^"\'&]+)', html)
            if match_iframe:
                play_url = match_iframe.group(1)
        
        # 4. 返回
        vod = {
            'vod_id': ids[0],
            'vod_name': title,
            'vod_pic': '',
            'vod_type': '',
            'vod_year': '',
            'vod_area': '',
            'vod_remarks': '',
            'vod_actor': '',
            'vod_director': '',
            'vod_content': desc,
            'vod_play_from': 'Px8x',
            # 如果没找到地址，play_url 为空，列表就不会显示播放按钮
            'vod_play_url': f'在线播放${play_url}' if play_url else ''
        }

        return {'list': [vod]}

    def searchContent(self, key, quick, pg="1"):
        url = f'/index.php/vod/search/page/{pg}/wd/{key}.html'
        data = self.getpq(url)
        return {'list': self.getlist(data(".thumbnail.group")), 'page': pg}

    def playerContent(self, flag, id, vipFlags):
        return {
            'parse': 0,
            'url': id,
            'header': {
                'User-Agent': self.headers['User-Agent'],
                'Referer': self.host
            }
        }

    def getlist(self, data):
        vlist = []
        for i in data.items():
            href = i('a').attr('href')
            vod_id = ""
            if href:
                # 提取数字ID
                id_match = re.search(r'id/(\d+)', href)
                if id_match:
                    vod_id = id_match.group(1)
            
            img = i('img.lozad').attr('data-src') or i('img.lozad').attr('src')
            if img and img.startswith('/'):
                img = self.host + img
                
            title = i('.text-secondary').text()
            
            if vod_id and title:
                vlist.append({
                    'vod_id': vod_id,
                    'vod_name': title,
                    'vod_pic': img,
                    'vod_remarks': '',
                    'style': {'ratio': 1.77, 'type': 'rect'}
                })
        return vlist

    def getpq(self, path=''):
        url = path if path.startswith('http') else f'{self.host}{path}'
        try:
            response = self.session.get(url, verify=False, timeout=10)
            if response.status_code == 200:
                response.encoding = 'utf-8'
                return pq(response.text)
            else:
                return pq("")
        except Exception as e:
            return pq("")
