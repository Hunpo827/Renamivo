"""条件判断预览截图（中英文）。"""
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from PySide6.QtCore import QSettings
from PySide6.QtWidgets import QApplication

from renamer import i18n
from renamer.core.rules import Rule
from renamer.ui.main_window import MainWindow
from renamer.ui.theme import QSS

DEMO = os.path.join(ROOT, "demo")
OUT = os.path.join(ROOT, "dev")

app = QApplication(sys.argv)
app.setStyle("Fusion")
app.setStyleSheet(QSS)


def pump(seconds):
    end = time.time() + seconds
    while time.time() < end:
        app.processEvents()
        time.sleep(0.02)


RULES = [
    Rule("add", params={"position": "prefix", "content": "{date}_"}),
    Rule("if", params={"mode": "contains", "scope": "full", "value": "副本"},
         children=[
             Rule("delete", params={"mode": "text", "text": " 副本", "trim_after": True}),
             Rule("convert", params={"scope": "stem", "trim": True}),
         ]),
    Rule("replace", params={"find": "产品", "repl": "商品"}),
]

for lang in ("zh", "en"):
    i18n.set_language(lang)
    QSettings("Renamivo", "Renamivo").clear()
    win = MainWindow()
    win.resize(1400, 960)
    win.show()
    pump(0.3)
    win.dir_panel.select_path(DEMO)
    win.open_dir(DEMO)
    win.rule_panel.set_rules(RULES)
    win.vsplit.setSizes([620, 260])
    win._recalc()
    pump(1.0)
    path = os.path.join(OUT, f"cond-{lang}.png")
    win.grab().save(path)
    print(lang, path, win.model.counts())
    win.close()
    win.deleteLater()
    pump(0.2)
