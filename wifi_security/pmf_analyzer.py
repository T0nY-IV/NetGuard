from dataclasses import dataclass
from typing import Optional


@dataclass
class PMFAssessment:
    status: str
    mfpc: Optional[bool]
    mfpr: Optional[bool]
    confidence: str
    evidence_source: str
    interpretation: str
    recommendation: str


def analyze_pmf(mfpc: Optional[bool], mfpr: Optional[bool], evidence_source: str = "Insufficient evidence") -> PMFAssessment:
    if mfpc is None or mfpr is None:
        return PMFAssessment(
            status="Insufficient Information",
            mfpc=mfpc,
            mfpr=mfpr,
            confidence="Low",
            evidence_source=evidence_source,
            interpretation="The available network information does not contain enough evidence to determine PMF capabilities.",
            recommendation="Record AP configuration or obtain a supported RSN evidence source.",
        )
    if not mfpc and not mfpr:
        return PMFAssessment(
            status="PMF Disabled",
            mfpc=False,
            mfpr=False,
            confidence="High",
            evidence_source=evidence_source,
            interpretation="Management Frame Protection is not advertised by this access point.",
            recommendation="Enable Protected Management Frames if supported by the access point and clients.",
        )
    if mfpc and not mfpr:
        return PMFAssessment(
            status="PMF Optional",
            mfpc=True,
            mfpr=False,
            confidence="High",
            evidence_source=evidence_source,
            interpretation="The access point supports PMF but does not require it. Protection depends on client and negotiated configuration.",
            recommendation="Consider requiring PMF after verifying client compatibility.",
        )
    if mfpc and mfpr:
        return PMFAssessment(
            status="PMF Required",
            mfpc=True,
            mfpr=True,
            confidence="High",
            evidence_source=evidence_source,
            interpretation="The access point advertises PMF as mandatory for compatible clients.",
            recommendation="Continue monitoring router configuration and client compatibility.",
        )
    return PMFAssessment(
        status="Inconsistent Configuration",
        mfpc=False,
        mfpr=True,
        confidence="High",
        evidence_source=evidence_source,
        interpretation="The RSN capability combination MFPC=0/MFPR=1 is invalid or inconsistent.",
        recommendation="Review access-point firmware and RSN configuration.",
    )
