"""SQLite persistence for RBAC Users/Sessions, Live Audit Database,
Officer Approval Gate (HITL), Voice Knowledge Capture, and Immutable Audit Trail.
"""
from __future__ import annotations

import hashlib
import json
import os
import secrets
import sqlite3
import sys
from datetime import datetime, timezone
from typing import Any

_MCP_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "mcp-services"))
if _MCP_DIR not in sys.path:
    sys.path.insert(0, _MCP_DIR)

from common.sample_data import AUDITS, COMPLIANCE_MATRIX, FINDINGS, INITIAL_TICKETS, SIEM_ALERTS

DB_PATH = os.getenv("MYVOICE_DB_PATH", os.path.join(os.path.dirname(__file__), "..", "data", "myvoice.db"))

DEFAULT_DEMO_USERS = [
    ("admin", "admin@123", "System Administrator", "admin@mahagov.in", "Admin", "MH-DEPT-A", 1, 1, ["users.manage", "audits.read", "tickets.approve", "kb.write"]),
    ("ciso_a", "ciso@123", "Rajesh Kulkarni", "rajesh.kulkarni@mahagov.in", "CISO", "MH-DEPT-A", 0, 1, ["audits.read", "tickets.approve", "kb.write"]),
    ("officer_a", "officer@123", "Amit Patil", "amit.patil@mahagov.in", "IT Officer", "MH-DEPT-A", 0, 0, ["audits.read", "tickets.propose", "kb.write"]),
    ("head_a", "head@123", "Sunita Joshi", "sunita.joshi@mahagov.in", "Department Head", "MH-DEPT-A", 0, 1, ["audits.read", "tickets.approve"]),
    ("auditor_a", "audit@123", "Vikram Rao (CISA)", "vikram.rao@cert-empanelled.in", "Auditor", "MH-DEPT-A", 0, 0, ["audits.read"]),
    ("ciso_b", "health@123", "Dr. Meera Deshmukh", "meera.deshmukh@health.mahagov.in", "CISO", "MH-DEPT-B", 0, 1, ["audits.read", "tickets.approve", "kb.write"]),
    ("ciso_c", "trans@123", "Sanjay Deshpande", "sanjay.deshpande@transport.mahagov.in", "CISO", "MH-DEPT-C", 0, 1, ["audits.read", "tickets.approve", "kb.write"]),
]


def _hash_password(password: str, salt: str = "myvoice_rbac_v2") -> str:
    return hashlib.sha256(f"{salt}:{password}".encode("utf-8")).hexdigest()


def _conn() -> sqlite3.Connection:
    os.makedirs(os.path.dirname(os.path.abspath(DB_PATH)), exist_ok=True)
    con = sqlite3.connect(DB_PATH)
    con.row_factory = sqlite3.Row
    return con


def init_db() -> None:
    with _conn() as con:
        con.executescript(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                name TEXT NOT NULL,
                email TEXT NOT NULL,
                role TEXT NOT NULL,
                tenant_id TEXT NOT NULL,
                is_admin INTEGER NOT NULL DEFAULT 0,
                can_approve INTEGER NOT NULL DEFAULT 0,
                permissions_json TEXT NOT NULL DEFAULT '[]',
                active INTEGER NOT NULL DEFAULT 1,
                created_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS sessions (
                token TEXT PRIMARY KEY,
                user_id INTEGER NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
            );
            CREATE TABLE IF NOT EXISTS audits (
                audit_id TEXT PRIMARY KEY,
                tenant_id TEXT NOT NULL,
                system TEXT NOT NULL,
                standard TEXT NOT NULL,
                status TEXT NOT NULL,
                open_ncs INTEGER NOT NULL,
                critical_ncs INTEGER NOT NULL,
                lead_auditor TEXT NOT NULL,
                audit_date TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS findings (
                id TEXT PRIMARY KEY,
                tenant_id TEXT NOT NULL,
                audit_id TEXT NOT NULL,
                title TEXT NOT NULL,
                severity TEXT NOT NULL,
                category TEXT NOT NULL,
                status TEXT NOT NULL,
                days_open INTEGER NOT NULL,
                overdue_30d INTEGER NOT NULL,
                internet_facing INTEGER NOT NULL,
                policy_clause TEXT NOT NULL,
                owner TEXT NOT NULL,
                plain_en TEXT NOT NULL,
                fix_steps_json TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS siem_alerts (
                alert_id TEXT PRIMARY KEY,
                tenant_id TEXT NOT NULL,
                severity TEXT NOT NULL,
                asset TEXT NOT NULL,
                summary TEXT NOT NULL,
                timestamp TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS compliance_matrix (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                tenant_id TEXT NOT NULL,
                standard TEXT NOT NULL,
                total_controls INTEGER NOT NULL,
                passed INTEGER NOT NULL,
                failed INTEGER NOT NULL,
                compliance_pct INTEGER NOT NULL
            );
            CREATE TABLE IF NOT EXISTS tickets (
                ticket_id TEXT PRIMARY KEY,
                tenant_id TEXT NOT NULL,
                finding_id TEXT NOT NULL,
                title TEXT NOT NULL,
                priority TEXT NOT NULL,
                assignee TEXT NOT NULL,
                status TEXT NOT NULL,
                approved_by TEXT NOT NULL,
                created_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS audit_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL,
                tenant_id TEXT NOT NULL,
                user_name TEXT NOT NULL,
                user_role TEXT NOT NULL,
                action_type TEXT NOT NULL,
                query_text TEXT NOT NULL,
                agents_used TEXT NOT NULL,
                mcp_calls TEXT NOT NULL,
                status TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS pending_approvals (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                created_at TEXT NOT NULL,
                tenant_id TEXT NOT NULL,
                requested_by TEXT NOT NULL,
                requested_role TEXT NOT NULL,
                action_title TEXT NOT NULL,
                action_summary TEXT NOT NULL,
                mcp_service TEXT NOT NULL,
                mcp_tool TEXT NOT NULL,
                payload_json TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'pending',
                decided_by TEXT,
                decided_at TEXT,
                result_json TEXT
            );
            CREATE TABLE IF NOT EXISTS captured_knowledge (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                created_at TEXT NOT NULL,
                tenant_id TEXT NOT NULL,
                author_name TEXT NOT NULL,
                author_role TEXT NOT NULL,
                category TEXT NOT NULL,
                title TEXT NOT NULL,
                note TEXT NOT NULL
            );
            """
        )
        _seed_initial_data(con)


def _seed_initial_data(con: sqlite3.Connection) -> None:
    ts = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    # 1. Seed default RBAC users if empty
    if con.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 0:
        for username, pwd, name, email, role, tid, is_adm, can_app, perms in DEFAULT_DEMO_USERS:
            con.execute(
                """
                INSERT INTO users (username, password_hash, name, email, role, tenant_id, is_admin, can_approve, permissions_json, active, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 1, ?)
                """,
                (username, _hash_password(pwd), name, email, role, tid, is_adm, can_app, json.dumps(perms), ts),
            )

    # 2. Seed live Audit DB tables if empty
    if con.execute("SELECT COUNT(*) FROM audits").fetchone()[0] == 0:
        for tid, items in AUDITS.items():
            for a in items:
                con.execute(
                    "INSERT INTO audits (audit_id, tenant_id, system, standard, status, open_ncs, critical_ncs, lead_auditor, audit_date) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                    (a["audit_id"], tid, a["system"], a["standard"], a["status"], a["open_ncs"], a["critical_ncs"], a["lead_auditor"], a["audit_date"]),
                )

    if con.execute("SELECT COUNT(*) FROM findings").fetchone()[0] == 0:
        for tid, items in FINDINGS.items():
            for f in items:
                con.execute(
                    """
                    INSERT INTO findings (id, tenant_id, audit_id, title, severity, category, status, days_open, overdue_30d, internet_facing, policy_clause, owner, plain_en, fix_steps_json)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        f["id"], tid, f["audit_id"], f["title"], f["severity"], f["category"], f["status"],
                        f["days_open"], 1 if f["overdue_30d"] else 0, 1 if f["internet_facing"] else 0,
                        f["policy_clause"], f["owner"], f["plain_en"], json.dumps(f["fix_steps"]),
                    ),
                )

    if con.execute("SELECT COUNT(*) FROM siem_alerts").fetchone()[0] == 0:
        for tid, items in SIEM_ALERTS.items():
            for s in items:
                con.execute(
                    "INSERT INTO siem_alerts (alert_id, tenant_id, severity, asset, summary, timestamp) VALUES (?, ?, ?, ?, ?, ?)",
                    (s["alert_id"], tid, s["severity"], s["asset"], s["summary"], s.get("timestamp", ts)),
                )

    if con.execute("SELECT COUNT(*) FROM compliance_matrix").fetchone()[0] == 0:
        for tid, items in COMPLIANCE_MATRIX.items():
            for m in items:
                con.execute(
                    "INSERT INTO compliance_matrix (tenant_id, standard, total_controls, passed, failed, compliance_pct) VALUES (?, ?, ?, ?, ?, ?)",
                    (tid, m["standard"], m["total_controls"], m["passed"], m["failed"], m["compliance_pct"]),
                )

    if con.execute("SELECT COUNT(*) FROM tickets").fetchone()[0] == 0:
        for tk in INITIAL_TICKETS:
            con.execute(
                "INSERT INTO tickets (ticket_id, tenant_id, finding_id, title, priority, assignee, status, approved_by, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (tk["ticket_id"], tk["tenant_id"], tk["finding_id"], tk["title"], tk["priority"], tk["assignee"], tk["status"], tk["approved_by"], ts),
            )


# ---------------- RBAC AUTH & USER MANAGEMENT ----------------

def _user_dict(row: sqlite3.Row) -> dict[str, Any]:
    d = dict(row)
    d.pop("password_hash", None)
    d["is_admin"] = bool(d["is_admin"])
    d["can_approve"] = bool(d["can_approve"])
    d["active"] = bool(d["active"])
    d["permissions"] = json.loads(d.pop("permissions_json", "[]"))
    return d


def authenticate_user(username: str, password: str) -> tuple[str, dict[str, Any]] | None:
    with _conn() as con:
        row = con.execute(
            "SELECT * FROM users WHERE LOWER(username) = LOWER(?) AND active = 1",
            (username.strip(),),
        ).fetchone()
        if not row or row["password_hash"] != _hash_password(password):
            return None
        token = f"mv_{secrets.token_urlsafe(24)}"
        ts = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
        con.execute("INSERT INTO sessions (token, user_id, created_at) VALUES (?, ?, ?)", (token, row["id"], ts))
        return token, _user_dict(row)


def get_user_by_token(token: str) -> dict[str, Any] | None:
    if not token:
        return None
    with _conn() as con:
        row = con.execute(
            """
            SELECT u.* FROM sessions s
            JOIN users u ON u.id = s.user_id
            WHERE s.token = ? AND u.active = 1
            """,
            (token.strip(),),
        ).fetchone()
    return _user_dict(row) if row else None


def list_users() -> list[dict[str, Any]]:
    with _conn() as con:
        rows = con.execute("SELECT * FROM users ORDER BY id ASC").fetchall()
    return [_user_dict(r) for r in rows]


def create_user(
    username: str,
    password: str,
    name: str,
    email: str,
    role: str,
    tenant_id: str,
    permissions: list[str] | None = None,
) -> dict[str, Any]:
    ts = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    is_admin = 1 if role == "Admin" else 0
    can_approve = 1 if role in ("Admin", "CISO", "Department Head") else 0
    perms = permissions if permissions is not None else (
        ["users.manage", "audits.read", "tickets.approve", "kb.write"]
        if is_admin
        else (["audits.read", "tickets.approve", "kb.write"] if can_approve else ["audits.read", "tickets.propose"])
    )
    with _conn() as con:
        cur = con.execute(
            """
            INSERT INTO users (username, password_hash, name, email, role, tenant_id, is_admin, can_approve, permissions_json, active, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 1, ?)
            """,
            (username.strip(), _hash_password(password), name.strip(), email.strip(), role, tenant_id, is_admin, can_approve, json.dumps(perms), ts),
        )
        row = con.execute("SELECT * FROM users WHERE id = ?", (int(cur.lastrowid),)).fetchone()
    return _user_dict(row)


def update_user(user_id: int, role: str | None = None, tenant_id: str | None = None, active: bool | None = None) -> dict[str, Any] | None:
    with _conn() as con:
        row = con.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
        if not row:
            return None
        new_role = role or row["role"]
        new_tenant = tenant_id or row["tenant_id"]
        new_active = row["active"] if active is None else (1 if active else 0)
        is_admin = 1 if new_role == "Admin" else 0
        can_approve = 1 if new_role in ("Admin", "CISO", "Department Head") else 0
        con.execute(
            "UPDATE users SET role = ?, tenant_id = ?, is_admin = ?, can_approve = ?, active = ? WHERE id = ?",
            (new_role, new_tenant, is_admin, can_approve, new_active, user_id),
        )
        updated = con.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
    return _user_dict(updated) if updated else None


def delete_user(user_id: int) -> bool:
    with _conn() as con:
        row = con.execute("SELECT username FROM users WHERE id = ?", (user_id,)).fetchone()
        if not row or row["username"] == "admin":
            return False
        con.execute("DELETE FROM sessions WHERE user_id = ?", (user_id,))
        con.execute("DELETE FROM users WHERE id = ?", (user_id,))
    return True


# ---------------- LIVE AUDIT DATABASE QUERIES ----------------

def db_list_audits(tenant_id: str | None) -> list[dict[str, Any]]:
    with _conn() as con:
        if not tenant_id or tenant_id == "ALL":
            rows = con.execute("SELECT * FROM audits ORDER BY tenant_id ASC, audit_date DESC").fetchall()
        else:
            rows = con.execute("SELECT * FROM audits WHERE tenant_id = ? ORDER BY audit_date DESC", (tenant_id,)).fetchall()
    return [dict(r) for r in rows]


def db_list_findings(tenant_id: str | None) -> list[dict[str, Any]]:
    with _conn() as con:
        if not tenant_id or tenant_id == "ALL":
            rows = con.execute("SELECT * FROM findings ORDER BY days_open DESC").fetchall()
        else:
            rows = con.execute("SELECT * FROM findings WHERE tenant_id = ? ORDER BY days_open DESC", (tenant_id,)).fetchall()
    out = []
    for r in rows:
        d = dict(r)
        d["overdue_30d"] = bool(d["overdue_30d"])
        d["internet_facing"] = bool(d["internet_facing"])
        d["fix_steps"] = json.loads(d.pop("fix_steps_json", "[]"))
        out.append(d)
    return out


def db_list_siem_alerts(tenant_id: str | None) -> list[dict[str, Any]]:
    with _conn() as con:
        if not tenant_id or tenant_id == "ALL":
            rows = con.execute("SELECT * FROM siem_alerts ORDER BY tenant_id ASC, alert_id ASC").fetchall()
        else:
            rows = con.execute("SELECT * FROM siem_alerts WHERE tenant_id = ? ORDER BY alert_id ASC", (tenant_id,)).fetchall()
    return [dict(r) for r in rows]


def db_get_compliance_matrix(tenant_id: str | None) -> list[dict[str, Any]]:
    with _conn() as con:
        if not tenant_id or tenant_id == "ALL":
            rows = con.execute("SELECT tenant_id, standard, total_controls, passed, failed, compliance_pct FROM compliance_matrix ORDER BY tenant_id ASC").fetchall()
        else:
            rows = con.execute("SELECT standard, total_controls, passed, failed, compliance_pct FROM compliance_matrix WHERE tenant_id = ?", (tenant_id,)).fetchall()
    return [dict(r) for r in rows]


def db_list_tickets(tenant_id: str | None) -> list[dict[str, Any]]:
    with _conn() as con:
        if not tenant_id or tenant_id == "ALL":
            rows = con.execute("SELECT * FROM tickets ORDER BY created_at DESC").fetchall()
        else:
            rows = con.execute("SELECT * FROM tickets WHERE tenant_id = ? ORDER BY created_at DESC", (tenant_id,)).fetchall()
    return [dict(r) for r in rows]


def db_save_ticket(ticket: dict[str, Any]) -> None:
    ts = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    with _conn() as con:
        con.execute(
            """
            INSERT OR REPLACE INTO tickets (ticket_id, tenant_id, finding_id, title, priority, assignee, status, approved_by, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                ticket["ticket_id"],
                ticket["tenant_id"],
                ticket["finding_id"],
                ticket["title"],
                ticket["priority"],
                ticket["assignee"],
                ticket["status"],
                ticket["approved_by"],
                ts,
            ),
        )


def db_find_entity_owner_tenant(nc_id: str | None = None, audit_id: str | None = None) -> str | None:
    with _conn() as con:
        if nc_id:
            row = con.execute("SELECT tenant_id FROM findings WHERE UPPER(id) = UPPER(?)", (nc_id,)).fetchone()
            if row:
                return row["tenant_id"]
        if audit_id:
            row = con.execute("SELECT tenant_id FROM audits WHERE UPPER(audit_id) = UPPER(?)", (audit_id,)).fetchone()
            if row:
                return row["tenant_id"]
    return None


# ---------------- AUDIT LOGS, APPROVALS & CAPTURED KB ----------------

def log_audit_event(
    tenant_id: str,
    user_name: str,
    user_role: str,
    action_type: str,
    query_text: str,
    agents_used: list[str],
    mcp_calls: list[str],
    status: str = "OK",
) -> int:
    ts = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    with _conn() as con:
        cur = con.execute(
            """
            INSERT INTO audit_logs (timestamp, tenant_id, user_name, user_role, action_type, query_text, agents_used, mcp_calls, status)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (ts, tenant_id, user_name, user_role, action_type, query_text, json.dumps(agents_used), json.dumps(mcp_calls), status),
        )
        return int(cur.lastrowid)


def list_audit_logs(tenant_id: str | None, limit: int = 25) -> list[dict[str, Any]]:
    with _conn() as con:
        if not tenant_id or tenant_id == "ALL":
            rows = con.execute("SELECT * FROM audit_logs ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
        else:
            rows = con.execute(
                "SELECT * FROM audit_logs WHERE tenant_id = ? ORDER BY id DESC LIMIT ?",
                (tenant_id, limit),
            ).fetchall()
    out = []
    for r in rows:
        d = dict(r)
        d["agents_used"] = json.loads(d["agents_used"])
        d["mcp_calls"] = json.loads(d["mcp_calls"])
        out.append(d)
    return out


def create_approval_request(
    tenant_id: str,
    requested_by: str,
    requested_role: str,
    action_title: str,
    action_summary: str,
    mcp_service: str,
    mcp_tool: str,
    payload: list[dict[str, Any]],
) -> dict[str, Any]:
    ts = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    with _conn() as con:
        cur = con.execute(
            """
            INSERT INTO pending_approvals
            (created_at, tenant_id, requested_by, requested_role, action_title, action_summary, mcp_service, mcp_tool, payload_json, status)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'pending')
            """,
            (ts, tenant_id, requested_by, requested_role, action_title, action_summary, mcp_service, mcp_tool, json.dumps(payload)),
        )
        aid = int(cur.lastrowid)
        row = con.execute("SELECT * FROM pending_approvals WHERE id = ?", (aid,)).fetchone()
    d = dict(row)
    d["payload"] = json.loads(d.pop("payload_json"))
    d["result"] = None
    return d


def list_approvals(tenant_id: str | None) -> list[dict[str, Any]]:
    with _conn() as con:
        if not tenant_id or tenant_id == "ALL":
            rows = con.execute("SELECT * FROM pending_approvals ORDER BY id DESC LIMIT 30").fetchall()
        else:
            rows = con.execute(
                "SELECT * FROM pending_approvals WHERE tenant_id = ? ORDER BY id DESC LIMIT 20",
                (tenant_id,),
            ).fetchall()
    out = []
    for r in rows:
        d = dict(r)
        d["payload"] = json.loads(d.pop("payload_json"))
        d["result"] = json.loads(d.pop("result_json")) if d.get("result_json") else None
        out.append(d)
    return out


def get_approval(approval_id: int) -> dict[str, Any] | None:
    with _conn() as con:
        row = con.execute("SELECT * FROM pending_approvals WHERE id = ?", (approval_id,)).fetchone()
    if not row:
        return None
    d = dict(row)
    d["payload"] = json.loads(d.pop("payload_json"))
    d["result"] = json.loads(d.pop("result_json")) if d.get("result_json") else None
    return d


def update_approval_decision(approval_id: int, status: str, decided_by: str, result: Any = None) -> dict[str, Any] | None:
    ts = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    with _conn() as con:
        con.execute(
            "UPDATE pending_approvals SET status = ?, decided_by = ?, decided_at = ?, result_json = ? WHERE id = ?",
            (status, decided_by, ts, json.dumps(result) if result is not None else None, approval_id),
        )
    return get_approval(approval_id)


def capture_knowledge(
    tenant_id: str,
    author_name: str,
    author_role: str,
    title: str,
    note: str,
    category: str = "Field Observation",
) -> dict[str, Any]:
    ts = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    with _conn() as con:
        cur = con.execute(
            """
            INSERT INTO captured_knowledge (created_at, tenant_id, author_name, author_role, category, title, note)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (ts, tenant_id, author_name, author_role, category, title, note),
        )
        kid = int(cur.lastrowid)
        row = con.execute("SELECT * FROM captured_knowledge WHERE id = ?", (kid,)).fetchone()
    return dict(row)


def list_captured_knowledge(tenant_id: str | None, limit: int = 15) -> list[dict[str, Any]]:
    with _conn() as con:
        if not tenant_id or tenant_id == "ALL":
            rows = con.execute("SELECT * FROM captured_knowledge ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
        else:
            rows = con.execute(
                "SELECT * FROM captured_knowledge WHERE tenant_id = ? ORDER BY id DESC LIMIT ?",
                (tenant_id, limit),
            ).fetchall()
    return [dict(r) for r in rows]
