# -*- coding: utf-8 -*-
# by @Gemini Final Fix: KTV Perfect Style & Logic
import json
import sys
import re
import base64
import requests
import urllib.parse
import urllib3

# 禁用 SSL 警告
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

sys.path.append('..')
from base.spider import Spider

class Spider(Spider):

    def init(self, extend=""):
        self.host = "https://music-dl.sayqz.com"
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Referer': self.host
        }

    def getName(self):
        return "聚合音乐"

    def isVideoFormat(self, url):
        return False

    def manualVideoCheck(self):
        return False

    def destroy(self):
        pass

    def _get_json(self, url):
        r = requests.get(url, headers=self.headers, verify=False, timeout=10)
        return r.json()

    # ================= LRC 转 SSA (样式切换 + 轮替循环) =================
    def lrc2ssa(self, lrc_str):
        if not lrc_str:
            return ""
        
        lines = []
        pattern = re.compile(r'\[(\d{2}):(\d{2})(\.\d+)\](.*)')
        
        for line in lrc_str.split('\n'):
            match = pattern.search(line)
            if match:
                m, s, ms, text = match.groups()
                start_time = int(m) * 60 + int(s) + float(ms)
                text = text.strip()
                if text: 
                    lines.append({'start': start_time, 'text': text})
        
        if not lines:
            return ""

        # 补全结束时间
        for i in range(len(lines)):
            if i < len(lines) - 1:
                lines[i]['end'] = lines[i+1]['start']
            else:
                lines[i]['end'] = lines[i]['start'] + 5.0
            
            if lines[i]['end'] - lines[i]['start'] < 0.1:
                lines[i]['end'] = lines[i]['start'] + 2.0

        # SSA 头部：定义 4 种样式
        # 颜色代码 (BGR): &H0000FFFF (纯黄), &H00FFFFFF (纯白)
        # T_Act / B_Act: 主色黄，次色白 (用于渐变)
        # T_Wai / B_Wai: 主色白 (用于等待)
        # 坐标: T(100, 900) 左上, B(1820, 1030) 右下
        ssa_header = """[Script Info]
ScriptType: v4.00+
Collisions: Normal
PlayResX: 1920
PlayResY: 1080
Timer: 100.0000

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: T_Act,Roboto,80,&H0000FFFF,&H00FFFFFF,&H00000000,&H64000000,-1,0,0,0,100,100,0,0,1,4,2,1,100,50,50,1
Style: T_Wai,Roboto,80,&H00FFFFFF,&H00FFFFFF,&H00000000,&H64000000,-1,0,0,0,100,100,0,0,1,4,2,1,100,50,50,1
Style: B_Act,Roboto,80,&H0000FFFF,&H00FFFFFF,&H00000000,&H64000000,-1,0,0,0,100,100,0,0,1,4,2,3,50,100,50,1
Style: B_Wai,Roboto,80,&H00FFFFFF,&H00FFFFFF,&H00000000,&H64000000,-1,0,0,0,100,100,0,0,1,4,2,3,50,100,50,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
        events = []
        
        def fmt_time(seconds):
            h = int(seconds // 3600)
            m = int((seconds % 3600) // 60)
            s = int(seconds % 60)
            cs = int((seconds * 100) % 100)
            return f"{h}:{m:02}:{s:02}.{cs:02}"

        # 绝对坐标字符串
        pos_L = r"{\pos(100,900)}"
        pos_R = r"{\pos(1820,1030)}"

        # 3. 轮替逻辑
        for i in range(len(lines)):
            line = lines[i]
            
            # 偶数行(0,2,4) -> Top轨道
            # 奇数行(1,3,5) -> Btm轨道
            is_top = (i % 2 == 0)
            
            # 1. 计算 "等待期" (White)
            # 等待期开始时间 = 同轨道上一句的结束时间
            # 如果是该轨道的第一句，则从0开始
            if i < 2:
                time_appear = 0
            else:
                time_appear = lines[i-2]['end']
            
            if time_appear < line['start']:
                # 样式选择：T_Wai 或 B_Wai
                style = "T_Wai" if is_top else "B_Wai"
                pos = pos_L if is_top else pos_R
                # 此时不需要 \kf，因为样式本身就是全白
                events.append(f"Dialogue: 0,{fmt_time(time_appear)},{fmt_time(line['start'])},{style},,0,0,0,,{pos}{line['text']}")

            # 2. 计算 "演唱期" (Yellow Gradient)
            dur = int((line['end'] - line['start']) * 100)
            # 样式选择：T_Act 或 B_Act
            style = "T_Act" if is_top else "B_Act"
            pos = pos_L if is_top else pos_R
            # 添加 \kf 特效，配合 T_Act 的黄主色/白次色，实现渐变
            events.append(f"Dialogue: 1,{fmt_time(line['start'])},{fmt_time(line['end'])},{style},,0,0,0,,{pos}{{\kf{dur}}}{line['text']}")

        return ssa_header + "\n".join(events)

    def homeContent(self, filter):
        return {
            'class': [
                {'type_name': '网易云音乐', 'type_id': 'netease'},
                {'type_name': 'QQ音乐', 'type_id': 'qq'},
                {'type_name': '酷我音乐', 'type_id': 'kuwo'}
            ],
            'filters': {}
        }

    def homeVideoContent(self):
        return {'list': []}

    def categoryContent(self, tid, pg, filter, extend):
        if pg != '1':
            return {'list': [], 'page': pg, 'pagecount': 1, 'limit': 30, 'total': 30}
        
        try:
            data = self._get_json(f"{self.host}/api/?source={tid}&type=toplists")
            vod_list = []
            if data.get('code') == 200:
                for item in data.get('data', {}).get('list', []):
                    name = item['name']
                    pic = item.get('pic', '')
                    vod_id = f"{tid}_{item['id']}@@{name}@@{pic}"
                    vod_list.append({
                        'vod_id': vod_id,
                        'vod_name': name,
                        'vod_pic': pic,
                        'vod_remarks': item.get('updateFrequency', '')
                    })
            return {'list': vod_list, 'page': 1, 'pagecount': 1, 'limit': len(vod_list), 'total': len(vod_list)}
        except:
            return {'list': [], 'page': 1, 'pagecount': 1, 'limit': 30, 'total': 30}

    def detailContent(self, ids):
        try:
            did = ids[0]
            if did == 'error':
                return {'list': []}
                
            vod_name = "音乐详情"
            vod_pic = ""
            
            parts = did.split('@@', 2) 
            real_did = parts[0]
            if len(parts) > 1:
                vod_name = parts[1]
            if len(parts) > 2:
                vod_pic = parts[2]
            
            if '_' not in real_did:
                return {'list': []}
                
            platform, real_id = real_did.split('_', 1)
            
            data = self._get_json(f"{self.host}/api/?source={platform}&id={real_id}&type=toplist")
            
            vod = {
                'vod_id': ids[0], 'vod_name': vod_name, 'vod_pic': vod_pic,
                'type_name': '音乐', 'vod_content': '', 'vod_play_from': '聚合音乐'
            }
            play_list = []
            
            d_obj = data.get('data')
            s_list = None
            if isinstance(d_obj, dict):
                s_list = d_obj.get('list')
            
            if data.get('code') == 200 and isinstance(s_list, list) and len(s_list) > 0:
                api_name = d_obj.get('name')
                if api_name:
                    vod['vod_name'] = api_name
                vod['vod_content'] = d_obj.get('desc', '')
                if s_list[0].get('pic'):
                    vod['vod_pic'] = s_list[0]['pic']
                
                for song in s_list:
                    name = f"{song.get('name')} - {song.get('artist')}".replace('$', ' ').replace('#', ' ')
                    sid = f"{platform}_{song['id']}@@{song.get('pic', '')}"
                    play_list.append(f"{name}${sid}")
            else:
                play_list.append(f"播放单曲${real_did}@@{vod_pic}")

            vod['vod_play_url'] = '#'.join(play_list)
            return {'list': [vod]}
        except:
            return {'list': []}

    def searchContent(self, key, quick, pg="1"):
        try:
            encoded_key = urllib.parse.quote(key)
            url = f"{self.host}/api/?type=aggregateSearch&keyword={encoded_key}&limit=10&page={pg}"
            data = self._get_json(url)
            vod_list = []
            
            if data.get('code') == 200:
                results = data.get('data', {}).get('results', [])
                if not results:
                     vod_list.append({
                        'vod_id': 'error', 'vod_name': '未搜索到结果', 'vod_pic': '', 'vod_remarks': '请检查关键词'
                    })
                for item in results:
                    p = item.get('platform', 'netease')
                    name = f"{item.get('name')} - {item.get('artist')}"
                    pic = item.get('pic', '')
                    vid = str(item.get('id'))
                    vod_id = f"{p}_{vid}@@{name}@@{pic}"
                    
                    vod_list.append({
                        'vod_id': vod_id,
                        'vod_name': name,
                        'vod_pic': pic,
                        'vod_remarks': f"{p} | {item.get('album', '')}"
                    })
            else:
                 vod_list.append({
                    'vod_id': 'error', 'vod_name': f"API错误: {data.get('message')}", 'vod_pic': '', 'vod_remarks': '接口异常'
                })
            return {'list': vod_list, 'page': pg}
        except Exception as e:
            return {'list': [{'vod_id': 'error', 'vod_name': f"搜索报错: {str(e)}", 'vod_pic': '', 'vod_remarks': '可能是网络或SSL问题'}], 'page': pg}

    def playerContent(self, flag, id, vipFlags):
        if id == 'error':
            return {}
            
        result = {
            "parse": 0, "jx": 0, "url": "", 
            "pic": "", "cover": "", "lrc": "", 
            "subt": "", "subs": [], "header": self.headers
        }
        passed_pic = ""
        
        if '@@' in id:
            parts = id.split('@@')
            id = parts[0]
            if len(parts) > 1:
                passed_pic = parts[-1]
            result['pic'] = passed_pic
            result['cover'] = passed_pic
            
        if '_' not in id:
            return result
            
        platform, real_id = id.split('_', 1)

        lrc_text = ""
        try:
            r = requests.get(f"{self.host}/api/?source={platform}&id={real_id}&type=lrc", headers=self.headers, verify=False, timeout=5)
            if r.text and '[' in r.text:
                lrc_text = r.text
        except:
            pass

        if lrc_text:
            result['lrc'] = lrc_text
            result['subt'] = lrc_text
            ssa_text = self.lrc2ssa(lrc_text)
            if ssa_text:
                ssa_base64 = base64.b64encode(ssa_text.encode('utf-8')).decode('utf-8')
                ssa_url = f"data:text/x-ssa;base64,{ssa_base64}"
                result['subs'] = [
                    {"name": "KTV渐变", "url": ssa_url, "format": "text/x-ssa", "selected": True},
                    {"name": "滚动歌词", "data": lrc_text, "format": "application/lrc"}
                ]
        
        if not passed_pic:
            try:
                info = self._get_json(f"{self.host}/api/?source={platform}&id={real_id}&type=info")
                p = info.get('data', {}).get('pic', '')
                if p:
                    result['pic'] = p
                    result['cover'] = p
            except:
                pass

        qualities = [('Hi-Res', 'flac24bit'), ('无损', 'flac'), ('超清', '320k'), ('标准', '128k')]
        url_list = []
        base_api = f"{self.host}/api/?source={platform}&id={real_id}&type=url&br="
        
        for name, code in qualities:
            url_list.extend([name, base_api + code])
        
        result['url'] = url_list
        return result

    def localProxy(self, param):
        pass
