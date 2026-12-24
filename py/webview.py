# coding=utf-8
import json
from base.spider import Spider as BaseSpider
import os

class Spider(BaseSpider):

    def getName(self):
        return "py动作测试"

    def init(self, extend=""):
        self.port = 9980

    def homeContent(self, filter):
        return {
            'class': [
                {'type_id': 'action', 'type_name': '动作'},
            ]
        }

    def homeVideoContent(self):
        return {'list': []}

    def categoryContent(self, tid, pg, filter, extend):
        if int(pg) > 1:
            return {'list': [], 'page': pg}
        return {'list': self._action_list(), 'page': pg}

    def detailContent(self, ids):
        try:
            cfg = json.loads(ids[0]) if ids else {}
        except Exception:
            cfg = {}
        url = cfg.get('url', '') if isinstance(cfg, dict) else ''
        if not url:
            return {'list': []}
        return {'list': [{'vod_id': ids[0], 'vod_name': cfg.get('title', 'webview'), 'vod_pic': '', 'vod_remarks': '', 'vod_play_from': 'webview', 'vod_play_url': '打开$' + url}]}

    def searchContent(self, key, quick, pg="1"):
        return {'list': []}

    def playerContent(self, flag, id, vipFlags):
        return {'parse': 0, 'url': id}

    def action(self, action_str):
        try:
            obj = json.loads(action_str)
            act = obj.get('action', action_str)
            value = obj.get('value', '')
        except (json.JSONDecodeError, TypeError):
            act = action_str
            value = ''

        if act == '单项输入':
            if isinstance(value, dict) and "text" in value:
                url = value["text"]
                if not url.startswith(('http://', 'https://')):
                    url = 'https://' + url
                return self._handle_webview(url)
            
        return f'py动作: {act}\n数据: {json.dumps(value, ensure_ascii=False) if value else "无"}'

    def _handle_webview(self, value):
        return {'action': {'actionId': 'OPEN_URL', 'type': 'browser', 'title': 'browser',
                           'height': -50, 'textZoom': 100, 'url': value}}

    def _action_list(self):
        return [
            self._vod('访问网址', {'actionId': '单项输入', 'id': 'text', 'type': 'input',
                                 'title': '网址输入', 'tip': '请输入网址', 'value': '',
                                 'msg': '请输入网址'}),
            self._vod('youtube', {'actionId': 'OPEN_URL', 'type': 'browser', 'title': 'browser',
                                  'height': -260, 'textZoom': 70, 'url': 'https://m.youtube.com'}),
            self._vod('ebo seks', {'actionId': 'OPEN_URL', 'type': 'browser', 'title': 'browser',
                                  'height': -260, 'textZoom': 70, 'url': 'https://eboseks.one/cat/18-let/'}),
          self._vod('老色胚', {'actionId': 'OPEN_URL', 'type': 'browser', 'title': 'browser',
                                  'height': -260, 'textZoom': 70, 'url': 'https://www.laidhub.com//shorties/ph61311f5650048'}),
                                  self._vod('Anysex', {'actionId': 'OPEN_URL', 'type': 'browser', 'title': 'browser',
                                  'height': -260, 'textZoom': 70, 'url': 'https://theporndude.com/zh/shorties/ph61311f5650048'}),
                                   self._vod('Xvdes', {'actionId': 'OPEN_URL', 'type': 'browser', 'title': 'browser',
                                  'height': -260, 'textZoom': 70, 'url': 'https://www.xvideos.com/shorties/ph61311f5650048'}),
                                  self._vod('XNXX', {'actionId': 'OPEN_URL', 'type': 'browser', 'title': 'browser',
                                  'height': -260, 'textZoom': 70, 'url': 'https://m.drtuber.com/##1/shorties/ph61311f5650048'}),
                                   self._vod('pornhub', {'actionId': 'OPEN_URL', 'type': 'browser', 'title': 'browser',
                                  'height': -260, 'textZoom': 70, 'url': 'https://cn.pornhub.com/shorties/ph61311f5650048'}),
            self._vod('随机视频', {'actionId': 'OPEN_URL', 'type': 'browser', 'title': 'browser', "style": "fullscreen", 
                                  'height': -260, 'textZoom': 70, 'url': f'http://localhost:{self.port}/妹子.html'}),
            self._vod('nostr-emby', {'actionId': 'OPEN_URL', 'type': 'browser', 'title': 'browser', "style": "fullscreen", 
                                  'height': -260, 'textZoom': 70, 'url': f'http://localhost:{self.port}/nostr-emby.html'}),
                                  self._vod('音乐搜索', {'actionId': 'OPEN_URL', 'type': 'browser', 'title': 'browser', "style": "fullscreen", 
                                  'height': -260, 'textZoom': 70, 'url': f'http://localhost:{self.port}/裤佬音乐.html'}),
        ]

    @staticmethod
    def _vod(name, config):
        return {
            'vod_id': json.dumps(config, ensure_ascii=False),
            'vod_name': name,
            'vod_tag': 'action'
        }

    def destroy(self):
        pass

    def isVideoFormat(self, url):
        pass

    def manualVideoCheck(self):
        pass

    def localProxy(self, param):
        pass
