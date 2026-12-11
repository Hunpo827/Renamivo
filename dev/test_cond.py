
import os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from PySide6.QtCore import QSettings
from PySide6.QtWidgets import QApplication, QMessageBox
from renamer import i18n
from renamer.core.rules import Rule, apply_rules, ApplyCtx, match_condition
from renamer.ui.theme import QSS
from renamer.ui.main_window import MainWindow
from renamer.ui.rule_widgets import RulePanel
from datetime import datetime

app = QApplication(sys.argv); app.setStyle("Fusion"); app.setStyleSheet(QSS)
QSettings("Renamivo","Renamivo").clear()
i18n.set_language("zh")

res = []
def check(label, cond, extra=""):
    res.append((label, bool(cond)))
    print(("PASS " if cond else "FAIL ") + label + ("  " + str(extra) if extra else ""))

p = RulePanel()
app.processEvents()

# 1. 新建条件块
p._append_root("if")
check("新建条件块 = 两张卡片", len(p.root) == 1 and p.root[0].is_cond, len(p.root))
check("渲染出 如果 + 结束 两行", len(p.rows) == 2, len(p.rows))

# 2. 往块里加规则
block = p.root[0]
p._add("add", block.children)
p._add("delete", block.children)
check("块里有两条", len(block.children) == 2, len(block.children))
check("渲染行数 = 4", len(p.rows) == 4, len(p.rows))

# 3. 顶层再加一条
p._append_root("replace")
check("顶层两条", len(p.root) == 2)
check("rules() 结构", [r.type for r in p.rules()] == ["if","replace"] and len(p.rules()[0].children) == 2,
      [(r.type, len(r.children)) for r in p.rules()])

# 4. 删除条件块 -> 里面的规则一起没
p._remove_node(block)
check("删块后只剩一条", [r.type for r in p.rules()] == ["replace"], [r.type for r in p.rules()])
check("渲染行数同步", len(p.rows) == 1, len(p.rows))

# 5. 拖拽：把普通规则拖进块里
p.set_rules([
    Rule("if", params={"mode":"contains","value":"副本"}, children=[Rule("add")]),
    Rule("convert"),
])
app.processEvents()
check("拖拽前", [(r.type, len(r.children)) for r in p.rules()] == [("if",1),("convert",0)])
# 模拟：把 convert 拖到 结束行 之前（即块内最后）
p.drag_node = p.root[1]
p._drag_rows = {i for i, r in enumerate(p.rows) if p._row_belongs(r, p.drag_node)}
vis = len(p._visible_rows())
p.reorder(vis - 1)      # 插到可见的最后一个位置＝结束行之前
p.drag_node = None
check("拖进块里", [(r.type, len(r.children)) for r in p.rules()] == [("if",2)] ,
      [(r.type, len(r.children)) for r in p.rules()])

# 6. 不允许把块拖进自己
p.set_rules([Rule("if", params={"mode":"contains","value":"x"}, children=[Rule("add")])])
app.processEvents()
before = [(r.type, len(r.children)) for r in p.rules()]
p.drag_node = p.root[0]
p._drag_rows = {i for i,r in enumerate(p.rows) if p._row_belongs(r, p.drag_node)}
p.reorder(1)            # 目标是块内部
p.drag_node = None
check("不能拖进自己", [(r.type, len(r.children)) for r in p.rules()] == before,
      [(r.type, len(r.children)) for r in p.rules()])

# 7. 嵌套
p.set_rules([Rule("if", params={"mode":"contains","value":"a"}, children=[
    Rule("if", params={"mode":"contains","value":"b"}, children=[Rule("add")])
])])
app.processEvents()
check("嵌套渲染 5 行", len(p.rows) == 5, len(p.rows))
check("嵌套结构", p.rules()[0].children[0].type == "if", p.rules()[0].children[0].type)

# 8. 存/取盘往返
d = p.rules()
d2 = [Rule.from_dict(x.to_dict()) for x in d]
check("序列化往返无损", d2[0].children[0].children[0].type == "add")

# 9. 条件真的生效
ctx = ApplyCtx(now=datetime(2024,1,1))
rules = [Rule("if", params={"mode":"contains","value":"副本"}, children=[
    Rule("delete", params={"mode":"text","text":" 副本"})])]
check("命中时改名", apply_rules(rules, "a 副本.txt", 0, ctx) == "a.txt")
check("不命中时不动", apply_rules(rules, "b.txt", 0, ctx) == "b.txt")

bad = [r for r in res if not r[1]]
print(f"\n{len(res)-len(bad)}/{len(res)} passed")
