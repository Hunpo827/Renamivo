import os, sys, time
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from PySide6.QtCore import QSettings
from PySide6.QtWidgets import QApplication
from renamer import i18n
from renamer.core.rules import Rule
from renamer.ui.theme import QSS
from renamer.ui.main_window import MainWindow

app = QApplication(sys.argv); app.setStyle("Fusion"); app.setStyleSheet(QSS)
QSettings("Renamivo","Renamivo").clear()
i18n.set_language("zh")
win = MainWindow(); win.resize(1400, 880); win.show()
def pump(s):
    end = time.time()+s
    while time.time() < end:
        app.processEvents(); time.sleep(0.02)
pump(0.3)
win.dir_panel.select_path(os.path.join(ROOT,"demo"))
win.open_dir(os.path.join(ROOT,"demo"))
rules = [
    Rule("add", params={"position":"prefix","content":"IMG_"}),
    Rule("if", params={"mode":"contains","scope":"full","value":"副本"}, children=[
        Rule("delete", params={"mode":"text","text":" 副本"}),
        Rule("convert", params={"scope":"stem","trim":True}),
    ]),
    Rule("replace", params={"find":"产品","repl":"商品"}),
]
win.rule_panel.set_rules(rules)
win.vsplit.setSizes([700, 160])
win._recalc()
pump(1.0)
win.grab().save(os.path.join(ROOT,"dev","cond_ui.png"))
print("rows:", len(win.rule_panel.rows), "| root nodes:", len(win.rule_panel.root))
print("nested:", [ (n.card.rule.type, None if n.children is None else len(n.children)) for n in win.rule_panel.root])
print("back:", [ (r.type, len(r.children)) for r in win.rule_panel.rules()])
print("files changed:", win.model.counts())
