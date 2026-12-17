# -*- coding: utf-8 -*-
"""Inspection preview for Work Log CSV imports."""

from pathlib import Path

from qgis.PyQt.QtCore import Qt
from qgis.PyQt.QtWidgets import (
    QAbstractItemView, QCheckBox, QDialog, QDialogButtonBox, QFormLayout,
    QHeaderView, QLabel, QLineEdit, QTableWidget, QTableWidgetItem, QVBoxLayout,
)


class CSVImportDialog(QDialog):
    def __init__(self, parsed, parent=None):
        super().__init__(parent)
        self.parsed = parsed
        self.setWindowTitle("Inspect and import Work Log CSV")
        self.resize(920, 580)

        layout = QVBoxLayout(self)
        start, end = parsed.date_range
        summary = QLabel(
            "<b>{}</b><br>{} entries · {} source project(s) · {} to {}".format(
                Path(parsed.path).name, len(parsed.entries), len(parsed.project_names),
                (start or "")[:10], (end or "")[:10],
            )
        )
        summary.setTextFormat(Qt.TextFormat.RichText)
        layout.addWidget(summary)

        note = QLabel(
            "Entries will be copied into separate inspection projects. The CSV contains "
            "workflow names only, so workflow definitions, steps and attachments cannot be imported."
        )
        note.setWordWrap(True)
        layout.addWidget(note)

        form = QFormLayout()
        self.prefix_edit = QLineEdit("Imported")
        self.prefix_edit.setToolTip("For example: Imported — My Project")
        form.addRow("Destination project prefix:", self.prefix_edit)
        layout.addLayout(form)

        self.skip_duplicates = QCheckBox("Skip exact duplicate entries")
        self.skip_duplicates.setChecked(True)
        layout.addWidget(self.skip_duplicates)

        self.table = QTableWidget(0, 6)
        self.table.setHorizontalHeaderLabels(
            ["Timestamp", "Source project", "User", "Work class", "Minutes", "Title"]
        )
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        for entry in parsed.entries[:200]:
            row = self.table.rowCount()
            self.table.insertRow(row)
            values = (entry.timestamp, entry.project_name, entry.user_name, entry.category,
                      "" if entry.duration_minutes is None else str(entry.duration_minutes), entry.title)
            for column, value in enumerate(values):
                self.table.setItem(row, column, QTableWidgetItem(value))
        header = self.table.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(5, QHeaderView.ResizeMode.Stretch)
        layout.addWidget(self.table, 1)
        if len(parsed.entries) > 200:
            layout.addWidget(QLabel("Preview shows the first 200 entries; all validated entries will be imported."))

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Cancel | QDialogButtonBox.StandardButton.Ok
        )
        buttons.button(QDialogButtonBox.StandardButton.Ok).setText("Import entries")
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def destination_prefix(self):
        return self.prefix_edit.text().strip() or "Imported"

    def should_skip_duplicates(self):
        return self.skip_duplicates.isChecked()
