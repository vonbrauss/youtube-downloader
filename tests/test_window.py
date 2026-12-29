from pathlib import Path
import subprocess

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QDialog

from downloader.model import Job, Settings, Storage
from downloader.settings_dialog import SettingsDialog
from downloader.system import ToolStatus, find_tool
from downloader.theme import STYLE
from downloader.window import JobRow, MainWindow


def test_window_queue_and_settings(app, tmp_path):
    app.setStyleSheet(STYLE)
    window = MainWindow(Storage(tmp_path), check_system=False)
    window.tool_status = ToolStatus(executable="/fake", ready=True)
    window.controller.executable = "/fake"
    window.show()
    app.processEvents()
    window.link_input.setPlainText("https://example.com/a\nhttps://example.com/b\nhttps://example.com/a")
    window.add_links()
    app.processEvents()
    assert len(window.jobs) == 2
    assert window.queue.count() == 2
    assert window.start.isEnabled()
    window.controller.cancel(window.jobs[0])
    window.retry_failed()
    assert window.jobs[0].status == "Queued"
    window.save_state()
    assert len(Storage(tmp_path).read("queue.json", [])) == 2
    window.close()


def test_settings_option_search_and_round_trip(app, tmp_path):
    executable = find_tool("yt-dlp")
    help_text = subprocess.check_output([executable, "--ignore-config", "--help"], text=True) if executable else "  Network Options:\n    --proxy URL                    Use this proxy\n"
    dialog = SettingsDialog(Settings(destination=str(tmp_path)), help_text, executable or "yt-dlp")
    dialog.search.setText("--proxy")
    assert dialog.option_list.count() >= 1
    index = next(i for i in range(dialog.option_list.count()) if dialog.option_list.item(i).data(Qt.ItemDataRole.UserRole).flag == "--proxy")
    dialog.option_list.setCurrentRow(index)
    dialog.option_value.setText('"http://127.0.0.1:8080"')
    dialog.insert_option()
    assert '--proxy "http://127.0.0.1:8080"' in dialog.controls["extra"].toPlainText()
    dialog.save()
    assert dialog.result() == QDialog.DialogCode.Accepted
    assert dialog.result_settings.destination == str(tmp_path)


def test_queue_row_displays_selected_resolution(app):
    row = JobRow(Job("https://example.com", resolution="1920x1080"))
    row.show()
    app.processEvents()
    assert row.quality.text() == "Selected 1920×1080"
    assert row.quality.isVisible()


def test_settings_pages_keep_dark_background(app):
    from PySide6.QtGui import QColor, QPalette

    original_palette = app.palette()
    original_style = app.styleSheet()
    try:
        for background in ("#ffffff", "#303030"):
            palette = QPalette(original_palette)
            palette.setColor(QPalette.ColorRole.Window, QColor(background))
            app.setPalette(palette)
            app.setStyleSheet(STYLE)
            dialog = SettingsDialog(Settings(), "", "")
            dialog.show()
            for index in range(dialog.tabs.count()):
                dialog.tabs.setCurrentIndex(index)
                app.processEvents()
                # Sample the empty margin inside each rendered page.
                image = dialog.tabs.currentWidget().grab().toImage()
                assert image.pixelColor(8, 8).name() == "#1a202a"
            dialog.close()
    finally:
        app.setPalette(original_palette)
        app.setStyleSheet(original_style)
