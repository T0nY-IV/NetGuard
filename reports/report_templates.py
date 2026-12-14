from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet


NETGUARD_COLORS = {
    "cyan": colors.HexColor("#00D4FF"),
    "indigo": colors.HexColor("#6366F1"),
    "danger": colors.HexColor("#EF4444"),
    "warning": colors.HexColor("#F59E0B"),
    "success": colors.HexColor("#22C55E"),
    "text": colors.HexColor("#172033"),
    "muted": colors.HexColor("#64748B"),
    "light": colors.HexColor("#F1F5F9"),
}


def build_styles():
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(
        name="NetGuardTitle",
        parent=styles["Title"],
        textColor=NETGUARD_COLORS["text"],
        fontSize=24,
        leading=29,
        alignment=TA_CENTER,
    ))
    styles.add(ParagraphStyle(
        name="NetGuardHeading",
        parent=styles["Heading1"],
        textColor=NETGUARD_COLORS["text"],
        fontSize=16,
        leading=20,
        spaceBefore=12,
        spaceAfter=8,
        borderWidth=0,
        borderPadding=4,
    ))
    styles.add(ParagraphStyle(
        name="NetGuardBody",
        parent=styles["BodyText"],
        textColor=NETGUARD_COLORS["text"],
        fontSize=9,
        leading=13,
    ))
    styles.add(ParagraphStyle(
        name="NetGuardMuted",
        parent=styles["BodyText"],
        textColor=NETGUARD_COLORS["muted"],
        fontSize=8,
        leading=11,
        alignment=TA_LEFT,
    ))
    styles.add(ParagraphStyle(
        name="NetGuardCenter",
        parent=styles["BodyText"],
        textColor=NETGUARD_COLORS["muted"],
        fontSize=9,
        alignment=TA_CENTER,
    ))
    return styles
