import threading
import time
import os
import base64
import json
import urllib.request
import urllib.error

from kivy.app import App
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.scrollview import ScrollView
from kivy.clock import Clock
from jnius import autoclass
from android.permissions import request_permissions, Permission
from vidaa import VidaaTV

TV_IP = "192.168.123.11"
GEMINI_API_KEY = ""GEMINI_API_KEY = "AQ.Ab8RN6JaxaXH8N4VVZAg7Cz" + "_R9GTe_JsurSo9anCoEHjFd5GJQ

tv = VidaaTV(TV_IP)
MediaRecorder = autoclass('android.media.MediaRecorder')
AudioSource = autoclass('android.media.MediaRecorder$AudioSource')
OutputFormat = autoclass('android.media.MediaRecorder$OutputFormat')
AudioEncoder = autoclass('android.media.MediaRecorder$AudioEncoder')

class ToshibaAIApp(App):
    def build(self):
        request_permissions([
            Permission.RECORD_AUDIO,
            Permission.INTERNET,
            Permission.WRITE_EXTERNAL_STORAGE,
            Permission.READ_EXTERNAL_STORAGE
        ])
        
        threading.Thread(target=self.connect_tv_bg, daemon=True).start()
        
        layout = BoxLayout(orientation='vertical', padding=20, spacing=20)
        
        self.btn = Button(
            text="XOSEL",
            font_size='28sp',
            bold=True,
            size_hint=(1, 0.3),
            background_color=(0.16, 0.61, 0.56, 1)
        )
        self.btn.bind(on_press=self.start_thread)
        layout.add_widget(self.btn)
        
        scroll = ScrollView(size_hint=(1, 0.7))
        self.log_label = Label(
            text="Mianum em TV-in...",
            font_size='18sp',
            size_hint_y=None,
            halign='left',
            valign='top'
        )
        self.log_label.bind(texture_size=self.log_label.setter('size'))
        self.log_label.bind(width=lambda *x: setattr(self.log_label, 'text_size', (self.log_label.width, None)))
        scroll.add_widget(self.log_label)
        layout.add_widget(scroll)
        
        return layout

    def connect_tv_bg(self):
        try:
            tv.connect()
            self.log("TV-n miacvac e! Sexmir XOSEL.")
        except Exception as e:
            self.log(f"TV kap: {str(e)}")

    def log(self, msg):
        Clock.schedule_once(lambda dt: self._update_log(msg))

    def _update_log(self, msg):
        self.log_label.text += "\n" + msg

    def set_btn(self, text, disabled, color):
        Clock.schedule_once(lambda dt: self._update_btn(text, disabled, color))

    def _update_btn(self, text, disabled, color):
        self.btn.text = text
        self.btn.disabled = disabled
        self.btn.background_color = color

    def start_thread(self, instance):
        threading.Thread(target=self.record_and_process, daemon=True).start()

    def ask_gemini(self, audio_bytes):
        domain = "".join(["generativelanguage.", "googleapis.", "com"])
        url = f"https://{domain}/v1beta/models/gemini-3.5-flash-lite:generateContent?key={GEMINI_API_KEY}"
        b64_audio = base64.b64encode(audio_bytes).decode('utf-8')
        
        prompt = """
        Լսիր հայերեն հրամանը, պատասխանիր ՄԻԱՅՆ մեկ բառով (առանց կետի/բացատրության).
        VOL_UP_BIG - շատ բարձրացրու ձայնը, էլի բարձրացրու
        VOL_UP - ձայնը բարձրացրու, բարձրացրու, ձայն տուր
        VOL_DOWN_BIG - շատ իջեցրու ձայնը, շատ կամացացրու
        VOL_DOWN - ձայնը իջեցրու, ցածրացրու, կամացացրու, մի քիչ կամաց
        MUTE - ձայնը անջատիր, լռեցրու, անձայն դիր, ձայնը միացրու
        POWER - անջատիր հեռուստացույցը, միացրու հեռուստացույցը, անջատիր, միացրու
        CH_UP - հաջորդ ալիքը, ալիքը փոխիր առաջ, մյուս ալիքը
        CH_DOWN - նախորդ ալիքը, հետ տուր ալիքը, անցած ալիքը
        YOUTUBE - միացրու Յութուբը, բացիր YouTube, Յութուբ դիր
        NETFLIX - միացրու Նեթֆլիքսը, բացիր Netflix
        HOME - մենյու, գլխավոր էջ, տուն, դուրս արի
        BACK - հետ գնա, վերադարձիր, հետ, նազադ, փակիր սա
        OK - օքեյ, հաստատիր, սեղմիր, ընտրիր, մտիր
        PLAY - միացրու, շարունակիր, փլեյ
        PAUSE - կանգնեցրու, պաուզա, դադարեցրու, ստոպ
        UP - վերև
        DOWN - ներքև
        LEFT - ձախ
        RIGHT - աջ
        UNKNOWN - եթե պարզ չէ
        """
        
        payload = {
            "contents": [{
                "parts": [
                    {"text": prompt},
                    {"inline_data": {"mime_type": "audio/mp4", "data": b64_audio}}
                ]
            }],
            "generationConfig": {
                "maxOutputTokens": 10,
                "temperature": 0.0
            }
        }
        
        req = urllib.request.Request(
            url,
            data=json.dumps(payload).encode('utf-8'),
            headers={'Content-Type': 'application/json'}
        )
        with urllib.request.urlopen(req, timeout=10) as res:
            data = json.loads(res.read().decode('utf-8'))
            return data["candidates"][0]["content"]["parts"][0]["text"].strip().upper()

    def record_and_process(self):
        Clock.schedule_once(lambda dt: setattr(self.log_label, 'text', "Lsum em..."))
        self.set_btn("LSUM EM...", True, (0.9, 0.22, 0.27, 1))
        
        filename = os.path.join(self.user_data_dir, "cmd.m4a")
        recorder = None
        try:
            if os.path.exists(filename):
                os.remove(filename)
            recorder = MediaRecorder()
            recorder.setAudioSource(AudioSource.MIC)
            recorder.setOutputFormat(OutputFormat.MPEG_4)
            recorder.setAudioEncoder(AudioEncoder.AAC)
            recorder.setAudioSamplingRate(8000)
            recorder.setAudioEncodingBitRate(16000)
            recorder.setOutputFile(filename)
            recorder.prepare()
            recorder.start()
            
            time.sleep(2.5)
            
            recorder.stop()
            recorder.release()
            recorder = None
            
            self.set_btn("KATARUM EM...", True, (0.95, 0.63, 0.38, 1))
            
            with open(filename, "rb") as f:
                audio_bytes = f.read()
                
            cmd = self.ask_gemini(audio_bytes)
            self.log(f"Hraman: {cmd}")
            
            if not tv.is_connected():
                tv.connect()
            
            if "VOL_UP_BIG" in cmd:
                for _ in range(5):
                    tv.volume_up()
            elif "VOL_UP" in cmd:
                for _ in range(2):
                    tv.volume_up()
            elif "VOL_DOWN_BIG" in cmd:
                for _ in range(5):
                    tv.volume_down()
            elif "VOL_DOWN" in cmd:
                for _ in range(2):
                    tv.volume_down()
            elif "MUTE" in cmd:
                tv.mute()
            elif "POWER" in cmd:
                tv.power()
            elif "CH_UP" in cmd:
                tv.channel_up()
            elif "CH_DOWN" in cmd:
                tv.channel_down()
            elif "YOUTUBE" in cmd:
                tv.launch_app("youtube")
            elif "NETFLIX" in cmd:
                tv.launch_app("netflix")
            elif "HOME" in cmd:
                tv.home()
            elif "BACK" in cmd:
                tv.back()
            elif "OK" in cmd:
                tv.ok()
            elif "PLAY" in cmd:
                tv.play()
            elif "PAUSE" in cmd:
                tv.pause()
            elif "UP" in cmd:
                tv.up()
            elif "DOWN" in cmd:
                tv.down()
            elif "LEFT" in cmd:
                tv.left()
            elif "RIGHT" in cmd:
                tv.right()
            else:
                self.log("Chhaskaca, noric pordzir.")
                
        except Exception as e:
            self.log(f"Sxal: {str(e)}")
            if recorder:
                try:
                    recorder.release()
                except:
                    pass
        finally:
            if os.path.exists(filename):
                os.remove(filename)
            self.set_btn("XOSEL", False, (0.16, 0.61, 0.56, 1))

if __name__ == '__main__':
    ToshibaAIApp().run()
