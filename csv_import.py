# -*- coding: utf-8 -*-
"""Parse TA Work Log CSV exports without requiring QGIS."""

from __future__ import annotations

import csv
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import List, Optional


REQUIRED_COLUMNS = {"timestamp", "project_name", "category"}
TIMESTAMP_FORMATS = (
    "%Y-%m-%d %H:%M:%S",
    "%Y-%m-%dT%H:%M:%S",
    "%Y-%m-%d %H:%M",
    "%Y-%m-%dT%H:%M",
    "%Y-%m-%d",
)


class CSVImportError(ValueError):
    """Raised when a file is not a recognisable Work Log export."""


@dataclass(frozen=True)
class ImportedEntry:
    line_number: int
    timestamp: str
    project_name: str
    user_name: str
    category: str
    duration_minutes: Optional[int]
    title: str
    description: str
    tags: str
    workflow_name: str
    workflow_version: str


@dataclass(frozen=True)
class ParsedWorkLogCSV:
    path: str
    entries: List[ImportedEntry]

    @property
    def project_names(self) -> List[str]:
        return sorted({row.project_name for row in self.entries}, key=str.casefold)

    @property
    def date_range(self):
        values = [row.timestamp for row in self.entries]
        return (min(values), max(values)) if values else (None, None)


def _clean(value) -> str:
    return (value or "").replace("\x00", "").strip()


def _timestamp(value: str, line_number: int) -> str:
    raw = _clean(value)
    for fmt in TIMESTAMP_FORMATS:
        try:
            # Store the plugin's native local timestamp format. EntryDialog in
            # older releases only recognised the space separator, so retaining
            # ISO's equivalent ``T`` could make an imported entry appear as now.
            return datetime.strptime(raw, fmt).strftime("%Y-%m-%d %H:%M:%S")
        except ValueError:
            continue
    raise CSVImportError("Line {} has an invalid timestamp: {}".format(line_number, raw or "(blank)"))


def _duration(row, line_number: int) -> Optional[int]:
    raw_minutes = _clean(row.get("duration_minutes"))
    raw_hours = _clean(row.get("hours"))
    try:
        if raw_minutes:
            value = int(round(float(raw_minutes)))
        elif raw_hours:
            value = int(round(float(raw_hours) * 60))
        else:
            return None
    except ValueError as exc:
        raise CSVImportError("Line {} has an invalid duration.".format(line_number)) from exc
    if value < 0:
        raise CSVImportError("Line {} has a negative duration.".format(line_number))
    return value


def parse_worklog_csv(path: str) -> ParsedWorkLogCSV:
    """Read and validate a Work Log CSV export."""
    source = Path(path)
    try:
        handle = source.open("r", encoding="utf-8-sig", newline="")
    except (OSError, UnicodeError) as exc:
        raise CSVImportError("The CSV could not be opened: {}".format(exc)) from exc

    with handle:
        reader = csv.DictReader(handle)
        columns = {_clean(name).lower() for name in (reader.fieldnames or [])}
        missing = sorted(REQUIRED_COLUMNS - columns)
        if missing:
            raise CSVImportError(
                "This is not a recognised Work Log export. Missing column(s): {}".format(
                    ", ".join(missing)
                )
            )
        entries = []
        for line_number, original in enumerate(reader, start=2):
            row = {_clean(key).lower(): value for key, value in original.items() if key is not None}
            if not any(_clean(value) for value in row.values()):
                continue
            entries.append(ImportedEntry(
                line_number=line_number,
                timestamp=_timestamp(row.get("timestamp", ""), line_number),
                project_name=_clean(row.get("project_name")) or "Imported Work Log",
                user_name=_clean(row.get("user_name")),
                category=_clean(row.get("category")) or "Other",
                duration_minutes=_duration(row, line_number),
                title=_clean(row.get("title")),
                description=_clean(row.get("description")),
                tags=_clean(row.get("tags")),
                workflow_name=_clean(row.get("workflow_name")),
                workflow_version=_clean(row.get("workflow_version")),
            ))
    if not entries:
        raise CSVImportError("The CSV contains no Work Log entries.")
    return ParsedWorkLogCSV(str(source), entries)
