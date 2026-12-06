from __future__ import annotations

import csv
import io
from datetime import datetime, timezone
from typing import Tuple

import openpyxl
from openpyxl.styles import Alignment, Font, PatternFill
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from sqlalchemy.orm import Session, joinedload

from app.analytics.engine import AnalyticsEngine
from app.models.models import NationalIndex, Route, RouteIndex


class ReportGenerationService:
    """Generates CSV, Excel (.xlsx), and branded PDF statistical reports for APIx."""

    def __init__(self, db: Session):
        self.db = db

    def _gather_report_payload(self) -> dict:
        latest_nat = (
            self.db.query(NationalIndex)
            .options(joinedload(NationalIndex.base_period), joinedload(NationalIndex.methodology_version))
            .order_by(NationalIndex.index_date.desc())
            .first()
        )
        route_indices = []
        if latest_nat:
            route_indices = (
                self.db.query(RouteIndex)
                .options(joinedload(RouteIndex.route))
                .filter(
                    RouteIndex.index_date == latest_nat.index_date,
                    RouteIndex.methodology_version_id == latest_nat.methodology_version_id,
                )
                .order_by(RouteIndex.route_weight.desc())
                .all()
            )
        analytics = AnalyticsEngine(self.db).compute_full_analytics()
        history = self.db.query(NationalIndex).order_by(NationalIndex.index_date.desc()).limit(30).all()
        return {
            "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC"),
            "latest_nat": latest_nat,
            "route_indices": route_indices,
            "analytics": analytics,
            "history": list(reversed(history)),
        }

    def generate_csv(self) -> Tuple[bytes, str]:
        data = self._gather_report_payload()
        buf = io.StringIO()
        writer = csv.writer(buf)
        writer.writerow(["APIx — India's Real-Time Airfare Price Index (SIH26056 / Binary Beasts)"])
        writer.writerow(["Generated At", data["generated_at"]])
        latest = data["latest_nat"]
        if latest:
            writer.writerow(["Index Date", latest.index_date.isoformat()])
            writer.writerow(["Arithmetic Index (Tax-Inclusive)", latest.index_arithmetic_inclusive])
            writer.writerow(["Arithmetic Index (Tax-Exclusive)", latest.index_arithmetic_exclusive])
            writer.writerow(["Geometric Index (Tax-Inclusive)", latest.index_geometric_inclusive])
            writer.writerow(["Daily Change (%)", latest.daily_change_pct if latest.daily_change_pct is not None else "N/A"])
            writer.writerow(["Weekly Change (%)", latest.weekly_change_pct if latest.weekly_change_pct is not None else "N/A"])
            writer.writerow(["Monthly Change (%)", latest.monthly_change_pct if latest.monthly_change_pct is not None else "N/A"])
            writer.writerow(["Data Quality Score (%)", latest.data_quality_score])
            writer.writerow(["Synthetic Demonstration Mode", "Yes" if latest.is_synthetic else "No"])
        writer.writerow([])
        writer.writerow([
            "Route Code",
            "Route Name",
            "Weight",
            "Index (Tax-Inclusive)",
            "Index (Tax-Exclusive)",
            "Avg Total Fare (INR)",
            "Avg Base Fare (INR)",
            "Avg Taxes (INR)",
            "Min Fare (INR)",
            "Max Fare (INR)",
            "Observations",
        ])
        for ri in data["route_indices"]:
            writer.writerow([
                ri.route.route_code if ri.route else ri.route_id,
                ri.route.name if ri.route else "",
                ri.route_weight,
                ri.index_tax_inclusive,
                ri.index_tax_exclusive,
                ri.avg_total_fare,
                ri.avg_base_fare,
                ri.avg_taxes,
                ri.min_fare,
                ri.max_fare,
                ri.observation_count,
            ])
        return buf.getvalue().encode("utf-8"), "apix_airfare_index_report.csv"

    def generate_excel(self) -> Tuple[bytes, str]:
        data = self._gather_report_payload()
        wb = openpyxl.Workbook()

        navy_fill = PatternFill(start_color="101B35", end_color="101B35", fill_type="solid")
        header_font = Font(color="FFFFFF", bold=True, size=11)

        ws1 = wb.active
        ws1.title = "National Summary"
        ws1.append(["APIx — India's Real-Time Airfare Price Index Report"])
        ws1["A1"].font = Font(bold=True, size=14, color="101B35")
        ws1.append(["Tagline", "What Indian Travellers Actually Pay (SIH26056 Experimental Index)"])
        ws1.append(["Generated At", data["generated_at"]])
        latest = data["latest_nat"]
        if latest:
            ws1.append(["Latest Index Date", latest.index_date.isoformat()])
            ws1.append(["Base Period", f"{latest.base_period.code} ({latest.base_period.label}) = {latest.base_period.base_index_value}"])
            ws1.append(["Methodology Version", latest.methodology_version.version_code])
            ws1.append(["National Index (Arithmetic, Tax-Inclusive)", latest.index_arithmetic_inclusive])
            ws1.append(["National Index (Arithmetic, Tax-Exclusive)", latest.index_arithmetic_exclusive])
            ws1.append(["National Index (Geometric, Tax-Inclusive)", latest.index_geometric_inclusive])
            ws1.append(["Daily % Change", latest.daily_change_pct])
            ws1.append(["Weekly % Change", latest.weekly_change_pct])
            ws1.append(["Monthly % Change", latest.monthly_change_pct])
            ws1.append(["YoY % Change", latest.yoy_change_pct if latest.yoy_change_pct is not None else "Insufficient (<365 days)"])
            ws1.append(["Routes Covered", latest.routes_covered])
            ws1.append(["Data Quality Score (%)", latest.data_quality_score])
            ws1.append(["Data Classification", "Synthetic Demonstration Dataset" if latest.is_synthetic else "Live Permitted Feed"])
        ws1.column_dimensions["A"].width = 44
        ws1.column_dimensions["B"].width = 38

        ws2 = wb.create_sheet("Route Indices")
        headers = [
            "Route Code", "Route Name", "Weight", "Index (Inclusive)", "Index (Exclusive)",
            "Avg Total (INR)", "Avg Base (INR)", "Avg Taxes (INR)", "Min (INR)", "Max (INR)", "Observations",
        ]
        ws2.append(headers)
        for col_idx in range(1, len(headers) + 1):
            cell = ws2.cell(row=1, column=col_idx)
            cell.fill = navy_fill
            cell.font = header_font
            cell.alignment = Alignment(horizontal="center")

        for ri in data["route_indices"]:
            ws2.append([
                ri.route.route_code if ri.route else ri.route_id,
                ri.route.name if ri.route else "",
                ri.route_weight,
                ri.index_tax_inclusive,
                ri.index_tax_exclusive,
                ri.avg_total_fare,
                ri.avg_base_fare,
                ri.avg_taxes,
                ri.min_fare,
                ri.max_fare,
                ri.observation_count,
            ])

        ws3 = wb.create_sheet("Airline Comparison")
        ws3.append(["Airline Code", "Airline Name", "Avg Total Fare (INR)", "Avg Base Fare (INR)", "Avg Taxes (INR)", "Tax Share (%)", "Observations"])
        for col_idx in range(1, 8):
            cell = ws3.cell(row=1, column=col_idx)
            cell.fill = navy_fill
            cell.font = header_font
        for al in data["analytics"].get("airline_comparison", []):
            ws3.append([
                al["airline_code"], al["airline_name"], al["avg_total_fare"],
                al["avg_base_fare"], al["avg_taxes"], al["tax_share_pct"], al["observations"],
            ])

        ws4 = wb.create_sheet("Daily History")
        ws4.append(["Date", "Arithmetic Inclusive", "Arithmetic Exclusive", "Geometric Inclusive", "Daily %", "Observations", "Quality %"])
        for col_idx in range(1, 8):
            cell = ws4.cell(row=1, column=col_idx)
            cell.fill = navy_fill
            cell.font = header_font
        for h in data["history"]:
            ws4.append([
                h.index_date.isoformat(), h.index_arithmetic_inclusive, h.index_arithmetic_exclusive,
                h.index_geometric_inclusive, h.daily_change_pct, h.total_observations, h.data_quality_score,
            ])

        out = io.BytesIO()
        wb.save(out)
        return out.getvalue(), "apix_airfare_index_report.xlsx"

    def generate_pdf(self) -> Tuple[bytes, str]:
        data = self._gather_report_payload()
        out = io.BytesIO()
        doc = SimpleDocTemplate(out, pagesize=A4, rightMargin=36, leftMargin=36, topMargin=36, bottomMargin=36)
        styles = getSampleStyleSheet()
        elements = []

        elements.append(Paragraph("<b>APIx — India's Real-Time Airfare Price Index</b>", styles["Title"]))
        elements.append(
            Paragraph(
                "Experimental Aviation Price Intelligence Bulletin | MoSPI CPI Augmentation Research (SIH26056 — Binary Beasts)",
                styles["Normal"],
            )
        )
        elements.append(Paragraph(f"Generated: {data['generated_at']}", styles["Normal"]))
        elements.append(Spacer(1, 14))

        latest = data["latest_nat"]
        if latest:
            summary_rows = [
                ["Metric", "Value"],
                ["Index Date", latest.index_date.isoformat()],
                ["Base Period", f"{latest.base_period.code} (= {latest.base_period.base_index_value})"],
                ["National Index (Weighted Arithmetic, Tax-Inclusive)", f"{latest.index_arithmetic_inclusive:.2f}"],
                ["National Index (Weighted Arithmetic, Tax-Exclusive)", f"{latest.index_arithmetic_exclusive:.2f}"],
                ["National Index (Weighted Geometric, Tax-Inclusive)", f"{latest.index_geometric_inclusive:.2f}"],
                ["Daily / Weekly / Monthly Change", f"{latest.daily_change_pct or 0:+.2f}% / {latest.weekly_change_pct or 0:+.2f}% / {latest.monthly_change_pct or 0:+.2f}%"],
                ["Year-over-Year Change", f"{latest.yoy_change_pct:.2f}%" if latest.yoy_change_pct is not None else "Insufficient coverage (<365 days)"],
                ["Routes Monitored / Observations", f"{latest.routes_covered} routes / {latest.total_observations} quotes"],
                ["Data Quality Score", f"{latest.data_quality_score:.2f}%"],
                ["Dataset Mode", "Synthetic Demonstration Dataset (Clearly Labelled)" if latest.is_synthetic else "Live Permitted Collection"],
            ]
            t = Table(summary_rows, colWidths=[260, 240])
            t.setStyle(
                TableStyle([
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#101B35")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
                    ("BACKGROUND", (0, 1), (-1, -1), colors.HexColor("#F8FAFC")),
                    ("PADDING", (0, 0), (-1, -1), 6),
                ])
            )
            elements.append(t)
            elements.append(Spacer(1, 16))

        elements.append(Paragraph("<b>Route-Level Airfare Indices</b>", styles["Heading2"]))
        route_rows = [["Route", "Weight", "Idx (Inc)", "Idx (Exc)", "Avg Fare (INR)", "Base", "Taxes"]]
        for ri in data["route_indices"]:
            route_rows.append([
                ri.route.route_code if ri.route else str(ri.route_id),
                f"{ri.route_weight:.2f}",
                f"{ri.index_tax_inclusive:.2f}",
                f"{ri.index_tax_exclusive:.2f}",
                f"{ri.avg_total_fare:,.0f}",
                f"{ri.avg_base_fare:,.0f}",
                f"{ri.avg_taxes:,.0f}",
            ])
        rt = Table(route_rows, colWidths=[72, 55, 65, 65, 85, 75, 70])
        rt.setStyle(
            TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2563EB")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#CBD5E1")),
                ("PADDING", (0, 0), (-1, -1), 5),
            ])
        )
        elements.append(rt)
        elements.append(Spacer(1, 14))

        airlines = data["analytics"].get("airline_comparison", [])
        if airlines:
            elements.append(Paragraph("<b>Airline-Wise Fare Decomposition</b>", styles["Heading2"]))
            al_rows = [["Carrier", "Avg Total (INR)", "Avg Base (INR)", "Avg Taxes (INR)", "Tax Share", "Obs"]]
            for al in airlines:
                al_rows.append([
                    f"{al['airline_name']} ({al['airline_code']})",
                    f"{al['avg_total_fare']:,.0f}",
                    f"{al['avg_base_fare']:,.0f}",
                    f"{al['avg_taxes']:,.0f}",
                    f"{al['tax_share_pct']:.1f}%",
                    str(al["observations"]),
                ])
            at = Table(al_rows, colWidths=[150, 80, 80, 80, 60, 50])
            at.setStyle(
                TableStyle([
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#101B35")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#CBD5E1")),
                    ("PADDING", (0, 0), (-1, -1), 5),
                ])
            )
            elements.append(at)
            elements.append(Spacer(1, 14))

        elements.append(
            Paragraph(
                "<b>Methodology & Compliance Disclaimer:</b> APIx is an experimental airfare price index prototype "
                "developed for Smart India Hackathon 2026 (SIH26056). It is not an official MoSPI CPI release. "
                "Route indices follow R_i = (P_i,t / P_i,0) x 100 across standardized booking windows (1-3, 4-7, 8-14, 15-30, 31-60 days), "
                "aggregated via normalized route passenger weights (sum = 1.0).",
                styles["Normal"],
            )
        )

        doc.build(elements)
        return out.getvalue(), "apix_airfare_index_report.pdf"

