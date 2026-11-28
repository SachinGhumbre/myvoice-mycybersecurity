"use client";

import React, { useCallback, useEffect, useState } from "react";
import { Plus, ShieldCheck, Trash2, UserPlus } from "lucide-react";
import type { AuthUser } from "@/components/LoginView";

interface DepartmentOption {
  id: string;
  name: string;
  short_name: string;
}

interface AdminRbacPanelProps {
  apiBase: string;
  token: string;
}

const ROLES = [
  { id: "Admin", label: "System Administrator (Admin RBAC + Global)" },
  { id: "CISO", label: "CISO (Department Read + Ticket Approver)" },
  { id: "Department Head", label: "Department Head (Executive Read + Approver)" },
  { id: "IT Officer", label: "IT Officer (Department Read + Ticket Proposal)" },
  { id: "Auditor", label: "Empanelled Auditor (Department Read-Only)" },
];

export function AdminRbacPanel({ apiBase, token }: AdminRbacPanelProps) {
  const [users, setUsers] = useState<AuthUser[]>([]);
  const [departments, setDepartments] = useState<DepartmentOption[]>([]);
  const [showForm, setShowForm] = useState(false);
  const [username, setUsername] = useState("");
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("pass@123");
  const [role, setRole] = useState("CISO");
  const [tenantId, setTenantId] = useState("MH-DEPT-A");
  const [msg, setMsg] = useState("");
  const [err, setErr] = useState("");

  const load = useCallback(async () => {
    try {
      const r = await fetch(`${apiBase}/api/admin/users`, {
        headers: { Authorization: `Bearer ${token}` },
      });
      if (!r.ok) {
        setErr("Admin access denied.");
        return;
      }
      const d = await r.json();
      setUsers(d.users || []);
      setDepartments(d.departments || []);
    } catch {
      setErr("Failed to load RBAC users.");
    }
  }, [apiBase, token]);

  useEffect(() => {
    load();
  }, [load]);

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    setErr("");
    setMsg("");
    try {
      const res = await fetch(`${apiBase}/api/admin/users`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify({
          username,
          password,
          name,
          email,
          role,
          tenant_id: tenantId,
        }),
      });
      const data = await res.json();
      if (!res.ok) {
        setErr(data.detail || "Failed to create user.");
        return;
      }
      setMsg(`RBAC user '${username}' (${role} · ${tenantId}) created and persisted to SQLite database.`);
      setUsername("");
      setName("");
      setEmail("");
      setShowForm(false);
      await load();
    } catch {
      setErr("Failed to create user.");
    }
  };

  const handleUpdate = async (userId: number, patch: { role?: string; tenant_id?: string; active?: boolean }) => {
    setErr("");
    setMsg("");
    try {
      const res = await fetch(`${apiBase}/api/admin/users/${userId}`, {
        method: "PATCH",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify(patch),
      });
      if (!res.ok) {
        const d = await res.json();
        setErr(d.detail || "Update failed.");
        return;
      }
      setMsg("User RBAC assignment updated.");
      await load();
    } catch {
      setErr("Update failed.");
    }
  };

  const handleDelete = async (u: AuthUser) => {
    if (!confirm(`Delete RBAC user '${u.username}'?`)) return;
    setErr("");
    try {
      const res = await fetch(`${apiBase}/api/admin/users/${u.id}`, {
        method: "DELETE",
        headers: { Authorization: `Bearer ${token}` },
      });
      if (!res.ok) {
        const d = await res.json();
        setErr(d.detail || "Cannot delete user.");
        return;
      }
      setMsg(`Deleted user '${u.username}'.`);
      await load();
    } catch {
      setErr("Failed to delete user.");
    }
  };

  return (
    <main className="flex-1 max-w-[1400px] w-full mx-auto p-5 space-y-4">
      <section className="bg-white rounded-2xl border border-slate-200 p-5 shadow-sm">
        <div className="flex flex-wrap items-center justify-between gap-3 mb-4">
          <div>
            <h2 className="text-lg font-extrabold text-navy-900 flex items-center gap-2">
              <ShieldCheck className="w-5 h-5 text-blue-700" />
              RBAC User &amp; Department Admin Management ({users.length})
            </h2>
            <p className="text-xs text-slate-600 mt-0.5">
              Admin-Only Governance Panel. Manage government officers, assign department tenant boundaries (MH-DEPT-A / B / C), and control HITL approval permissions.
            </p>
          </div>
          <button
            onClick={() => setShowForm((s) => !s)}
            className="bg-navy-900 hover:bg-blue-800 text-white text-xs font-bold px-3.5 py-2 rounded-lg flex items-center gap-1.5"
          >
            <UserPlus className="w-4 h-4" />
            {showForm ? "Close Form" : "Add Officer / User"}
          </button>
        </div>

        {msg && (
          <div className="mb-3 rounded-lg border border-emerald-200 bg-emerald-50 px-3 py-2 text-xs font-semibold text-emerald-900">
            {msg}
          </div>
        )}
        {err && (
          <div className="mb-3 rounded-lg border border-red-200 bg-red-50 px-3 py-2 text-xs font-semibold text-red-800">
            {err}
          </div>
        )}

        {showForm && (
          <form onSubmit={handleCreate} className="mb-5 rounded-xl border border-blue-200 bg-blue-50/50 p-4 space-y-3">
            <h3 className="text-sm font-bold text-navy-900">Create New RBAC Officer Account</h3>
            <div className="grid gap-3 md:grid-cols-3">
              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">Username *</label>
                <input
                  required
                  value={username}
                  onChange={(e) => setUsername(e.target.value)}
                  placeholder="e.g. officer_b"
                  className="w-full rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs"
                />
              </div>
              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">Full Name *</label>
                <input
                  required
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                  placeholder="e.g. Priya Deshmukh"
                  className="w-full rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs"
                />
              </div>
              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">Official Email *</label>
                <input
                  type="email"
                  required
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="priya@mahagov.in"
                  className="w-full rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs"
                />
              </div>
              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">Password *</label>
                <input
                  type="password"
                  required
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  className="w-full rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs"
                />
              </div>
              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">RBAC Role *</label>
                <select
                  value={role}
                  onChange={(e) => setRole(e.target.value)}
                  className="w-full rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs"
                >
                  {ROLES.map((r) => (
                    <option key={r.id} value={r.id}>
                      {r.label}
                    </option>
                  ))}
                </select>
              </div>
              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">Department Scope *</label>
                <select
                  value={tenantId}
                  onChange={(e) => setTenantId(e.target.value)}
                  className="w-full rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs"
                >
                  {departments.map((d) => (
                    <option key={d.id} value={d.id}>
                      {d.id} — {d.short_name}
                    </option>
                  ))}
                </select>
              </div>
            </div>
            <div className="flex justify-end gap-2">
              <button
                type="button"
                onClick={() => setShowForm(false)}
                className="px-3 py-1.5 rounded-lg border border-slate-300 bg-white text-xs font-semibold text-slate-700"
              >
                Cancel
              </button>
              <button
                type="submit"
                className="bg-emerald-600 hover:bg-emerald-500 text-white text-xs font-bold px-3.5 py-1.5 rounded-lg flex items-center gap-1"
              >
                <Plus className="w-3.5 h-3.5" /> Save User to SQLite DB
              </button>
            </div>
          </form>
        )}

        <div className="overflow-x-auto">
          <table className="w-full text-left border-collapse text-xs">
            <thead>
              <tr className="bg-slate-100 border-b border-slate-200 text-[11px] uppercase text-slate-600">
                <th className="px-3 py-2.5">Officer</th>
                <th className="px-3 py-2.5">Email</th>
                <th className="px-3 py-2.5">RBAC Role</th>
                <th className="px-3 py-2.5">Department Tenant</th>
                <th className="px-3 py-2.5">HITL Approver</th>
                <th className="px-3 py-2.5">Status</th>
                <th className="px-3 py-2.5 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-200">
              {users.map((u) => (
                <tr key={u.id} className="hover:bg-slate-50">
                  <td className="px-3 py-2.5">
                    <div className="font-bold text-slate-900">{u.name}</div>
                    <div className="font-mono text-[11px] text-slate-500">{u.username}</div>
                  </td>
                  <td className="px-3 py-2.5 text-slate-600">{u.email}</td>
                  <td className="px-3 py-2.5">
                    <select
                      aria-label={`Role for ${u.username}`}
                      disabled={u.username === "admin"}
                      value={u.role}
                      onChange={(e) => handleUpdate(u.id, { role: e.target.value })}
                      className="rounded border border-slate-300 bg-white px-2 py-1 text-xs font-semibold"
                    >
                      {ROLES.map((r) => (
                        <option key={r.id} value={r.id}>
                          {r.id}
                        </option>
                      ))}
                    </select>
                  </td>
                  <td className="px-3 py-2.5">
                    <select
                      aria-label={`Department for ${u.username}`}
                      value={u.tenant_id}
                      onChange={(e) => handleUpdate(u.id, { tenant_id: e.target.value })}
                      className="rounded border border-slate-300 bg-white px-2 py-1 text-xs font-mono font-semibold"
                    >
                      {departments.map((d) => (
                        <option key={d.id} value={d.id}>
                          {d.id} ({d.short_name})
                        </option>
                      ))}
                    </select>
                  </td>
                  <td className="px-3 py-2.5">
                    <span
                      className={`px-2 py-0.5 rounded-full text-[10px] font-bold ${
                        u.can_approve ? "bg-emerald-100 text-emerald-800" : "bg-slate-100 text-slate-600"
                      }`}
                    >
                      {u.can_approve ? "YES (Approver)" : "Read / Propose"}
                    </span>
                  </td>
                  <td className="px-3 py-2.5">
                    <button
                      disabled={u.username === "admin"}
                      onClick={() => handleUpdate(u.id, { active: !u.active })}
                      className={`px-2 py-0.5 rounded-full text-[10px] font-bold ${
                        u.active ? "bg-blue-100 text-blue-800" : "bg-red-100 text-red-700"
                      }`}
                    >
                      {u.active ? "Active" : "Disabled"}
                    </button>
                  </td>
                  <td className="px-3 py-2.5 text-right">
                    {u.username !== "admin" && (
                      <button
                        onClick={() => handleDelete(u)}
                        className="p-1.5 rounded text-red-600 hover:bg-red-50"
                        title="Delete user"
                      >
                        <Trash2 className="w-4 h-4" />
                      </button>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>
    </main>
  );
}
