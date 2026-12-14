from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from threading import Event
from typing import Callable, Optional

from core.risk_engine import findings_from_ports
from core.target_validator import validate_ports, validate_target
from database.db import connect_database
from database.repository import ScanRepository
from database.repositories.finding_repository import FindingRepository
from scanners.discovery import discover_devices
from scanners.external_scanner import analyze_http, inspect_tls_certificate, resolve_target
from scanners.port_scanner import scan_tcp_ports
from scanners.scan_models import Finding, ScanResult
from scanners.scan_profiles import PROFILE_PORTS


class ScannerController:
    def __init__(self, database_path: str, timeout: float = 1.0, max_workers: int = 32, inventory=None, connection=None):
        self.timeout = timeout
        self.max_workers = max_workers
        self.inventory = inventory
        self.connection = connection or connect_database(database_path)
        self.repository = ScanRepository(self.connection)
        self.finding_repository = FindingRepository(self.connection)
        self.executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix="netguard-scan-job")
        self.cancel_event = Event()
        self.progress_callback: Optional[Callable] = None
        self.result_callback: Optional[Callable] = None
        self.current_result: Optional[ScanResult] = None

    def set_callbacks(self, progress_callback: Callable, result_callback: Callable) -> None:
        self.progress_callback = progress_callback
        self.result_callback = result_callback

    def cancel(self) -> None:
        self.cancel_event.set()
        if self.current_result:
            self.current_result.status = "Cancelled"
            self.current_result.end_time = datetime.now()
        if self.progress_callback:
            self.progress_callback({"stage": "Scan cancelled", "status": "Cancelled"})

    def _save_unified_findings(self, scan_id: int, findings: list) -> None:
        for finding in findings:
            finding.source_module = getattr(finding, "source_module", "") or "Network Scanner"
            finding.category = getattr(finding, "category", "") or "Open Services"
            if not hasattr(finding, "evidence"):
                finding.evidence = ""
            self.finding_repository.upsert_finding(finding, scan_id=scan_id)

    def _emit_progress(self, progress: dict) -> None:
        if self.progress_callback:
            progress["status"] = "Running"
            progress["elapsed"] = self._elapsed()
            self.progress_callback(progress)

    def _elapsed(self) -> str:
        if not self.current_result:
            return "0 s"
        seconds = int((datetime.now() - self.current_result.start_time).total_seconds())
        return f"{seconds} s"

    def start_local(
        self,
        cidr: str,
        profile: str = "Common Ports",
        custom_ports: str = "",
        require_large_confirmation: bool = False,
    ) -> None:
        ports = self._ports_for_profile(profile, custom_ports)
        self._start_job(
            lambda: self._run_local(cidr, profile, ports, require_large_confirmation),
            "Local Network",
            cidr,
        )

    def start_external(
        self,
        target: str,
        authorized: bool,
        profile: str = "Common Ports",
        custom_ports: str = "",
    ) -> None:
        if not authorized:
            raise ValueError("Confirm that you own or are authorized to assess this target.")
        target_type, normalized_target = validate_target(target)
        ports = self._ports_for_profile(profile, custom_ports)
        self._start_job(
            lambda: self._run_external(normalized_target, target_type, profile, ports),
            "External Target",
            normalized_target,
        )

    def _ports_for_profile(self, profile: str, custom_ports: str) -> list:
        if profile == "Custom":
            return validate_ports(custom_ports)
        ports = list(PROFILE_PORTS.get(profile, PROFILE_PORTS["Common Ports"]))
        if custom_ports.strip():
            ports = sorted(set(ports + validate_ports(custom_ports)))
        return ports

    def _start_job(self, function, scan_type: str, target: str) -> None:
        self.cancel_event = Event()
        self.current_result = ScanResult(
            scan_type=scan_type,
            target=target,
            status="Running",
            start_time=datetime.now(),
        )
        self.executor.submit(self._execute, function)

    def _execute(self, function) -> None:
        try:
            result = function()
            if self.cancel_event.is_set():
                result.status = "Cancelled"
            elif result.status == "Running":
                result.status = "Completed"
            result.end_time = datetime.now()
        except Exception as exc:
            if self.current_result:
                self.current_result.status = "Failed"
                self.current_result.end_time = datetime.now()
                self.current_result.findings.append(Finding(
                    title="Scan could not complete",
                    description=str(exc),
                    severity="Informational",
                    confidence="High",
                    recommendation="Correct the target or network settings and try again.",
                    affected_target=self.current_result.target,
                ))
            result = self.current_result
        if result:
            if self.result_callback:
                self.result_callback(result)

    def _run_local(self, cidr: str, profile: str, ports: list, large_confirmation: bool) -> ScanResult:
        from core.target_validator import validate_cidr

        network = validate_cidr(cidr, require_confirmation=large_confirmation)
        scan_id = self.repository.create_scan(
            str(network),
            "Local Network",
            "Running",
            f"profile={profile}; ports={','.join(map(str, ports))}",
        )
        result = self.current_result
        self._emit_progress({"stage": "Discovering local devices", "hosts_processed": 0,
                             "hosts_total": network.num_addresses - 2})
        devices = discover_devices(
            str(network),
            timeout=min(self.timeout, 0.8),
            max_workers=self.max_workers,
            require_large_confirmation=large_confirmation,
            cancel_event=self.cancel_event,
            progress_callback=self._emit_progress,
        )
        result.devices = devices
        if self.inventory is not None:
            notification_result = self.inventory.upsert_discovered(devices)
        if not self.cancel_event.is_set():
            targets = [device.ip_address for device in devices]
            result.ports = scan_tcp_ports(
                targets,
                ports,
                timeout=self.timeout,
                max_workers=self.max_workers,
                cancel_event=self.cancel_event,
                progress_callback=self._emit_progress,
            )
            result.findings = findings_from_ports(str(network), result.ports)
        self.repository.save_devices(scan_id, devices)
        self.repository.save_ports(scan_id, result.ports)
        self.repository.save_findings(scan_id, result.findings)
        self._save_unified_findings(scan_id, result.findings)
        final_status = "Cancelled" if self.cancel_event.is_set() else "Completed"
        self.repository.finish_scan(scan_id, final_status)
        return result

    def _run_external(self, target: str, target_type: str, profile: str, ports: list) -> ScanResult:
        result = self.current_result
        scan_id = self.repository.create_scan(
            target,
            "External Target",
            "Running",
            f"target_type={target_type}; profile={profile}; ports={','.join(map(str, ports))}",
        )
        self._emit_progress({"stage": "Resolving target", "hosts_processed": 0, "hosts_total": 1})
        addresses = [target] if target_type == "ip" else resolve_target(target)
        result.resolved_addresses = addresses
        self._emit_progress({
            "stage": "Scanning resolved addresses",
            "hosts_processed": 0,
            "hosts_total": len(addresses),
        })
        result.ports = scan_tcp_ports(
            addresses,
            ports,
            timeout=self.timeout,
            max_workers=self.max_workers,
            cancel_event=self.cancel_event,
            progress_callback=self._emit_progress,
        )
        result.findings = findings_from_ports(target, result.ports)

        open_ports = {port.port_number for port in result.ports if port.state == "Open"}
        if 80 in open_ports:
            result.findings.append(Finding(
                title="HTTP service without HTTPS verification",
                description="TCP port 80 was reachable. HTTPS availability was not confirmed as a vulnerability.",
                severity="Informational",
                confidence="Medium",
                evidence="TCP port 80 accepted a connection",
                recommendation="Verify whether HTTPS is available and redirect HTTP traffic appropriately.",
                affected_target=target,
            ))
            for address in addresses:
                analyze_http(address, 80, timeout=min(self.timeout, 3.0))
        for https_port in (443, 8443):
            if https_port in open_ports:
                for address in addresses:
                    tls = inspect_tls_certificate(address, https_port, timeout=min(self.timeout, 3.0))
                    if tls.get("verified") is False:
                        result.findings.append(Finding(
                            title="TLS certificate verification observation",
                            description=str(tls.get("error", "TLS verification was unavailable")),
                            severity="Medium",
                            confidence="Medium",
                            evidence="TLS handshake or certificate verification result",
                            recommendation="Verify the certificate chain, hostname, and expiration date.",
                            affected_target=f"{target}:{https_port}",
                        ))

        self.repository.save_ports(scan_id, result.ports)
        self.repository.save_findings(scan_id, result.findings)
        self._save_unified_findings(scan_id, result.findings)
        final_status = "Cancelled" if self.cancel_event.is_set() else "Completed"
        self.repository.finish_scan(scan_id, final_status)
        return result
