
import sys
import os
import json
import subprocess
import html
from pathlib import Path
from datetime import datetime

from PySide6.QtCore import Qt, QRect, QPoint, QSize, QEvent
from PySide6.QtGui import (
    QPainter, QColor, QPen, QPixmap, QGuiApplication, QIcon,
    QFont, QPolygonF, QAction, QShortcut, QKeySequence
)
from PySide6.QtWidgets import (
    QApplication, QWidget, QPushButton, QLabel, QFileDialog, QComboBox,
    QSlider, QHBoxLayout, QVBoxLayout, QGridLayout, QMessageBox,
    QColorDialog, QSystemTrayIcon, QMenu, QScrollArea, QDialog,
    QCheckBox, QLineEdit, QSpinBox, QFrame
)
from PIL import Image, ImageFilter
from PIL.ImageQt import fromqpixmap, ImageQt

try:
    from pynput import keyboard as pynput_keyboard
    PYNPUT_AVAILABLE = True
except Exception:
    pynput_keyboard = None
    PYNPUT_AVAILABLE = False

try:
    import pytesseract
    OCR_AVAILABLE = True
except Exception:
    pytesseract = None
    OCR_AVAILABLE = False

APP_NAME = "Neo Cutter"
CREATOR_NAME = "Neandro Avelino"
CREATOR_LINKEDIN = "https://www.linkedin.com/in/neandro-avelino/"

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ICON_PATH = os.path.join(BASE_DIR, "icon.ico")
FLOATING_IMAGE = os.path.join(BASE_DIR, "floating.png")
PNGQUANT_PATH = os.path.join(BASE_DIR, "pngquant.exe")

APP_DATA_DIR = Path(os.getenv("APPDATA", str(Path.home()))) / "NeoCutter"
APP_DATA_DIR.mkdir(parents=True, exist_ok=True)
SETTINGS_PATH = APP_DATA_DIR / "settings.json"

EULA_TEXT = f"""
{APP_NAME}

Software caseiro/independente de produtividade visual.

Desenvolvido por {CREATOR_NAME}
LinkedIn: {CREATOR_LINKEDIN}

Uso:
- Ferramenta criada para auxiliar captura, recorte, marcação e compressão de imagens.
- O software opera localmente no computador do usuário.
- O software não envia imagens, dados ou arquivos para servidores externos.
- O software não coleta dados pessoais.
- O usuário é responsável pelos arquivos que captura, copia, salva ou compartilha.
- Esta ferramenta não substitui validação manual em fluxos críticos de QA.

Observação:
Por ser um software independente, o Windows SmartScreen ou antivírus pode exibir alerta ao executar versões novas/locais geradas por PyInstaller. Isso é comum em executáveis caseiros sem assinatura digital.
"""

def load_settings():
    default = {"last_dir": str(Path.home() / "Desktop"), "format": "PNG otimizado", "quality": 80, "eula_accepted": False, "hotkey_enabled": False, "hotkey": "print_screen", "text_size": 20, "text_bold": True, "ultra_compress": False}
    try:
        if SETTINGS_PATH.exists():
            data = json.loads(SETTINGS_PATH.read_text(encoding="utf-8"))
            default.update(data)
    except Exception:
        pass
    return default

def save_settings(settings):
    try:
        SETTINGS_PATH.write_text(json.dumps(settings, ensure_ascii=False, indent=2), encoding="utf-8")
    except Exception:
        pass

SETTINGS = load_settings()

def resource_exists(path):
    try:
        return os.path.exists(path)
    except Exception:
        return False


def show_about(parent=None):
    text = (
        f"{APP_NAME}\n\n"
        "Ferramenta local de captura, marcação, OCR simples e compressão de imagens.\n\n"
        f"Desenvolvida por {CREATOR_NAME}\n"
        f"LinkedIn: {CREATOR_LINKEDIN}\n\n"
        "Privacidade:\n"
        "- Opera localmente no computador.\n"
        "- Não envia imagens ou dados para servidores externos.\n"
        "- Não coleta dados pessoais.\n\n"
        "Observação: por ser software independente gerado localmente, o Windows pode exibir alertas de reputação em builds novos sem assinatura digital."
    )
    QMessageBox.information(parent, f"Sobre {APP_NAME}", text)


def show_eula_on_first_launch():
    if SETTINGS.get("eula_accepted"):
        return
    msg = QMessageBox()
    msg.setWindowTitle(f"{APP_NAME} - Informações")
    msg.setText(EULA_TEXT.strip())
    msg.setIcon(QMessageBox.Icon.Information)
    msg.setStandardButtons(QMessageBox.StandardButton.Ok)
    msg.exec()
    SETTINGS["eula_accepted"] = True
    save_settings(SETTINGS)


class InlineTextEditor(QFrame):
    def __init__(self, parent, start_text, color, font_size, bold, on_ok):
        super().__init__(parent)
        self.on_ok = on_ok
        self.color = QColor(color)

        self.setFrameShape(QFrame.Shape.StyledPanel)
        self.setStyleSheet("""
            QFrame {
                background: rgba(250,250,250,245);
                border: 1px solid #222;
                border-radius: 6px;
            }
            QLineEdit {
                background: white;
                color: #111;
                border: 1px solid #aaa;
                padding: 4px;
            }
            QPushButton {
                padding: 3px 7px;
                border-radius: 4px;
                border: 1px solid #888;
                background: #f5f5f5;
            }
            QPushButton:hover {
                background: #e8e8e8;
            }
        """)

        self.input = QLineEdit(start_text)
        self.input.setPlaceholderText("Digite o texto...")
        self.input.textChanged.connect(self.update_preview_style)

        self.bold_check = QCheckBox("B")
        self.bold_check.setToolTip("Negrito")
        self.bold_check.setChecked(bool(bold))
        self.bold_check.stateChanged.connect(self.update_preview_style)

        self.size_spin = QSpinBox()
        self.size_spin.setRange(8, 72)
        self.size_spin.setValue(int(font_size))
        self.size_spin.setToolTip("Tamanho da fonte")
        self.size_spin.valueChanged.connect(self.update_preview_style)

        ok_btn = QPushButton("OK")
        cancel_btn = QPushButton("Cancelar")

        ok_btn.clicked.connect(self.accept_text)
        cancel_btn.clicked.connect(self.close)
        self.input.returnPressed.connect(self.accept_text)

        row1 = QHBoxLayout()
        row1.setContentsMargins(6, 6, 6, 2)
        row1.addWidget(self.input)

        row2 = QHBoxLayout()
        row2.setContentsMargins(6, 2, 6, 6)
        row2.addWidget(QLabel("Fonte"))
        row2.addWidget(self.size_spin)
        row2.addWidget(self.bold_check)
        row2.addStretch()
        row2.addWidget(ok_btn)
        row2.addWidget(cancel_btn)

        layout = QVBoxLayout()
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addLayout(row1)
        layout.addLayout(row2)
        self.setLayout(layout)
        self.resize(330, 78)
        self.update_preview_style()

    def update_preview_style(self):
        weight = "bold" if self.bold_check.isChecked() else "normal"
        size = self.size_spin.value()
        rgb = f"rgb({self.color.red()},{self.color.green()},{self.color.blue()})"
        self.input.setStyleSheet(
            f"QLineEdit {{ font-size: {size}px; font-weight: {weight}; color: {rgb}; }}"
        )

    def accept_text(self):
        self.on_ok(
            self.input.text(),
            self.size_spin.value(),
            self.bold_check.isChecked(),
        )
        self.close()


class ConfigDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle(f"{APP_NAME} - Configurações")
        self.setWindowFlags(Qt.WindowType.WindowStaysOnTopHint | Qt.WindowType.Tool)
        if resource_exists(ICON_PATH):
            self.setWindowIcon(QIcon(ICON_PATH))

        self.hotkey_check = QCheckBox("Habilitar atalho global / macro")
        self.hotkey_check.setChecked(bool(SETTINGS.get("hotkey_enabled", False)))

        self.hotkey_input = QLineEdit(str(SETTINGS.get("hotkey", "print_screen")))
        self.hotkey_input.setPlaceholderText("Ex: print_screen ou ctrl+shift+x")

        info = QLabel(
            "Atalhos aceitos: print_screen, ctrl+shift+x, ctrl+alt+p.\n"
            "Para funcionar em qualquer janela, o pacote pynput precisa estar instalado.\n"
            "Se o atalho falhar, rode: python -m pip install pynput"
        )
        info.setWordWrap(True)

        save_btn = QPushButton("Salvar")
        cancel_btn = QPushButton("Cancelar")
        save_btn.clicked.connect(self.save)
        cancel_btn.clicked.connect(self.reject)

        layout = QVBoxLayout()
        layout.addWidget(self.hotkey_check)
        layout.addWidget(QLabel("Atalho:"))
        layout.addWidget(self.hotkey_input)
        layout.addWidget(info)

        buttons = QHBoxLayout()
        buttons.addStretch()
        buttons.addWidget(save_btn)
        buttons.addWidget(cancel_btn)
        layout.addLayout(buttons)

        self.setLayout(layout)
        self.resize(430, 190)

    def save(self):
        SETTINGS["hotkey_enabled"] = self.hotkey_check.isChecked()
        SETTINGS["hotkey"] = self.hotkey_input.text().strip() or "print_screen"
        save_settings(SETTINGS)
        self.accept()


class HotkeyManager:
    def __init__(self, callback):
        self.callback = callback
        self.listener = None
        self.hotkey = None

    def normalize_hotkey(self, hotkey):
        value = (hotkey or "").strip().lower().replace(" ", "")
        mapping = {
            "print": "<print_screen>",
            "printscr": "<print_screen>",
            "printscreen": "<print_screen>",
            "prtsc": "<print_screen>",
            "prtscr": "<print_screen>",
            "print_screen": "<print_screen>",
            "ctrl+shift+x": "<ctrl>+<shift>+x",
            "ctrl+alt+p": "<ctrl>+<alt>+p",
        }
        return mapping.get(value, value)

    def start(self):
        self.stop()

        if not SETTINGS.get("hotkey_enabled", False):
            return

        if not PYNPUT_AVAILABLE:
            return

        sequence = self.normalize_hotkey(SETTINGS.get("hotkey", "print_screen"))

        try:
            self.hotkey = pynput_keyboard.GlobalHotKeys({
                sequence: self.callback
            })
            self.hotkey.start()
        except Exception:
            self.hotkey = None

    def stop(self):
        if self.hotkey:
            try:
                self.hotkey.stop()
            except Exception:
                pass
            self.hotkey = None

class FloatingButton(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(APP_NAME)
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint | Qt.WindowType.Tool)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.drag_pos = None
        self.press_pos = None
        self.has_dragged = False
        self.is_in_tray = False
        self.keep_hidden_after_capture = False
        self.setFixedSize(58, 74)

        self.capture_btn = QPushButton(self)
        self.capture_btn.setFixedSize(50, 50)
        self.capture_btn.move(4, 0)
        if resource_exists(FLOATING_IMAGE):
            self.capture_btn.setIcon(QIcon(FLOATING_IMAGE))
        else:
            self.capture_btn.setText("✂")
        self.capture_btn.setIconSize(QSize(50, 50))
        self.capture_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.capture_btn.setToolTip("Clique para capturar • segure e arraste para mover")
        self.capture_btn.setStyleSheet("""
            QPushButton { border: none; background: transparent; color: white; font-size: 22px; font-weight: bold; }
            QPushButton:hover { background-color: rgba(255,255,255,25); border-radius: 25px; }
        """)
        self.capture_btn.installEventFilter(self)

        self.min_btn = QPushButton("−", self)
        self.min_btn.setFixedSize(18, 18)
        self.min_btn.move(10, 51)
        self.min_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.min_btn.setToolTip("Minimizar para ícones ocultos")
        self.min_btn.clicked.connect(self.minimize_to_tray)

        self.close_btn = QPushButton("×", self)
        self.close_btn.setFixedSize(18, 18)
        self.close_btn.move(30, 51)
        self.close_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.close_btn.setToolTip("Fechar")
        self.close_btn.clicked.connect(QApplication.quit)

        control_style = """
            QPushButton { background-color: rgba(0,0,0,220); color: white; border: 1px solid rgba(255,255,255,140); border-radius: 9px; font-size: 12px; font-weight: bold; }
            QPushButton:hover { background-color: rgba(40,40,40,240); }
        """
        self.min_btn.setStyleSheet(control_style)
        self.close_btn.setStyleSheet(control_style)
        self.hotkey_manager = HotkeyManager(self.start_capture_from_hotkey)
        self.create_tray_icon()
        self.move_to_bottom_right()

        # Atalho local fallback enquanto o widget está focado
        QShortcut(QKeySequence("Ctrl+Shift+X"), self, activated=self.start_capture)
        self.hotkey_manager.start()

    def showEvent(self, event):
        super().showEvent(event)
        self.force_front()

    def force_front(self):
        self.setWindowFlag(Qt.WindowType.WindowStaysOnTopHint, True)
        self.show()
        self.raise_()
        self.activateWindow()

    def move_to_bottom_right(self):
        geometry = QGuiApplication.primaryScreen().availableGeometry()
        self.move(geometry.right() - self.width() - 16, geometry.bottom() - self.height() - 16)

    def create_tray_icon(self):
        self.tray = QSystemTrayIcon(self)
        if resource_exists(ICON_PATH):
            self.tray.setIcon(QIcon(ICON_PATH))
        elif resource_exists(FLOATING_IMAGE):
            self.tray.setIcon(QIcon(FLOATING_IMAGE))
        menu = QMenu()
        show_action = QAction("Mostrar Neo Cutter", self)
        show_action.triggered.connect(self.restore_from_tray)
        capture_action = QAction("Capturar área", self)
        capture_action.triggered.connect(self.start_capture_from_tray)
        config_action = QAction("Configurações", self)
        config_action.triggered.connect(self.open_config)
        about_action = QAction("Sobre", self)
        about_action.triggered.connect(lambda: show_about(self))
        exit_action = QAction("Sair", self)
        exit_action.triggered.connect(QApplication.quit)
        menu.addAction(show_action)
        menu.addAction(capture_action)
        menu.addAction(config_action)
        menu.addAction(about_action)
        menu.addSeparator()
        menu.addAction(exit_action)
        self.tray.setContextMenu(menu)
        self.tray.activated.connect(self.on_tray_activated)
        self.tray.show()

    def on_tray_activated(self, reason):
        if reason == QSystemTrayIcon.ActivationReason.Trigger:
            self.restore_from_tray()

    def minimize_to_tray(self):
        self.is_in_tray = True
        self.hide()
        if self.tray.isVisible():
            self.tray.showMessage(APP_NAME, "Neo Cutter foi minimizado para os ícones ocultos do Windows.", QSystemTrayIcon.MessageIcon.Information, 1800)

    def restore_from_tray(self):
        self.is_in_tray = False
        self.keep_hidden_after_capture = False
        self.show()
        self.force_front()

    def start_capture_from_tray(self):
        self.keep_hidden_after_capture = True
        self.start_capture()

    def start_capture_from_hotkey(self):
        QApplication.instance().postEvent(self, QEvent(QEvent.Type.User))

    def customEvent(self, event):
        if event.type() == QEvent.Type.User:
            self.keep_hidden_after_capture = self.is_in_tray or not self.isVisible()
            if not self.keep_hidden_after_capture:
                self.force_front()
            self.start_capture()

    def open_config(self):
        dialog = ConfigDialog(self)
        if dialog.exec():
            self.hotkey_manager.start()
            if SETTINGS.get("hotkey_enabled") and not PYNPUT_AVAILABLE:
                QMessageBox.warning(
                    self,
                    APP_NAME,
                    "Atalho global habilitado, mas pynput não está instalado.\n\n"
                    "Rode: python -m pip install pynput"
                )

    def eventFilter(self, obj, event):
        if obj == self.capture_btn:
            if event.type() == QEvent.Type.MouseButtonPress and event.button() == Qt.MouseButton.LeftButton:
                self.drag_pos = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
                self.press_pos = event.globalPosition().toPoint()
                self.has_dragged = False
                return True
            if event.type() == QEvent.Type.MouseMove and self.drag_pos and event.buttons() == Qt.MouseButton.LeftButton:
                current_pos = event.globalPosition().toPoint()
                if (current_pos - self.press_pos).manhattanLength() > 4:
                    self.has_dragged = True
                    self.move(current_pos - self.drag_pos)
                return True
            if event.type() == QEvent.Type.MouseButtonRelease and event.button() == Qt.MouseButton.LeftButton:
                self.drag_pos = None
                if not self.has_dragged:
                    self.start_capture()
                return True
        return super().eventFilter(obj, event)

    def start_capture(self):
        self.hide()
        QApplication.processEvents()
        self.overlay = CaptureOverlay(self)
        self.overlay.showFullScreen()
        self.overlay.force_front()

class CaptureOverlay(QWidget):
    HANDLE_MARGIN = 8
    MIN_SIZE = 10

    def __init__(self, parent_button):
        super().__init__()
        self.parent_button = parent_button
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint | Qt.WindowType.Tool)
        self.setCursor(Qt.CursorShape.CrossCursor)
        self.screenshot = QGuiApplication.primaryScreen().grabWindow(0)
        self.start_point = QPoint()
        self.end_point = QPoint()
        self.selection_rect = QRect()
        self.is_selecting = False
        self.is_adjusting = False
        self.adjust_mode = None
        self.last_mouse_pos = QPoint()
        self.ok_button_rect = QRect()
        self.cancel_button_rect = QRect()
        self.mouse_pos = QPoint()
        self.show_magnifier = False

    def force_front(self):
        self.setWindowFlag(Qt.WindowType.WindowStaysOnTopHint, True)
        self.showFullScreen()
        self.raise_()
        self.activateWindow()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.drawPixmap(0, 0, self.screenshot)
        painter.fillRect(self.rect(), QColor(0, 0, 0, 105))
        rect = self.current_rect()
        if rect.isValid() and rect.width() > 0 and rect.height() > 0:
            painter.drawPixmap(rect, self.screenshot, rect)
            pen = QPen(QColor(0, 0, 0, 210), 1, Qt.PenStyle.DashLine)
            painter.setPen(pen)
            painter.drawRect(rect)
            self.draw_size_label(painter, rect)
            self.draw_help_label(painter, rect)
            self.draw_handles(painter, rect)
            if not self.is_selecting:
                self.draw_action_buttons(painter, rect)

        # Lupa desativada no overlay para não atrapalhar seleção/ajuste.
        # A lupa agora fica no editor pós-captura.

    def current_rect(self):
        if self.is_selecting:
            return QRect(self.start_point, self.end_point).normalized()
        return self.selection_rect.normalized()

    def draw_handles(self, painter, rect):
        painter.setPen(QColor(255, 255, 255, 180))
        painter.setBrush(QColor(0, 0, 0, 230))
        size = 4
        points = [rect.topLeft(), rect.topRight(), rect.bottomLeft(), rect.bottomRight(), QPoint(rect.center().x(), rect.top()), QPoint(rect.center().x(), rect.bottom()), QPoint(rect.left(), rect.center().y()), QPoint(rect.right(), rect.center().y())]
        for point in points:
            painter.drawRect(point.x() - size, point.y() - size, size * 2, size * 2)

    def draw_size_label(self, painter, rect):
        text = f"{rect.width()} x {rect.height()} px"
        painter.setFont(QFont("Arial", 9, QFont.Weight.Bold))
        metrics = painter.fontMetrics()
        label_rect = QRect(rect.left(), rect.top() - metrics.height() - 14, metrics.horizontalAdvance(text) + 14, metrics.height() + 8)
        if label_rect.top() < 6:
            label_rect.moveTop(rect.bottom() + 6)
        painter.fillRect(label_rect, QColor(0, 0, 0, 220))
        painter.setPen(QColor(255, 255, 255))
        painter.drawText(label_rect, Qt.AlignmentFlag.AlignCenter, text)

    def draw_help_label(self, painter, rect):
        if self.is_selecting:
            return
        text = "Ajuste a área • Enter/OK confirma • Esc/Cancelar cancela"
        painter.setFont(QFont("Arial", 8))
        metrics = painter.fontMetrics()
        label_rect = QRect(rect.left(), rect.bottom() + 40, metrics.horizontalAdvance(text) + 16, metrics.height() + 8)
        if label_rect.bottom() > self.height() - 8:
            label_rect.moveTop(rect.top() - label_rect.height() - 38)
        painter.fillRect(label_rect, QColor(0, 0, 0, 180))
        painter.setPen(QColor(255, 255, 255))
        painter.drawText(label_rect, Qt.AlignmentFlag.AlignCenter, text)

    def draw_action_buttons(self, painter, rect):
        btn_w, btn_h, gap = 74, 28, 8
        x = rect.right() - (btn_w * 2 + gap)
        y = rect.bottom() + 8
        if x < 8:
            x = rect.left()
        if y + btn_h > self.height() - 8:
            y = rect.top() - btn_h - 8
        self.ok_button_rect = QRect(x, y, btn_w, btn_h)
        self.cancel_button_rect = QRect(x + btn_w + gap, y, btn_w, btn_h)
        self.draw_button(painter, self.ok_button_rect, "OK", QColor(0,0,0,230), QColor(255,255,255))
        self.draw_button(painter, self.cancel_button_rect, "Cancelar", QColor(255,255,255,235), QColor(0,0,0))

    def draw_button(self, painter, rect, text, bg, fg):
        painter.setPen(QColor(0,0,0,180))
        painter.setBrush(bg)
        painter.drawRoundedRect(rect, 6, 6)
        painter.setPen(fg)
        painter.drawText(rect, Qt.AlignmentFlag.AlignCenter, text)

    def draw_magnifier(self, painter):
        if self.mouse_pos.isNull():
            return

        zoom_size = 112
        crop_size = 28
        x = self.mouse_pos.x()
        y = self.mouse_pos.y()

        source = QRect(
            max(0, x - crop_size // 2),
            max(0, y - crop_size // 2),
            crop_size,
            crop_size,
        ).intersected(self.rect())

        if source.width() <= 2 or source.height() <= 2:
            return

        target_x = x + 18
        target_y = y + 18

        if target_x + zoom_size > self.width():
            target_x = x - zoom_size - 18
        if target_y + zoom_size > self.height():
            target_y = y - zoom_size - 18

        target = QRect(target_x, target_y, zoom_size, zoom_size)

        painter.setPen(QPen(QColor(0, 0, 0, 220), 2))
        painter.setBrush(QColor(255, 255, 255, 245))
        painter.drawRect(target.adjusted(-3, -3, 3, 3))
        painter.drawPixmap(target, self.screenshot, source)

        painter.setPen(QPen(QColor(0, 0, 0, 180), 1, Qt.PenStyle.DashLine))
        painter.drawLine(target.center().x(), target.top(), target.center().x(), target.bottom())
        painter.drawLine(target.left(), target.center().y(), target.right(), target.center().y())

    def get_adjust_mode(self, point):
        rect = self.selection_rect.normalized()
        if not rect.isValid():
            return None
        m = self.HANDLE_MARGIN
        left, right = abs(point.x() - rect.left()) <= m, abs(point.x() - rect.right()) <= m
        top, bottom = abs(point.y() - rect.top()) <= m, abs(point.y() - rect.bottom()) <= m
        if left and top: return "top_left"
        if right and top: return "top_right"
        if left and bottom: return "bottom_left"
        if right and bottom: return "bottom_right"
        if left: return "left"
        if right: return "right"
        if top: return "top"
        if bottom: return "bottom"
        if rect.contains(point): return "move"
        return None

    def update_cursor(self, point):
        if self.ok_button_rect.contains(point) or self.cancel_button_rect.contains(point):
            self.setCursor(Qt.CursorShape.PointingHandCursor); return
        mode = self.get_adjust_mode(point)
        cursors = {"top_left": Qt.CursorShape.SizeFDiagCursor, "bottom_right": Qt.CursorShape.SizeFDiagCursor, "top_right": Qt.CursorShape.SizeBDiagCursor, "bottom_left": Qt.CursorShape.SizeBDiagCursor, "left": Qt.CursorShape.SizeHorCursor, "right": Qt.CursorShape.SizeHorCursor, "top": Qt.CursorShape.SizeVerCursor, "bottom": Qt.CursorShape.SizeVerCursor, "move": Qt.CursorShape.SizeAllCursor}
        self.setCursor(cursors.get(mode, Qt.CursorShape.CrossCursor))


    def draw_editor_magnifier(self, painter, img_rect):
        if self.mouse_pos.isNull() or not img_rect.contains(self.mouse_pos):
            return

        img_point = self.widget_to_image_point(self.mouse_pos)
        if img_point is None:
            return

        zoom_size = 150
        source_size = max(18, int(zoom_size / max(1, self.zoom_factor)))

        x0 = max(0, img_point.x() - source_size // 2)
        y0 = max(0, img_point.y() - source_size // 2)
        x1 = min(self.original_pixmap.width(), x0 + source_size)
        y1 = min(self.original_pixmap.height(), y0 + source_size)

        if x1 <= x0 or y1 <= y0:
            return

        source = QRect(x0, y0, x1 - x0, y1 - y0)

        target_x = self.mouse_pos.x() + 18
        target_y = self.mouse_pos.y() + 18

        if target_x + zoom_size > self.width():
            target_x = self.mouse_pos.x() - zoom_size - 18
        if target_y + zoom_size > self.height():
            target_y = self.mouse_pos.y() - zoom_size - 18

        target = QRect(target_x, target_y, zoom_size, zoom_size)

        painter.setPen(QPen(QColor(0, 0, 0, 230), 2))
        painter.setBrush(QColor(255, 255, 255, 245))
        painter.drawRect(target.adjusted(-4, -4, 4, 4))
        painter.drawPixmap(target, self.original_pixmap, source)

        painter.setPen(QPen(QColor(0, 0, 0, 180), 1, Qt.PenStyle.DashLine))
        painter.drawLine(target.center().x(), target.top(), target.center().x(), target.bottom())
        painter.drawLine(target.left(), target.center().y(), target.right(), target.center().y())

    def mousePressEvent(self, event):
        if event.button() != Qt.MouseButton.LeftButton:
            return
        point = event.position().toPoint()
        if self.selection_rect.isValid():
            if self.ok_button_rect.contains(point):
                self.confirm_selection(); return
            if self.cancel_button_rect.contains(point):
                self.cancel_selection(); return
            mode = self.get_adjust_mode(point)
            if mode:
                self.is_adjusting = True
                self.adjust_mode = mode
                self.last_mouse_pos = point
                return
        if self.selection_rect.isValid():
            # Com área já selecionada, clique fora não reinicia nem quebra a tela.
            # O usuário deve ajustar pelas bordas, clicar OK, Cancelar, Enter ou Esc.
            self.update()
            return

        self.start_point = point
        self.end_point = point
        self.selection_rect = QRect()
        self.is_selecting = True
        self.update()

    def mouseMoveEvent(self, event):
        point = event.position().toPoint()
        self.mouse_pos = point
        if self.is_selecting:
            self.end_point = point
            self.update(); return
        if self.is_adjusting:
            self.adjust_selection(point)
            self.last_mouse_pos = point
            self.update(); return
        self.update_cursor(point)

    def leaveEvent(self, event):
        self.mouse_pos = QPoint()
        self.update()

    def mouseReleaseEvent(self, event):
        if event.button() != Qt.MouseButton.LeftButton:
            return
        if self.is_selecting:
            self.is_selecting = False
            rect = QRect(self.start_point, self.end_point).normalized()
            self.selection_rect = rect if rect.width() >= self.MIN_SIZE and rect.height() >= self.MIN_SIZE else QRect()
            self.update(); return
        if self.is_adjusting:
            self.is_adjusting = False
            self.adjust_mode = None
            self.selection_rect = self.selection_rect.normalized()
            self.update()

    def mouseDoubleClickEvent(self, event):
        point = event.position().toPoint()
        if self.selection_rect.isValid() and self.selection_rect.contains(point):
            self.confirm_selection()

    def adjust_selection(self, point):
        rect = QRect(self.selection_rect)
        dx, dy = point.x() - self.last_mouse_pos.x(), point.y() - self.last_mouse_pos.y()
        mode = self.adjust_mode
        if mode == "move":
            rect.translate(dx, dy)
            if rect.left() < 0: rect.moveLeft(0)
            if rect.top() < 0: rect.moveTop(0)
            if rect.right() > self.width(): rect.moveRight(self.width())
            if rect.bottom() > self.height(): rect.moveBottom(self.height())
        else:
            if "left" in mode: rect.setLeft(point.x())
            if "right" in mode: rect.setRight(point.x())
            if "top" in mode: rect.setTop(point.y())
            if "bottom" in mode: rect.setBottom(point.y())
            rect = rect.normalized()
            if rect.width() < self.MIN_SIZE: rect.setWidth(self.MIN_SIZE)
            if rect.height() < self.MIN_SIZE: rect.setHeight(self.MIN_SIZE)
            rect = rect.intersected(self.rect())
        self.selection_rect = rect

    def confirm_selection(self):
        rect = self.selection_rect.normalized()
        if not rect.isValid() or rect.width() < self.MIN_SIZE or rect.height() < self.MIN_SIZE:
            return
        self.close()
        cropped = self.screenshot.copy(rect)
        editor = EditorWindow(cropped, self.parent_button)
        editor.show()
        editor.force_front()

    def cancel_selection(self):
        self.close()
        if not getattr(self.parent_button, "keep_hidden_after_capture", False):
            self.parent_button.show()
            self.parent_button.force_front()

    def keyPressEvent(self, event):
        if event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            self.confirm_selection(); return
        if event.key() == Qt.Key.Key_Escape:
            self.cancel_selection()

class ImageCanvas(QWidget):
    def __init__(self, pixmap: QPixmap):
        super().__init__()
        self.original_pixmap = pixmap
        self.annotations = []
        self.current_annotation = None
        self.tool = "seta"
        self.annotation_color = QColor(255, 80, 180)
        self.annotation_width = 4
        self.zoom_enabled = False
        self.zoom_factor = 2
        self.mouse_pos = QPoint()
        self.setMinimumSize(420, 300)
        self.setMouseTracking(True)

    def set_tool(self, tool): self.tool = tool
    def set_color(self, color):
        if color.isValid(): self.annotation_color = color; self.update()
    def set_width(self, width): self.annotation_width = width; self.update()

    def set_zoom_enabled(self, enabled):
        self.zoom_enabled = bool(enabled)
        self.update()

    def set_zoom_factor(self, value):
        self.zoom_factor = max(1, int(value))
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.fillRect(self.rect(), QColor(25,25,35))
        scaled = self.scaled_pixmap()
        img_rect = self.image_rect(scaled)
        painter.drawPixmap(img_rect, scaled)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        for ann in self.annotations: self.draw_annotation(painter, img_rect, ann)
        if self.current_annotation: self.draw_annotation(painter, img_rect, self.current_annotation)
        if self.zoom_enabled:
            self.draw_editor_magnifier(painter, img_rect)

    def scaled_pixmap(self):
        return self.original_pixmap.scaled(self.size(), Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.FastTransformation)

    def image_rect(self, scaled):
        return QRect((self.width()-scaled.width())//2, (self.height()-scaled.height())//2, scaled.width(), scaled.height())

    def widget_to_image_point(self, point):
        scaled = self.scaled_pixmap(); rect = self.image_rect(scaled)
        if not rect.contains(point): return None
        return QPoint(int((point.x()-rect.left()) * self.original_pixmap.width()/rect.width()), int((point.y()-rect.top()) * self.original_pixmap.height()/rect.height()))

    def image_to_widget_point(self, img_rect, point):
        return QPoint(img_rect.left() + int(point.x()*img_rect.width()/self.original_pixmap.width()), img_rect.top() + int(point.y()*img_rect.height()/self.original_pixmap.height()))


    def draw_editor_magnifier(self, painter, img_rect):
        if self.mouse_pos.isNull() or not img_rect.contains(self.mouse_pos):
            return

        img_point = self.widget_to_image_point(self.mouse_pos)
        if img_point is None:
            return

        zoom_size = 150
        source_size = max(18, int(zoom_size / max(1, self.zoom_factor)))

        x0 = max(0, img_point.x() - source_size // 2)
        y0 = max(0, img_point.y() - source_size // 2)
        x1 = min(self.original_pixmap.width(), x0 + source_size)
        y1 = min(self.original_pixmap.height(), y0 + source_size)

        if x1 <= x0 or y1 <= y0:
            return

        source = QRect(x0, y0, x1 - x0, y1 - y0)

        target_x = self.mouse_pos.x() + 18
        target_y = self.mouse_pos.y() + 18

        if target_x + zoom_size > self.width():
            target_x = self.mouse_pos.x() - zoom_size - 18
        if target_y + zoom_size > self.height():
            target_y = self.mouse_pos.y() - zoom_size - 18

        target = QRect(target_x, target_y, zoom_size, zoom_size)

        painter.setPen(QPen(QColor(0, 0, 0, 230), 2))
        painter.setBrush(QColor(255, 255, 255, 245))
        painter.drawRect(target.adjusted(-4, -4, 4, 4))
        painter.drawPixmap(target, self.original_pixmap, source)

        painter.setPen(QPen(QColor(0, 0, 0, 180), 1, Qt.PenStyle.DashLine))
        painter.drawLine(target.center().x(), target.top(), target.center().x(), target.bottom())
        painter.drawLine(target.left(), target.center().y(), target.right(), target.center().y())

    def mousePressEvent(self, event):
        if event.button() != Qt.MouseButton.LeftButton: return
        img_point = self.widget_to_image_point(event.position().toPoint())
        if img_point is None: return
        if self.tool == "texto":
            widget_point = event.position().toPoint()
            self.open_text_editor(img_point, widget_point)
            return

        self.current_annotation = {"type":self.tool,"start":img_point,"end":img_point,"color":QColor(self.annotation_color),"width":self.annotation_width}
        self.update()

    def mouseMoveEvent(self, event):
        self.mouse_pos = event.position().toPoint()
        if self.zoom_enabled and not self.current_annotation:
            self.update()
        if self.current_annotation:
            img_point = self.widget_to_image_point(event.position().toPoint())
            if img_point: self.current_annotation["end"] = img_point; self.update()

    def leaveEvent(self, event):
        self.mouse_pos = QPoint()
        self.update()

    def mouseReleaseEvent(self, event):
        if self.current_annotation and event.button() == Qt.MouseButton.LeftButton:
            img_point = self.widget_to_image_point(event.position().toPoint())
            if img_point: self.current_annotation["end"] = img_point
            self.annotations.append(self.current_annotation)
            self.current_annotation = None
            self.update()

    def open_text_editor(self, img_point, widget_point):
        if hasattr(self, "text_editor") and self.text_editor:
            self.text_editor.close()

        self.text_editor = InlineTextEditor(
            parent=self,
            start_text="",
            color=QColor(self.annotation_color),
            font_size=int(SETTINGS.get("text_size", 20)),
            bold=bool(SETTINGS.get("text_bold", True)),
            on_ok=lambda text, size, bold: self.commit_text(img_point, text, size, bold),
        )

        x = max(8, min(widget_point.x(), self.width() - 260))
        y = max(8, min(widget_point.y(), self.height() - 82))
        self.text_editor.move(x, y)
        self.text_editor.show()
        self.text_editor.input.setFocus()

    def commit_text(self, img_point, text, size, bold):
        if text.strip():
            SETTINGS["text_size"] = int(size)
            SETTINGS["text_bold"] = bool(bold)
            save_settings(SETTINGS)
            self.annotations.append({
                "type": "texto",
                "pos": img_point,
                "text": text.strip(),
                "color": QColor(self.annotation_color),
                "width": self.annotation_width,
                "font_size": int(size),
                "bold": bool(bold),
            })
            self.update()


    def draw_annotation(self, painter, img_rect, ann):
        if ann["type"] == "seta": self.draw_arrow(painter, img_rect, ann)
        elif ann["type"] == "retangulo": self.draw_rect(painter, img_rect, ann)
        elif ann["type"] == "highlight": self.draw_highlight(painter, img_rect, ann)
        elif ann["type"] == "blur": self.draw_blur_preview(painter, img_rect, ann)
        elif ann["type"] == "texto": self.draw_text(painter, img_rect, ann)


    def draw_arrow(self, painter, img_rect, ann):
        start = self.image_to_widget_point(img_rect, ann["start"]); end = self.image_to_widget_point(img_rect, ann["end"])
        pen = QPen(ann["color"], ann["width"]); pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        painter.setPen(pen); painter.setBrush(ann["color"]); painter.drawLine(start,end)
        dx,dy=end.x()-start.x(),end.y()-start.y(); length=max((dx*dx+dy*dy)**0.5,1)
        ux,uy=dx/length,dy/length; size=max(10,ann["width"]*4)
        left=QPoint(int(end.x()-size*ux-size*.55*uy), int(end.y()-size*uy+size*.55*ux))
        right=QPoint(int(end.x()-size*ux+size*.55*uy), int(end.y()-size*uy-size*.55*ux))
        painter.drawPolygon(QPolygonF([end,left,right]))

    def draw_rect(self,painter,img_rect,ann):
        rect=QRect(self.image_to_widget_point(img_rect,ann["start"]), self.image_to_widget_point(img_rect,ann["end"])).normalized()
        painter.setPen(QPen(ann["color"], ann["width"])); painter.setBrush(Qt.BrushStyle.NoBrush); painter.drawRect(rect)

    def draw_highlight(self,painter,img_rect,ann):
        rect=QRect(self.image_to_widget_point(img_rect,ann["start"]), self.image_to_widget_point(img_rect,ann["end"])).normalized()
        color=QColor(ann["color"]); color.setAlpha(38); painter.fillRect(rect,color)
        painter.setPen(QPen(ann["color"], max(1,ann["width"]//2))); painter.drawRect(rect)

    def draw_blur_preview(self,painter,img_rect,ann):
        rect=QRect(self.image_to_widget_point(img_rect,ann["start"]), self.image_to_widget_point(img_rect,ann["end"])).normalized()
        painter.fillRect(rect,QColor(0,0,0,80)); painter.setPen(QPen(QColor(255,255,255,180),1,Qt.PenStyle.DashLine)); painter.drawRect(rect); painter.drawText(rect,Qt.AlignmentFlag.AlignCenter,"BLUR")

    def draw_text(self,painter,img_rect,ann):
        pos=self.image_to_widget_point(img_rect,ann["pos"])
        font_size = int(ann.get("font_size", max(10, ann.get("width", 4)*3)))
        weight = QFont.Weight.Bold if ann.get("bold", True) else QFont.Weight.Normal
        painter.setFont(QFont("Arial", font_size, weight))
        painter.setPen(ann["color"])
        painter.drawText(pos, ann["text"])

    def undo(self):
        if self.annotations: self.annotations.pop(); self.update()
    def clear_annotations(self): self.annotations.clear(); self.update()


    def annotation_anchor(self, ann):
        if ann.get("type") == "texto":
            return QPoint(ann.get("pos", QPoint(8, 8)))

        if "start" in ann:
            return QPoint(ann["start"])

        return QPoint(8, 8)

    def numbered_report_pixmap(self):
        result = self.final_pixmap()
        painter = QPainter(result)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        for index, ann in enumerate(self.annotations, start=1):
            anchor = self.annotation_anchor(ann)
            x = max(10, min(anchor.x(), result.width() - 24))
            y = max(10, min(anchor.y(), result.height() - 24))

            circle_rect = QRect(x - 10, y - 10, 22, 22)

            painter.setPen(QPen(QColor(255, 255, 255), 2))
            painter.setBrush(QColor(0, 0, 0, 230))
            painter.drawEllipse(circle_rect)

            painter.setPen(QColor(255, 255, 255))
            painter.setFont(QFont("Arial", 9, QFont.Weight.Bold))
            painter.drawText(circle_rect, Qt.AlignmentFlag.AlignCenter, str(index))

        painter.end()
        return result

    def final_pixmap(self):
        result = QPixmap(self.original_pixmap)
        image = fromqpixmap(result).convert("RGBA")
        for ann in self.annotations:
            if ann["type"] == "blur":
                x0=min(ann["start"].x(),ann["end"].x()); y0=min(ann["start"].y(),ann["end"].y())
                x1=max(ann["start"].x(),ann["end"].x()); y1=max(ann["start"].y(),ann["end"].y())
                if x1-x0>2 and y1-y0>2:
                    region=image.crop((x0,y0,x1,y1)); image.paste(region.filter(ImageFilter.GaussianBlur(radius=8)), (x0,y0))
        result = QPixmap.fromImage(ImageQt(image))
        painter = QPainter(result); painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        img_rect=QRect(0,0,result.width(),result.height())
        for ann in self.annotations:
            if ann["type"] != "blur": self.draw_annotation(painter,img_rect,ann)
        painter.end()
        return result


class QAReportDialog(QDialog):
    def __init__(self, annotations, parent=None):
        super().__init__(parent)
        self.setWindowTitle(f"{APP_NAME} - QA Report")
        self.setWindowFlags(Qt.WindowType.WindowStaysOnTopHint | Qt.WindowType.Tool)

        if resource_exists(ICON_PATH):
            self.setWindowIcon(QIcon(ICON_PATH))

        self.annotations = annotations
        self.result_data = None
        self.rows = []

        self.project_input = QLineEdit()
        self.project_input.setPlaceholderText("Ex: Email Santander / Campanha 106521")

        self.qa_input = QLineEdit()
        self.qa_input.setPlaceholderText("Nome do QA")

        intro = QLabel("Preencha somente o necessário. Cada marcação vira um item do relatório.")
        intro.setWordWrap(True)

        form = QGridLayout()
        form.setHorizontalSpacing(8)
        form.setVerticalSpacing(6)

        form.addWidget(QLabel("Projeto:"), 0, 0)
        form.addWidget(self.project_input, 0, 1, 1, 3)
        form.addWidget(QLabel("QA:"), 1, 0)
        form.addWidget(self.qa_input, 1, 1, 1, 3)

        line = 2

        if not annotations:
            empty = QLabel("Nenhuma marcação encontrada. O relatório será gerado apenas com a imagem.")
            empty.setWordWrap(True)
            form.addWidget(empty, line, 0, 1, 4)
        else:
            for index, annotation in enumerate(annotations, start=1):
                ann_type = annotation.get("type", "marcação")

                title = QLineEdit()
                title.setPlaceholderText(f"Resumo do bug #{index}")
                title.setText(self.default_title(ann_type, index))

                desc = QLineEdit()
                desc.setPlaceholderText("Descrição rápida / comportamento esperado")

                form.addWidget(QLabel(f"#{index} {ann_type}"), line, 0)
                form.addWidget(title, line, 1)
                form.addWidget(desc, line, 2, 1, 2)

                self.rows.append({
                    "index": index,
                    "type": ann_type,
                    "title": title,
                    "description": desc,
                })

                line += 1

        scroll_content = QWidget()
        scroll_content.setLayout(form)

        scroll = QScrollArea()
        scroll.setWidget(scroll_content)
        scroll.setWidgetResizable(True)
        scroll.setMinimumHeight(260)

        ok_btn = QPushButton("Gerar report")
        cancel_btn = QPushButton("Cancelar")

        ok_btn.clicked.connect(self.accept_report)
        cancel_btn.clicked.connect(self.reject)

        buttons = QHBoxLayout()
        buttons.addStretch()
        buttons.addWidget(ok_btn)
        buttons.addWidget(cancel_btn)

        layout = QVBoxLayout()
        layout.addWidget(intro)
        layout.addWidget(scroll)
        layout.addLayout(buttons)

        self.setLayout(layout)
        self.resize(820, 420)

    def default_title(self, ann_type, index):
        mapping = {
            "seta": "Ponto visual indicado",
            "retangulo": "Área com possível divergência",
            "highlight": "Área destacada para revisão",
            "blur": "Dado sensível ocultado",
            "texto": "Observação adicionada",

        }
        return mapping.get(ann_type, f"Marcação #{index}")

    def accept_report(self):
        items = []

        for row in self.rows:
            items.append({
                "index": row["index"],
                "type": row["type"],
                "title": row["title"].text().strip(),
                "description": row["description"].text().strip(),
            })

        self.result_data = {
            "project": self.project_input.text().strip(),
            "qa": self.qa_input.text().strip(),
            "items": items,
        }

        self.accept()

class EditorWindow(QWidget):
    def __init__(self, pixmap: QPixmap, parent_button):
        super().__init__()
        self.parent_button = parent_button
        self.setWindowTitle(APP_NAME)
        self.setWindowFlags(Qt.WindowType.WindowStaysOnTopHint | Qt.WindowType.Tool)
        if resource_exists(ICON_PATH): self.setWindowIcon(QIcon(ICON_PATH))
        self.canvas = ImageCanvas(pixmap)

        self.tool_combo=QComboBox(); self.tool_combo.addItems(["seta","retangulo","highlight","blur","texto"]); self.tool_combo.currentTextChanged.connect(self.canvas.set_tool)
        self.format_combo=QComboBox(); self.format_combo.addItems(["PNG otimizado","PNG ultra compressão","JPG qualidade alta","WEBP leve"])
        idx=self.format_combo.findText(SETTINGS.get("format","PNG otimizado"))
        if idx>=0: self.format_combo.setCurrentIndex(idx)
        self.quality_slider=QSlider(Qt.Orientation.Horizontal); self.quality_slider.setMinimum(30); self.quality_slider.setMaximum(100); self.quality_slider.setValue(int(SETTINGS.get("quality",80))); self.quality_slider.setMinimumWidth(150)
        self.quality_label=QLabel(f"Qualidade: {self.quality_slider.value()}%  |  100% = sem perda"); self.quality_label.setMinimumWidth(160); self.quality_slider.valueChanged.connect(lambda v:self.quality_label.setText(f"Qualidade: {v}%  |  100% = sem perda"))
        self.width_slider=QSlider(Qt.Orientation.Horizontal); self.width_slider.setMinimum(1); self.width_slider.setMaximum(14); self.width_slider.setValue(4); self.width_slider.setMinimumWidth(100); self.width_slider.valueChanged.connect(self.canvas.set_width)

        self.zoom_btn = QPushButton("Lupa OFF")
        self.zoom_btn.setCheckable(True)
        self.zoom_btn.clicked.connect(self.toggle_zoom)

        self.zoom_slider = QSlider(Qt.Orientation.Horizontal)
        self.zoom_slider.setMinimum(2)
        self.zoom_slider.setMaximum(5)
        self.zoom_slider.setValue(2)
        self.zoom_slider.setFixedWidth(80)
        self.zoom_slider.valueChanged.connect(self.canvas.set_zoom_factor)

        color_btn=QPushButton("Cor"); color_btn.clicked.connect(self.choose_color)
        undo_btn=QPushButton("Desfazer"); undo_btn.clicked.connect(self.canvas.undo)
        clear_btn=QPushButton("Limpar"); clear_btn.clicked.connect(self.canvas.clear_annotations)
        copy_btn=QPushButton("Copiar"); copy_btn.clicked.connect(self.copy_to_clipboard)
        save_btn=QPushButton("Salvar"); save_btn.clicked.connect(self.save_image)
        report_btn=QPushButton("QA Report"); report_btn.clicked.connect(self.export_qa_report)
        close_btn=QPushButton("Fechar"); close_btn.clicked.connect(self.close)
        for btn in [color_btn,undo_btn,clear_btn,copy_btn,save_btn,report_btn,self.zoom_btn,close_btn]:
            btn.setMinimumHeight(24)
            btn.setMaximumHeight(28)
            btn.setStyleSheet("""
                QPushButton {
                    padding: 3px 8px;
                    border-radius: 5px;
                    border: 1px solid #999;
                    background: #f7f7f7;
                    font-size: 11px;
                }
                QPushButton:hover {
                    background: #ececec;
                }
            """)

        toolbar_widget=QWidget(); toolbar=QGridLayout(toolbar_widget); toolbar.setContentsMargins(6,6,6,6); toolbar.setHorizontalSpacing(6); toolbar.setVerticalSpacing(6)
        toolbar.addWidget(QLabel("Ferramenta:"),0,0); toolbar.addWidget(self.tool_combo,0,1); toolbar.addWidget(QLabel("Espessura"),0,2); toolbar.addWidget(self.width_slider,0,3); toolbar.addWidget(color_btn,0,4); toolbar.addWidget(undo_btn,0,5); toolbar.addWidget(clear_btn,0,6); toolbar.addWidget(self.zoom_btn,0,7); toolbar.addWidget(QLabel("Zoom"),0,8); toolbar.addWidget(self.zoom_slider,0,9)
        toolbar.addWidget(QLabel("Formato:"),1,0); toolbar.addWidget(self.format_combo,1,1); toolbar.addWidget(self.quality_label,1,2); toolbar.addWidget(self.quality_slider,1,3); toolbar.addWidget(copy_btn,1,4); toolbar.addWidget(save_btn,1,5); toolbar.addWidget(report_btn,1,6); toolbar.addWidget(close_btn,1,7)
        toolbar_scroll=QScrollArea(); toolbar_scroll.setWidget(toolbar_widget); toolbar_scroll.setWidgetResizable(True); toolbar_scroll.setFixedHeight(82); toolbar_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded); toolbar_scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        layout=QVBoxLayout(); layout.addWidget(self.canvas); layout.addWidget(toolbar_scroll); self.setLayout(layout)

        screen=QGuiApplication.primaryScreen().availableGeometry()
        self.resize(min(max(pixmap.width()+80,780),screen.width()-80), min(max(pixmap.height()+150,520),screen.height()-80))
        self.move(screen.center().x()-self.width()//2, screen.center().y()-self.height()//2)
        QShortcut(QKeySequence("Ctrl+C"), self, activated=self.copy_to_clipboard)
        QShortcut(QKeySequence("Ctrl+S"), self, activated=self.save_image)
        QShortcut(QKeySequence("Esc"), self, activated=self.close)

    def force_front(self):
        self.setWindowFlag(Qt.WindowType.WindowStaysOnTopHint, True); self.show(); self.raise_(); self.activateWindow()

    def toggle_zoom(self):
        enabled = self.zoom_btn.isChecked()
        self.zoom_btn.setText("Lupa ON" if enabled else "Lupa OFF")
        self.canvas.set_zoom_enabled(enabled)
        self.canvas.set_zoom_factor(self.zoom_slider.value())

    def choose_color(self):
        color=QColorDialog.getColor(self.canvas.annotation_color,self,"Escolher cor")
        if color.isValid(): self.canvas.set_color(color)

    def copy_to_clipboard(self):
        QGuiApplication.clipboard().setPixmap(self.canvas.final_pixmap()); self.close()


    def save_pixmap_png(self, pixmap, path):
        image = fromqpixmap(pixmap)
        if image.mode not in ("RGB", "RGBA"):
            image = image.convert("RGBA")
        image.save(path, "PNG", optimize=True, compress_level=9)

    def export_qa_report(self):
        dialog = QAReportDialog(self.canvas.annotations, self)

        if dialog.exec() != QDialog.DialogCode.Accepted:
            return

        data = dialog.result_data or {"project": "", "qa": "", "items": []}

        last_dir = Path(SETTINGS.get("last_dir", str(Path.home() / "Desktop")))
        if not last_dir.exists():
            last_dir = Path.home() / "Desktop"

        suggested_dir = last_dir / f"neo-cutter-report_{datetime.now().strftime('%Y%m%d_%H%M%S')}"

        output_dir = QFileDialog.getExistingDirectory(
            self,
            "Escolha a pasta onde salvar o QA Report",
            str(last_dir)
        )

        if not output_dir:
            return

        report_dir = Path(output_dir) / suggested_dir.name
        images_dir = report_dir / "images"

        try:
            images_dir.mkdir(parents=True, exist_ok=True)

            SETTINGS["last_dir"] = str(Path(output_dir))
            save_settings(SETTINGS)

            report_image_name = "captura_marcada.png"
            clean_image_name = "captura_sem_numeracao.png"

            report_image_path = images_dir / report_image_name
            clean_image_path = images_dir / clean_image_name

            self.save_pixmap_png(self.canvas.numbered_report_pixmap(), report_image_path)
            self.save_pixmap_png(self.canvas.final_pixmap(), clean_image_path)

            now = datetime.now().strftime("%d/%m/%Y %H:%M:%S")

            items_html = ""

            if data["items"]:
                for item in data["items"]:
                    title = html.escape(item.get("title") or f"Marcação #{item.get('index')}")
                    description = html.escape(item.get("description") or "Sem descrição informada.")
                    item_type = html.escape(item.get("type") or "marcação")
                    index = item.get("index")

                    items_html += f"""
                    <section class="item">
                        <div class="badge">#{index}</div>
                        <div class="item-content">
                            <h3>{title}</h3>
                            <p class="meta">Tipo: {item_type}</p>
                            <p>{description}</p>
                        </div>
                    </section>
                    """
            else:
                items_html = "<p class='empty'>Nenhuma marcação foi cadastrada neste report.</p>"

            project = html.escape(data.get("project") or "Não informado")
            qa_name = html.escape(data.get("qa") or "Não informado")
            total_items = len(data.get("items", []))

            html_content = f"""<!doctype html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<title>Neo Cutter QA Report</title>
<style>
    body {{
        margin: 0;
        padding: 32px;
        font-family: Arial, Helvetica, sans-serif;
        background: #f3f5f8;
        color: #1d1d1f;
    }}
    .container {{
        max-width: 1100px;
        margin: 0 auto;
        background: #ffffff;
        border-radius: 14px;
        box-shadow: 0 10px 30px rgba(0,0,0,0.12);
        overflow: hidden;
    }}
    header {{
        padding: 24px 28px;
        background: linear-gradient(135deg, #141827, #29304a);
        color: white;
    }}
    header h1 {{
        margin: 0 0 8px;
        font-size: 26px;
    }}
    header p {{
        margin: 3px 0;
        color: #e5e7ef;
    }}
    .content {{
        padding: 28px;
    }}
    .summary {{
        display: grid;
        grid-template-columns: repeat(3, 1fr);
        gap: 12px;
        margin-bottom: 24px;
    }}
    .card {{
        background: #f7f8fb;
        border: 1px solid #e3e5ea;
        border-radius: 10px;
        padding: 14px;
    }}
    .card strong {{
        display: block;
        margin-bottom: 5px;
        color: #33384d;
    }}
    .screenshot {{
        margin: 20px 0 28px;
        border: 1px solid #dcdfe7;
        border-radius: 10px;
        overflow: auto;
        background: #111;
        padding: 12px;
    }}
    .screenshot img {{
        max-width: 100%;
        display: block;
        margin: 0 auto;
    }}
    .item {{
        display: flex;
        gap: 14px;
        padding: 16px;
        border: 1px solid #e4e6eb;
        border-radius: 10px;
        margin-bottom: 12px;
        background: #fff;
    }}
    .badge {{
        min-width: 34px;
        height: 34px;
        border-radius: 50%;
        background: #111827;
        color: white;
        display: flex;
        align-items: center;
        justify-content: center;
        font-weight: bold;
    }}
    .item h3 {{
        margin: 0 0 6px;
        font-size: 17px;
    }}
    .item p {{
        margin: 4px 0;
        line-height: 1.4;
    }}
    .meta {{
        color: #677085;
        font-size: 13px;
    }}
    footer {{
        padding: 18px 28px;
        background: #f7f8fb;
        color: #5d6679;
        font-size: 13px;
        border-top: 1px solid #e4e6eb;
    }}
    .empty {{
        color: #777;
        font-style: italic;
    }}
</style>
</head>
<body>
<div class="container">
<header>
    <h1>Neo Cutter QA Report</h1>
    <p>Relatório visual gerado localmente pelo Neo Cutter.</p>
</header>

<div class="content">
    <div class="summary">
        <div class="card"><strong>Projeto</strong>{project}</div>
        <div class="card"><strong>QA</strong>{qa_name}</div>
        <div class="card"><strong>Data</strong>{now}</div>
    </div>

    <div class="card"><strong>Total de marcações</strong>{total_items}</div>

    <div class="screenshot">
        <img src="images/{report_image_name}" alt="Screenshot marcado">
    </div>

    <h2>Apontamentos</h2>
    {items_html}
</div>

<footer>
    Desenvolvido por Neandro Avelino — LinkedIn: https://www.linkedin.com/in/neandro-avelino/
    <br>
    O Neo Cutter opera localmente e não envia imagens ou dados para servidores externos.
</footer>
</div>
</body>
</html>
"""

            report_path = report_dir / "report.html"
            report_path.write_text(html_content, encoding="utf-8")

            try:
                os.startfile(report_path)
            except Exception:
                os.startfile(report_dir)

            QMessageBox.information(
                self,
                APP_NAME,
                f"QA Report gerado com sucesso:\n{report_path}"
            )

        except Exception as exc:
            QMessageBox.critical(self, APP_NAME, f"Erro ao gerar QA Report:\n{exc}")

    def save_image(self):
        selected = self.format_combo.currentText()
        is_jpg = selected.startswith("JPG")
        is_webp = selected.startswith("WEBP")
        ext = "jpg" if is_jpg else "webp" if is_webp else "png"

        default_name = f"neo-cutter_{datetime.now().strftime('%Y%m%d_%H%M%S')}.{ext}"
        last_dir = Path(SETTINGS.get("last_dir", str(Path.home() / "Desktop")))
        if not last_dir.exists():
            last_dir = Path.home() / "Desktop"

        file_path, _ = QFileDialog.getSaveFileName(
            self,
            "Salvar captura",
            str(last_dir / default_name),
            "PNG (*.png);;JPG (*.jpg *.jpeg);;WEBP (*.webp)"
        )

        if not file_path:
            return

        try:
            quality = int(self.quality_slider.value())
            SETTINGS["last_dir"] = str(Path(file_path).parent)
            SETTINGS["format"] = selected
            SETTINGS["quality"] = quality
            save_settings(SETTINGS)

            image = fromqpixmap(self.canvas.final_pixmap())
            if image.mode not in ("RGB", "RGBA"):
                image = image.convert("RGBA")

            if is_jpg:
                # JPG nunca é 100% lossless, mas em 100 usamos a configuração máxima
                # possível para preservar qualidade visual: quality=100 e subsampling=0.
                image.convert("RGB").save(
                    file_path,
                    "JPEG",
                    quality=100 if quality == 100 else quality,
                    optimize=True,
                    progressive=True,
                    subsampling=0 if quality >= 90 else 2,
                )

            elif is_webp:
                if quality == 100:
                    # 100% em WEBP = lossless real.
                    image.save(
                        file_path,
                        "WEBP",
                        lossless=True,
                        method=6,
                    )
                else:
                    image.save(
                        file_path,
                        "WEBP",
                        lossless=False,
                        quality=quality,
                        method=6,
                    )

            else:
                # 100% em PNG = sem perda: salva lossless e NÃO roda pngquant.
                image.save(
                    file_path,
                    "PNG",
                    optimize=True,
                    compress_level=9,
                )

                if quality < 100:
                    if resource_exists(PNGQUANT_PATH):
                        # Quanto menor o slider, mais agressiva a paletização.
                        # Mantém uma faixa controlada para reduzir peso preservando visual.
                        min_quality = max(30, quality - 10)
                        max_quality = min(99, quality)

                        subprocess.run(
                            [
                                PNGQUANT_PATH,
                                "--force",
                                "--strip",
                                "--ext", ".png",
                                "--quality", f"{min_quality}-{max_quality}",
                                "--speed", "1",
                                file_path,
                            ],
                            check=False,
                            creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0,
                        )
                    else:
                        QMessageBox.warning(
                            self,
                            APP_NAME,
                            "pngquant.exe não encontrado. PNG salvo com compressão padrão sem perda."
                        )

            self.close()

        except Exception as exc:
            QMessageBox.critical(self, APP_NAME, f"Erro ao salvar imagem:\n{exc}")

    def closeEvent(self,event):
        if not getattr(self.parent_button, "keep_hidden_after_capture", False):
            self.parent_button.show()
            self.parent_button.force_front()
        event.accept()

if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    app.setQuitOnLastWindowClosed(False)
    if resource_exists(ICON_PATH):
        app.setWindowIcon(QIcon(ICON_PATH))
    window = FloatingButton()
    window.show()
    window.force_front()
    sys.exit(app.exec())
