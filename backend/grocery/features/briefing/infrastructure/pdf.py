"""The business briefing as a PDF: figures and rule-based highlights, no AI text."""

import io
from datetime import UTC, datetime
from xml.sax.saxutils import escape

from reportlab.graphics.charts.barcharts import VerticalBarChart
from reportlab.graphics.charts.linecharts import HorizontalLineChart
from reportlab.graphics.shapes import Drawing
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from sqlalchemy.orm import Session

from grocery.features.kpis.infrastructure.board import SqlKpiBoard
from grocery.features.outlook.application.use_cases import ForecastMeasure, ReviewQuarters
from grocery.features.outlook.infrastructure.history import WarehouseSalesHistory
from grocery.features.outlook.infrastructure.models import MODELS
from grocery.features.warehouse.infrastructure.store import DatasetStore

STYLES = getSampleStyleSheet()
DISCLAIMER = (
    "Independent study project, not affiliated with Albert Heijn. Branches and product names are "
    "real; shoppers, receipts, stock and unit costs are simulated. These figures say nothing "
    "about Albert Heijn's actual business."
)
STATUS = {"on_track": "On track", "at_risk": "At risk", "off_track": "Off track",
          "no_data": "No data"}


def _text(value: object, style: str = "BodyText") -> Paragraph:
    return Paragraph(escape(str(value)), STYLES[style])


def _number(value: object, unit: str = "") -> str:
    if value is None:
        return "-"
    if unit == "eur":
        return f"EUR {value:,.2f}" if abs(value) < 1000 else f"EUR {value:,.0f}"
    if unit == "pct":
        return f"{value:.1f}%"
    return f"{value:,.0f}"


def _signed(value: float | None) -> str:
    return "-" if value is None else f"{value:+.1f}%"


def _table(header: list[str], rows: list[list[str]], width: float) -> Table:
    cell = STYLES["BodyText"].clone("cell", fontSize=8, leading=10)
    data = [[Paragraph(f"<b>{escape(h)}</b>", cell) for h in header]]
    data += [[Paragraph(escape(str(v)), cell) for v in row] for row in rows]
    table = Table(data, colWidths=[width / len(header)] * len(header), repeatRows=1)
    table.setStyle(TableStyle([
        ("GRID", (0, 0), (-1, -1), 0.4, colors.lightgrey),
        ("BACKGROUND", (0, 0), (-1, 0), colors.whitesmoke),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
    ]))
    return table


def _chart(chart, labels: list[str], series: list[list[float]], width: float) -> Drawing:
    chart.x, chart.y, chart.width, chart.height = 55, 30, width - 70, 130
    chart.data = series
    step = max(1, len(labels) // 8)
    chart.categoryAxis.categoryNames = [v if i % step == 0 else "" for i, v in enumerate(labels)]
    chart.categoryAxis.labels.fontSize = 7
    chart.valueAxis.labels.fontSize = 7
    chart.valueAxis.valueMin = 0
    drawing = Drawing(width, 175)
    drawing.add(chart)
    return drawing


class PdfBriefing:
    def __init__(self, session: Session, store: DatasetStore) -> None:
        self._session = session
        self._store = store

    def pdf(self) -> bytes:
        history = WarehouseSalesHistory(self._store)
        quarters = ReviewQuarters(history, MODELS).execute("revenue", "category")
        margin = ReviewQuarters(history, MODELS).execute("margin", outlook=False)
        outlook = ForecastMeasure(history, MODELS).execute("revenue", "week", 8)
        kpis = SqlKpiBoard(self._session, self._store).kpis()

        buffer = io.BytesIO()
        document = SimpleDocTemplate(buffer, title="Business briefing")
        width = document.width
        story = [
            _text("Business briefing: Albert Heijn study project", "Title"),
            _text(DISCLAIMER, "Italic"),
            _text(f"Sales data {quarters['data_from']} to {quarters['data_to']}; written "
                  f"{datetime.now(UTC):%Y-%m-%d %H:%M} UTC."),
        ]

        full = [r for r in quarters["quarters"] if r["complete"]]
        if full:
            last = full[-1]
            story += [_text("Highlights", "Heading2"),
                      _text(f"- Revenue in {last['quarter']}: {_number(last['value'], 'eur')} "
                            f"({_signed(last['qoq_pct'])} on the quarter, "
                            f"{_signed(last['yoy_pct'])} on the year).")]
            for p in quarters["projection"]:
                story.append(_text(
                    f"- Expected {p['quarter']}: {_number(p['expected'], 'eur')} (range "
                    f"{_number(p['low'], 'eur')} to {_number(p['high'], 'eur')})."))
            off = [k["name"] for k in kpis if k["status"] == "off_track"]
            story.append(_text(f"- KPIs off track: {', '.join(off) if off else 'none'}."))

        story += [_text("Key performance indicators", "Heading2"), _table(
            ["KPI", "Month", "Actual", "Target", "vs last year", "Status"],
            [[k["name"], k["month"] or "-", _number(k["actual"], k["unit"]),
              _number(k["target"], k["unit"]), _signed(k["vs_last_year_pct"]),
              STATUS[k["status"]]] for k in kpis], width)]

        margins = {r["quarter"]: r["value"] for r in margin["quarters"]}
        story += [_text("Quarterly performance", "Heading2"), _table(
            ["Quarter", "Revenue", "Gross margin", "Quarter on quarter", "Year on year",
             "Complete"],
            [[r["quarter"], _number(r["value"], "eur"), _number(margins.get(r["quarter"]), "eur"),
              _signed(r["qoq_pct"]), _signed(r["yoy_pct"]),
              "yes" if r["complete"] else f"{r['days_covered_pct']}% of days"]
             for r in quarters["quarters"]], width)]
        if full:
            story.append(_chart(VerticalBarChart(), [r["quarter"] for r in full],
                                [[r["value"] for r in full]], width))
            latest = full[-1]["quarter"]
            rows = []
            for group in quarters["groups"]:
                match = next((q for q in group["quarters"] if q["quarter"] == latest), None)
                if match:
                    rows.append([group["group"], _number(match["value"], "eur"),
                                 _signed(match["qoq_pct"]), _signed(match["yoy_pct"])])
            story += [_text(f"Categories in {latest}", "Heading2"), _table(
                ["Category", "Revenue", "Quarter on quarter", "Year on year"], rows, width)]

        recent = outlook["history"][-26:]
        labels = [h["period"][5:] for h in recent] + [f["period"][5:] for f in outlook["forecast"]]
        actual = [h["value"] for h in recent] + [None] * len(outlook["forecast"])
        expected = [None] * len(recent) + [f["value"] for f in outlook["forecast"]]
        story += [
            _text("Next eight weeks", "Heading2"),
            _text(f"Model: {outlook['model'].replace('_', ' ')}, backtest error "
                  f"{outlook['accuracy']['wape_pct']:.1f}%."),
            _chart(HorizontalLineChart(), labels, [actual, expected], width),
            _table(["Week of", "Expected revenue", "80% range"],
                   [[f["period"], _number(f["value"], "eur"),
                     f"{_number(f['low_80'], 'eur')} to {_number(f['high_80'], 'eur')}"]
                    for f in outlook["forecast"]], width),
            Spacer(1, 12),
            _text("How to read this", "Heading2"),
            _text("Ranges come from how wrong the model was in past tests. Growth rates are "
                  "only given between complete quarters."),
        ]
        document.build(story)
        return buffer.getvalue()
