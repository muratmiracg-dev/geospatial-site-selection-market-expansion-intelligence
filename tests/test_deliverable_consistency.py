"""The hand-built workbook and deck must quote the scenario results the pipeline commits."""

from __future__ import annotations

import re
import zipfile
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
WORKBOOK = ROOT / "excel/Istanbul_Location_Evaluation_Scenario_Workbook.xlsx"
DECK = ROOT / "presentation/Istanbul_Geospatial_Market_Expansion_Executive_Deck.pptx"
SUMMARIES = ROOT / "artifacts/data/scenario_summaries.csv"


def _scenario_rows() -> dict[str, dict[str, str]]:
    """Read the Scenarios sheet (sheet6) without an Excel dependency."""
    with zipfile.ZipFile(WORKBOOK) as archive:
        xml = archive.read("xl/worksheets/sheet6.xml").decode("utf-8")
    rows: dict[str, dict[str, str]] = {}
    for row_number in range(5, 8):
        cells = dict(re.findall(rf'<x:c r="([A-M]){row_number}"[^>]*><x:v>([^<]*)</x:v>', xml))
        rows[cells["A"]] = cells
    return rows


def test_workbook_scenarios_match_committed_results() -> None:
    summaries = pd.read_csv(SUMMARIES).set_index("scenario")
    rows = _scenario_rows()
    assert set(rows) == set(summaries.index)
    for scenario, expected in summaries.iterrows():
        cells = rows[scenario]
        assert int(cells["E"]) == expected["selected_store_count"], scenario
        assert float(cells["F"]) == pytest.approx(expected["budget_used_try_m"]), scenario
        assert float(cells["K"]) == pytest.approx(
            expected["portfolio_expected_ebit_try_m"], abs=1e-6
        ), scenario
        assert cells["M"] == expected["selected_candidate_ids"], scenario


def test_deck_scenario_table_matches_committed_results() -> None:
    pptx = pytest.importorskip("pptx")
    summaries = pd.read_csv(SUMMARIES).set_index("scenario")
    deck = pptx.Presentation(DECK)
    tables = [
        shape.table
        for slide in deck.slides
        for shape in slide.shapes
        if shape.has_table and shape.table.cell(0, 0).text == "Scenario"
    ]
    assert len(tables) == 1
    for row in list(tables[0].rows)[1:]:
        cells = [cell.text for cell in row.cells]
        expected = summaries.loc[cells[0].lower()]
        assert int(cells[1]) == expected["selected_store_count"], cells[0]
        assert cells[4] == f"TRY {expected['portfolio_expected_ebit_try_m']:.1f}m", cells[0]
