import os, sys, json
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from PySide6.QtWidgets import QApplication
from renamer import i18n
from renamer.core.rules import Rule
from renamer.core.config import PRESET_DIR
from renamer.ui.theme import QSS
from renamer.ui.rule_widgets import RulePanel

app = QApplication(sys.argv); app.setStyle("Fusion"); app.setStyleSheet(QSS)
i18n.set_language("zh")
p = RulePanel(); app.processEvents()

menu = p._build_add_menu(lambda t: None, lambda x: None)
print("菜单项:", [a.text() for a in menu.actions() if a.text()])
sub = [a.menu() for a in menu.actions() if a.menu()]
print("子菜单:", [s.title() for s in sub], [ [x.text() for x in s.actions()] for s in sub])

# 造一个规则组文件，里面含一条条件块
d = PRESET_DIR(); d.mkdir(parents=True, exist_ok=True)
path = d / "_测试组.json"
json.dump([
    {"type":"add","enabled":True,"params":{"position":"prefix","content":"X_"}},
    {"type":"if","enabled":True,"params":{"mode":"contains","value":"a"},
     "children":[{"type":"delete","enabled":True,"params":{"mode":"text","text":"a"}}]},
], open(path,"w",encoding="utf-8"), ensure_ascii=False)

p.set_rules([Rule("if", params={"mode":"contains","value":"z"}, children=[])])
p._add_group_into(p.root[0].children, path)
def shape(nodes):
    return [(n.card.rule.type, shape(n.children) if n.is_cond else None) for n in nodes]
print("插入后:", shape(p.root))
print("渲染行数:", len(p.rows))
path.unlink()
