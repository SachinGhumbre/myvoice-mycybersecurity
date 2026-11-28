"""Rich, standalone multi-department government cybersecurity & audit data.
Three isolated tenants (MH-DEPT-A, MH-DEPT-B, MH-DEPT-C) prove strict tenant isolation.
Seeded into the live SQLite audit database so all voice responses are genuinely fetched from DB.
Zero runtime dependency on any external auditing product.
"""
from __future__ import annotations

TENANTS = {
    "MH-DEPT-A": {
        "id": "MH-DEPT-A",
        "name": "Maharashtra Govt — Dept A (Digital Citizen Services)",
        "short_name": "Dept A · Citizen Services",
        "state": "Maharashtra",
        "ciso": "Rajesh Kulkarni, IAS (CISO)",
        "compliance_score": 74,
        "keywords": ["dept a", "department a", "mh-dept-a", "विभाग a", "विभाग अ", "mahacitizen", "citizen benefits", "land records", "pension"],
    },
    "MH-DEPT-B": {
        "id": "MH-DEPT-B",
        "name": "Maharashtra Govt — Dept B (Public Health & e-Hospital)",
        "short_name": "Dept B · Public Health",
        "state": "Maharashtra",
        "ciso": "Dr. Meera Deshmukh (Health CISO)",
        "compliance_score": 82,
        "keywords": ["dept b", "department b", "mh-dept-b", "विभाग b", "विभाग ब", "e-hospital", "ehospital", "health", "vaccine", "patient", "abdm", "diagnostic"],
    },
    "MH-DEPT-C": {
        "id": "MH-DEPT-C",
        "name": "Maharashtra Govt — Dept C (Urban Transport & Smart Traffic)",
        "short_name": "Dept C · Urban Transport",
        "state": "Maharashtra",
        "ciso": "Sanjay Deshpande (Transport CISO)",
        "compliance_score": 78,
        "keywords": ["dept c", "department c", "mh-dept-c", "विभाग c", "विभाग क", "e-challan", "echallan", "anpr", "metro", "parivahan", "rto", "transport", "traffic"],
    },
}

PERSONAS = [
    {"id": "admin", "username": "admin", "name": "System Administrator", "email": "admin@mahagov.in", "role": "Admin", "tenant_id": "MH-DEPT-A", "is_admin": True, "can_approve": True, "scope": "System Admin · RBAC User Management + Dept A"},
    {"id": "ciso_a", "username": "ciso_a", "name": "Rajesh Kulkarni", "email": "rajesh.kulkarni@mahagov.in", "role": "CISO", "tenant_id": "MH-DEPT-A", "is_admin": False, "can_approve": True, "scope": "Full Read + Action Approval (Dept A Only)"},
    {"id": "officer_a", "username": "officer_a", "name": "Amit Patil", "email": "amit.patil@mahagov.in", "role": "IT Officer", "tenant_id": "MH-DEPT-A", "is_admin": False, "can_approve": False, "scope": "Read + Ticket Proposal Only (Dept A Only)"},
    {"id": "head_a", "username": "head_a", "name": "Sunita Joshi", "email": "sunita.joshi@mahagov.in", "role": "Department Head", "tenant_id": "MH-DEPT-A", "is_admin": False, "can_approve": True, "scope": "Executive Read + Action Approval (Dept A Only)"},
    {"id": "auditor_a", "username": "auditor_a", "name": "Vikram Rao (CISA)", "email": "vikram.rao@cert-empanelled.in", "role": "Auditor", "tenant_id": "MH-DEPT-A", "is_admin": False, "can_approve": False, "scope": "Audit & Evidence Read-Only (Dept A Only)"},
    {"id": "ciso_b", "username": "ciso_b", "name": "Dr. Meera Deshmukh", "email": "meera.deshmukh@health.mahagov.in", "role": "CISO", "tenant_id": "MH-DEPT-B", "is_admin": False, "can_approve": True, "scope": "Full Read + Action Approval (Dept B Only)"},
    {"id": "ciso_c", "username": "ciso_c", "name": "Sanjay Deshpande", "email": "sanjay.deshpande@transport.mahagov.in", "role": "CISO", "tenant_id": "MH-DEPT-C", "is_admin": False, "can_approve": True, "scope": "Full Read + Action Approval (Dept C Only)"},
]

AUDITS = {
    "MH-DEPT-A": [
        {"audit_id": "AUD-2026-A01", "system": "MahaCitizen Unified Portal", "standard": "CERT-In 2022 & MeitY GIGW 3.0", "status": "NON_COMPLY", "open_ncs": 5, "critical_ncs": 4, "lead_auditor": "Vikram Rao (CISA — Empanelled)", "audit_date": "2026-10-12"},
        {"audit_id": "AUD-2026-A02", "system": "Citizen Benefits API Gateway", "standard": "CERT-In 2022 & ISO 27001", "status": "NON_COMPLY", "open_ncs": 4, "critical_ncs": 3, "lead_auditor": "Sneha Nair (CERT-In Lead)", "audit_date": "2026-10-18"},
        {"audit_id": "AUD-2026-A03", "system": "District Land Records DB", "standard": "DPDP Act 2023 & NCIIPC CII", "status": "PARTIAL", "open_ncs": 2, "critical_ncs": 1, "lead_auditor": "Vikram Rao (CISA — Empanelled)", "audit_date": "2026-11-02"},
    ],
    "MH-DEPT-B": [
        {"audit_id": "AUD-2026-B01", "system": "State e-Hospital Portal", "standard": "CERT-In 2022 & DPDP Act 2023", "status": "NON_COMPLY", "open_ncs": 3, "critical_ncs": 2, "lead_auditor": "Ananya Iyer (CERT-In Empanelled)", "audit_date": "2026-11-05"},
        {"audit_id": "AUD-2026-B02", "system": "Vaccine Cold-Chain IoT Hub", "standard": "NCIIPC & ISO 27001", "status": "COMPLY", "open_ncs": 0, "critical_ncs": 0, "lead_auditor": "Prakash Verma (CISA)", "audit_date": "2026-11-10"},
        {"audit_id": "AUD-2026-B03", "system": "ABDM Health ID Exchange API", "standard": "DISHA / DPDP Act 2023 & OWASP API", "status": "PARTIAL", "open_ncs": 1, "critical_ncs": 1, "lead_auditor": "Ananya Iyer (CERT-In Empanelled)", "audit_date": "2026-11-18"},
    ],
    "MH-DEPT-C": [
        {"audit_id": "AUD-2026-C01", "system": "State e-Challan & ANPR Camera Portal", "standard": "CERT-In 2022 & MeitY GIGW 3.0", "status": "NON_COMPLY", "open_ncs": 3, "critical_ncs": 2, "lead_auditor": "Rohan Kulkarni (CISA)", "audit_date": "2026-10-25"},
        {"audit_id": "AUD-2026-C02", "system": "Smart Metro AFC Payment Gateway", "standard": "PCI-DSS / NCIIPC CII & ISO 27001", "status": "PARTIAL", "open_ncs": 1, "critical_ncs": 1, "lead_auditor": "Kavita Menon (CERT-In Lead)", "audit_date": "2026-11-14"},
    ],
}

FINDINGS = {
    "MH-DEPT-A": [
        {"id": "NC-14", "audit_id": "AUD-2026-A02", "title": "Missing OAuth2 JWT Scope Validation on Citizen API Gateway", "severity": "Critical", "category": "API Security", "status": "Open", "days_open": 42, "overdue_30d": True, "internet_facing": True, "policy_clause": "CERT-In Sec 4.2", "owner": "NIC API Integration Unit", "plain_en": "The Citizen API Gateway accepts login tokens without checking what permissions the token has, so a low-level token could read restricted citizen records.", "fix_steps": ["Enforce strict OAuth2 JWT scope & audience validation at the API Gateway.", "Set short token expiry (15 minutes) with automatic refresh rotation.", "Enable per-endpoint rate limiting (120 req/min) and re-test with sample tokens."]},
        {"id": "NC-15", "audit_id": "AUD-2026-A02", "title": "Unauthenticated Rate-Limit Bypass on Pension Status API", "severity": "Critical", "category": "API Security", "status": "Open", "days_open": 38, "overdue_30d": True, "internet_facing": False, "policy_clause": "CERT-In Sec 4.2", "owner": "NIC API Integration Unit", "plain_en": "Attackers can flood the Pension Status API by rotating X-Forwarded-For headers, risking citizen data scraping or service outage.", "fix_steps": ["Key rate limiting on verified client IP / API key rather than spoofable headers.", "Require mutual TLS or signed API keys for internal department consumers.", "Log and alert on 429 bursts in the department SIEM."]},
        {"id": "NC-16", "audit_id": "AUD-2026-A01", "title": "TLS 1.0/1.1 Enabled & Missing HSTS on MahaCitizen Portal", "severity": "Critical", "category": "Transport Security", "status": "Open", "days_open": 35, "overdue_30d": True, "internet_facing": False, "policy_clause": "MeitY GIGW 3.0 Sec 7.1", "owner": "State Data Centre (SDC) WebOps", "plain_en": "The citizen portal still allows outdated encryption (TLS 1.0/1.1) and lacks HSTS, making citizen sessions vulnerable to downgrade attacks.", "fix_steps": ["Disable TLS 1.0 and TLS 1.1 on Nginx/Load Balancer; enforce TLS 1.2+ / TLS 1.3.", "Add Strict-Transport-Security (max-age=31536000; includeSubDomains) header.", "Verify with SSL/TLS baseline check and archive config proof."]},
        {"id": "NC-17", "audit_id": "AUD-2026-A01", "title": "SQL Injection Risk in Legacy Grievance Search Module", "severity": "Critical", "category": "Web Application", "status": "Open", "days_open": 21, "overdue_30d": False, "internet_facing": False, "policy_clause": "OWASP ASVS 5.3 / CERT-In", "owner": "e-Gov Vendor Team (MahaIT)", "plain_en": "User search text is joined directly into a database query instead of using safe parameters, allowing attackers to read database tables.", "fix_steps": ["Replace string-concatenated SQL with parameterized prepared statements.", "Add strict allowlist input validation on grievance ID and district filters.", "Run SAST scan and attach clean diff as closure evidence."]},
        {"id": "NC-18", "audit_id": "AUD-2026-A01", "title": "Admin Console Lacks Mandatory Multi-Factor Authentication", "severity": "Critical", "category": "Identity & Access", "status": "Open", "days_open": 19, "overdue_30d": False, "internet_facing": False, "policy_clause": "ISO 27001 A.8.5", "owner": "Dept IAM Team", "plain_en": "Portal administrators can sign in with only a password. If one password leaks, an attacker gains full admin control.", "fix_steps": ["Enable mandatory TOTP/Hardware-key MFA for all admin and auditor accounts.", "Restrict admin console access to Govt VPN / whitelisted IPs."]},
        {"id": "NC-19", "audit_id": "AUD-2026-A01", "title": "Unencrypted Citizen Aadhaar/PAN Exports in Temp Folder", "severity": "Critical", "category": "Data Privacy (DPDP)", "status": "Open", "days_open": 14, "overdue_30d": False, "internet_facing": False, "policy_clause": "DPDP Act 2023 Sec 8(5)", "owner": "e-Gov Vendor Team (MahaIT)", "plain_en": "Temporary CSV reports containing citizen Aadhaar and PAN numbers are stored in plain text without encryption or auto-deletion.", "fix_steps": ["Mask Aadhaar (last 4 digits only) and PAN in all exported reports.", "Encrypt temporary files with KMS and auto-delete after 1 hour."]},
        {"id": "NC-20", "audit_id": "AUD-2026-A02", "title": "Outdated OpenSSL & FastAPI Dependencies with Known CVEs", "severity": "Critical", "category": "Supply Chain / SCA", "status": "Open", "days_open": 12, "overdue_30d": False, "internet_facing": False, "policy_clause": "CERT-In Patch Policy", "owner": "SDC Platform Team", "plain_en": "Core server libraries are behind on security patches and contain publicly known high-risk vulnerabilities.", "fix_steps": ["Upgrade OpenSSL and Python/Node dependencies to patched versions.", "Schedule weekly automated SCA checks before every release."]},
        {"id": "NC-21", "audit_id": "AUD-2026-A03", "title": "180-Day ICT Log Retention Not Enabled on Land Records DB", "severity": "Critical", "category": "Logging & Forensics", "status": "Open", "days_open": 9, "overdue_30d": False, "internet_facing": False, "policy_clause": "CERT-In Directions 2022 (iv)", "owner": "DB Administration Cell", "plain_en": "Database access logs are rotated every 14 days instead of the mandatory 180 days required by CERT-In for incident investigation.", "fix_steps": ["Enable immutable 180-day log shipping to India-region SIEM/Storage.", "Synchronize DB server clocks with NIC NTP servers."]},
    ],
    "MH-DEPT-B": [
        {"id": "NC-B04", "audit_id": "AUD-2026-B01", "title": "Missing Field-Level Encryption on Patient Diagnostic Reports", "severity": "Critical", "category": "Health Data Privacy", "status": "Open", "days_open": 36, "overdue_30d": True, "internet_facing": True, "policy_clause": "DPDP Act 2023 Sec 8(5)", "owner": "State Health IT Cell", "plain_en": "Patient lab reports stored in the State e-Hospital portal are not encrypted at the field level, exposing sensitive medical data if storage is compromised.", "fix_steps": ["Enable AES-256 envelope encryption with department KMS keys.", "Restrict diagnostic downloads to authenticated clinicians with ABDM consent."]},
        {"id": "NC-B05", "audit_id": "AUD-2026-B01", "title": "Audit Trail Missing User Role on Prescription Edits", "severity": "High", "category": "Logging & Forensics", "status": "Open", "days_open": 18, "overdue_30d": False, "internet_facing": False, "policy_clause": "CERT-In Directions 2022 (iv)", "owner": "e-Hospital Vendor", "plain_en": "Edit logs record timestamps but do not capture which doctor or staff role modified a patient prescription.", "fix_steps": ["Include verified user_id, role, and IP address in every write audit event.", "Forward e-Hospital audit logs to the Health SIEM for 180-day retention."]},
        {"id": "NC-B06", "audit_id": "AUD-2026-B01", "title": "Unpatched Apache Struts Component on OPD Appointment Portal", "severity": "Critical", "category": "Supply Chain / SCA", "status": "Open", "days_open": 33, "overdue_30d": True, "internet_facing": True, "policy_clause": "CERT-In Patch Policy", "owner": "Health SDC Platform Team", "plain_en": "The public OPD appointment portal runs a vulnerable library version with a known remote code execution flaw.", "fix_steps": ["Upgrade the framework package to the latest CERT-In recommended patched release.", "Deploy WAF virtual patch immediately until production maintenance window completes."]},
        {"id": "NC-B07", "audit_id": "AUD-2026-B03", "title": "Missing Consent Token Verification on ABDM Health ID Exchange", "severity": "Critical", "category": "API Security", "status": "Open", "days_open": 14, "overdue_30d": False, "internet_facing": True, "policy_clause": "DPDP Act 2023 Sec 6 & CERT-In Sec 4.2", "owner": "ABDM Integration Team", "plain_en": "Hospital connectors can pull patient health summaries without verifying an active patient-signed consent artefact.", "fix_steps": ["Validate signed ABDM consent artefact & expiry before returning health records.", "Log every consent verification failure to the Health SOC."]},
    ],
    "MH-DEPT-C": [
        {"id": "NC-C01", "audit_id": "AUD-2026-C01", "title": "Default Credentials on 14 Highway ANPR Edge Cameras", "severity": "Critical", "category": "IoT & Edge Security", "status": "Open", "days_open": 41, "overdue_30d": True, "internet_facing": True, "policy_clause": "CERT-In IoT Baseline & ISO 27001 A.8.5", "owner": "Traffic Field Engineering Unit", "plain_en": "Fourteen automated number-plate recognition cameras on expressways still use factory default admin passwords.", "fix_steps": ["Rotate all edge camera credentials using unique vault-managed keys.", "Isolate ANPR camera VLANs behind private APN / VPN with zero public exposure."]},
        {"id": "NC-C02", "audit_id": "AUD-2026-C01", "title": "Unencrypted Vehicle Owner PII in e-Challan Webhook Payload", "severity": "Critical", "category": "API Security", "status": "Open", "days_open": 32, "overdue_30d": True, "internet_facing": True, "policy_clause": "DPDP Act 2023 Sec 8(5) & CERT-In Sec 4.2", "owner": "e-Challan API Team", "plain_en": "Challan webhooks send vehicle owner mobile numbers and addresses over plain HTTP without mutual TLS or payload signing.", "fix_steps": ["Enforce HTTPS TLS 1.3 + mutual TLS on all e-Challan webhook endpoints.", "Sign payloads with HMAC-SHA256 and mask sensitive owner PII."]},
        {"id": "NC-C03", "audit_id": "AUD-2026-C01", "title": "Missing Rate Limiting on Public Challan Lookup Portal", "severity": "High", "category": "Web Application", "status": "Open", "days_open": 15, "overdue_30d": False, "internet_facing": True, "policy_clause": "MeitY GIGW 3.0 Sec 7.1", "owner": "Transport WebOps", "plain_en": "Automated bots can enumerate vehicle registration numbers on the challan lookup page without CAPTCHA or rate limits.", "fix_steps": ["Enforce per-IP throttling (30 req/min) and OTP verification for full challan details."]},
        {"id": "NC-C04", "audit_id": "AUD-2026-C02", "title": "Metro AFC Card Reconciliation Batch Runs Without Checksum Verification", "severity": "Critical", "category": "Payment & Integrity", "status": "Open", "days_open": 11, "overdue_30d": False, "internet_facing": False, "policy_clause": "NCIIPC CII & ISO 27001 A.8.24", "owner": "Metro AFC Settlement Team", "plain_en": "Nightly fare settlement files between station gates and the clearing house are processed without cryptographic signature verification.", "fix_steps": ["Sign every settlement batch with HSM-backed SHA-256 digital signatures.", "Reject and alert on any unsigned or tampered reconciliation file."]},
    ],
}

POLICIES = [
    {"code": "CERT-In Sec 4.2", "standard": "CERT-In Security Guidelines & API Baseline", "title": "API Authentication, Token Expiry & Rate Limiting", "summary": "All government APIs must enforce OAuth2/OIDC scope validation, short-lived tokens, strict rate limiting, and non-spoofable client identity."},
    {"code": "CERT-In Directions 2022 (iv)", "standard": "CERT-In Directions (28 April 2022)", "title": "Mandatory 180-Day ICT Log Retention & NTP Sync", "summary": "All government entities must securely maintain ICT system logs for a rolling period of 180 days within Indian jurisdiction and sync clocks to NIC/NPL NTP."},
    {"code": "MeitY GIGW 3.0 Sec 7.1", "standard": "Guidelines for Indian Government Websites (GIGW 3.0)", "title": "TLS 1.2+/1.3 Encryption & Security Headers", "summary": "Public government portals must disable TLS 1.0/1.1, enforce HTTPS with HSTS, CSP, X-Frame-Options, and pass Safe-to-Host certification."},
    {"code": "DPDP Act 2023 Sec 8(5)", "standard": "Digital Personal Data Protection Act 2023", "title": "Reasonable Security Safeguards for Citizen PII", "summary": "Data fiduciaries must protect personal data (Aadhaar, PAN, health records, vehicle owner data) using encryption, masking, access control, and breach prevention."},
    {"code": "ISO 27001 A.8.5", "standard": "ISO/IEC 27001:2022 Annex A", "title": "Secure Authentication & Privileged MFA", "summary": "Multi-factor authentication is mandatory for all administrative, auditor, IoT edge, and privileged remote access accounts."},
]

COMPLIANCE_MATRIX = {
    "MH-DEPT-A": [
        {"standard": "CERT-In Directions 2022", "total_controls": 28, "passed": 21, "failed": 7, "compliance_pct": 75},
        {"standard": "MeitY GIGW 3.0", "total_controls": 22, "passed": 17, "failed": 5, "compliance_pct": 77},
        {"standard": "ISO 27001:2022", "total_controls": 24, "passed": 18, "failed": 6, "compliance_pct": 75},
        {"standard": "DPDP Act 2023", "total_controls": 16, "passed": 11, "failed": 5, "compliance_pct": 69},
    ],
    "MH-DEPT-B": [
        {"standard": "CERT-In Directions 2022", "total_controls": 28, "passed": 24, "failed": 4, "compliance_pct": 86},
        {"standard": "DPDP Act 2023 (Health)", "total_controls": 16, "passed": 12, "failed": 4, "compliance_pct": 75},
        {"standard": "NCIIPC CII Guidelines", "total_controls": 18, "passed": 16, "failed": 2, "compliance_pct": 89},
    ],
    "MH-DEPT-C": [
        {"standard": "CERT-In Directions 2022", "total_controls": 28, "passed": 22, "failed": 6, "compliance_pct": 79},
        {"standard": "MeitY GIGW 3.0", "total_controls": 22, "passed": 17, "failed": 5, "compliance_pct": 77},
        {"standard": "NCIIPC CII (Transport)", "total_controls": 18, "passed": 14, "failed": 4, "compliance_pct": 78},
    ],
}

SIEM_ALERTS = {
    "MH-DEPT-A": [
        {"alert_id": "SIEM-901", "severity": "Critical", "asset": "Citizen Benefits API Gateway", "summary": "340 unauthorized JWT replay attempts in last 2 hours (linked to NC-14)", "timestamp": "2026-11-28 10:15 IST"},
        {"alert_id": "SIEM-902", "severity": "High", "asset": "MahaCitizen Unified Portal", "summary": "TLS 1.0 downgrade probe detected from external scanner (linked to NC-16)", "timestamp": "2026-11-28 09:40 IST"},
    ],
    "MH-DEPT-B": [
        {"alert_id": "SIEM-B01", "severity": "Critical", "asset": "State e-Hospital Portal", "summary": "Bulk diagnostic report export triggered outside clinic hours (linked to NC-B04)", "timestamp": "2026-11-28 08:20 IST"},
        {"alert_id": "SIEM-B02", "severity": "High", "asset": "ABDM Health ID Exchange API", "summary": "Repeated unverified consent token probes from external clinic IP (linked to NC-B07)", "timestamp": "2026-11-28 11:05 IST"},
    ],
    "MH-DEPT-C": [
        {"alert_id": "SIEM-C01", "severity": "Critical", "asset": "Highway ANPR Camera Cluster", "summary": "Automated SSH brute-force targeting default credentials on 4 edge cameras (linked to NC-C01)", "timestamp": "2026-11-28 09:12 IST"},
        {"alert_id": "SIEM-C02", "severity": "High", "asset": "State e-Challan Portal", "summary": "High-rate scraping of vehicle registration numbers detected (linked to NC-C03)", "timestamp": "2026-11-28 11:30 IST"},
    ],
}

GOVERNANCE = {
    "MH-DEPT-A": {
        "auditable_entities": [
            {"entity_id": "ENT-A1", "name": "MahaCitizen Unified Portal", "type": "Citizen Web Portal", "criticality": "Critical (CII)", "hosting": "State Data Centre (SDC) Mumbai"},
            {"entity_id": "ENT-A2", "name": "Citizen Benefits API Gateway", "type": "REST API Gateway", "criticality": "Critical (CII)", "hosting": "GCP asia-south1 (Mumbai)"},
            {"entity_id": "ENT-A3", "name": "District Land Records DB", "type": "PostgreSQL Database", "criticality": "High", "hosting": "State Data Centre (SDC) Pune"},
            {"entity_id": "ENT-A4", "name": "Pension Disbursement Mobile App", "type": "Android/iOS Mobile App", "criticality": "High", "hosting": "NIC Cloud (MeghRaj)"},
        ],
        "auditors": [
            {"name": "Vikram Rao", "cert": "CISA, CERT-In Empanelled", "assigned_systems": ["MahaCitizen Unified Portal", "District Land Records DB"]},
            {"name": "Sneha Nair", "cert": "CISSP, CERT-In Lead Auditor", "assigned_systems": ["Citizen Benefits API Gateway", "Pension Disbursement Mobile App"]},
        ],
        "role_matrix": [
            {"role": "CISO", "owner": "Rajesh Kulkarni, IAS", "permissions": "View all Dept A audits, approve remediation tickets, sign off Safe-to-Host"},
            {"role": "Department Head", "owner": "Sunita Joshi", "permissions": "Executive risk review, approve escalations & budget actions"},
            {"role": "IT Officer", "owner": "Amit Patil", "permissions": "Investigate findings, coordinate with NIC/vendors, propose tickets"},
            {"role": "Empanelled Auditor", "owner": "Vikram Rao / Sneha Nair", "permissions": "Read-only evidence verification & NC closure confirmation"},
        ],
    },
    "MH-DEPT-B": {
        "auditable_entities": [
            {"entity_id": "ENT-B1", "name": "State e-Hospital Portal", "type": "Health Citizen Portal", "criticality": "Critical (CII)", "hosting": "NIC Cloud (MeghRaj)"},
            {"entity_id": "ENT-B2", "name": "Vaccine Cold-Chain IoT Hub", "type": "IoT Telemetry Platform", "criticality": "High", "hosting": "GCP asia-south1 (Mumbai)"},
            {"entity_id": "ENT-B3", "name": "ABDM Health ID Exchange API", "type": "Health Exchange Gateway", "criticality": "Critical (CII)", "hosting": "State Health SDC Nagpur"},
        ],
        "auditors": [
            {"name": "Ananya Iyer", "cert": "CERT-In Empanelled Auditor", "assigned_systems": ["State e-Hospital Portal", "ABDM Health ID Exchange API"]},
            {"name": "Prakash Verma", "cert": "CISA", "assigned_systems": ["Vaccine Cold-Chain IoT Hub"]},
        ],
        "role_matrix": [
            {"role": "Health CISO", "owner": "Dr. Meera Deshmukh", "permissions": "Full visibility & approval authority for Dept B health systems"},
            {"role": "State Health IT Cell", "owner": "Dr. Sanjay Kale", "permissions": "Remediation owner for e-Hospital encryption & logging"},
        ],
    },
    "MH-DEPT-C": {
        "auditable_entities": [
            {"entity_id": "ENT-C1", "name": "State e-Challan & ANPR Camera Portal", "type": "Traffic Enforcement Platform", "criticality": "Critical (CII)", "hosting": "State Transport SDC Pune"},
            {"entity_id": "ENT-C2", "name": "Smart Metro AFC Payment Gateway", "type": "Transit Payment Switch", "criticality": "Critical (CII)", "hosting": "GCP asia-south1 (Mumbai)"},
        ],
        "auditors": [
            {"name": "Rohan Kulkarni", "cert": "CISA, CERT-In Empanelled", "assigned_systems": ["State e-Challan & ANPR Camera Portal"]},
            {"name": "Kavita Menon", "cert": "CISSP, PCI-QSA", "assigned_systems": ["Smart Metro AFC Payment Gateway"]},
        ],
        "role_matrix": [
            {"role": "Transport CISO", "owner": "Sanjay Deshpande", "permissions": "Full visibility & approval authority for Dept C transport systems"},
            {"role": "Traffic Field Engineering Unit", "owner": "Nikhil Pawar", "permissions": "Edge ANPR camera hardening & e-Challan API remediation"},
        ],
    },
}

INITIAL_TICKETS = [
    {"ticket_id": "SNOW-4410", "tenant_id": "MH-DEPT-A", "finding_id": "NC-17", "title": "Fix SQLi in Grievance Search Module", "priority": "High", "assignee": "e-Gov Vendor Team (MahaIT)", "status": "In Progress", "approved_by": "Rajesh Kulkarni"},
    {"ticket_id": "SNOW-4412", "tenant_id": "MH-DEPT-B", "finding_id": "NC-B04", "title": "Enable Field-Level Encryption on Diagnostic Reports", "priority": "High", "assignee": "State Health IT Cell", "status": "Open", "approved_by": "Dr. Meera Deshmukh"},
    {"ticket_id": "SNOW-4415", "tenant_id": "MH-DEPT-C", "finding_id": "NC-C01", "title": "Rotate Default Credentials on 14 Highway ANPR Cameras", "priority": "Critical", "assignee": "Traffic Field Engineering Unit", "status": "In Progress", "approved_by": "Sanjay Deshpande"},
]
