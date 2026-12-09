# HRIS Modules and Sub-Modules

This document outlines the complete inventory of all functional modules and sub-modules in the Enterprise HRIS application, structured according to the application's sidebar navigation hierarchy, application route URLs, and role access permissions.

---

## 1. Dashboard

| Sub-Module | Route / URL | Accessible Roles | Description |
|---|---|---|---|
| **HR Admin Dashboard** | `/dashboard/index`<br>`/dashboard/hr-admin` | Admin | Executive summary displaying workforce metrics, headcount stats, pending approvals, daily attendance feed, and quick search palette. |
| **Employee Dashboard** | `/dashboard/employee` | Employee, Manager, Admin | Personal employee dashboard displaying attendance clock widget, leave balances, pending requests, and announcements. |

---

## 2. Employees

| Sub-Module | Route / URL | Accessible Roles | Description |
|---|---|---|---|
| **All Employees** | `/employees/employee/index` | Admin | Complete workforce directory with multi-column filtering, status toggling, PJAX pagination, and export tools. |
| **Add Employee** | `/employees/employee/create` | Admin | Employee onboarding wizard to create employee records, assign departments/positions, and link user accounts. |
| **Departments** | `/employees/department/index` | Admin | Organization department management (Create, Read, Update, Delete) and employee assignment counts. |
| **Positions** | `/employees/position/index` | Admin | Job title and position hierarchy catalog management. |
| **Countries** | `/employees/country/index` | Admin | Geographical locations and regional office configuration. |

---

## 3. Attendance

| Sub-Module | Route / URL | Accessible Roles | Description |
|---|---|---|---|
| **All Records** | `/attendance/index` | Admin | Comprehensive time-log audit table across all employees and shifts. |
| **My Attendance** | `/attendance/my-attendance` | Employee, Manager, Admin | Personal daily time records (time-in, time-out, breaks, duration, and statuses). |
| **Daily Status** | `/attendance/report-daily` | Admin | Real-time daily snapshot of present, absent, on-leave, and late employees. |
| **Full Report** | `/attendance/report` | Admin | Consolidated attendance analytics with date range and department filters. |
| **Manage Shifts** | `/shift/index` | Admin | Configuration of shift schedules, grace periods, core working hours, and work days. |
| **Assign Shift** | `/employee-shift/assign` | Admin | Shift allocation tool to assign standard or custom work schedules to employees. |
| **Shift Assignments** | `/employee-shift/index` | Admin | Central registry of active and historical shift assignments. |
| **My Shift Change Requests** | `/shift-change-request/index` | Employee, Manager, Admin | Submission and status tracking for personal shift adjustment requests. |
| **Approve Shift Changes** | `/shift-change-request/pending-approval` | Manager, Admin | Review and approval workflow for employee shift schedule modifications. |
| **My Overtime Requests** | `/attendance/overtime-request/index` | Employee, Manager, Admin | Submission and tracking of pre-shift, post-shift, or rest-day overtime. |
| **Approve Overtime** | `/attendance/overtime-request/pending-approval` | Manager, Admin | Triage and approval workflow for submitted employee overtime hours. |
| **My Correction Requests** | `/correction-request/index` | Employee, Manager, Admin | Filing of attendance dispute tickets (missed punch, faulty biometric log). |
| **Approve Corrections** | `/correction-request/pending-approval` | Manager, Admin | Review and reconciliation queue for disputed employee time entries. |

---

## 4. Leave Management

| Sub-Module | Route / URL | Accessible Roles | Description |
|---|---|---|---|
| **My Leave Requests** | `/leave/leave-request/index` | Employee, Manager, Admin | Personal leave application history and current workflow statuses. |
| **Apply for Leave** | `/leave/leave-request/create` | Employee, Manager, Admin | Leave application form with dynamic balance checks and attachment upload. |
| **My Leave Balance** | `/leave/leave-balance/index` | Employee, Manager, Admin | Employee view of accrued, used, and remaining credits per leave type. |
| **Team Balances** | `/leave/leave-balance/index` | Manager, Admin | Supervisory overview of departmental team leave allocations. |
| **Approve Leave** | `/leave/leave-request/pending-approval` | Manager, Admin | Leave approval queue for supervisors and HR administrators. |
| **Manage Leave Types** | `/leave/leave-type/index` | Admin | Configuration of statutory (SIL, Maternity, Paternity) and company leave types. |
| **Manage Holidays** | `/leave/holiday/index` | Admin | Annual calendar setup for regular, special non-working, and company holidays. |

---

## 5. Payroll

| Sub-Module | Route / URL | Accessible Roles | Description |
|---|---|---|---|
| **Pay Periods** | `/pay-period/index` | Admin | Semi-monthly, bi-weekly, or monthly payroll cycle schedule management. |
| **Cutoff Settings** | `/cutoff-settings/index` | Admin | Rules and dates governing timesheet cutoffs and payroll calculation freezes. |
| **Timesheet Report** | `/payroll/timesheet/index` | Admin | Aggregated employee work hours, overtime, tardiness, and deductions for payroll computation. |
| **Import Timesheet** | `/attendance/import` | Admin | Batch CSV/Excel file import utility for external biometric time-clock data. |

---

## 6. Performance

| Sub-Module | Route / URL | Accessible Roles | Description |
|---|---|---|---|
| **My Reviews** | `/performance/review/index` | Employee, Manager, Admin | Individual performance appraisal forms, KPI scores, and self-evaluations. |
| **Team Reviews** | `/performance/review/index?filter=team` | Manager, Admin | Departmental review pipeline for managerial appraisals and scoring. |
| **Review Cycles** | `/performance/cycle/index` | Admin | Configuration of performance evaluation timelines, templates, and rating scales. |

---

## 7. Expenses

| Sub-Module | Route / URL | Accessible Roles | Description |
|---|---|---|---|
| **My Expenses / Expense Claims** | `/expense/claim/index` | Employee, Manager, Admin | History and status tracking of submitted reimbursement requests. |
| **Submit Expense** | `/expense/claim/create` | Employee, Manager, Admin | Expense claim entry form supporting multi-item receipts and currency handling. |
| **Reimbursements** | `/expense/reimbursement/index` | Admin | Financial settlement queue and disbursement records for approved claims. |
| **Pending Approvals** | `/expense/approval/pending` | Manager, Admin | Supervisory review and verification queue for employee receipts and amounts. |
| **Approval History** | `/expense/approval/history` | Manager, Admin | Audit log of approved, rejected, or modified expense claims. |

---

## 8. Users

| Sub-Module | Route / URL | Accessible Roles | Description |
|---|---|---|---|
| **All Users** | `/user/index` | Admin | User account administration, credential status, and role assignment overview. |
| **Create User** | `/user/create` | Admin | User provisioning interface to generate authentication credentials and link roles. |
| **Update User** | `/user/update` | Admin | Account maintenance, credential resets, and status activation/deactivation. |

---

## 9. Settings & RBAC Management

| Sub-Module | Route / URL | Accessible Roles | Description |
|---|---|---|---|
| **Company Settings** | `/employees/company/index` | Admin | Corporate profile, branding, tax identification, and localized business rules. |
| **RBAC Dashboard** | `/rbac/default/index` | Admin | High-level summary of security roles, assigned users, and permissions. |
| **RBAC Roles** | `/rbac/role/index` | Admin | Definition and permission mapping for standard and custom RBAC roles. |
| **RBAC Permissions** | `/rbac/permission/index` | Admin | Granular access control privileges covering routes, views, and actions. |
| **Assignments** | `/rbac/assignment/index` | Admin | User-to-role assignment matrix with bulk allocation features. |
| **Audit Trail** | `/rbac/audit/index` | Admin | Security audit trail tracking all RBAC permission and role alterations. |
| **Export / Import** | `/rbac/export/index` | Admin | JSON/YAML configuration migration utility for RBAC security schemas. |
| **Backup Management** | `/rbac/backup/index` | Admin | System configuration snapshots and restoration point controls. |

---

## 10. Compliance

| Sub-Module | Route / URL | Accessible Roles | Description |
|---|---|---|---|
| **Policies** | `/compliance/policy/index` | Employee, Manager, Admin | Corporate compliance documents (Privacy Notice, Acceptable Use Policy). |
| **Submit DSAR** | `/compliance/dsar/create` | Employee, Manager, Admin | Data Subject Access Request intake form compliant with RA 10173 (DPA). |
| **My DSAR Requests** | `/compliance/dsar/my` | Employee, Manager, Admin | Individual tracking of submitted personal data access or erasure requests. |
| **DSAR Queue** | `/compliance/dsar/index` | Admin | Data Protection Officer (DPO) triage queue to fulfill statutory privacy requests. |
| **ISMS Library** | `/compliance/isms-document/index` | Admin | Information Security Management System standard document repository. |

---

## 11. Audit Logs

| Sub-Module | Route / URL | Accessible Roles | Description |
|---|---|---|---|
| **Audit Logs** | `/audit-log/index` | Admin | Centralized system telemetry recording user actions, IP addresses, timestamps, and model mutations. |

---

## 12. Documentation & Support

| Sub-Module | Route / URL | Accessible Roles | Description |
|---|---|---|---|
| **Documentation** | `/documentation/index` | Employee, Manager, Admin | User guides, system documentation, and operational standard procedures. |
| **FAQs** | `/faq/index` | Employee, Manager, Admin | Knowledge base answering common system usage questions. |

---

## 13. Profile & Account Settings *(User Header Menu)*

| Sub-Module | Route / URL | Accessible Roles | Description |
|---|---|---|---|
| **My Profile** | `/profile/index` | Employee, Manager, Admin | Personal employee profile overview, contact details, and emergency contacts. |
| **Change Password** | `/profile/change-password` | Employee, Manager, Admin | Password modification form enforcing complexity standards and session rotation. |
| **Account Settings** | `/profile/settings` | Employee, Manager, Admin | User preferences (Regional Timezone, Items per page, Notification toggles). |

---

## 14. Authentication & Gateway *(System Services)*

| Sub-Module | Route / URL | Accessible Roles | Description |
|---|---|---|---|
| **Login & SSO** | `/site/login` | Public / All | Standard username/password authentication and Microsoft Entra ID SSO. |
| **Logout** | `/site/logout` | Authenticated | Session invalidation and secure cookie revocation. |
| **Policy Acknowledgment** | `/compliance/policy/acknowledge` | Authenticated | Mandatory first-login privacy notice and policy sign-off gateway. |
