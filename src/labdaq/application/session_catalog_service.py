"""Resilient, bounded-metadata session catalog for DAQ-M09."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from typing import TYPE_CHECKING

from labdaq.errors import LabDAQError
from labdaq.ports.session import Recoverability, SessionCompletionState, VerificationLevel

if TYPE_CHECKING:
    from pathlib import Path

    from labdaq.ports.session import (
        SessionCatalogPort,
        SessionDiscardPort,
        SessionReaderPort,
        SessionSummary,
    )


@dataclass(frozen=True, slots=True)
class SessionCatalogEntry:
    session_path: Path
    valid: bool
    summary: SessionSummary | None
    error_code: str | None = None
    error_message: str | None = None
    remediation: str | None = None

    @property
    def discardable(self) -> bool:
        return (
            self.valid
            and self.summary is not None
            and self.summary.integrity.recoverability is not Recoverability.ACTIVE_WRITER
            and self.summary.integrity.manifest_state
            in {
                SessionCompletionState.COMPLETED,
                SessionCompletionState.STOPPED,
                SessionCompletionState.FAULTED,
                SessionCompletionState.INTERRUPTED,
                SessionCompletionState.CORRUPT,
            }
        )


@dataclass(frozen=True, slots=True)
class SessionCatalog:
    parent_directory: Path
    entries: tuple[SessionCatalogEntry, ...]
    scanned_at: datetime


class SessionCatalogService:
    def __init__(
        self,
        catalog: SessionCatalogPort,
        reader: SessionReaderPort,
        discarder: SessionDiscardPort | None = None,
    ) -> None:
        self._catalog = catalog
        self._reader = reader
        self._discarder = discarder

    @property
    def can_discard(self) -> bool:
        return self._discarder is not None

    def discard(self, parent: Path, entry: SessionCatalogEntry) -> None:
        if self._discarder is None or not entry.discardable or entry.summary is None:
            raise LabDAQError(
                "Select a finalized LabDAQ session to discard.",
                code="DAQ.STORAGE.SESSION_NOT_DISCARDABLE",
            )
        self._discarder.discard_session(
            parent, entry.session_path, session_id=entry.summary.session_id
        )

    def scan(self, parent: Path) -> SessionCatalog:
        entries: list[SessionCatalogEntry] = []
        for path in self._catalog.discover_session_paths(parent):
            try:
                summary = self._reader.summarize_session(path, level=VerificationLevel.FAST)
                entries.append(SessionCatalogEntry(path, True, summary))
            except LabDAQError as error:
                entries.append(
                    SessionCatalogEntry(
                        path,
                        False,
                        None,
                        error.code,
                        error.message,
                        error.remediation,
                    )
                )
            except Exception:
                entries.append(
                    SessionCatalogEntry(
                        path,
                        False,
                        None,
                        "DAQ.SESSION.CATALOG_ENTRY_INVALID",
                        "The session metadata could not be summarized.",
                        "Preserve the directory and inspect its manifest and diagnostics.",
                    )
                )
        valid = sorted(
            (entry for entry in entries if entry.valid and entry.summary is not None),
            key=lambda entry: (
                (
                    entry.summary.started_at
                    if entry.summary is not None
                    else datetime.min.replace(tzinfo=UTC)
                ),
                entry.session_path.name.casefold(),
            ),
            reverse=True,
        )
        invalid = sorted(
            (entry for entry in entries if not entry.valid),
            key=lambda entry: entry.session_path.name.casefold(),
        )
        return SessionCatalog(parent.absolute(), tuple((*valid, *invalid)), datetime.now(UTC))
