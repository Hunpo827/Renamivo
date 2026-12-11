"""新功能回归：拖动排序 / 结果提示 / 语言切换 / 关于 / 更新入口。"""
import os, sys, shutil
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from PySide6.QtCore import QSettings, QTimer
from PySide6.QtWidgets import QApplication, QMessageBox

from renamer import i18n, meta
from renamer.app import Controller
from renamer.core.rules import Rule
from renamer.ui.theme import QSS
from renamer.ui.dialogs import AboutDialog, github_repo
from renamer.ui.main_window import MainWindow

captured = []
def fake_exec(self):
    captured.append(self.text())
    self._clicked = self.button(QMessageBox.Ok) or self.button(QMessageBox.Yes)
    return 0
QMessageBox.exec = fake_exec
QMessageBox.clickedButton = lambda self: getattr(self, "_clicked", None)
QMessageBox.question = staticmethod(lambda *a, **k: QMessageBox.Ok)
QMessageBox.information = staticmethod(lambda *a, **k: captured.append(a[2] if len(a) > 2 else ""))
QMessageBox.warning = staticmethod(lambda *a, **k: captured.append(a[2] if len(a) > 2 else ""))
QMessageBox.critical = staticmethod(lambda *a, **k: captured.append(a[2] if len(a) > 2 else ""))
QMessageBox.about = staticmethod(lambda *a, **k: None)

results = []
def check(label, cond, extra=""):
    results.append((label, bool(cond)))
    print(("PASS " if cond else "FAIL ") + label + ("  " + str(extra) if extra else ""))

app = QApplication(sys.argv)
app.setStyle("Fusion")
app.setStyleSheet(QSS)
QSettings('Renamivo', 'Renamivo').clear()

i18n.set_language("zh")
ctl = Controller(app)
ctl.launch()
win = ctl.win
app.processEvents()

src = os.path.join(ROOT, "demo3")
shutil.rmtree(src, ignore_errors=True)
os.makedirs(src)
for n in ("a1.txt", "a2.txt", "a3.txt"):
    open(os.path.join(src, n), "w").write("x")

win.open_dir(src)
app.processEvents()

# ---------- 1. 拖动排序
from renamer.ui.rule_widgets import RuleCard

def drag_to(panel, node, pos):
    """模拟一次拖拽：设置被拖节点，再按落点插入。"""
    panel.drag_node = node
    panel._drag_rows = {i for i, r in enumerate(panel.rows)
                        if panel._row_belongs(r, node)}
    panel.reorder(pos)
    panel.drag_node = None
    panel._drag_rows = set()

win.rule_panel.set_rules([Rule("add"), Rule("delete"), Rule("replace")])
app.processEvents()
panel = win.rule_panel
check("初始顺序", [r.type for r in panel.rules()] == ["add", "delete", "replace"])
drag_to(panel, panel.root[2], 0)          # 第三条拖到最前
check("拖到最前", [r.type for r in panel.rules()] == ["replace", "add", "delete"],
      [r.type for r in panel.rules()])
visual = [r.inner.rule.type for r in panel.rows if isinstance(r.inner, RuleCard)]
check("视觉顺序同步", visual == [r.type for r in panel.rules()], visual)
drag_to(panel, panel.root[0], 2)          # 再拖回末尾
check("拖到末尾", [r.type for r in panel.rules()] == ["add", "delete", "replace"],
      [r.type for r in panel.rules()])
drag_to(panel, panel.root[0], 99)
check("越界被夹到末尾", [r.type for r in panel.rules()][-1] == "add",
      [r.type for r in panel.rules()])

# ---------- 2. 失败路径 + 结果提示
win.rule_panel.set_rules([Rule("add", params={"position": "prefix", "content": "x_"})])
win._recalc(); app.processEvents()
check("预览已生成", win.model.counts()[2] == 3, win.model.counts())

handles = [open(os.path.join(src, n), "r") for n in ("a1.txt", "a2.txt", "a3.txt")]
captured.clear()
win.do_rename(); app.processEvents()
text = " ".join(captured)
check("失败会提示数量", ("成功" in text and "失败" in text), text[:120])
check("失败后已回滚", sorted(os.listdir(src)) == ["a1.txt", "a2.txt", "a3.txt"],
      sorted(os.listdir(src)))
for h in handles:
    h.close()

# ---------- 3. 成功路径 + 结果提示
captured.clear()
win._recalc(); win.do_rename(); app.processEvents()
text = " ".join(captured)
check("成功会提示数量", ("全部成功" in text) and ("3" in text), text[:120])
check("文件确实改了名", sorted(os.listdir(src)) == ["x_a1.txt", "x_a2.txt", "x_a3.txt"],
      sorted(os.listdir(src)))

# ---------- 4. 语言切换（重建窗口）
i18n.set_language("zh")
check("中文窗口标题", win.windowTitle() == "易名匣", win.windowTitle())
win.rule_panel.set_rules([Rule("convert")])
win.set_language("en")
app.processEvents()
win2 = ctl.win
check("切换后是新窗口", win2 is not win)
check("英文窗口标题", win2.windowTitle() == "Renamivo", win2.windowTitle())
check("规则被带过去", [r.type for r in win2.rule_panel.rules()] == ["convert"])
check("语言设置已保存",
      QSettings('Renamivo', 'Renamivo').value("language") == "en")
from PySide6.QtCore import Qt as _Qt
check("表头已英文", win2.model.headerData(1, _Qt.Horizontal) == "Name",
      win2.model.headerData(1, _Qt.Horizontal))

# ---------- 5. 语言回退规则
check("系统语言解析-中文", i18n.resolve_language("zh") == "zh")
check("系统语言解析-英文", i18n.resolve_language("en") == "en")
check("auto 有回退", i18n.resolve_language("auto") in ("zh", "en"))
i18n.set_language("hu")
check("未知语言回退英文", i18n.current_language() == "en")

# ---------- 6. 关于 / 更新入口
i18n.set_language("zh")
dlg = AboutDialog(win2)
check("关于窗口可构建", dlg is not None and dlg.windowTitle() == "关于", dlg.windowTitle())
import renamer.meta as _meta
from renamer.core.config import save_config
save_config({})
check("默认仓库来自 meta", github_repo() == _meta.GITHUB_REPO, github_repo())
check("默认仓库时按钮可用", dlg.btn_update.isEnabled() and dlg.btn_gh.isEnabled())
save_config({"github_repo": "someone/batch-renamer"})
check("config 可覆盖仓库", github_repo() == "someone/batch-renamer", github_repo())
dlg2 = AboutDialog(win2)
check("覆盖后按钮仍可用", dlg2.btn_update.isEnabled() and dlg2.btn_gh.isEnabled())
save_config({})
_old_repo = _meta.GITHUB_REPO
_meta.GITHUB_REPO = ""
dlg3 = AboutDialog(win2)
check("仓库为空时按钮禁用", not dlg3.btn_update.isEnabled() and not dlg3.btn_gh.isEnabled())
_meta.GITHUB_REPO = _old_repo
dlg.close(); dlg2.close(); dlg3.close()

# ---------- 7. 目录树内边距
wrap = win2.dir_panel.view.parentWidget()
m = wrap.layout().contentsMargins()
check("目录树有内边距", m.left() >= 4 and m.top() >= 4, (m.left(), m.top()))


# ---------- 8. 规则组保存 / 载入 / 删除
from PySide6.QtWidgets import QInputDialog
from renamer.core.config import PRESET_DIR, LAST_RULES_PATH, load_json
from pathlib import Path
QInputDialog.getText = staticmethod(lambda *a, **k: ("测试规则组", True))
win2.set_language("zh"); app.processEvents()
win3 = ctl.win
win3.rule_panel.set_rules([Rule("add", params={"content": "x"}), Rule("convert")])
win3.rule_panel._save_group()
gp = PRESET_DIR() / "测试规则组.json"
check("规则组已写入磁盘", gp.exists(), str(gp))
names = [f.stem for f in win3.rule_panel._preset_files()]
check("规则组列表里有它", "测试规则组" in names, names)
win3.rule_panel.clear_rules()
check("清空后没有规则", len(win3.rule_panel.rules()) == 0)
win3.rule_panel._load_preset(gp)
check("载入规则组恢复两条规则",
      [r.type for r in win3.rule_panel.rules()] == ["add", "convert"],
      [r.type for r in win3.rule_panel.rules()])
win3.rule_panel._delete_group(gp)
check("规则组已删除", not gp.exists())

# ---------- 9. 关窗口自动记住规则，下次开恢复
win3.rule_panel.set_rules([Rule("replace")])
win3.close()
saved = load_json(LAST_RULES_PATH(), [])
check("关闭时保存了规则", isinstance(saved, list) and len(saved) == 1, saved)
win4 = MainWindow()
app.processEvents()
check("新窗口自动恢复上次规则",
      [r.type for r in win4.rule_panel.rules()] == ["replace"],
      [r.type for r in win4.rule_panel.rules()])
win4.close()

# ---------- 9.5 启动默认落在桌面
from renamer.resources import desktop_dir
QSettings('Renamivo', 'Renamivo').clear()
win5 = MainWindow()
app.processEvents()
check("启动默认打开桌面", win5.current_dir == desktop_dir(), win5.current_dir)
idx = win5.dir_panel.view.currentIndex()
check("目录树也定位到桌面",
      idx.isValid() and win5.dir_panel.fs.filePath(idx).replace("\\", "/") == desktop_dir().replace("\\", "/"),
      win5.dir_panel.fs.filePath(idx) if idx.isValid() else "(none)")
check("设置按钮是纯文字无图标", win5.btn_help.text() != "" and win5.btn_help.icon().isNull(),
      (win5.btn_help.text(), win5.btn_help.icon().isNull()))
check("撤销按钮无图标", win5.btn_undo.text() == "撤销" and win5.btn_undo.icon().isNull(),
      (win5.btn_undo.text(), win5.btn_undo.icon().isNull()))
check("规则组带下拉菜单", win5.rule_panel.btn_load.menu() is not None,
      win5.rule_panel.btn_load.menu() is not None)
win5.close()

# ---------- 10. Qt 自带文案已中文化
from PySide6.QtCore import QCoreApplication
zh_ok = QCoreApplication.translate("QPlatformTheme", "OK")
check("对话框按钮已中文化", zh_ok == "确定", zh_ok)
i18n.set_language("en")
from renamer.app import install_qt_translations
install_qt_translations(app, "en")
en_ok = QCoreApplication.translate("QPlatformTheme", "OK")
check("英文模式下按钮是 OK", en_ok == "OK", en_ok)

bad = [r for r in results if not r[1]]
print(f"\n{len(results) - len(bad)}/{len(results)} passed")
app.quit()
