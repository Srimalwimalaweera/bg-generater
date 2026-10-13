"""Dark and Light Theme QSS stylesheets for Background Studio.

Strictly adhering to MASTER_SPEC §30:
Dark: Background #080F21, Sidebar #0C162B, Cards #111E35, Borders #263956,
Primary #3678FF, Secondary Violet #7057FF, Cyan #38D9FF, Text #F3F6FF, Muted #9BAEC9.
"""

DARK_THEME_QSS = """
QMainWindow {
    background-color: #080F21;
    color: #F3F6FF;
}

QWidget {
    background-color: transparent;
    color: #F3F6FF;
    font-family: 'Segoe UI', 'Inter', -apple-system, sans-serif;
    font-size: 13px;
}

/* Sidebar Navigation */
QFrame#sidebarFrame {
    background-color: #0C162B;
    border-right: 1px solid #263956;
}

QLabel#appTitle {
    color: #F3F6FF;
    font-size: 18px;
    font-weight: 700;
    letter-spacing: 0.5px;
}

QLabel#appSubtitle {
    color: #38D9FF;
    font-size: 11px;
    font-weight: 600;
    letter-spacing: 1.0px;
}

QPushButton.navBtn {
    background-color: transparent;
    color: #9BAEC9;
    border: none;
    border-radius: 8px;
    padding: 10px 14px;
    text-align: left;
    font-size: 13px;
    font-weight: 500;
}

QPushButton.navBtn:hover {
    background-color: #111E35;
    color: #F3F6FF;
}

QPushButton.navBtn:checked, QPushButton.navBtn.active {
    background-color: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 rgba(54, 120, 255, 0.25), stop:1 rgba(112, 87, 255, 0.20));
    color: #38D9FF;
    border-left: 3px solid #3678FF;
    font-weight: 600;
}

/* Top Tabs in Collections */
QTabBar::tab {
    background-color: #111E35;
    color: #9BAEC9;
    border: 1px solid #263956;
    border-bottom: none;
    border-top-left-radius: 8px;
    border-top-right-radius: 8px;
    padding: 10px 20px;
    margin-right: 4px;
    font-weight: 600;
}

QTabBar::tab:selected {
    background-color: #080F21;
    color: #38D9FF;
    border: 1px solid #3678FF;
    border-bottom: 2px solid #080F21;
}

QTabBar::tab:hover:!selected {
    background-color: #162642;
    color: #F3F6FF;
}

/* Elevated Cards */
QFrame.elevatedCard {
    background-color: #111E35;
    border: 1px solid #263956;
    border-radius: 14px;
}

QFrame.elevatedCard:hover {
    border: 1px solid #3678FF;
}

/* Input Fields */
QLineEdit, QComboBox, QSpinBox {
    background-color: #0C162B;
    color: #F3F6FF;
    border: 1px solid #263956;
    border-radius: 8px;
    padding: 8px 12px;
}

QLineEdit:focus, QComboBox:focus, QSpinBox:focus {
    border: 1px solid #3678FF;
}

QComboBox::drop-down {
    border: none;
    padding-right: 8px;
}

/* Primary Action Buttons */
QPushButton.primaryBtn {
    background-color: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #3678FF, stop:1 #7057FF);
    color: #FFFFFF;
    border: none;
    border-radius: 8px;
    padding: 9px 18px;
    font-weight: 600;
}

QPushButton.primaryBtn:hover {
    background-color: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #4285FF, stop:1 #7E65FF);
}

QPushButton.primaryBtn:pressed {
    background-color: #3065D6;
}

/* Secondary Buttons */
QPushButton.secondaryBtn {
    background-color: #111E35;
    color: #F3F6FF;
    border: 1px solid #263956;
    border-radius: 8px;
    padding: 8px 16px;
    font-weight: 500;
}

QPushButton.secondaryBtn:hover {
    background-color: #182B4B;
    border-color: #3678FF;
}

/* Status Badges */
QLabel.badgeBlue {
    background-color: rgba(54, 120, 255, 0.20);
    color: #38D9FF;
    border-radius: 6px;
    padding: 3px 8px;
    font-size: 11px;
    font-weight: 600;
}

QLabel.badgeGreen {
    background-color: rgba(40, 201, 154, 0.20);
    color: #28C99A;
    border-radius: 6px;
    padding: 3px 8px;
    font-size: 11px;
    font-weight: 600;
}

QLabel.badgePurple {
    background-color: rgba(112, 87, 255, 0.20);
    color: #C084FC;
    border-radius: 6px;
    padding: 3px 8px;
    font-size: 11px;
    font-weight: 600;
}

/* ScrollBars */
QScrollBar:vertical {
    background-color: #080F21;
    width: 10px;
    margin: 0px;
}

QScrollBar::handle:vertical {
    background-color: #263956;
    border-radius: 5px;
    min-height: 20px;
}

QScrollBar::handle:vertical:hover {
    background-color: #3678FF;
}

QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
    height: 0px;
}
"""

LIGHT_THEME_QSS = """
QMainWindow {
    background-color: #F4F7FC;
    color: #0F172A;
}

QWidget {
    background-color: transparent;
    color: #0F172A;
    font-family: 'Segoe UI', 'Inter', -apple-system, sans-serif;
    font-size: 13px;
}

QFrame#sidebarFrame {
    background-color: #FFFFFF;
    border-right: 1px solid #D9E2EC;
}

QLabel#appTitle {
    color: #0F172A;
    font-size: 18px;
    font-weight: 700;
}

QLabel#appSubtitle {
    color: #2B6CB0;
    font-size: 11px;
    font-weight: 600;
}

QPushButton.navBtn {
    background-color: transparent;
    color: #486581;
    border: none;
    border-radius: 8px;
    padding: 10px 14px;
    text-align: left;
    font-size: 13px;
    font-weight: 500;
}

QPushButton.navBtn:hover {
    background-color: #E2E8F0;
    color: #0F172A;
}

QPushButton.navBtn:checked, QPushButton.navBtn.active {
    background-color: #EBF8FF;
    color: #2B6CB0;
    border-left: 3px solid #3182CE;
    font-weight: 600;
}

QTabBar::tab {
    background-color: #E2E8F0;
    color: #486581;
    border: 1px solid #CBD5E0;
    border-bottom: none;
    border-top-left-radius: 8px;
    border-top-right-radius: 8px;
    padding: 10px 20px;
    margin-right: 4px;
    font-weight: 600;
}

QTabBar::tab:selected {
    background-color: #FFFFFF;
    color: #2B6CB0;
    border: 1px solid #3182CE;
    border-bottom: 2px solid #FFFFFF;
}

QFrame.elevatedCard {
    background-color: #FFFFFF;
    border: 1px solid #E2E8F0;
    border-radius: 14px;
}

QFrame.elevatedCard:hover {
    border: 1px solid #3182CE;
}

QLineEdit, QComboBox, QSpinBox {
    background-color: #FFFFFF;
    color: #0F172A;
    border: 1px solid #CBD5E0;
    border-radius: 8px;
    padding: 8px 12px;
}

QPushButton.primaryBtn {
    background-color: #3182CE;
    color: #FFFFFF;
    border: none;
    border-radius: 8px;
    padding: 9px 18px;
    font-weight: 600;
}

QPushButton.primaryBtn:hover {
    background-color: #2B6CB0;
}

QPushButton.secondaryBtn {
    background-color: #FFFFFF;
    color: #0F172A;
    border: 1px solid #CBD5E0;
    border-radius: 8px;
    padding: 8px 16px;
    font-weight: 500;
}

QPushButton.secondaryBtn:hover {
    background-color: #EDF2F7;
    border-color: #3182CE;
}

QLabel.badgeBlue {
    background-color: #EBF8FF;
    color: #2B6CB0;
    border-radius: 6px;
    padding: 3px 8px;
    font-size: 11px;
    font-weight: 600;
}

QLabel.badgeGreen {
    background-color: #F0FFF4;
    color: #22543D;
    border-radius: 6px;
    padding: 3px 8px;
    font-size: 11px;
    font-weight: 600;
}

QLabel.badgePurple {
    background-color: #FAF5FF;
    color: #553C9A;
    border-radius: 6px;
    padding: 3px 8px;
    font-size: 11px;
    font-weight: 600;
}
"""
