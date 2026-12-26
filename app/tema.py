BASE = """
QLabel#tag{color:#75e8cc;font:700 12px 'Segoe UI';letter-spacing:1px}
QPushButton#primary:hover{background:#a5ffe6}
QPushButton:disabled{color:#697080}
QCheckBox::indicator{width:17px;height:17px;background:#313649;border-radius:5px}
QCheckBox::indicator:checked{background:#75ebcd;border:4px solid #325c56;width:10px;height:10px}
QSlider::groove:horizontal{height:5px;background:#34384d;border-radius:2px}
QSlider::handle:horizontal{background:#d2ccff;width:15px;margin:-5px 0;border-radius:7px}
QStackedWidget,QTabBar{background:#171c27}
QComboBox QAbstractItemView{background:#222b3a;color:#f5f6ff;selection-background-color:#4a4281;padding:4px}
QSpinBox::up-arrow,QDoubleSpinBox::up-arrow{image:url(up.svg);width:11px;height:8px} QSpinBox::down-arrow,QDoubleSpinBox::down-arrow,QComboBox::down-arrow{image:url(down.svg);width:11px;height:8px}
QCheckBox::indicator:checked{border:3px solid #284f4a;background:#77efc6;width:11px;height:11px}
QLabel#tag{color:#83ebce;font:700 11px 'Segoe UI';letter-spacing:1px}
QLabel#file{font:600 14px 'Segoe UI';color:#e5e6ee;padding:8px 4px}
QPushButton,QLineEdit,QPlainTextEdit,QDoubleSpinBox,QComboBox{background:#202737;border:1px solid #344053;border-radius:8px;padding:8px 11px;selection-background-color:#6257b7}
QPushButton{font-weight:600}
QPushButton#primary:hover{background:#9ef6db}
QPushButton#ghost{border:1px solid #272d39;background:#161a24;padding:9px 13px}
QPushButton#ghost:hover{background:#262b39}
QPushButton::menu-indicator{width:0}
QPushButton:disabled{color:#718096}
QMenu,QListWidget{background:#1c2130;border:1px solid #363e51;padding:6px}
QMenu::item,QListWidget::item{padding:10px 16px}
QMenu::item:selected,QListWidget::item:selected{background:#353950}
QTabWidget::pane{border:0;background:transparent}
QCheckBox{spacing:9px}
QSlider::handle:horizontal{background:#e6e1ff}
QToolTip{color:white;background:#242a3a;padding:6px}
QTabBar#tools::tab{padding:10px 14px;background:#0d1017;color:#aeb7cc;font-weight:600;border-bottom:2px solid transparent}
QTabBar#tools::tab:selected{color:#80efcf;border-bottom:2px solid #80efcf}
QTabBar#tools::tab:hover{color:white;background:#1c2331}
QFrame#commands,QStackedWidget#ribbon{background:#171c27;border-radius:10px}
QFrame#commands QPushButton{background:transparent;border:1px solid transparent;color:#e2e8fa;padding:7px 9px}
QFrame#commands QPushButton:hover{background:#283448;border-color:#394c67}
QFrame#commands QComboBox{min-width:85px}
QLabel#file{padding:0}
"""
THEME = """
QWidget {font:13px 'Segoe UI';color:#e2e9f6;background:#0c1018}
QFrame#library,QFrame#panel,QFrame#commands,QStackedWidget#ribbon {background:#151c29;border:0;border-radius:9px}
QFrame#viewer{background:#070b12;border:1px solid #1d2634;border-radius:8px}
QLabel,QCheckBox,QSlider,QWidget#tab,QTabBar,QTabWidget,QListWidget{background:transparent}
QFrame#library QListWidget {border:none;outline:0}
QListWidget::item{padding:7px 3px;border-radius:5px}
QListWidget::item:selected{background:#263f47;color:#9ff9d5}
QTabBar::tab{background:transparent;padding:8px 9px;color:#a6b6ce;border-bottom:2px solid transparent}
QTabBar::tab:selected{color:#7aefcf;border-bottom-color:#79ead3}
QLabel#brand{font:700 18px 'Segoe UI'}
QLabel#title{font:600 15px 'Segoe UI'}
QLabel#dim{color:#9daec5;font-size:12px}
QPushButton,QComboBox,QDoubleSpinBox{padding:6px 9px;border-radius:6px;background:#202b3c;border:1px solid #303d52}
QPushButton:hover,QComboBox:hover{border-color:#67ccbb}
QPushButton#primary{padding:8px 16px;background:#7be9cc;color:#0d2a26;font-weight:bold}
QScrollBar:vertical{width:9px;background:#151c29}
QScrollBar::handle:vertical{background:#41506a;border-radius:4px;min-height:25px}
QScrollBar::add-line:vertical,QScrollBar::sub-line:vertical{height:0}
QSlider::sub-page:horizontal{background:#60d3bb}
"""


def style(root):
    result = BASE + THEME
    for name in ("up.svg", "down.svg"):
        result = result.replace("url(" + name + ")", 'url("' + (root / name).as_posix() + '")')
    return result
