# A real, offline, no-microphone test. Run separately after building the engine.
import os
import sys

os.environ["QT_QPA_PLATFORM"] = "offscreen"
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tingdesk.desktop import QApplication, QTimer, Window

app = QApplication([])
w = Window()
w.present()
app.processEvents()
assert w.height() <= 38 and not w.panel.isVisible()
if "--screen" in sys.argv:
    out = Path(sys.argv[sys.argv.index("--screen") + 1])
    w.grab().save(str(out.with_name("bar.png")))
    w.icons.setChecked(True)
    app.processEvents()
    w.grab().save(str(out.with_name("icons.png")))
    w.icons.setChecked(False)
w.example.trigger()


def poll():
    if w.session is not None:
        QTimer.singleShot(180, poll)
    else:
        app.quit()


QTimer.singleShot(180, poll)
QTimer.singleShot(35000, app.quit)
app.exec()
w.shutdown()
assert (
    "blue" in w.answer.lower() and "window" in w.answer.lower() and w.answer.isascii()
), w.status.text()
w.compare()
assert "窗台" in w.box.toPlainText()
w.compare()
assert w.box.toPlainText() == w.answer
if "--screen" in sys.argv:
    w.grab().save(str(out))
w.forget()
assert not w.raw and not w.answer and not w.box.toPlainText()
print("PASS: text demo, EN, compare, clear")
