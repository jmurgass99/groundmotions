"""
database.py — Interface to ground-motion databases.

Provides a unified high-level API to query and retrieve accelerograms
from public databases. Networked retrieval (PEER NGA-West2, ESM, CESMD)
is presented as documented stubs because all three sites require either
a registered user session or institutional credentials — they cannot be
scraped anonymously. The robust, immediately-usable functionality is:

  * :class:`LocalDatabase` — index a folder of accelerogram files plus
    an optional flat-file CSV of metadata, and query it with a
    :class:`~seismicrecordsjm.filter.RecordFilter`.
  * :class:`PEERDatabase`, :class:`ESMDatabase`, :class:`CESMDDatabase`
    — thin wrappers that load any records already present in the local
    cache and document the manual-download workflow.

Cache layout
------------
``~/.seismicrecordsjm/cache/<source>/<record_id>/<file>``
plus a sibling ``metadata.csv`` flat-file.
"""
from __future__ import annotations
import csv
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable

from .record import SeismicRecord, RecordMetadata
from .parsers import parse_at2, parse_csv, parse_esm
from ._brand import SLUG as _BRAND_SLUG

CACHE_ROOT = Path(
    os.environ.get(f"{_BRAND_SLUG.upper()}_CACHE",
                   Path.home() / f".{_BRAND_SLUG}" / "cache")
)


def ensure_cache(source: str | None = None) -> Path:
    """Create (if needed) and return the cache directory for *source*."""
    target = CACHE_ROOT if source is None else CACHE_ROOT / source
    target.mkdir(parents=True, exist_ok=True)
    return target


# ---------------------------------------------------------------------
# Metadata flat-file
# ---------------------------------------------------------------------
_FLATFILE_FIELDS = (
    "name", "filename", "format", "event", "station", "Mw",
    "Rjb", "Rrup", "vs30", "faulting", "PGA_g", "PGV_cms",
    "duration_D595", "database",
)


def read_flatfile(path: str | Path) -> list[dict]:
    """Read a metadata CSV flat-file. Missing columns default to empty."""
    path = Path(path)
    if not path.exists():
        return []
    with path.open(newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def write_flatfile(path: str | Path, rows: Iterable[dict]) -> Path:
    """Write/overwrite the metadata flat-file."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(_FLATFILE_FIELDS))
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k, "") for k in _FLATFILE_FIELDS})
    return path


def _row_to_metadata(row: dict) -> RecordMetadata:
    def _f(k):
        try:
            return float(row.get(k) or 0.0)
        except ValueError:
            return 0.0
    return RecordMetadata(
        name=row.get("name", "Unknown"),
        event=row.get("event", "Unknown"),
        station=row.get("station", "Unknown"),
        Mw=_f("Mw"), Rjb=_f("Rjb"), Rrup=_f("Rrup"),
        vs30=_f("vs30"), faulting=row.get("faulting", "unknown"),
        PGA_g=_f("PGA_g"), PGV_cms=_f("PGV_cms"),
        duration_D595=_f("duration_D595"),
        database=row.get("database", "unknown"),
    )


# ---------------------------------------------------------------------
# Local on-disk database
# ---------------------------------------------------------------------
@dataclass
class LocalDatabase:
    """
    Index a folder of accelerogram files.

    Parameters
    ----------
    root : Path
        Directory containing the record files.
    flatfile : Path, optional
        Optional ``metadata.csv`` (see :func:`write_flatfile`).
    source_tag : str
        Free-text label written to ``metadata.database`` when missing.
    """
    root: Path
    flatfile: Path | None = None
    source_tag: str = "local"
    _entries: list[dict] = field(default_factory=list, init=False)

    def __post_init__(self) -> None:
        self.root = Path(self.root)
        if self.flatfile is None:
            candidate = self.root / "metadata.csv"
            if candidate.exists():
                self.flatfile = candidate
        if self.flatfile and Path(self.flatfile).exists():
            self._entries = read_flatfile(self.flatfile)
        else:
            self._entries = self._scan_folder()

    # ---- discovery -----------------------------------------------------
    def _scan_folder(self) -> list[dict]:
        entries: list[dict] = []
        if not self.root.exists():
            return entries
        for p in sorted(self.root.rglob("*")):
            if not p.is_file():
                continue
            fmt = self._infer_format(p)
            if fmt is None:
                continue
            entries.append({
                "name":     p.stem,
                "filename": str(p.relative_to(self.root)),
                "format":   fmt,
                "database": self.source_tag,
            })
        return entries

    @staticmethod
    def _infer_format(p: Path) -> str | None:
        s = p.suffix.lower()
        if s in (".at2", ".at1"):
            return "at2"
        if s in (".csv", ".txt"):
            return "csv"
        if s in (".asc", ".dat"):
            return "esm"
        return None

    # ---- queries -------------------------------------------------------
    def __len__(self) -> int:
        return len(self._entries)

    def list_records(self) -> list[dict]:
        return list(self._entries)

    def load(self, name_or_index: str | int) -> SeismicRecord:
        """Load a single record by index or by name."""
        if isinstance(name_or_index, int):
            row = self._entries[name_or_index]
        else:
            row = next((e for e in self._entries
                        if e.get("name") == name_or_index), None)
            if row is None:
                raise KeyError(f"Record '{name_or_index}' not in database")
        return self._load_row(row)

    def load_all(self) -> list[SeismicRecord]:
        return [self._load_row(r) for r in self._entries]

    def query(self, filt) -> list[SeismicRecord]:
        """Return records whose metadata matches a ``RecordFilter``."""
        out = []
        for row in self._entries:
            meta = _row_to_metadata(row)
            if filt.matches(meta):
                out.append(self._load_row(row))
        return out

    # ---- internals -----------------------------------------------------
    def _load_row(self, row: dict) -> SeismicRecord:
        path = self.root / row["filename"]
        meta = _row_to_metadata(row) if row.get("Mw") else None
        fmt  = row.get("format", self._infer_format(path) or "csv")
        if fmt == "at2":
            return parse_at2(path, metadata=meta)
        if fmt == "esm":
            return parse_esm(path, metadata=meta)
        return parse_csv(path, metadata=meta)


# ---------------------------------------------------------------------
# Remote database stubs (download not implemented — see docstrings)
# ---------------------------------------------------------------------
class _RemoteDatabaseStub(LocalDatabase):
    """Common base for not-yet-implemented HTTP databases."""

    BASE_URL = ""
    SOURCE   = "remote"

    def __init__(self, cache_dir: Path | None = None) -> None:
        super().__init__(
            root=Path(cache_dir) if cache_dir else ensure_cache(self.SOURCE),
            source_tag=self.SOURCE,
        )

    def search(self, **kwargs) -> list[dict]:
        """
        Remote search — **not implemented**.

        All three target databases (PEER, ESM, CESMD) require an
        authenticated session and do not expose a public REST API
        for bulk record retrieval. Use the official web UI to perform
        the search and download, then drop the files into ``self.root``
        and re-instantiate this object.
        """
        raise NotImplementedError(
            f"Remote search not implemented for {self.SOURCE}. "
            f"Manually download from {self.BASE_URL} and place files in "
            f"{self.root}"
        )

    def fetch(self, record_id: str) -> Path:
        """Download a single record — **not implemented** (see :meth:`search`)."""
        raise NotImplementedError(
            f"Direct fetch from {self.SOURCE} is not implemented. "
            f"Place '{record_id}' in {self.root} manually."
        )


class PEERDatabase(_RemoteDatabaseStub):
    """
    PEER NGA-West2 — https://ngawest2.berkeley.edu/

    Workflow:
      1. Login on the PEER NGA-West2 website.
      2. Build your search (Mw, Rjb, Vs30, ...).
      3. Download the ZIP of selected ``.AT2`` records.
      4. Extract into ``~/.seismicrecordsjm/cache/peer/``.
      5. ``db = PEERDatabase(); records = db.load_all()``.
    """
    BASE_URL = "https://ngawest2.berkeley.edu/"
    SOURCE   = "peer"


class ESMDatabase(_RemoteDatabaseStub):
    """
    ESM — Engineering Strong-Motion database (https://esm-db.eu/).

    ESM offers a token-based web service; future versions of this
    module may implement it via :func:`urllib.request` with the
    ESM access token supplied through ``ESM_TOKEN`` env var.
    FIXME: implement ESM web-service download once a test account is
    available.
    """
    BASE_URL = "https://esm-db.eu/"
    SOURCE   = "esm"


class CESMDDatabase(_RemoteDatabaseStub):
    """
    CESMD — Center for Engineering Strong Motion Data
    (https://strongmotioncenter.org/). Distributes COSMOS V1/V2 ASCII.
    """
    BASE_URL = "https://strongmotioncenter.org/"
    SOURCE   = "cesmd"


__all__ = [
    "CACHE_ROOT", "ensure_cache",
    "read_flatfile", "write_flatfile",
    "LocalDatabase",
    "PEERDatabase", "ESMDatabase", "CESMDDatabase",
]
