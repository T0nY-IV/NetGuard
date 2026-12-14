from __future__ import annotations

import os
import re
from datetime import datetime
from typing import Callable, Optional

try:
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.units import mm
    from reportlab.platypus import (
        SimpleDocTemplate,
        Paragraph,
        Spacer,
        Table,
        TableStyle,
        PageBreak,
    )
    from reports.report_templates import build_styles, NETGUARD_COLORS
    REPORTLAB_AVAILABLE = True
except ImportError:
    REPORTLAB_AVAILABLE = False


class PDFGenerator:
    def __init__(self, output_path: str):
        self.output_path = output_path
        self.styles = build_styles() if REPORTLAB_AVAILABLE else None

    def _generate_fallback(self, report_type: str, report_id: str, data: dict,
                           progress_callback: Optional[Callable] = None) -> str:
        lines = [
            "NETGUARD",
            report_type,
            f"Report ID: {report_id}",
            f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
            "",
            "Executive summary",
        ]
        findings = data.get("findings") or []
        devices = data.get("devices") or []
        scans = data.get("scan") or data.get("scans") or []
        if isinstance(scans, dict):
            scans = [scans]
        lines.extend([
            f"Scans: {len(scans)}",
            f"Devices: {len(devices)}",
            f"Active findings: {len(findings)}",
            "",
            "Security findings",
        ])
        if findings:
            for finding in findings[:500]:
                lines.extend([
                    str(finding.get("title") or "Finding"),
                    f"Severity: {finding.get('severity') or 'Informational'}",
                    f"Confidence: {finding.get('confidence') or 'Low'}",
                    f"Target: {finding.get('affected_target') or 'Unknown'}",
                    f"Evidence: {finding.get('evidence') or 'Not recorded'}",
                    f"Recommendation: {finding.get('recommendation') or 'Review manually'}",
                    "",
                ])
        else:
            lines.append("No active security findings are stored.")
        lines.extend([
            "",
            "Assessment limitations",
            "Open ports are observations, not confirmed vulnerabilities.",
            "PMF, TLS, and classifications depend on available evidence.",
            "Confidential — authorized security assessment use only.",
        ])
        return self._write_simple_pdf(lines, progress_callback)

    def _write_simple_pdf(self, lines: list, progress_callback: Optional[Callable] = None) -> str:
        def pdf_text(value: str) -> str:
            value = str(value).replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
            value = re.sub(r"[^\x20-\x7E]", "?", value)
            return value[:180]

        pages = []
        page_lines = []
        for line in lines:
            page_lines.append(pdf_text(line))
            if len(page_lines) >= 48:
                pages.append(page_lines)
                page_lines = []
        if page_lines:
            pages.append(page_lines)
        if not pages:
            pages = [["NETGUARD", "No report data"]]

        objects = []
        objects.append("1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n")
        kids = []
        first_page_id = 3
        for index in range(len(pages)):
            page_id = first_page_id + index * 2
            content_id = page_id + 1
            kids.append(f"{page_id} 0 R")
        objects.append(
            "2 0 obj\n<< /Type /Pages /Kids ["
            + " ".join(kids)
            + f"] /Count {len(pages)} >>\nendobj\n"
        )
        font_id = first_page_id + len(pages) * 2
        for index, page in enumerate(pages):
            page_id = first_page_id + index * 2
            content_id = page_id + 1
            text_commands = ["BT", "/F1 10 Tf", "50 790 Td"]
            for line in page:
                text_commands.append(f"({line}) Tj")
                text_commands.append("0 -14 Td")
            text_commands.append("ET")
            content = "\n".join(text_commands).encode("latin-1", "replace")
            objects.append(
                f"{page_id} 0 obj\n<< /Type /Page /Parent 2 0 R "
                f"/MediaBox [0 0 595 842] /Resources << /Font << /F1 {font_id} 0 R >> >> "
                f"/Contents {content_id} 0 R >>\nendobj\n"
            )
            objects.append(
                f"{content_id} 0 obj\n<< /Length {len(content)} >>\nstream\n".encode("ascii", "replace")
                + content
                + b"\nendstream\nendobj\n"
            )
        font_id = first_page_id + len(pages) * 2
        objects.append(
            f"{font_id} 0 obj\n<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>\nendobj\n"
        )

        pdf = bytearray(b"%PDF-1.4\n")
        offsets = [0]
        for obj in objects:
            offsets.append(len(pdf))
            if isinstance(obj, bytes):
                pdf.extend(obj)
            else:
                pdf.extend(obj.encode("latin-1", "replace"))
        xref = len(pdf)
        pdf.extend(f"xref\n0 {len(objects) + 1}\n".encode("ascii"))
        pdf.extend(b"0000000000 65535 f \n")
        for offset in offsets[1:]:
            pdf.extend(f"{offset:010d} 00000 n \n".encode("ascii"))
        pdf.extend(
            f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\n"
            f"startxref\n{xref}\n%%EOF\n".encode("ascii")
        )
        with open(self.output_path, "wb") as output:
            output.write(pdf)
        if progress_callback:
            progress_callback(100)
        return self.output_path

    def generate(self, report_type: str, report_id: str, data: dict,
                 progress_callback: Optional[Callable] = None) -> str:
        os.makedirs(os.path.dirname(self.output_path) or ".", exist_ok=True)
        if not REPORTLAB_AVAILABLE:
            return self._generate_fallback(report_type, report_id, data, progress_callback)
        doc = SimpleDocTemplate(
            self.output_path,
            pagesize=A4,
            rightMargin=18 * mm,
            leftMargin=18 * mm,
            topMargin=18 * mm,
            bottomMargin=16 * mm,
            title=f"NetGuard - {report_type}",
            author="NetGuard",
        )
        story = []
        story.extend(self._cover(report_type, report_id))
        story.append(PageBreak())

        if report_type == "Network Scan Report":
            story.extend(self._network_scan(data))
        elif report_type == "Wi-Fi Security Report":
            story.extend(self._wifi(data))
        elif report_type == "Device Inventory Report":
            story.extend(self._devices(data))
        else:
            story.extend(self._comprehensive(data))

        story.append(Spacer(1, 8 * mm))
        story.append(Paragraph(
            "Assessment limitations: Open ports are observations, not confirmed vulnerabilities. "
            "PMF, certificates, and classifications depend on available evidence.",
            self.styles["NetGuardMuted"],
        ))
        doc.build(
            story,
            onFirstPage=self._page_decorator,
            onLaterPages=self._page_decorator,
        )
        if progress_callback:
            progress_callback(100)
        return self.output_path

    def _cover(self, report_type: str, report_id: str) -> list:
        return [
            Spacer(1, 22 * mm),
            Paragraph("NETGUARD", self.styles["NetGuardTitle"]),
            Spacer(1, 8 * mm),
            Paragraph(report_type, self.styles["NetGuardHeading"]),
            Spacer(1, 30 * mm),
            Table(
                [
                    ["Report ID", report_id],
                    ["Generated", datetime.now().strftime("%Y-%m-%d %H:%M:%S")],
                    ["Status", "Local security assessment report"],
                ],
                colWidths=[45 * mm, 115 * mm],
                style=self._table_style(),
            ),
            Spacer(1, 45 * mm),
            Paragraph(
                "Confidential — use only for authorized security assessment.",
                self.styles["NetGuardCenter"],
            ),
        ]

    def _network_scan(self, data: dict) -> list:
        story = [Paragraph("Network Scan Report", self.styles["NetGuardHeading"])]
        scan = data.get("scan")
        if not scan:
            story.append(Paragraph("No scan record is available.", self.styles["NetGuardBody"]))
        else:
            story.append(self._table([
                ["Scan ID", str(scan.get("id", "Unknown"))],
                ["Type", scan.get("scan_type") or "Unknown"],
                ["Target", scan.get("target") or "Unknown"],
                ["Start", scan.get("start_time") or "Unknown"],
                ["End", scan.get("end_time") or "Unknown"],
                ["Status", scan.get("status") or "Unknown"],
                ["Configuration", scan.get("configuration") or "Not recorded"],
            ]))
        story.append(Paragraph("Port Results", self.styles["NetGuardHeading"]))
        ports = data.get("ports") or []
        if ports:
            rows = [["Target", "Port", "State", "Service"]]
            for port in ports:
                rows.append([
                    str(port.get("target_ip") or "Unknown"),
                    str(port.get("port_number") or ""),
                    str(port.get("state") or "Not tested"),
                    str(port.get("service_name") or "Unknown"),
                ])
            story.append(self._table(rows))
        else:
            story.append(Paragraph("No TCP port results are stored.", self.styles["NetGuardBody"]))
        story.extend(self._findings(data.get("findings") or []))
        return story

    def _wifi(self, data: dict) -> list:
        story = [Paragraph("Wi-Fi Security Report", self.styles["NetGuardHeading"])]
        assessment = data.get("assessment")
        if not assessment:
            story.append(Paragraph("No Wi-Fi assessment is available.", self.styles["NetGuardBody"]))
        else:
            story.append(self._table([
                ["Security protocol", assessment.get("security_protocol") or "Unknown"],
                ["PMF status", assessment.get("pmf_status") or "Insufficient Information"],
                ["Evidence source", assessment.get("evidence_source") or "Unavailable"],
                ["Confidence", assessment.get("confidence") or "Low"],
                ["Negotiated PMF", "Not verified" if assessment.get("negotiated_pmf") is None else str(bool(assessment["negotiated_pmf"]))],
                ["Assessment date", assessment.get("created_at") or "Unknown"],
            ]))
        story.extend(self._findings(data.get("findings") or []))
        return story

    def _devices(self, data: dict) -> list:
        story = [Paragraph("Device Inventory Report", self.styles["NetGuardHeading"])]
        devices = data.get("devices") or []
        status_counts = {
            "Online": sum(1 for d in devices if d.get("availability_status") == "Online"),
            "Offline": sum(1 for d in devices if d.get("availability_status") == "Offline"),
            "Unknown": sum(1 for d in devices if d.get("availability_status") != "Online" and d.get("availability_status") != "Offline"),
            "Trusted": sum(1 for d in devices if d.get("trust_status") == "Trusted"),
        }
        story.append(self._table([
            ["Total devices", str(len(devices))],
            ["Online", str(status_counts["Online"])],
            ["Offline", str(status_counts["Offline"])],
            ["Unknown status", str(status_counts["Unknown"])],
            ["Trusted", str(status_counts["Trusted"])],
        ]))
        if not devices:
            story.append(Paragraph("No discovered devices are stored.", self.styles["NetGuardBody"]))
        else:
            rows = [["Name", "IP", "MAC", "Category", "Trust", "Status"]]
            for device in devices:
                rows.append([
                    str(device.get("custom_name") or device.get("hostname") or "Unnamed"),
                    str(device.get("ip_address") or "Unknown"),
                    str(device.get("mac_address") or "Unavailable"),
                    str(device.get("device_type") or "Unknown") + " (estimated)",
                    str(device.get("trust_status") or "Unknown"),
                    str(device.get("availability_status") or "Unknown"),
                ])
            story.append(Spacer(1, 4 * mm))
            story.append(self._table(rows))
        story.extend(self._findings(data.get("findings") or []))
        return story

    def _comprehensive(self, data: dict) -> list:
        story = [Paragraph("Comprehensive Network Security Report", self.styles["NetGuardHeading"])]
        devices = data.get("devices") or []
        scans = data.get("scans") or []
        findings = data.get("findings") or []
        ports = data.get("ports") or []
        counts = {severity: 0 for severity in ("Critical", "High", "Medium", "Low", "Informational")}
        for finding in findings:
            severity = finding.get("severity")
            if severity in counts:
                counts[severity] += 1
        story.append(self._table([
            ["Total scans", str(len(scans))],
            ["Discovered devices", str(len(devices))],
            ["Open ports", str(sum(1 for port in ports if port.get("state") == "Open"))],
            ["Active findings", str(len(findings))],
        ]))
        story.append(Paragraph("Risk Distribution", self.styles["NetGuardHeading"]))
        risk_rows = [["Severity", "Count"]]
        for severity in ("Critical", "High", "Medium", "Low", "Informational"):
            risk_rows.append([severity, str(counts[severity])])
        story.append(self._table(risk_rows))

        wifi = data.get("wifi_assessments") or []
        story.append(Paragraph("Wi-Fi Assessment", self.styles["NetGuardHeading"]))
        if wifi:
            latest = wifi[0]
            story.append(self._table([
                ["Protocol", latest.get("security_protocol") or "Unknown"],
                ["PMF status", latest.get("pmf_status") or "Insufficient Information"],
                ["Evidence", latest.get("evidence_source") or "Unavailable"],
                ["Confidence", latest.get("confidence") or "Low"],
            ]))
        else:
            story.append(Paragraph("No Wi-Fi assessment is stored.", self.styles["NetGuardBody"]))
        story.extend(self._findings(findings))
        return story

    def _findings(self, findings: list) -> list:
        story = [Paragraph("Security Findings", self.styles["NetGuardHeading"])]
        if not findings:
            story.append(Paragraph("No active security findings are stored.", self.styles["NetGuardBody"]))
            return story
        for finding in findings:
            story.append(Paragraph(
                f"<b>{finding.get('title') or 'Finding'}</b>",
                self.styles["NetGuardBody"],
            ))
            rows = [
                ["Severity", finding.get("severity") or "Informational"],
                ["Confidence", finding.get("confidence") or "Low"],
                ["Category", finding.get("category") or "Other"],
                ["Affected target", finding.get("affected_target") or "Unknown"],
                ["Evidence", finding.get("evidence") or "Not recorded"],
                ["Description", finding.get("description") or "Not recorded"],
                ["Recommendation", finding.get("recommendation") or "Review manually"],
            ]
            story.append(self._table(rows))
            story.append(Spacer(1, 3 * mm))
        return story

    def _table(self, rows: list) -> Table:
        table = Table(rows, repeatRows=1 if rows and len(rows[0]) > 1 else 0)
        table.setStyle(self._table_style())
        return table

    def _table_style(self) -> TableStyle:
        return TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), NETGUARD_COLORS["light"]),
            ("TEXTCOLOR", (0, 0), (-1, -1), NETGUARD_COLORS["text"]),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTNAME", (0, 1), (-1, -1), "Helvetica"),
            ("FONTSIZE", (0, 0), (-1, -1), 8),
            ("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#CBD5E1")),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("LEFTPADDING", (0, 0), (-1, -1), 6),
            ("RIGHTPADDING", (0, 0), (-1, -1), 6),
            ("TOPPADDING", (0, 0), (-1, -1), 5),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ])

    def _page_decorator(self, canvas, doc) -> None:
        canvas.saveState()
        canvas.setFillColor(NETGUARD_COLORS["text"])
        canvas.rect(0, A4[1] - 10 * mm, A4[0], 10 * mm, fill=1, stroke=0)
        canvas.setFillColor(colors.white)
        canvas.setFont("Helvetica-Bold", 8)
        canvas.drawString(18 * mm, A4[1] - 7 * mm, "NETGUARD")
        canvas.setFillColor(NETGUARD_COLORS["muted"])
        canvas.setFont("Helvetica", 8)
        canvas.drawString(18 * mm, 8 * mm, "Local security assessment")
        canvas.drawRightString(A4[0] - 18 * mm, 8 * mm, f"Page {doc.page}")
        canvas.restoreState()
