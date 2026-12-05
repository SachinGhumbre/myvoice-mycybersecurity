"""Rich, standalone Government of India multi-Ministry cybersecurity & audit data.
Three isolated GoI Ministries (MEITY, MOHFW, MORTH) prove strict tenant isolation.
Seeded into the live SQLite audit database so all voice responses are genuinely fetched from DB.
Zero runtime dependency on any external auditing product.
"""
from __future__ import annotations

TENANTS = {
    "MEITY": {
        "id": "MEITY",
        "name": "Ministry of Electronics & IT (MeitY), Govt. of India",
        "short_name": "MeitY · Electronics & IT",
        "jurisdiction": "Government of India (Central)",
        "ciso": "Rajesh Kulkarni, IAS (CISO — MeitY)",
        "compliance_score": 76,
        "keywords": [
            "meity", "electronics", "digilocker", "umang", "mygov", "e-pramaan", "epramaan",
            "मेइटी", "इलेक्ट्रॉनिक्स", "डिजिलॉकर", "उमंग", "मायगव्ह",
        ],
    },
    "MOHFW": {
        "id": "MOHFW",
        "name": "Ministry of Health & Family Welfare (MoHFW), Govt. of India",
        "short_name": "MoHFW · Health & Family Welfare",
        "jurisdiction": "Government of India (Central)",
        "ciso": "Dr. Meera Deshmukh (CISO — MoHFW)",
        "compliance_score": 82,
        "keywords": [
            "mohfw", "health", "family welfare", "e-hospital", "ehospital", "cowin", "u-win",
            "vaccine", "patient", "abdm", "ayushman", "diagnostic",
            "स्वास्थ्य", "आरोग्य", "आयुष्मान", "ई-हॉस्पिटल",
        ],
    },
    "MORTH": {
        "id": "MORTH",
        "name": "Ministry of Road Transport & Highways (MoRTH), Govt. of India",
        "short_name": "MoRTH · Road Transport & Highways",
        "jurisdiction": "Government of India (Central)",
        "ciso": "Sanjay Deshpande (CISO — MoRTH)",
        "compliance_score": 78,
        "keywords": [
            "morth", "transport", "highways", "parivahan", "vahan", "sarathi", "fastag",
            "e-challan", "echallan", "anpr", "toll", "netc", "traffic",
            "परिवहन", "महामार्ग", "वाहन", "सारथी", "फास्टॅग",
        ],
    },
}

PERSONAS = [
    {"id": "admin", "username": "admin", "name": "System Administrator", "email": "admin@nic.in", "role": "Admin", "tenant_id": "MEITY", "is_admin": True, "can_approve": True, "scope": "GoI System Admin · RBAC User Management + All Ministries"},
    {"id": "ciso_meity", "username": "ciso_meity", "name": "Rajesh Kulkarni", "email": "rajesh.kulkarni@meity.gov.in", "role": "CISO", "tenant_id": "MEITY", "is_admin": False, "can_approve": True, "scope": "Full Read + Action Approval (MeitY Only)"},
    {"id": "officer_meity", "username": "officer_meity", "name": "Amit Patil", "email": "amit.patil@meity.gov.in", "role": "IT Officer", "tenant_id": "MEITY", "is_admin": False, "can_approve": False, "scope": "Read + Ticket Proposal Only (MeitY Only)"},
    {"id": "head_meity", "username": "head_meity", "name": "Sunita Joshi", "email": "sunita.joshi@meity.gov.in", "role": "Department Head", "tenant_id": "MEITY", "is_admin": False, "can_approve": True, "scope": "Executive Read + Action Approval (MeitY Only)"},
    {"id": "auditor_meity", "username": "auditor_meity", "name": "Vikram Rao (CISA)", "email": "vikram.rao@cert-in.org.in", "role": "Auditor", "tenant_id": "MEITY", "is_admin": False, "can_approve": False, "scope": "Audit & Evidence Read-Only (MeitY Only)"},
    {"id": "ciso_mohfw", "username": "ciso_mohfw", "name": "Dr. Meera Deshmukh", "email": "meera.deshmukh@mohfw.gov.in", "role": "CISO", "tenant_id": "MOHFW", "is_admin": False, "can_approve": True, "scope": "Full Read + Action Approval (MoHFW Only)"},
    {"id": "ciso_morth", "username": "ciso_morth", "name": "Sanjay Deshpande", "email": "sanjay.deshpande@morth.gov.in", "role": "CISO", "tenant_id": "MORTH", "is_admin": False, "can_approve": True, "scope": "Full Read + Action Approval (MoRTH Only)"},
]

AUDITS = {
    "MEITY": [
        {"audit_id": "AUD-2026-MEITY-01", "system": "UMANG Unified Citizen Portal", "standard": "CERT-In 2022 & MeitY GIGW 3.0", "status": "NON_COMPLY", "open_ncs": 5, "critical_ncs": 4, "lead_auditor": "Vikram Rao (CISA — CERT-In Empanelled)", "audit_date": "2026-10-12"},
        {"audit_id": "AUD-2026-MEITY-02", "system": "DigiLocker National API Gateway", "standard": "CERT-In 2022 & ISO 27001", "status": "NON_COMPLY", "open_ncs": 4, "critical_ncs": 3, "lead_auditor": "Sneha Nair (CERT-In Lead Auditor)", "audit_date": "2026-10-18"},
        {"audit_id": "AUD-2026-MEITY-03", "system": "MyGov Citizen Engagement DB", "standard": "DPDP Act 2023 & NCIIPC CII", "status": "PARTIAL", "open_ncs": 2, "critical_ncs": 1, "lead_auditor": "Vikram Rao (CISA — CERT-In Empanelled)", "audit_date": "2026-11-02"},
    ],
    "MOHFW": [
        {"audit_id": "AUD-2026-MOHFW-01", "system": "National e-Hospital Portal (NIC)", "standard": "CERT-In 2022 & DPDP Act 2023", "status": "NON_COMPLY", "open_ncs": 3, "critical_ncs": 2, "lead_auditor": "Ananya Iyer (CERT-In Empanelled)", "audit_date": "2026-11-05"},
        {"audit_id": "AUD-2026-MOHFW-02", "system": "U-WIN Vaccine Cold-Chain IoT Hub", "standard": "NCIIPC & ISO 27001", "status": "COMPLY", "open_ncs": 0, "critical_ncs": 0, "lead_auditor": "Prakash Verma (CISA)", "audit_date": "2026-11-10"},
        {"audit_id": "AUD-2026-MOHFW-03", "system": "ABDM Ayushman Health ID Exchange", "standard": "DISHA / DPDP Act 2023 & OWASP API", "status": "PARTIAL", "open_ncs": 1, "critical_ncs": 1, "lead_auditor": "Ananya Iyer (CERT-In Empanelled)", "audit_date": "2026-11-18"},
    ],
    "MORTH": [
        {"audit_id": "AUD-2026-MORTH-01", "system": "Parivahan Sewa & National e-Challan Portal", "standard": "CERT-In 2022 & MeitY GIGW 3.0", "status": "NON_COMPLY", "open_ncs": 3, "critical_ncs": 2, "lead_auditor": "Rohan Kulkarni (CISA)", "audit_date": "2026-10-25"},
        {"audit_id": "AUD-2026-MORTH-02", "system": "NETC FASTag & Vahan Settlement Gateway", "standard": "PCI-DSS / NCIIPC CII & ISO 27001", "status": "PARTIAL", "open_ncs": 1, "critical_ncs": 1, "lead_auditor": "Kavita Menon (CERT-In Lead)", "audit_date": "2026-11-14"},
    ],
}

FINDINGS = {
    "MEITY": [
        {"id": "NC-14", "audit_id": "AUD-2026-MEITY-02", "title": "Missing OAuth2 JWT Scope Validation on DigiLocker National API Gateway", "severity": "Critical", "category": "API Security", "status": "Open", "days_open": 42, "overdue_30d": True, "internet_facing": True, "policy_clause": "CERT-In Sec 4.2", "owner": "NIC DigiLocker API Unit", "plain_en": "The DigiLocker API Gateway accepts login tokens without checking what permissions the token has, so a low-level token could read restricted citizen documents.", "fix_steps": ["Enforce strict OAuth2 JWT scope & audience validation at the DigiLocker API Gateway.", "Set short token expiry (15 minutes) with automatic refresh rotation.", "Enable per-endpoint rate limiting (120 req/min) and re-test with sample tokens."]},
        {"id": "NC-15", "audit_id": "AUD-2026-MEITY-02", "title": "Unauthenticated Rate-Limit Bypass on e-Pramaan Verification API", "severity": "Critical", "category": "API Security", "status": "Open", "days_open": 38, "overdue_30d": True, "internet_facing": False, "policy_clause": "CERT-In Sec 4.2", "owner": "NIC DigiLocker API Unit", "plain_en": "Attackers can flood the e-Pramaan verification API by rotating X-Forwarded-For headers, risking citizen record scraping or service outage.", "fix_steps": ["Key rate limiting on verified client IP / API key rather than spoofable headers.", "Require mutual TLS or signed API keys for consuming ministries.", "Log and alert on 429 bursts in the MeitY SOC SIEM."]},
        {"id": "NC-16", "audit_id": "AUD-2026-MEITY-01", "title": "TLS 1.0/1.1 Enabled & Missing HSTS on UMANG Unified Citizen Portal", "severity": "Critical", "category": "Transport Security", "status": "Open", "days_open": 35, "overdue_30d": True, "internet_facing": False, "policy_clause": "MeitY GIGW 3.0 Sec 7.1", "owner": "NIC National Data Centre (NDC) WebOps", "plain_en": "The UMANG portal still allows outdated encryption (TLS 1.0/1.1) and lacks HSTS, making citizen sessions vulnerable to downgrade attacks.", "fix_steps": ["Disable TLS 1.0 and TLS 1.1 on Nginx/Load Balancer; enforce TLS 1.2+ / TLS 1.3.", "Add Strict-Transport-Security (max-age=31536000; includeSubDomains) header.", "Verify with STQC SSL/TLS baseline check and archive config proof."]},
        {"id": "NC-17", "audit_id": "AUD-2026-MEITY-01", "title": "SQL Injection Risk in Legacy UMANG Grievance Search Module", "severity": "Critical", "category": "Web Application", "status": "Open", "days_open": 21, "overdue_30d": False, "internet_facing": False, "policy_clause": "OWASP ASVS 5.3 / CERT-In", "owner": "NeGD Portal Engineering Team", "plain_en": "User search text is joined directly into a database query instead of using safe parameters, allowing attackers to read database tables.", "fix_steps": ["Replace string-concatenated SQL with parameterized prepared statements.", "Add strict allowlist input validation on grievance ID and state filters.", "Run SAST scan and attach clean diff as closure evidence."]},
        {"id": "NC-18", "audit_id": "AUD-2026-MEITY-01", "title": "Admin Console Lacks Mandatory Multi-Factor Authentication", "severity": "Critical", "category": "Identity & Access", "status": "Open", "days_open": 19, "overdue_30d": False, "internet_facing": False, "policy_clause": "ISO 27001 A.8.5", "owner": "MeitY IAM Security Cell", "plain_en": "Portal administrators can sign in with only a password. If one password leaks, an attacker gains full admin control.", "fix_steps": ["Enable mandatory TOTP/Hardware-key MFA for all admin and auditor accounts.", "Restrict admin console access to NICNET VPN / whitelisted IPs."]},
        {"id": "NC-19", "audit_id": "AUD-2026-MEITY-01", "title": "Unencrypted Citizen Aadhaar/PAN Exports in Temp Folder", "severity": "Critical", "category": "Data Privacy (DPDP)", "status": "Open", "days_open": 14, "overdue_30d": False, "internet_facing": False, "policy_clause": "DPDP Act 2023 Sec 8(5)", "owner": "NeGD Portal Engineering Team", "plain_en": "Temporary CSV reports containing citizen Aadhaar and PAN numbers are stored in plain text without encryption or auto-deletion.", "fix_steps": ["Mask Aadhaar (last 4 digits only) and PAN in all exported reports.", "Encrypt temporary files with KMS and auto-delete after 1 hour."]},
        {"id": "NC-20", "audit_id": "AUD-2026-MEITY-02", "title": "Outdated OpenSSL & FastAPI Dependencies with Known CVEs", "severity": "Critical", "category": "Supply Chain / SCA", "status": "Open", "days_open": 12, "overdue_30d": False, "internet_facing": False, "policy_clause": "CERT-In Patch Policy", "owner": "NIC MeghRaj Platform Team", "plain_en": "Core server libraries are behind on security patches and contain publicly known high-risk vulnerabilities.", "fix_steps": ["Upgrade OpenSSL and Python/Node dependencies to patched versions.", "Schedule weekly automated SCA checks before every release."]},
        {"id": "NC-21", "audit_id": "AUD-2026-MEITY-03", "title": "180-Day ICT Log Retention Not Enabled on MyGov Engagement DB", "severity": "Critical", "category": "Logging & Forensics", "status": "Open", "days_open": 9, "overdue_30d": False, "internet_facing": False, "policy_clause": "CERT-In Directions 2022 (iv)", "owner": "NIC DB Administration Cell", "plain_en": "Database access logs are rotated every 14 days instead of the mandatory 180 days required by CERT-In for incident investigation.", "fix_steps": ["Enable immutable 180-day log shipping to India-region SIEM/Storage.", "Synchronize DB server clocks with NIC/NPL NTP servers."]},
    ],
    "MOHFW": [
        {"id": "NC-H04", "audit_id": "AUD-2026-MOHFW-01", "title": "Missing Field-Level Encryption on National e-Hospital Diagnostic Reports", "severity": "Critical", "category": "Health Data Privacy", "status": "Open", "days_open": 36, "overdue_30d": True, "internet_facing": True, "policy_clause": "DPDP Act 2023 Sec 8(5)", "owner": "MoHFW National Health IT Cell", "plain_en": "Patient diagnostic lab reports stored in the National e-Hospital portal are not encrypted at the field level, exposing medical privacy if storage is breached.", "fix_steps": ["Enable AES-256 envelope encryption with Ministry KMS keys.", "Restrict diagnostic downloads to authenticated clinicians with ABDM consent."]},
        {"id": "NC-H05", "audit_id": "AUD-2026-MOHFW-01", "title": "Audit Trail Missing Clinician Role on e-Hospital Prescription Edits", "severity": "High", "category": "Logging & Forensics", "status": "Open", "days_open": 18, "overdue_30d": False, "internet_facing": False, "policy_clause": "CERT-In Directions 2022 (iv)", "owner": "NIC e-Hospital Engineering", "plain_en": "Edit logs record timestamps but do not capture which doctor or clinician role modified a patient prescription.", "fix_steps": ["Include verified user_id, role, and IP address in every write audit event.", "Forward e-Hospital audit logs to the MoHFW Health SOC for 180-day retention."]},
        {"id": "NC-H06", "audit_id": "AUD-2026-MOHFW-01", "title": "Unpatched Apache Struts Component on ORS OPD Appointment Portal", "severity": "Critical", "category": "Supply Chain / SCA", "status": "Open", "days_open": 33, "overdue_30d": True, "internet_facing": True, "policy_clause": "CERT-In Patch Policy", "owner": "MoHFW NDC Platform Team", "plain_en": "The public Online Registration System (ORS) OPD appointment portal runs a vulnerable library version with a known remote code execution flaw.", "fix_steps": ["Upgrade the framework package to the latest CERT-In recommended patched release.", "Deploy WAF virtual patch immediately until production maintenance window completes."]},
        {"id": "NC-H07", "audit_id": "AUD-2026-MOHFW-03", "title": "Missing Consent Artefact Verification on ABDM Health ID Exchange", "severity": "Critical", "category": "API Security", "status": "Open", "days_open": 14, "overdue_30d": False, "internet_facing": True, "policy_clause": "DPDP Act 2023 Sec 6 & CERT-In Sec 4.2", "owner": "NHA ABDM Integration Team", "plain_en": "Hospital connectors can pull Ayushman Bharat patient health summaries without verifying an active patient-signed consent artefact.", "fix_steps": ["Validate signed ABDM consent artefact & expiry before returning health records.", "Log every consent verification failure to the NHA Health SOC."]},
    ],
    "MORTH": [
        {"id": "NC-T01", "audit_id": "AUD-2026-MORTH-01", "title": "Default Credentials on 14 National Highway ANPR Edge Cameras", "severity": "Critical", "category": "IoT & Edge Security", "status": "Open", "days_open": 41, "overdue_30d": True, "internet_facing": True, "policy_clause": "CERT-In IoT Baseline & ISO 27001 A.8.5", "owner": "NHAI Traffic Field Engineering Unit", "plain_en": "Fourteen automated number-plate recognition cameras on national highways still use factory default admin passwords.", "fix_steps": ["Rotate all edge camera credentials using unique vault-managed keys.", "Isolate ANPR camera VLANs behind private APN / VPN with zero public exposure."]},
        {"id": "NC-T02", "audit_id": "AUD-2026-MORTH-01", "title": "Unencrypted Vehicle Owner PII in Parivahan e-Challan Webhook", "severity": "Critical", "category": "API Security", "status": "Open", "days_open": 32, "overdue_30d": True, "internet_facing": True, "policy_clause": "DPDP Act 2023 Sec 8(5) & CERT-In Sec 4.2", "owner": "NIC Parivahan API Team", "plain_en": "Challan webhooks transmit vehicle owner mobile numbers and addresses over plain HTTP without mutual TLS or payload signing.", "fix_steps": ["Enforce HTTPS TLS 1.3 + mutual TLS on all Parivahan e-Challan webhook endpoints.", "Sign payloads with HMAC-SHA256 and mask sensitive owner PII."]},
        {"id": "NC-T03", "audit_id": "AUD-2026-MORTH-01", "title": "Missing Rate Limiting on Public Vahan / Challan Lookup Portal", "severity": "High", "category": "Web Application", "status": "Open", "days_open": 15, "overdue_30d": False, "internet_facing": True, "policy_clause": "MeitY GIGW 3.0 Sec 7.1", "owner": "MoRTH Transport WebOps", "plain_en": "Automated bots can enumerate vehicle registration numbers on the Parivahan challan lookup page without CAPTCHA or rate limits.", "fix_steps": ["Enforce per-IP throttling (30 req/min) and OTP verification for full challan details."]},
        {"id": "NC-T04", "audit_id": "AUD-2026-MORTH-02", "title": "NETC FASTag Toll Reconciliation Batch Runs Without Checksum Verification", "severity": "Critical", "category": "Payment & Integrity", "status": "Open", "days_open": 11, "overdue_30d": False, "internet_facing": False, "policy_clause": "NCIIPC CII & ISO 27001 A.8.24", "owner": "IHMCL FASTag Settlement Team", "plain_en": "Nightly toll settlement files between plaza lanes and the national clearing house are processed without cryptographic signature verification.", "fix_steps": ["Sign every settlement batch with HSM-backed SHA-256 digital signatures.", "Reject and alert on any unsigned or tampered reconciliation file."]},
    ],
}

POLICIES = [
    {"code": "CERT-In Sec 4.2", "standard": "CERT-In Security Guidelines & API Baseline", "title": "API Authentication, Token Expiry & Rate Limiting", "summary": "All Government of India APIs must enforce OAuth2/OIDC scope validation, short-lived tokens, strict rate limiting, and non-spoofable client identity."},
    {"code": "CERT-In Directions 2022 (iv)", "standard": "CERT-In Directions (28 April 2022)", "title": "Mandatory 180-Day ICT Log Retention & NTP Sync", "summary": "All Ministries and government entities must securely maintain ICT system logs for a rolling period of 180 days within Indian jurisdiction and sync clocks to NIC/NPL NTP."},
    {"code": "MeitY GIGW 3.0 Sec 7.1", "standard": "Guidelines for Indian Government Websites (GIGW 3.0)", "title": "TLS 1.2+/1.3 Encryption & Security Headers", "summary": "Public government portals must disable TLS 1.0/1.1, enforce HTTPS with HSTS, CSP, X-Frame-Options, and pass STQC Safe-to-Host certification."},
    {"code": "DPDP Act 2023 Sec 8(5)", "standard": "Digital Personal Data Protection Act 2023", "title": "Reasonable Security Safeguards for Citizen PII", "summary": "Data fiduciaries must protect personal data (Aadhaar, PAN, health records, vehicle owner data) using encryption, masking, access control, and breach prevention."},
    {"code": "ISO 27001 A.8.5", "standard": "ISO/IEC 27001:2022 Annex A", "title": "Secure Authentication & Privileged MFA", "summary": "Multi-factor authentication is mandatory for all administrative, auditor, IoT edge, and privileged remote access accounts."},
]

COMPLIANCE_MATRIX = {
    "MEITY": [
        {"standard": "CERT-In Directions 2022", "total_controls": 28, "passed": 21, "failed": 7, "compliance_pct": 75},
        {"standard": "MeitY GIGW 3.0", "total_controls": 22, "passed": 17, "failed": 5, "compliance_pct": 77},
        {"standard": "ISO 27001:2022", "total_controls": 24, "passed": 18, "failed": 6, "compliance_pct": 75},
        {"standard": "DPDP Act 2023", "total_controls": 16, "passed": 11, "failed": 5, "compliance_pct": 69},
    ],
    "MOHFW": [
        {"standard": "CERT-In Directions 2022", "total_controls": 28, "passed": 24, "failed": 4, "compliance_pct": 86},
        {"standard": "DPDP Act 2023 (Health)", "total_controls": 16, "passed": 12, "failed": 4, "compliance_pct": 75},
        {"standard": "NCIIPC CII Guidelines", "total_controls": 18, "passed": 16, "failed": 2, "compliance_pct": 89},
    ],
    "MORTH": [
        {"standard": "CERT-In Directions 2022", "total_controls": 28, "passed": 22, "failed": 6, "compliance_pct": 79},
        {"standard": "MeitY GIGW 3.0", "total_controls": 22, "passed": 17, "failed": 5, "compliance_pct": 77},
        {"standard": "NCIIPC CII (Transport)", "total_controls": 18, "passed": 14, "failed": 4, "compliance_pct": 78},
    ],
}

SIEM_ALERTS = {
    "MEITY": [
        {"alert_id": "SIEM-901", "severity": "Critical", "asset": "DigiLocker National API Gateway", "summary": "340 unauthorized JWT replay attempts in last 2 hours (linked to NC-14)", "timestamp": "2026-11-28 10:15 IST"},
        {"alert_id": "SIEM-902", "severity": "High", "asset": "UMANG Unified Citizen Portal", "summary": "TLS 1.0 downgrade probe detected from external scanner (linked to NC-16)", "timestamp": "2026-11-28 09:40 IST"},
    ],
    "MOHFW": [
        {"alert_id": "SIEM-H01", "severity": "Critical", "asset": "National e-Hospital Portal (NIC)", "summary": "Bulk diagnostic report export triggered outside clinic hours (linked to NC-H04)", "timestamp": "2026-11-28 08:20 IST"},
        {"alert_id": "SIEM-H02", "severity": "High", "asset": "ABDM Ayushman Health ID Exchange", "summary": "Repeated unverified consent artefact probes from external clinic IP (linked to NC-H07)", "timestamp": "2026-11-28 11:05 IST"},
    ],
    "MORTH": [
        {"alert_id": "SIEM-T01", "severity": "Critical", "asset": "NHAI Highway ANPR Camera Cluster", "summary": "Automated SSH brute-force targeting default credentials on 4 edge cameras (linked to NC-T01)", "timestamp": "2026-11-28 09:12 IST"},
        {"alert_id": "SIEM-T02", "severity": "High", "asset": "Parivahan Sewa e-Challan Portal", "summary": "High-rate scraping of vehicle registration numbers detected (linked to NC-T03)", "timestamp": "2026-11-28 11:30 IST"},
    ],
}

GOVERNANCE = {
    "MEITY": {
        "auditable_entities": [
            {"entity_id": "ENT-M1", "name": "UMANG Unified Citizen Portal", "type": "National Citizen Portal", "criticality": "Critical (CII)", "hosting": "NIC National Data Centre (Shastri Park, Delhi)"},
            {"entity_id": "ENT-M2", "name": "DigiLocker National API Gateway", "type": "National REST API Gateway", "criticality": "Critical (CII)", "hosting": "NIC MeghRaj Cloud / GCP Mumbai"},
            {"entity_id": "ENT-M3", "name": "MyGov Citizen Engagement DB", "type": "PostgreSQL Database", "criticality": "High", "hosting": "NIC National Data Centre (Pune)"},
            {"entity_id": "ENT-M4", "name": "e-Pramaan National Auth Service", "type": "Identity & SSO Platform", "criticality": "Critical (CII)", "hosting": "NIC MeghRaj Cloud"},
        ],
        "auditors": [
            {"name": "Vikram Rao", "cert": "CISA, CERT-In Empanelled", "assigned_systems": ["UMANG Unified Citizen Portal", "MyGov Citizen Engagement DB"]},
            {"name": "Sneha Nair", "cert": "CISSP, CERT-In Lead Auditor", "assigned_systems": ["DigiLocker National API Gateway", "e-Pramaan National Auth Service"]},
        ],
        "role_matrix": [
            {"role": "CISO (MeitY)", "owner": "Rajesh Kulkarni, IAS", "permissions": "View all MeitY audits, approve remediation tickets, sign off STQC Safe-to-Host"},
            {"role": "Department Head (JS)", "owner": "Sunita Joshi", "permissions": "Executive risk review, approve escalations & budget actions"},
            {"role": "IT Officer", "owner": "Amit Patil", "permissions": "Investigate findings, coordinate with NIC/NeGD, propose tickets"},
            {"role": "Empanelled Auditor", "owner": "Vikram Rao / Sneha Nair", "permissions": "Read-only evidence verification & NC closure confirmation"},
        ],
    },
    "MOHFW": {
        "auditable_entities": [
            {"entity_id": "ENT-H1", "name": "National e-Hospital Portal (NIC)", "type": "National Health Portal", "criticality": "Critical (CII)", "hosting": "NIC MeghRaj Cloud (Delhi)"},
            {"entity_id": "ENT-H2", "name": "U-WIN Vaccine Cold-Chain IoT Hub", "type": "IoT Telemetry Platform", "criticality": "High", "hosting": "GCP asia-south1 (Mumbai)"},
            {"entity_id": "ENT-H3", "name": "ABDM Ayushman Health ID Exchange", "type": "Health Exchange Gateway", "criticality": "Critical (CII)", "hosting": "NHA National Data Centre (Hyderabad)"},
        ],
        "auditors": [
            {"name": "Ananya Iyer", "cert": "CERT-In Empanelled Auditor", "assigned_systems": ["National e-Hospital Portal (NIC)", "ABDM Ayushman Health ID Exchange"]},
            {"name": "Prakash Verma", "cert": "CISA", "assigned_systems": ["U-WIN Vaccine Cold-Chain IoT Hub"]},
        ],
        "role_matrix": [
            {"role": "CISO (MoHFW)", "owner": "Dr. Meera Deshmukh", "permissions": "Full visibility & approval authority for MoHFW national health systems"},
            {"role": "National Health IT Cell", "owner": "Dr. Sanjay Kale", "permissions": "Remediation owner for e-Hospital encryption & ABDM consent logs"},
        ],
    },
    "MORTH": {
        "auditable_entities": [
            {"entity_id": "ENT-T1", "name": "Parivahan Sewa & National e-Challan Portal", "type": "National Transport Platform", "criticality": "Critical (CII)", "hosting": "NIC Transport Data Centre (Delhi)"},
            {"entity_id": "ENT-T2", "name": "NETC FASTag & Vahan Settlement Gateway", "type": "National Toll Payment Switch", "criticality": "Critical (CII)", "hosting": "NPCI / GCP asia-south1 (Mumbai)"},
        ],
        "auditors": [
            {"name": "Rohan Kulkarni", "cert": "CISA, CERT-In Empanelled", "assigned_systems": ["Parivahan Sewa & National e-Challan Portal"]},
            {"name": "Kavita Menon", "cert": "CISSP, PCI-QSA", "assigned_systems": ["NETC FASTag & Vahan Settlement Gateway"]},
        ],
        "role_matrix": [
            {"role": "CISO (MoRTH)", "owner": "Sanjay Deshpande", "permissions": "Full visibility & approval authority for MoRTH transport & highway systems"},
            {"role": "NHAI Traffic Field Unit", "owner": "Nikhil Pawar", "permissions": "Edge ANPR camera hardening & Parivahan e-Challan API remediation"},
        ],
    },
}

INITIAL_TICKETS = [
    {"ticket_id": "SNOW-4410", "tenant_id": "MEITY", "finding_id": "NC-17", "title": "Fix SQLi in UMANG Grievance Search Module", "priority": "High", "assignee": "NeGD Portal Engineering Team", "status": "In Progress", "approved_by": "Rajesh Kulkarni"},
    {"ticket_id": "SNOW-4412", "tenant_id": "MOHFW", "finding_id": "NC-H04", "title": "Enable Field-Level Encryption on e-Hospital Diagnostic Reports", "priority": "High", "assignee": "MoHFW National Health IT Cell", "status": "Open", "approved_by": "Dr. Meera Deshmukh"},
    {"ticket_id": "SNOW-4415", "tenant_id": "MORTH", "finding_id": "NC-T01", "title": "Rotate Default Credentials on 14 NHAI Highway ANPR Cameras", "priority": "Critical", "assignee": "NHAI Traffic Field Engineering Unit", "status": "In Progress", "approved_by": "Sanjay Deshpande"},
]
