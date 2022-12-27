from google.cloud import translate_v2 as translate
import html
from typing import Dict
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
        # 왜 이렇게 했나요? 왜냐면 자동 인식을 하는 경우 유저의 입력 != 대상 언어이기 때문에
        # dict key 받느니 그냥 하나 더 만들어두고 이모지랑 같이 내보내는게 좋을 듯 해서 (귀찮아서)
        self.translate_client = translate.Client()

    def translate(self, text: str, source: str, target: str) -> Dict[str, str]:
        """
        Google Cloud Translation API를 이용해 번역합니다.
        번역 실패한 경우 translatedText에 에러가 들어감.
        :param text: 번역할 문장
        :param source: 번역할 원문의 언어
        :param target: 번역할 대상 언어
        :return: Dict[translatedText: str, input: str]
        """
        try:
            temp = self.translate_client.translate(text, source_language=source, target_language=target)
            # 결과가 가끔 decode되지 않던 것은 html 형식이어서 그랬음.
            return {"translatedText": html.unescape(temp["translatedText"]), "input": html.unescape(temp["input"])}
        except Exception as e:
            return {"translatedText": f"```번역 실패\n{type(e).__name__} - {e}```", 'input': text}

    def detect(self, text: str) -> Dict:
        """
        입력된 문장의 언어를 반환
        :param text: 언어를 확인할 문장
        :return: Dict[language: str, confidence: float, isReliable: bool, input: str]
        """
        return self.translate_client.detect_language(text)

tr = Translator()

print(tr.translate("아 진짜 짜증나네", "ko", "en"))
