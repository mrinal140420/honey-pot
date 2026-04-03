from __future__ import annotations

import html
import math
import uuid
from datetime import datetime, timedelta
from io import BytesIO
from typing import Any

from motor.motor_asyncio import AsyncIOMotorDatabase

from app.config import settings
from app.repositories.attack_repo import AttackRepository
from app.repositories.report_repo import ReportRepository
from app.schemas.analytics import ReportMeta, ReportRequest
from app.schemas.common import PaginatedResponse, PaginationParams


REPORT_SECTION_DEFAULTS: dict[str, list[str]] = {
    "daily": ["overview", "sources", "activity"],
    "weekly": ["overview", "sources", "threats", "activity"],
    "monthly": ["overview", "sources", "threats", "activity"],
    "custom": ["overview", "sources", "threats", "activity"],
}

REPORT_SECTION_LABELS: dict[str, str] = {
    "overview": "Executive Summary",
    "sources": "Source Intelligence",
    "threats": "Threat Analysis",
    "activity": "Activity Timeline",
}


class ReportService:
    _artifact_cache: dict[str, tuple[datetime, bytes, str, str]] = {}

    def __init__(self, db: AsyncIOMotorDatabase) -> None:
        self._repo = ReportRepository(db)
        self._attack_repo = AttackRepository(db)
        self._cache_ttl_seconds = max(60, settings.report_cache_ttl_seconds)
        self._cache_max_entries = max(8, settings.report_cache_max_entries)
        self._cache_max_artifact_bytes = max(1024, settings.report_cache_max_artifact_bytes)

    def _resolve_sections(self, report_type: str, sections: list[str] | None) -> list[str]:
        allowed = list(REPORT_SECTION_DEFAULTS.get(report_type, REPORT_SECTION_DEFAULTS["custom"]))
        if not sections:
            return allowed
        requested = [section for section in sections if section in REPORT_SECTION_LABELS]
        if not requested:
            return allowed
        ordered = [section for section in allowed if section in requested]
        for section in requested:
            if section not in ordered:
                ordered.append(section)
        return ordered

    async def create_pending(self, body: ReportRequest) -> ReportMeta:
        now = datetime.utcnow()
        selected_sections = self._resolve_sections(body.report_type, body.sections)
        report = ReportMeta(
            report_id=uuid.uuid4().hex,
            title=body.title,
            report_type=body.report_type,
            status="ready",
            created_at=now,
            completed_at=now,
            summary={
                "requested_start": self._iso(body.start),
                "requested_end": self._iso(body.end),
                "requested_sections": selected_sections,
                "delivery_mode": "direct_download",
            },
        )
        await self._repo.insert_one(report.model_dump())
        return report

    async def generate_from_pending(self, report_id: str, body_data: dict[str, Any]) -> None:
        # Legacy compatibility hook retained for old call sites.
        await self.get_or_generate_artifact(report_id, "html")

    async def get_or_generate_artifact(self, report_id: str, format_: str) -> tuple[bytes, str, str]:
        if format_ not in {"html", "pdf"}:
            raise ValueError("Unsupported report format")

        report = await self.get_report(report_id)
        if not report:
            raise LookupError("Report not found")

        cached = self._get_cached(report_id, format_)
        if cached:
            return cached

        body = self._request_from_report(report)
        selected_sections = self._resolve_sections(body.report_type, body.sections)
        needs_overview = self._section_enabled(selected_sections, "overview")
        needs_sources = self._section_enabled(selected_sections, "sources")
        needs_threats = self._section_enabled(selected_sections, "threats")
        needs_activity = self._section_enabled(selected_sections, "activity")
        generated_at = datetime.utcnow()
        start, end = self._resolve_window(body, generated_at)
        filter_query = self._build_filter(start, end)

        try:
            overview: dict[str, Any] = {}
            top_ips: list[dict[str, Any]] = []
            top_countries: list[dict[str, Any]] = []
            top_services: list[dict[str, Any]] = []
            risk_distribution: list[dict[str, Any]] = []
            categories: list[dict[str, Any]] = []
            anomalies: list[dict[str, Any]] = []
            timeline: list[dict[str, Any]] = []
            recent: list[dict[str, Any]] = []

            if needs_overview:
                overview = await self._attack_repo.overview_stats(filter_query)
            if needs_sources:
                top_ips = await self._attack_repo.top_field("source_ip", limit=8, filter_=filter_query)
                top_countries = await self._attack_repo.top_field("country", limit=8, filter_=filter_query)
                top_services = await self._attack_repo.top_field("service", limit=8, filter_=filter_query)
            if needs_threats:
                risk_distribution = await self._attack_repo.risk_distribution(filter_query)
                categories = await self._attack_repo.category_distribution(filter_query)
                anomalies = await self._attack_repo.anomalies(threshold=0.8, limit=10, filter_=filter_query)
            if needs_activity:
                timeline = await self._attack_repo.timeline(interval="day", filter_=filter_query)
                recent = await self._attack_repo.get_latest(filter_=filter_query, limit=12)

            stem = self._safe_file_stem(body.title)
            html_filename = f"honeyshield-{stem}-{report_id[:8]}.html"
            pdf_filename = f"honeyshield-{stem}-{report_id[:8]}.pdf"

            html_report = self._build_html_report(
                report_id=report_id,
                title=body.title,
                report_type=body.report_type,
                generated_at=generated_at,
                start=start,
                end=end,
                overview=overview,
                top_ips=top_ips,
                top_countries=top_countries,
                top_services=top_services,
                risk_distribution=risk_distribution,
                categories=categories,
                anomalies=anomalies,
                timeline=timeline,
                recent=recent,
                selected_sections=selected_sections,
            )
            html_bytes = html_report.encode("utf-8")

            pdf_bytes = self._build_pdf_report(
                report_id=report_id,
                title=body.title,
                report_type=body.report_type,
                generated_at=generated_at,
                start=start,
                end=end,
                overview=overview,
                top_ips=top_ips,
                top_countries=top_countries,
                top_services=top_services,
                risk_distribution=risk_distribution,
                categories=categories,
                anomalies=anomalies,
                timeline=timeline,
                recent=recent,
                selected_sections=selected_sections,
            )

            completed_at = datetime.utcnow()
            cache_expires_at = completed_at + timedelta(seconds=self._cache_ttl_seconds)
            summary = {
                "period_start": self._iso(start),
                "period_end": self._iso(end),
                "total_attacks": int(overview.get("total_attacks", 0) or 0) if overview else 0,
                "high_risk_events": int(
                    sum(item.get("count", 0) for item in risk_distribution if item.get("risk_level") == "high")
                ) if risk_distribution else 0,
                "top_ip": top_ips[0]["key"] if top_ips else None,
                "top_country": top_countries[0]["key"] if top_countries else None,
                "requested_start": self._iso(body.start),
                "requested_end": self._iso(body.end),
                "requested_sections": selected_sections,
                "delivery_mode": "direct_download",
                "last_generated_at": self._iso(generated_at),
                "cache_expires_at": self._iso(cache_expires_at),
            }

            await self._repo.update_report(
                report_id,
                {
                    "status": "completed",
                    "completed_at": completed_at,
                    "file_path": None,
                    "summary": summary,
                },
            )

            self._cache_artifact(
                report_id,
                "html",
                html_bytes,
                "text/html; charset=utf-8",
                html_filename,
            )
            self._cache_artifact(
                report_id,
                "pdf",
                pdf_bytes,
                "application/pdf",
                pdf_filename,
            )

            return self._get_cached(report_id, format_) or (
                html_bytes if format_ == "html" else pdf_bytes,
                html_filename if format_ == "html" else pdf_filename,
                "text/html; charset=utf-8" if format_ == "html" else "application/pdf",
            )
        except Exception as exc:
            await self._repo.update_report(
                report_id,
                {
                    "status": "failed",
                    "completed_at": datetime.utcnow(),
                    "file_path": None,
                    "summary": {
                        "error": str(exc),
                        "delivery_mode": "direct_download",
                    },
                },
            )
            raise

    async def list_reports(self, pagination: PaginationParams) -> PaginatedResponse[ReportMeta]:
        total = await self._repo.count_reports()
        rows = await self._repo.list_reports(skip=pagination.skip, limit=pagination.page_size)
        items = []
        for r in rows:
            r.pop("_id", None)
            items.append(ReportMeta(**r))
        return PaginatedResponse(
            items=items,
            total=total,
            page=pagination.page,
            page_size=pagination.page_size,
            pages=math.ceil(total / pagination.page_size) if pagination.page_size else 0,
        )

    async def get_report(self, report_id: str) -> ReportMeta | None:
        doc = await self._repo.get_by_report_id(report_id)
        if doc:
            doc.pop("_id", None)
            return ReportMeta(**doc)
        return None

    def _request_from_report(self, report: ReportMeta) -> ReportRequest:
        summary = report.summary or {}
        requested_start_raw = summary.get("requested_start") if isinstance(summary, dict) else None
        requested_end_raw = summary.get("requested_end") if isinstance(summary, dict) else None

        requested_start = None
        if isinstance(requested_start_raw, str) and requested_start_raw:
            requested_start = datetime.fromisoformat(requested_start_raw)
        requested_end = None
        if isinstance(requested_end_raw, str) and requested_end_raw:
            requested_end = datetime.fromisoformat(requested_end_raw)

        return ReportRequest(
            title=report.title,
            report_type=report.report_type,
            start=requested_start,
            end=requested_end,
            sections=(summary.get("requested_sections") if isinstance(summary.get("requested_sections"), list) else None),
        )

    def _cache_key(self, report_id: str, format_: str) -> str:
        return f"{report_id}:{format_}"

    def _purge_expired_cache(self) -> None:
        now = datetime.utcnow()
        expired = [k for k, (expires_at, _, _, _) in self._artifact_cache.items() if expires_at <= now]
        for key in expired:
            self._artifact_cache.pop(key, None)

    def _get_cached(self, report_id: str, format_: str) -> tuple[bytes, str, str] | None:
        self._purge_expired_cache()
        key = self._cache_key(report_id, format_)
        cached = self._artifact_cache.get(key)
        if not cached:
            return None
        _, payload, media_type, filename = cached
        return payload, filename, media_type

    def _cache_artifact(self, report_id: str, format_: str, payload: bytes, media_type: str, filename: str) -> None:
        if len(payload) > self._cache_max_artifact_bytes:
            return
        self._purge_expired_cache()
        if len(self._artifact_cache) >= self._cache_max_entries:
            oldest_key = min(self._artifact_cache.items(), key=lambda item: item[1][0])[0]
            self._artifact_cache.pop(oldest_key, None)
        expires_at = datetime.utcnow() + timedelta(seconds=self._cache_ttl_seconds)
        self._artifact_cache[self._cache_key(report_id, format_)] = (
            expires_at,
            payload,
            media_type,
            filename,
        )

    def _resolve_window(self, body: ReportRequest, now: datetime) -> tuple[datetime | None, datetime | None]:
        if body.report_type == "custom":
            return body.start, body.end
        if body.report_type == "daily":
            return now.replace(hour=0, minute=0, second=0, microsecond=0), now
        if body.report_type == "weekly":
            return now.replace(hour=0, minute=0, second=0, microsecond=0) - timedelta(days=6), now
        return now.replace(hour=0, minute=0, second=0, microsecond=0) - timedelta(days=29), now

    def _build_filter(self, start: datetime | None, end: datetime | None) -> dict[str, Any] | None:
        if not start and not end:
            return None
        ts: dict[str, Any] = {}
        if start:
            ts["$gte"] = start
        if end:
            ts["$lte"] = end
        return {"timestamp": ts}

    def _safe_file_stem(self, title: str) -> str:
        safe = "".join(c if c.isalnum() or c in ("-", "_") else "-" for c in title.strip().lower())
        safe = "-".join(part for part in safe.split("-") if part)
        return safe or "report"

    def _iso(self, value: datetime | None) -> str | None:
        return value.isoformat() if value else None

    def _fmt(self, value: Any) -> str:
        if isinstance(value, datetime):
            return value.strftime("%Y-%m-%d %H:%M:%S UTC")
        if value is None or value == "":
            return "-"
        return str(value)

    def _section_enabled(self, selected_sections: list[str], section: str) -> bool:
        return section in selected_sections

    def _table_rows(self, rows: list[dict[str, Any]], key_label: str = "Key") -> str:
        if not rows:
            return "<tr><td colspan='2'>No data available</td></tr>"
        return "".join(
            f"<tr><td>{html.escape(self._fmt(r.get('key') or key_label))}</td><td>{int(r.get('count', 0))}</td></tr>"
            for r in rows
        )

    def _build_html_report(
        self,
        *,
        report_id: str,
        title: str,
        report_type: str,
        generated_at: datetime,
        start: datetime | None,
        end: datetime | None,
        overview: dict[str, Any],
        top_ips: list[dict[str, Any]],
        top_countries: list[dict[str, Any]],
        top_services: list[dict[str, Any]],
        risk_distribution: list[dict[str, Any]],
        categories: list[dict[str, Any]],
        anomalies: list[dict[str, Any]],
        timeline: list[dict[str, Any]],
        recent: list[dict[str, Any]],
        selected_sections: list[str],
    ) -> str:
        honey = "#f2b705"
        slate = "#141923"

        risk_rows = "".join(
            f"<tr><td>{html.escape(self._fmt(item.get('risk_level')))}</td><td>{int(item.get('count', 0))}</td></tr>"
            for item in risk_distribution
        ) or "<tr><td colspan='2'>No data available</td></tr>"
        category_rows = "".join(
            f"<tr><td>{html.escape(self._fmt(item.get('category')))}</td><td>{int(item.get('count', 0))}</td></tr>"
            for item in categories
        ) or "<tr><td colspan='2'>No data available</td></tr>"
        anomaly_rows = "".join(
            f"<tr><td>{html.escape(self._fmt(item.get('event_id')))}</td><td>{html.escape(self._fmt(item.get('source_ip')))}</td><td>{html.escape(self._fmt(item.get('anomaly_score')))}</td></tr>"
            for item in anomalies
        ) or "<tr><td colspan='3'>No anomalies in selected window</td></tr>"
        timeline_rows = "".join(
            f"<tr><td>{html.escape(self._fmt(item.get('timestamp')))}</td><td>{int(item.get('count', 0))}</td></tr>"
            for item in timeline
        ) or "<tr><td colspan='2'>No timeline data available</td></tr>"
        recent_rows = "".join(
            f"<tr><td>{html.escape(self._fmt(item.get('event_id')))}</td><td>{html.escape(self._fmt(item.get('source_ip')))}</td><td>{html.escape(self._fmt(item.get('event_type')))}</td><td>{html.escape(self._fmt(item.get('service')))}</td><td>{html.escape(self._fmt(item.get('timestamp')))}</td></tr>"
            for item in recent
        ) or "<tr><td colspan='5'>No recent activity available</td></tr>"

        section_badges = "".join(
            f"<span class='pill'>{html.escape(REPORT_SECTION_LABELS.get(section, section.title()))}</span>"
            for section in selected_sections
        ) or "<span class='pill pill-muted'>Using default sections</span>"

        overview_cards = ""
        if self._section_enabled(selected_sections, "overview"):
            overview_cards = f"""
    <section class='grid'>
      <article class='card'><div class='kpi-label'>Total Attacks</div><div class='kpi-value'>{int(overview.get('total_attacks', 0) or 0)}</div></article>
      <article class='card'><div class='kpi-label'>Unique IPs</div><div class='kpi-value'>{int(overview.get('unique_ips', 0) or 0)}</div></article>
      <article class='card'><div class='kpi-label'>Countries</div><div class='kpi-value'>{int(overview.get('unique_countries', 0) or 0)}</div></article>
      <article class='card'><div class='kpi-label'>Active Services</div><div class='kpi-value'>{int(overview.get('active_services', 0) or 0)}</div></article>
    </section>
"""

        sources_section = ""
        if self._section_enabled(selected_sections, "sources"):
            sources_section = f"""
    <section class='section'>
      <div class='section-tag'>Source Intelligence</div>
      <div class='split'>
        <article class='card'><h2>Top Source IPs</h2><table><thead><tr><th>IP</th><th>Count</th></tr></thead><tbody>{self._table_rows(top_ips, key_label='IP')}</tbody></table></article>
        <article class='card'><h2>Top Countries</h2><table><thead><tr><th>Country</th><th>Count</th></tr></thead><tbody>{self._table_rows(top_countries, key_label='Country')}</tbody></table></article>
      </div>
      <div class='card section'><h2>Top Services</h2><table><thead><tr><th>Service</th><th>Count</th></tr></thead><tbody>{self._table_rows(top_services, key_label='Service')}</tbody></table></div>
    </section>
"""

        threats_section = ""
        if self._section_enabled(selected_sections, "threats"):
            threats_section = f"""
    <section class='section'>
      <div class='section-tag'>Threat Analysis</div>
      <div class='split'>
        <article class='card'><h2>Risk Distribution</h2><table><thead><tr><th>Risk</th><th>Count</th></tr></thead><tbody>{risk_rows}</tbody></table></article>
        <article class='card'><h2>Attack Categories</h2><table><thead><tr><th>Category</th><th>Count</th></tr></thead><tbody>{category_rows}</tbody></table></article>
      </div>
      <div class='card section'><h2>Anomaly Highlights</h2><table><thead><tr><th>Event</th><th>Source IP</th><th>Score</th></tr></thead><tbody>{anomaly_rows}</tbody></table></div>
    </section>
"""

        activity_section = ""
        if self._section_enabled(selected_sections, "activity"):
            activity_section = f"""
    <section class='section'>
      <div class='section-tag'>Activity Timeline</div>
      <div class='split'>
        <article class='card'><h2>Daily Timeline</h2><table><thead><tr><th>Date</th><th>Events</th></tr></thead><tbody>{timeline_rows}</tbody></table></article>
        <article class='card'><h2>Recent Attack Activity</h2><table><thead><tr><th>Event ID</th><th>Source IP</th><th>Type</th><th>Service</th><th>Timestamp</th></tr></thead><tbody>{recent_rows}</tbody></table></article>
      </div>
    </section>
"""

        return f"""<!doctype html>
<html lang='en'>
<head>
  <meta charset='utf-8' />
  <meta name='viewport' content='width=device-width, initial-scale=1' />
  <title>HoneyShield Report - {html.escape(title)}</title>
  <style>
    :root {{
      --honey: {honey};
      --slate: {slate};
      --ink: #1f2937;
      --muted: #6b7280;
      --panel: #ffffff;
      --bg: #f4f6f8;
      --line: #e5e7eb;
    }}
    * {{ box-sizing: border-box; }}
    body {{ margin: 0; padding: 0; font-family: 'Segoe UI', Tahoma, sans-serif; color: var(--ink); background: var(--bg); }}
    .shell {{ max-width: 1200px; margin: 0 auto; padding: 24px; }}
    .hero {{ background: linear-gradient(130deg, var(--slate), #27374d); color: #fff; border-radius: 16px; padding: 28px; position: relative; overflow: hidden; }}
    .hero::after {{ content: ''; position: absolute; width: 320px; height: 320px; right: -90px; top: -140px; background: radial-gradient(circle, rgba(242,183,5,0.45) 0%, rgba(242,183,5,0) 70%); }}
    .brand {{ display: inline-flex; align-items: center; gap: 10px; font-weight: 700; letter-spacing: 0.6px; text-transform: uppercase; }}
    .hex {{ width: 12px; height: 12px; border-radius: 3px; background: var(--honey); box-shadow: 18px 0 0 rgba(242,183,5,0.75), 36px 0 0 rgba(242,183,5,0.5); }}
    .title {{ margin: 14px 0 6px; font-size: 30px; line-height: 1.2; }}
    .meta {{ color: #d7dde5; font-size: 14px; }}
    .grid {{ display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 14px; margin-top: 20px; }}
    .card {{ background: var(--panel); border: 1px solid var(--line); border-radius: 14px; padding: 16px; }}
    .kpi-label {{ color: var(--muted); font-size: 12px; text-transform: uppercase; letter-spacing: 0.4px; }}
    .kpi-value {{ margin-top: 8px; font-size: 28px; font-weight: 700; color: var(--slate); }}
    .section {{ margin-top: 18px; }}
    .pill {{ display: inline-flex; align-items: center; padding: 6px 10px; border-radius: 999px; background: rgba(242,183,5,0.14); color: #141923; font-size: 12px; font-weight: 600; border: 1px solid rgba(242,183,5,0.28); }}
    .pill-muted {{ background: rgba(255,255,255,0.12); color: #ffffff; border-color: rgba(255,255,255,0.18); }}
    .section-tag {{ display: inline-flex; align-items: center; gap: 8px; margin-bottom: 12px; padding: 6px 10px; border-radius: 999px; background: rgba(242,183,5,0.14); color: var(--slate); font-size: 12px; font-weight: 700; letter-spacing: 0.3px; text-transform: uppercase; }}
    h2 {{ margin: 0 0 10px; font-size: 18px; color: var(--slate); }}
    table {{ width: 100%; border-collapse: collapse; font-size: 13px; }}
    th, td {{ text-align: left; border-bottom: 1px solid var(--line); padding: 8px 10px; vertical-align: top; }}
    th {{ background: #fafafa; color: #374151; text-transform: uppercase; font-size: 11px; letter-spacing: 0.4px; }}
    .split {{ display: grid; grid-template-columns: 1fr 1fr; gap: 14px; margin-top: 14px; }}
    .foot {{ margin-top: 24px; color: var(--muted); font-size: 12px; text-align: center; }}
    @media (max-width: 980px) {{
      .grid {{ grid-template-columns: repeat(2, minmax(0, 1fr)); }}
      .split {{ grid-template-columns: 1fr; }}
      .title {{ font-size: 24px; }}
    }}
  </style>
</head>
<body>
  <main class='shell'>
    <section class='hero'>
      <div class='brand'><span class='hex'></span> HoneyShield</div>
      <h1 class='title'>{html.escape(title)}</h1>
      <div class='meta'>Report ID: {html.escape(report_id)} | Type: {html.escape(report_type.title())} | Generated: {html.escape(self._fmt(generated_at))}</div>
      <div class='meta'>Window: {html.escape(self._fmt(start))} to {html.escape(self._fmt(end))}</div>
            <div style='margin-top: 14px; display: flex; flex-wrap: wrap; gap: 8px;'>{section_badges}</div>
    </section>

        {overview_cards}
        {sources_section}
        {threats_section}
        {activity_section}

    <div class='foot'>HoneyShield Intelligence Report | Generated automatically by the reporting engine</div>
  </main>
</body>
</html>
"""

    def _build_pdf_report(
        self,
        *,
        report_id: str,
        title: str,
        report_type: str,
        generated_at: datetime,
        start: datetime | None,
        end: datetime | None,
        overview: dict[str, Any],
        top_ips: list[dict[str, Any]],
        top_countries: list[dict[str, Any]],
        top_services: list[dict[str, Any]],
        risk_distribution: list[dict[str, Any]],
        categories: list[dict[str, Any]],
        anomalies: list[dict[str, Any]],
        timeline: list[dict[str, Any]],
        recent: list[dict[str, Any]],
        selected_sections: list[str],
    ) -> bytes:
        from reportlab.lib import colors
        from reportlab.lib.pagesizes import letter
        from reportlab.pdfgen import canvas

        buffer = BytesIO()
        c = canvas.Canvas(buffer, pagesize=letter)
        width, height = letter

        honey = colors.HexColor("#f2b705")
        slate = colors.HexColor("#141923")
        light_bg = colors.HexColor("#f4f6f8")
        border = colors.HexColor("#e5e7eb")
        muted = colors.HexColor("#6b7280")

        enabled = set(selected_sections)

        def draw_page_header(page_title: str) -> None:
            c.setFillColor(light_bg)
            c.rect(0, 0, width, height, stroke=0, fill=1)
            c.setFillColor(slate)
            c.roundRect(24, height - 132, width - 48, 108, 14, stroke=0, fill=1)
            c.setFillColor(honey)
            c.roundRect(42, height - 92, 14, 14, 3, stroke=0, fill=1)
            c.setFillColor(colors.Color(0.95, 0.75, 0.2, alpha=0.45))
            c.circle(width - 76, height - 44, 36, stroke=0, fill=1)

            c.setFillColor(colors.white)
            c.setFont("Helvetica-Bold", 18)
            c.drawString(64, height - 80, "HoneyShield Security Report")
            c.setFont("Helvetica", 10)
            c.drawString(42, height - 108, f"Report ID: {report_id}")
            c.drawRightString(width - 42, height - 108, f"Generated: {self._fmt(generated_at)}")

            y = height - 164
            c.setFillColor(colors.black)
            c.setFont("Helvetica-Bold", 14)
            c.drawString(30, y, page_title)
            y -= 16
            c.setFont("Helvetica", 10)
            c.setFillColor(muted)
            c.drawString(30, y, f"Type: {report_type.title()}  |  Window: {self._fmt(start)} to {self._fmt(end)}")

        def draw_footer() -> None:
            c.setFont("Helvetica", 8)
            c.setFillColor(muted)
            c.drawCentredString(width / 2, 20, "HoneyShield Intelligence | Confidential")

        def finish_page() -> None:
            draw_footer()
            c.showPage()

        def draw_overview_page() -> None:
            kpi_top = height - 202
            card_h = 58
            card_w = (width - 30 * 2 - 12 * 3) / 4
            kpis = [
                ("Total Attacks", int(overview.get("total_attacks", 0) or 0)),
                ("Unique IPs", int(overview.get("unique_ips", 0) or 0)),
                ("Countries", int(overview.get("unique_countries", 0) or 0)),
                ("Active Services", int(overview.get("active_services", 0) or 0)),
            ]
            for i, (label, value) in enumerate(kpis):
                x = 30 + i * (card_w + 12)
                c.setFillColor(colors.white)
                c.setStrokeColor(border)
                c.roundRect(x, kpi_top - card_h, card_w, card_h, 8, stroke=1, fill=1)
                c.setFillColor(muted)
                c.setFont("Helvetica", 8)
                c.drawString(x + 10, kpi_top - 16, label.upper())
                c.setFillColor(slate)
                c.setFont("Helvetica-Bold", 16)
                c.drawString(x + 10, kpi_top - 38, str(value))

        def draw_sources_page() -> None:
            row_h = 128
            col_gap = 14
            col_w = (width - 30 * 2 - col_gap) / 2
            section_top = height - 214
            left_rows = top_ips if top_ips else [{"key": "No data available", "count": "-"}]
            right_rows = top_countries if top_countries else [{"key": "No data available", "count": "-"}]
            self._draw_table_card(c, 30, section_top, col_w, row_h, "Top Source IPs", "IP", left_rows, key_name="key", value_name="count", value_label="Count")
            self._draw_table_card(c, 30 + col_w + col_gap, section_top, col_w, row_h, "Top Countries", "Country", right_rows, key_name="key", value_name="count", value_label="Count")
            section_top -= row_h + 12
            service_rows = top_services if top_services else [{"key": "No data available", "count": "-"}]
            self._draw_table_card(c, 30, section_top, width - 60, 128, "Top Services", "Service", service_rows, key_name="key", value_name="count", value_label="Count")

        def draw_threats_page() -> None:
            row_h = 128
            col_gap = 14
            col_w = (width - 30 * 2 - col_gap) / 2
            section_top = height - 214
            risk_rows = risk_distribution if risk_distribution else [{"risk_level": "No data available", "count": "-"}]
            category_rows = categories if categories else [{"category": "No data available", "count": "-"}]
            anomaly_rows = anomalies if anomalies else [{"event_id": "No data available", "source_ip": "-", "anomaly_score": "-"}]
            self._draw_table_card(c, 30, section_top, col_w, row_h, "Risk Distribution", "Risk", risk_rows, key_name="risk_level", value_name="count", value_label="Count")
            self._draw_table_card(c, 30 + col_w + col_gap, section_top, col_w, row_h, "Attack Categories", "Category", category_rows, key_name="category", value_name="count", value_label="Count")
            section_top -= row_h + 12
            self._draw_table_card(c, 30, section_top, width - 60, 128, "Anomaly Highlights", "Event", anomaly_rows, key_name="event_id", value_name="anomaly_score", value_label="Score")

        def draw_activity_page() -> None:
            row_h = 128
            col_gap = 14
            col_w = (width - 30 * 2 - col_gap) / 2
            section_top = height - 214
            timeline_rows = timeline if timeline else [{"timestamp": "No data available", "count": "-"}]
            recent_rows = recent if recent else [{"event_id": "No data available", "source_ip": "-", "event_type": "-", "service": "-", "timestamp": "-"}]
            self._draw_table_card(c, 30, section_top, col_w, row_h, "Daily Timeline", "Date", timeline_rows, key_name="timestamp", value_name="count", value_label="Count")
            self._draw_table_card(c, 30 + col_w + col_gap, section_top, col_w, row_h, "Recent Attack Activity", "Event", recent_rows, key_name="event_id", value_name="timestamp", value_label="Timestamp")

        draw_page_header(title)
        if self._section_enabled(selected_sections, "overview"):
            draw_overview_page()
        else:
            c.setFont("Helvetica", 11)
            c.setFillColor(muted)
            c.drawString(30, height - 214, "Overview section not selected; rendering only the requested detail sections.")
        finish_page()

        detail_sections = [section for section in ("sources", "threats", "activity") if section in enabled]
        for section in detail_sections:
            draw_page_header(REPORT_SECTION_LABELS[section])
            if section == "sources":
                draw_sources_page()
            elif section == "threats":
                draw_threats_page()
            elif section == "activity":
                draw_activity_page()
            finish_page()

        c.save()

        return buffer.getvalue()

    def _draw_table_card(
        self,
        c: Any,
        x: float,
        top: float,
        width: float,
        height: float,
        title: str,
        key_label: str,
        rows: list[dict[str, Any]],
        key_name: str = "key",
        value_name: str = "count",
        value_label: str = "Count",
    ) -> None:
        from reportlab.lib import colors

        border = colors.HexColor("#e5e7eb")
        slate = colors.HexColor("#141923")
        muted = colors.HexColor("#6b7280")

        c.setFillColor(colors.white)
        c.setStrokeColor(border)
        c.roundRect(x, top - height, width, height, 8, stroke=1, fill=1)

        c.setFillColor(slate)
        c.setFont("Helvetica-Bold", 11)
        c.drawString(x + 10, top - 16, title)

        c.setFillColor(muted)
        c.setFont("Helvetica-Bold", 8)
        c.drawString(x + 10, top - 32, key_label.upper())
        c.drawRightString(x + width - 10, top - 32, value_label.upper())

        y = top - 44
        c.setFont("Helvetica", 9)
        for row in rows[:6]:
            if y < top - height + 12:
                break
            c.setStrokeColor(border)
            c.line(x + 10, y - 2, x + width - 10, y - 2)
            c.setFillColor(colors.black)
            c.drawString(x + 10, y + 4, self._fmt(row.get(key_name))[:34])
            c.drawRightString(x + width - 10, y + 4, str(row.get(value_name, "-")))
            y -= 14
