import sys
import os
from pathlib import Path

from PyQt6.QtWidgets import (
    QApplication,
    QMainWindow,
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QPushButton,
    QLabel,
    QFileDialog,
    QListWidget,
    QListWidgetItem,
    QAbstractItemView,
    QMessageBox,
)
from PyQt6.QtCore import Qt, QSize
from PyQt6.QtGui import QIcon, QPixmap, QDragEnterEvent, QDropEvent
from PIL import Image


STYLESHEET = """
QMainWindow {
    background-color: #1e1e2e;
}
QWidget#central {
    background-color: #1e1e2e;
}
QLabel#title {
    color: #cdd6f4;
    font-size: 22px;
    font-weight: 700;
    padding: 8px 0;
}
QLabel#subtitle {
    color: #a6adc8;
    font-size: 13px;
    padding-bottom: 4px;
}
QLabel#status {
    color: #a6adc8;
    font-size: 13px;
    padding: 6px 0;
}
QPushButton {
    border: none;
    border-radius: 8px;
    padding: 10px 20px;
    font-size: 14px;
    font-weight: 600;
    color: #1e1e2e;
}
QPushButton#upload {
    background-color: #89b4fa;
}
QPushButton#upload:hover {
    background-color: #74c7ec;
}
QPushButton#convert {
    background-color: #a6e3a1;
}
QPushButton#convert:hover {
    background-color: #94e2d5;
}
QPushButton#convert:disabled {
    background-color: #45475a;
    color: #6c7086;
}
QPushButton#download {
    background-color: #f9e2af;
}
QPushButton#download:hover {
    background-color: #f5c2e7;
}
QPushButton#download:disabled {
    background-color: #45475a;
    color: #6c7086;
}
QPushButton#clear {
    background-color: #f38ba8;
}
QPushButton#clear:hover {
    background-color: #eba0ac;
}
QPushButton#clear:disabled {
    background-color: #45475a;
    color: #6c7086;
}
QListWidget {
    background-color: #313244;
    border: 2px dashed #585b70;
    border-radius: 10px;
    padding: 8px;
    color: #cdd6f4;
    font-size: 13px;
}
QListWidget::item {
    padding: 6px 4px;
    border-radius: 4px;
}
QListWidget::item:selected {
    background-color: #45475a;
}
QListWidget::item:hover {
    background-color: #3b3d50;
}
"""

IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".bmp", ".gif", ".tiff", ".tif", ".webp"}


class DropListWidget(QListWidget):
    """A QListWidget that accepts file drops."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAcceptDrops(True)
        self.setDragDropMode(QAbstractItemView.DragDropMode.InternalMove)
        self.setDefaultDropAction(Qt.DropAction.MoveAction)

    def dragEnterEvent(self, event: QDragEnterEvent):
        if event.mimeData().hasUrls():
            event.acceptProposedAction()
        else:
            super().dragEnterEvent(event)

    def dragMoveEvent(self, event):
        if event.mimeData().hasUrls():
            event.acceptProposedAction()
        else:
            super().dragMoveEvent(event)

    def dropEvent(self, event: QDropEvent):
        if event.mimeData().hasUrls():
            paths = []
            for url in event.mimeData().urls():
                p = url.toLocalFile()
                if Path(p).suffix.lower() in IMAGE_EXTENSIONS:
                    paths.append(p)
            if paths:
                window = self.window()
                if isinstance(window, MainWindow):
                    window.add_images(paths)
            event.acceptProposedAction()
        else:
            super().dropEvent(event)


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("img2pdf")
        self.setMinimumSize(520, 560)
        self.resize(560, 640)

        self.image_paths: list[str] = []
        self.pdf_data: bytes | None = None

        central = QWidget()
        central.setObjectName("central")
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)
        layout.setContentsMargins(28, 20, 28, 20)
        layout.setSpacing(10)

        # Title
        title = QLabel("Image → PDF Converter")
        title.setObjectName("title")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(title)

        subtitle = QLabel("Upload images, reorder by drag & drop, then convert to a single PDF.")
        subtitle.setObjectName("subtitle")
        subtitle.setAlignment(Qt.AlignmentFlag.AlignCenter)
        subtitle.setWordWrap(True)
        layout.addWidget(subtitle)

        # Buttons row
        btn_row = QHBoxLayout()
        btn_row.setSpacing(10)

        self.upload_btn = QPushButton("Upload Images")
        self.upload_btn.setObjectName("upload")
        self.upload_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.upload_btn.clicked.connect(self.pick_images)
        btn_row.addWidget(self.upload_btn)

        self.clear_btn = QPushButton("Clear All")
        self.clear_btn.setObjectName("clear")
        self.clear_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.clear_btn.setEnabled(False)
        self.clear_btn.clicked.connect(self.clear_images)
        btn_row.addWidget(self.clear_btn)

        layout.addLayout(btn_row)

        # Image list
        self.list_widget = DropListWidget()
        self.list_widget.setMinimumHeight(220)
        self.list_widget.setDragEnabled(True)
        self.list_widget.model().rowsMoved.connect(self.sync_order)
        layout.addWidget(self.list_widget, stretch=1)

        # Status
        self.status_label = QLabel("No images selected.")
        self.status_label.setObjectName("status")
        self.status_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.status_label)

        # Convert & Download row
        action_row = QHBoxLayout()
        action_row.setSpacing(10)

        self.convert_btn = QPushButton("Convert to PDF")
        self.convert_btn.setObjectName("convert")
        self.convert_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.convert_btn.setEnabled(False)
        self.convert_btn.clicked.connect(self.convert_to_pdf)
        action_row.addWidget(self.convert_btn)

        self.download_btn = QPushButton("Download PDF")
        self.download_btn.setObjectName("download")
        self.download_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.download_btn.setEnabled(False)
        self.download_btn.clicked.connect(self.download_pdf)
        action_row.addWidget(self.download_btn)

        layout.addLayout(action_row)

    # ── Image management ──────────────────────────────────────

    def pick_images(self):
        files, _ = QFileDialog.getOpenFileNames(
            self,
            "Select Images",
            "",
            "Images (*.png *.jpg *.jpeg *.bmp *.gif *.tiff *.tif *.webp)",
        )
        if files:
            self.add_images(files)

    def add_images(self, paths: list[str]):
        for p in paths:
            if p not in self.image_paths:
                self.image_paths.append(p)
                item = QListWidgetItem(os.path.basename(p))
                item.setData(Qt.ItemDataRole.UserRole, p)
                icon = QPixmap(p).scaled(
                    48, 48, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation
                )
                item.setIcon(QIcon(icon))
                item.setSizeHint(QSize(0, 52))
                self.list_widget.addItem(item)
        self.pdf_data = None
        self.update_ui_state()

    def clear_images(self):
        self.image_paths.clear()
        self.list_widget.clear()
        self.pdf_data = None
        self.update_ui_state()

    def sync_order(self):
        self.image_paths = [
            self.list_widget.item(i).data(Qt.ItemDataRole.UserRole)
            for i in range(self.list_widget.count())
        ]
        self.pdf_data = None
        self.download_btn.setEnabled(False)

    def update_ui_state(self):
        count = len(self.image_paths)
        has_images = count > 0
        self.clear_btn.setEnabled(has_images)
        self.convert_btn.setEnabled(has_images)
        self.download_btn.setEnabled(self.pdf_data is not None)
        if count == 0:
            self.status_label.setText("No images selected.")
        else:
            self.status_label.setText(f"{count} image{'s' if count != 1 else ''} ready.")

    # ── PDF conversion ────────────────────────────────────────

    def convert_to_pdf(self):
        if not self.image_paths:
            return

        images: list[Image.Image] = []
        for p in self.image_paths:
            try:
                img = Image.open(p)
                if img.mode in ("RGBA", "P", "LA"):
                    img = img.convert("RGB")
                elif img.mode != "RGB":
                    img = img.convert("RGB")
                images.append(img)
            except Exception as exc:
                QMessageBox.warning(self, "Error", f"Cannot open {os.path.basename(p)}:\n{exc}")
                return

        import io

        buf = io.BytesIO()
        if len(images) == 1:
            images[0].save(buf, "PDF")
        else:
            images[0].save(buf, "PDF", save_all=True, append_images=images[1:])
        self.pdf_data = buf.getvalue()

        self.status_label.setText(f"PDF created ({len(self.pdf_data) / 1024:.1f} KB). Ready to download.")
        self.download_btn.setEnabled(True)

    def download_pdf(self):
        if self.pdf_data is None:
            return

        path, _ = QFileDialog.getSaveFileName(
            self, "Save PDF", "output.pdf", "PDF Files (*.pdf)"
        )
        if path:
            with open(path, "wb") as f:
                f.write(self.pdf_data)
            self.status_label.setText(f"Saved to {os.path.basename(path)}")


def main():
    app = QApplication(sys.argv)
    app.setStyleSheet(STYLESHEET)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
