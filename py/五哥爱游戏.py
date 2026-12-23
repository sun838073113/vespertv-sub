# coding=utf-8
import sys
import threading
import requests
from base.spider import Spider

class Spider(Spider):
    
    def getName(self):
        return "五哥游戏"
    
    def init(self, extend=""):
        pass

    def isVideoFormat(self, url): return False
    def manualVideoCheck(self): return False
    def homeVideoContent(self): return {'list': []}
    def searchContent(self, key, quick): return {'list': []}
    def playerContent(self, flag, id, vipFlags): return {}

    def homeContent(self, filter):
        result = [{"type_name": "游戏", "type_id": "x_home"}]
        return {'class': result}

    def categoryContent(self, tid, pg, filter, extend):
        style = {"type": "rect", "ratio": 1.33}
        videos = [
            {
                "vod_id": "webview###https://cdn-xyx-fire.raink.com.cn/9046/ljtf/web-mobile/index.html",
                "vod_name": "上面三个#后面放网站",
                "vod_pic": "https://cdn-xyx-fire.raink.com.cn/9046/ljtf/web-mobile/assets/main/native/1e/1e86039a2.png",
                "vod_remarks": "五哥牛逼",
                "style": style
            }
        ]
        return {'list': videos, 'page': 1, 'pagecount': 1, 'limit': 1, 'total': 1}

    def detailContent(self, ids):
        tid = ids[0]
        if tid.startswith("webview###"):
            url = tid.split("###")[1]
            threading.Thread(target=self._show_fullscreen_webview, args=(url,)).start()
            return {'list': [{'vod_id': 'ignore', 'vod_name': '正在加载 x...', 'vod_pic': ''}]}
        return {'list': []}

    def _show_fullscreen_webview(self, target_url):
        def launch_ui():
            try:
                from java import jclass, dynamic_proxy
                from java.lang import Runnable

                JClass = jclass("java.lang.Class")
                AT = JClass.forName("android.app.ActivityThread")
                currentAT = AT.getMethod("currentActivityThread").invoke(None)
                mActivities = AT.getDeclaredField("mActivities")
                mActivities.setAccessible(True)
                values = mActivities.get(currentAT).values()
                
                try: records = values.toArray()
                except: records = values.getClass().getMethod("toArray").invoke(values)
                
                act = None
                for record in records:
                    try:
                        recordClass = record.getClass()
                        pausedField = recordClass.getDeclaredField("paused")
                        pausedField.setAccessible(True)
                        if not pausedField.getBoolean(record):
                            activityField = recordClass.getDeclaredField("activity")
                            activityField.setAccessible(True)
                            act = activityField.get(record)
                            break
                    except: continue
                
                if not act: return

                class UiRunner(dynamic_proxy(Runnable)):
                    def __init__(self, func): super().__init__(); self.func = func
                    def run(self):
                        try: self.func()
                        except: pass

                def build_dialog():
                    try:
                        Dialog = jclass("android.app.Dialog")
                        WebView = jclass("android.webkit.WebView")
                        WebViewClient = jclass("android.webkit.WebViewClient") 
                        ColorDrawable = jclass("android.graphics.drawable.ColorDrawable")
                        Color = jclass("android.graphics.Color")
                        
                        dialog = Dialog(act)
                        dialog.requestWindowFeature(1) 
                        window = dialog.getWindow()
                        window.setBackgroundDrawable(ColorDrawable(Color.WHITE))
                        window.getDecorView().setPadding(0, 0, 0, 0)
                        window.setLayout(-1, -1)
                        window.setFlags(1024, 1024) 

                        webview = WebView(act)
                        settings = webview.getSettings()
                        
                        settings.setJavaScriptEnabled(True)
                        settings.setDomStorageEnabled(True)
                        settings.setDatabaseEnabled(True)
                        settings.setUseWideViewPort(True)
                        settings.setLoadWithOverviewMode(True)
                        settings.setBuiltInZoomControls(True)
                        settings.setDisplayZoomControls(False)
                        
                        settings.setUserAgentString("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36")

                        webview.setWebViewClient(WebViewClient())
                        webview.loadUrl(target_url)

                        dialog.setContentView(webview)
                        dialog.show()

                    except Exception as e:
                        print(f"UI Error: {e}")

                act.runOnUiThread(UiRunner(build_dialog))

            except Exception as e:
                print(f"Reflect Error: {e}")

        threading.Thread(target=launch_ui).start()