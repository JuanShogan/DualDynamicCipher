from pathlib import Path
from PySide6.QtCore import QLocale, QTranslator, QCoreApplication

LANGS = dict(zh_CN="简体中文", en_US="English", ja_JP="日本語", ko_KR="한국어",
             fr_FR="Français", de_DE="Deutsch", es_ES="Español", ru_RU="Русский")


def match(code):
    return next((x for x in LANGS if x[:2] == code[:2]), "en_US")


class Translator:
    def __init__(self, settings):
        self.settings = settings
        self.current = None
        self.switch(match(settings.value("locale", QLocale.system().name())), False)

    def switch(self, code, save=True):
        new = QTranslator()
        path = Path(__file__).parent / "translations" / ("ddc_" + code + ".qm")
        if not new.load(str(path)):
            raise RuntimeError(str(path))
        if self.current:
            QCoreApplication.removeTranslator(self.current)
        self.current = new
        QCoreApplication.installTranslator(new)
        self.code = code
        self.locale = QLocale(code)
        QLocale.setDefault(self.locale)
        if save:
            self.settings.setValue("locale", code)
            self.settings.sync()

    def text(self, key):
        return self.current.translate("DDC3", key) or key
