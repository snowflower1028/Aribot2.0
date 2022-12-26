from google.cloud import translate_v2 as translate
import os


class Translator:
    def __init__(self):
        path = os.path.dirname(os.path.abspath(os.path.dirname(__file__)))
        os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = f"{path}/data/aribot-300006-ed990e1cd100.json"
        self.languages = {"한국어": "ko",
                          "영어": "en",
                          "일본어": "ja",
                          "중국어 간체": "zh-CN",
                          "중국어 번체": "zh-TW",
                          "스페인어": "es",
                          "프랑스어": "fr",
                          "독일어": "de",
                          "러시아어": "ru",
                          "아랍어": "ar"
                          }
        self.emoji = {"ko": ["한국어", "🇰🇷"],
                      "en": ["영어", "🇬🇧"],
                      "ja": ["일본어", "🇯🇵"],
                      "zh-CN": ["중국어 간체", "🇨🇳"],
                      "zh-TW": ["중국어 번체", "🇨🇳"],
                      "es": ["스페인어", "🇪🇸"],
                      "fr": ["프랑스어", "🇫🇷"],
                      "de": ["독일어", "🇩🇪"],
                      "ru": ["러시아어", "🇷🇺"],
                      "ar": ["아랍어", "🇸🇦"]
                      }
        self.translate_client = translate.Client()

    def translate(self, text, source, target):
        try:
            return self.translate_client.translate(text, source_language=source, target_language=target)
        except Exception as e:
            return {"translatedText": f"```번역 실패\n{type(e).__name__} - {e}```", 'input': text}

    def detect(self, text):
        return self.translate_client.detect_language(text)
