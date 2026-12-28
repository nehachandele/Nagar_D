import re
from typing import Any, Dict, List, Optional, Tuple
from sqlalchemy.orm import Session

from app.models.audit_log import ComplaintStatusHistory
from app.models.complaint import Complaint
from app.models.department import Department
from app.models.user import User
from app.schemas.chat import ChatAction, ChatContext, ChatResponse
from app.services.ai_service import CATEGORY_TO_DEPARTMENT
from app.utils.geo import calculate_haversine_distance

CATEGORY_KEYWORDS: List[Tuple[str, str, Tuple[str, ...]]] = [
    ("Pothole", "high", ("pothole", "potholes", "gaddha", "gaddhe", "pit", "crater")),
    ("Road Damage", "high", ("road damage", "broken road", "sadak", "footpath", "asphalt", "crack")),
    ("Garbage", "medium", ("garbage", "trash", "waste", "kachra", "litter", "dump", "sanitation", "dustbin")),
    ("Water Leakage", "critical", ("water leak", "water leakage", "pipe burst", "sewage", "drain", "paani", "nali", "flooding")),
    ("Broken Streetlight", "medium", ("streetlight", "street light", "lamp", "dark road", "bulb", "pole", "bijli")),
    ("Encroachment", "medium", ("encroachment", "illegal stall", "blocked footpath", "kabza", "hawker", "trespass")),
]

SEVERITY_KEYWORDS: List[Tuple[str, Tuple[str, ...]]] = [
    ("critical", ("critical", "urgent", "emergency", "dangerous", "accident", "severe", "major")),
    ("high", ("high", "big", "huge", "deep", "bad", "heavy")),
    ("low", ("low", "minor", "small")),
]


def _detect_category_and_severity(text: str) -> Tuple[Optional[str], str]:
    """Infer civic category and severity from English or Hinglish text."""
    lower = text.lower()
    detected_category = None
    default_severity = "medium"

    for category, cat_sev, keywords in CATEGORY_KEYWORDS:
        if any(kw in lower for kw in keywords):
            detected_category = category
            default_severity = cat_sev
            break

    for sev, keywords in SEVERITY_KEYWORDS:
        if any(kw in lower for kw in keywords):
            return detected_category, sev

    return detected_category, default_severity


def _extract_complaint_id(text: str, context: Optional[ChatContext]) -> Optional[int]:
    """Extract complaint ID from `#12` / `complaint 12` patterns or UI context."""
    match = re.search(r"(?:#|complaint\s*(?:id|no\.?)?\s*|id\s*:?\s*)(\d+)", text, re.IGNORECASE)
    if match:
        return int(match.group(1))
    if context and context.complaint_id:
        return context.complaint_id
    return None


def _build_draft_title(category: str, text: str) -> str:
    """Create a concise complaint title from the user's chat description."""
    cleaned = re.sub(r"\s+", " ", text).strip()
    if len(cleaned) <= 60:
        return cleaned.capitalize()
    return f"{category} issue: {cleaned[:48].rstrip()}..."


def _format_department_name(db: Session, department_id: Optional[int], category: str) -> str:
    """Resolve department display name from DB or fallback mapping."""
    if department_id:
        dept = db.query(Department).filter(Department.id == department_id).first()
        if dept:
            return dept.name
    return CATEGORY_TO_DEPARTMENT.get(category, "General Administration")


def _handle_status_lookup(
    db: Session,
    current_user: User,
    complaint_id: Optional[int],
    text: str,
) -> ChatResponse:
    """Look up live complaint status & latest timeline entry respecting RBAC."""
    is_authority = current_user.role in ("officer", "admin")

    if complaint_id is not None:
        query = db.query(Complaint).filter(Complaint.id == complaint_id)
        if not is_authority:
            query = query.filter(Complaint.citizen_id == current_user.id)
        complaint = query.first()

        if not complaint:
            return ChatResponse(
                reply=(
                    f"I couldn't find complaint #{complaint_id}"
                    + (" under your account." if not is_authority else ".")
                    + " Please double-check the complaint ID or open the Tracking tab."
                ),
                intent="status_lookup",
                role_scope=current_user.role,
                suggestions=["Show my complaints", "File a new issue"] if not is_authority else ["Show overview", "Show critical issues"],
                action=ChatAction(type="NAVIGATE", label="Open Tracking", screen="Tracking") if not is_authority else None,
            )

        dept_name = _format_department_name(db, complaint.department_id, complaint.category)
        latest_hist = (
            db.query(ComplaintStatusHistory)
            .filter(ComplaintStatusHistory.complaint_id == complaint.id)
            .order_by(ComplaintStatusHistory.created_at.desc())
            .first()
        )
        note_line = f"\nLatest note: \"{latest_hist.comment}\"" if latest_hist and latest_hist.comment else ""
        dup_line = (
            f"\nDuplicate flag: Linked near complaint #{complaint.duplicate_of_id} (score {round((complaint.duplicate_score or 0) * 100)}%)."
            if complaint.is_potential_duplicate and complaint.duplicate_of_id
            else ""
        )

        action = (
            ChatAction(
                type="OPEN_COMPLAINT",
                label=f"Inspect #{complaint.id}",
                params={"complaintId": complaint.id},
            )
            if is_authority
            else ChatAction(
                type="NAVIGATE",
                label=f"Track #{complaint.id}",
                screen="Tracking",
                params={"complaintId": complaint.id},
            )
        )

        return ChatResponse(
            reply=(
                f"Complaint #{complaint.id} ({complaint.title}) is currently **{complaint.status.replace('_', ' ').upper()}**.\n"
                f"• Category: {complaint.category} ({complaint.severity} severity)\n"
                f"• Department: {dept_name}\n"
                f"• Priority Score: {complaint.priority_score or 0}/100"
                f"{dup_line}{note_line}"
            ),
            intent="status_lookup",
            role_scope=current_user.role,
            suggestions=(
                [f"Draft update for #{complaint.id}", "Show critical queue"]
                if is_authority
                else ["Check nearby issues", "Report another issue"]
            ),
            action=action,
            data={"complaint_id": complaint.id, "status": complaint.status},
        )

    # No specific ID requested: summarize user's recent complaints (or queue for authority)
    if is_authority:
        return _handle_authority_analytics(db, current_user, text)

    my_complaints = (
        db.query(Complaint)
        .filter(Complaint.citizen_id == current_user.id)
        .order_by(Complaint.created_at.desc())
        .limit(5)
        .all()
    )
    if not my_complaints:
        return ChatResponse(
            reply="You haven't filed any civic complaints yet. Describe an issue here or tap Report to capture a photo with GPS.",
            intent="status_lookup",
            role_scope=current_user.role,
            suggestions=["Report a pothole", "Check nearby issues", "How does priority work?"],
            action=ChatAction(type="NAVIGATE", label="Report Issue", screen="Report"),
        )

    lines = [
        f"• #{c.id}: {c.title} — {c.status.replace('_', ' ').upper()} ({c.category})"
        for c in my_complaints
    ]
    latest = my_complaints[0]
    return ChatResponse(
        reply="Here are your most recent complaints:\n" + "\n".join(lines),
        intent="status_lookup",
        role_scope=current_user.role,
        suggestions=[f"Status of #{latest.id}", "Report a new issue", "Check nearby issues"],
        action=ChatAction(
            type="NAVIGATE",
            label=f"View #{latest.id} Timeline",
            screen="Tracking",
            params={"complaintId": latest.id},
        ),
        data={"count": len(my_complaints), "latest_id": latest.id},
    )


def _handle_nearby_check(db: Session, current_user: User, context: Optional[ChatContext]) -> ChatResponse:
    """Check active civic issues near the user's current GPS coordinates."""
    if not context or context.latitude is None or context.longitude is None:
        return ChatResponse(
            reply="I need your GPS coordinates to scan nearby civic complaints. You can open the Nearby tab to view issues around you.",
            intent="nearby_check",
            role_scope=current_user.role,
            suggestions=["Show my complaints", "Report a pothole"],
            action=ChatAction(type="NAVIGATE", label="Open Nearby Map", screen="Nearby"),
        )

    active = db.query(Complaint).filter(Complaint.status.notin_(["rejected", "withdrawn"])).all()
    nearby: List[Tuple[Complaint, float]] = []
    for item in active:
        dist = calculate_haversine_distance(context.latitude, context.longitude, item.latitude, item.longitude)
        if dist <= 1000.0:
            nearby.append((item, dist))

    nearby.sort(key=lambda pair: pair[1])
    top = nearby[:3]
    if not top:
        return ChatResponse(
            reply="No active civic complaints were found within 1 km of your location. You can file a new report if you spot an issue.",
            intent="nearby_check",
            role_scope=current_user.role,
            suggestions=["Report an issue", "Show my complaints"],
            action=ChatAction(type="NAVIGATE", label="Report New Issue", screen="Report"),
            data={"nearby_count": 0},
        )

    lines = [f"• #{c.id} {c.category}: {c.title} ({round(d)}m away, {c.status})" for c, d in top]
    close_warning = (
        "\nNote: Reports within 150m of an existing similar issue may be flagged as potential duplicates."
        if top[0][1] <= 150.0
        else ""
    )
    return ChatResponse(
        reply=f"Found {len(nearby)} active complaint(s) within 1 km:\n" + "\n".join(lines) + close_warning,
        intent="nearby_check",
        role_scope=current_user.role,
        suggestions=["Open Nearby tab", "Report different issue"],
        action=ChatAction(type="NAVIGATE", label="View Nearby Issues", screen="Nearby"),
        data={"nearby_count": len(nearby)},
    )


def _handle_file_issue_helper(
    db: Session,
    current_user: User,
    text: str,
    category: str,
    severity: str,
) -> ChatResponse:
    """Prepare a prefilled report draft and check whether a department handles it."""
    dept_name = _format_department_name(db, None, category)
    draft_title = _build_draft_title(category, text)

    return ChatResponse(
        reply=(
            f"I've prepared a **{category}** complaint draft for you:\n"
            f"• Suggested Severity: {severity.upper()}\n"
            f"• Routed Department: {dept_name}\n\n"
            "Tap **Open Prefilled Form** below to attach a photo and capture live GPS."
        ),
        intent="file_issue_helper",
        role_scope=current_user.role,
        suggestions=["Check nearby issues first", "Show my complaints"],
        action=ChatAction(
            type="NAVIGATE",
            label="Open Prefilled Form",
            screen="Report",
            params={
                "preselectedCategory": category,
                "prefillTitle": draft_title,
                "prefillDescription": text.strip(),
                "prefillSeverity": severity,
            },
        ),
        data={"category": category, "severity": severity, "department": dept_name},
    )


def _handle_draft_remark(db: Session, current_user: User, complaint_id: Optional[int]) -> ChatResponse:
    """Draft an actionable status update remark for an authority officer/admin."""
    if complaint_id is None:
        return ChatResponse(
            reply="Open a complaint or mention its ID (e.g., `Draft update for #4`) and I'll prepare an official municipal status note.",
            intent="draft_remark",
            role_scope=current_user.role,
            suggestions=["Show critical queue", "Show overview"],
        )

    complaint = db.query(Complaint).filter(Complaint.id == complaint_id).first()
    if not complaint:
        return ChatResponse(
            reply=f"Complaint #{complaint_id} was not found.",
            intent="draft_remark",
            role_scope=current_user.role,
            suggestions=["Show overview", "Show critical queue"],
        )

    dept_name = _format_department_name(db, complaint.department_id, complaint.category)
    draft = (
        f"Field team from {dept_name} assigned for {complaint.category.lower()} inspection "
        f"at {complaint.address or 'reported coordinates'}. Priority score: {complaint.priority_score or 50}/100."
    )
    return ChatResponse(
        reply=f"Suggested official status remark for **#{complaint.id}**:\n\n\"{draft}\"",
        intent="draft_remark",
        role_scope=current_user.role,
        suggestions=[f"Status of #{complaint.id}", "Show duplicate clusters"],
        action=ChatAction(
            type="PREFILL_DRAFT",
            label=f"Use Draft on #{complaint.id}",
            params={"complaintId": complaint.id, "draftComment": draft},
        ),
        data={"complaint_id": complaint.id, "draft_comment": draft},
    )


def _handle_authority_analytics(db: Session, current_user: User, text: str) -> ChatResponse:
    """Answer officer/admin queries about queues, critical issues, duplicates, and KPIs."""
    if current_user.role not in ("officer", "admin"):
        return ChatResponse(
            reply="City-wide operations analytics are restricted to municipal officers and admins. I can help you track your own complaints or file a new issue!",
            intent="rbac_restricted",
            role_scope=current_user.role,
            suggestions=["Show my complaints", "Report a pothole", "Check nearby issues"],
        )

    lower = text.lower()
    if any(k in lower for k in ("duplicate", "cluster", "similar")):
        dups = (
            db.query(Complaint)
            .filter(Complaint.is_potential_duplicate == True)
            .order_by(Complaint.created_at.desc())
            .limit(5)
            .all()
        )
        if not dups:
            return ChatResponse(
                reply="There are currently 0 flagged duplicate complaints in the queue.",
                intent="authority_duplicates",
                role_scope=current_user.role,
                suggestions=["Show critical queue", "Show overview"],
            )
        lines = [
            f"• #{c.id} {c.title} -> linked to #{c.duplicate_of_id} ({round((c.duplicate_score or 0) * 100)}% match)"
            for c in dups
        ]
        return ChatResponse(
            reply=f"Showing {len(dups)} flagged duplicate cluster item(s):\n" + "\n".join(lines),
            intent="authority_duplicates",
            role_scope=current_user.role,
            suggestions=["Show critical queue", "Show overview"],
            action=ChatAction(type="NAVIGATE", label="Open Duplicate Clusters", screen="duplicates"),
        )

    if any(k in lower for k in ("critical", "urgent", "high", "pending", "queue", "priority")):
        pending = (
            db.query(Complaint)
            .filter(Complaint.status.in_(["reported", "assigned", "in_progress"]))
            .order_by(Complaint.priority_score.desc())
            .limit(5)
            .all()
        )
        if not pending:
            return ChatResponse(
                reply="Great news! There are no pending unresolved complaints right now.",
                intent="authority_queue",
                role_scope=current_user.role,
                suggestions=["Show overview", "Show duplicate clusters"],
            )
        lines = [
            f"• #{c.id} [{c.severity.upper()} • P:{c.priority_score or 0}] {c.title} ({c.status})"
            for c in pending
        ]
        return ChatResponse(
            reply="Top unresolved complaints ordered by Priority Score:\n" + "\n".join(lines),
            intent="authority_queue",
            role_scope=current_user.role,
            suggestions=[f"Inspect #{pending[0].id}", f"Draft update for #{pending[0].id}"],
            action=ChatAction(
                type="FILTER_QUEUE",
                label="Filter Critical Queue",
                screen="dashboard",
                params={"severityFilter": "critical"},
            ),
            data={"top_ids": [c.id for c in pending]},
        )

    # Default: Overview KPI summary
    total = db.query(Complaint).count()
    reported = db.query(Complaint).filter(Complaint.status == "reported").count()
    in_progress = db.query(Complaint).filter(Complaint.status == "in_progress").count()
    resolved = db.query(Complaint).filter(Complaint.status == "resolved").count()
    dups = db.query(Complaint).filter(Complaint.is_potential_duplicate == True).count()
    res_rate = round((resolved / total * 100), 1) if total > 0 else 0.0

    return ChatResponse(
        reply=(
            f"Municipal Queue Summary:\n"
            f"• Total Complaints: {total}\n"
            f"• New (Reported): {reported} | Active Field Work: {in_progress}\n"
            f"• Resolved: {resolved} ({res_rate}% resolution rate)\n"
            f"• Flagged Duplicates: {dups}"
        ),
        intent="authority_overview",
        role_scope=current_user.role,
        suggestions=["Show critical queue", "Show duplicate clusters"],
        data={"total": total, "reported": reported, "in_progress": in_progress, "resolved": resolved},
    )


def _handle_civic_faq(current_user: User, text: str) -> ChatResponse:
    """Answer platform, department routing, priority math, and workflow FAQs."""
    lower = text.lower()
    if any(k in lower for k in ("priority", "score", "ranking")):
        return ChatResponse(
            reply=(
                "Nagar Drishti calculates Priority Score (0–100) using:\n"
                "`Priority = 0.5 × Severity + 0.3 × Local Frequency (200m cluster) + 0.2 × Location Risk`."
            ),
            intent="civic_faq",
            role_scope=current_user.role,
            suggestions=["Show my complaints", "Report a pothole"],
        )

    if any(k in lower for k in ("department", "who handles", "route", "routing")):
        lines = [f"• {cat} -> {dept}" for cat, dept in CATEGORY_TO_DEPARTMENT.items()]
        return ChatResponse(
            reply="Complaints are auto-routed by category to municipal departments:\n" + "\n".join(lines),
            intent="civic_faq",
            role_scope=current_user.role,
            suggestions=["Report a pothole", "Report water leakage"],
        )

    if any(k in lower for k in ("edit", "withdraw", "delete", "cancel")):
        return ChatResponse(
            reply="You can edit or withdraw a complaint from the **Track** tab as long as its status is still `reported` (before field assignment).",
            intent="civic_faq",
            role_scope=current_user.role,
            suggestions=["Show my complaints", "Check nearby issues"],
            action=ChatAction(type="NAVIGATE", label="Open Track Tab", screen="Tracking"),
        )

    is_authority = current_user.role in ("officer", "admin")
    if is_authority:
        return ChatResponse(
            reply=(
                "I'm **Nagar Sahayak** (Authority Copilot). I can help you:\n"
                "• Inspect any complaint by ID (e.g., `Status of #4`)\n"
                "• List top priority / critical unresolved complaints\n"
                "• Check flagged duplicate clusters or KPI summary\n"
                "• Draft official field-dispatch remarks"
            ),
            intent="help",
            role_scope=current_user.role,
            suggestions=["Show critical queue", "Show overview", "Show duplicate clusters"],
        )

    return ChatResponse(
        reply=(
            "Namaste! I'm **Nagar Sahayak**, your civic assistant. I can help you:\n"
            "• File a complaint (just describe the pothole, garbage, water leak, or streetlight issue)\n"
            "• Check live status of your complaints (`Status of #1` or `Show my complaints`)\n"
            "• Scan nearby issues around your GPS location\n"
            "• Explain department routing & priority scoring"
        ),
        intent="help",
        role_scope=current_user.role,
        suggestions=["Show my complaints", "Check nearby issues", "Report a pothole near me"],
    )


def process_chat_message(
    db: Session,
    current_user: User,
    message: str,
    context: Optional[ChatContext] = None,
) -> ChatResponse:
    """Route an incoming chat message to the right DB-backed civic assistant handler."""
    text = message.strip()
    lower = text.lower()
    is_authority = current_user.role in ("officer", "admin")
    complaint_id = _extract_complaint_id(text, context)

    # 1. Authority draft remark request
    if is_authority and any(k in lower for k in ("draft", "remark", "reply text", "write note")):
        return _handle_draft_remark(db, current_user, complaint_id)

    # 2. Authority queue / analytics / duplicates queries
    authority_explicit = ("overview", "analytics", "kpi", "workload", "cluster", "summary", "critical queue")
    if any(k in lower for k in authority_explicit) or (
        is_authority and any(k in lower for k in ("critical", "overdue", "duplicate", "queue", "pending"))
    ):
        return _handle_authority_analytics(db, current_user, text)

    # 3. Specific complaint status lookup or "my complaints"
    if complaint_id is not None or any(k in lower for k in ("status", "track", "my complaint", "my issue", "kaha tak", "update")):
        return _handle_status_lookup(db, current_user, complaint_id, text)

    # 4. Nearby / duplicate check around current GPS
    if any(k in lower for k in ("nearby", "around me", "near me", "paas", "duplicate")):
        return _handle_nearby_check(db, current_user, context)

    # 5. FAQ / Routing / Priority / Edit rules (check before generic category keywords if asking a question)
    if any(k in lower for k in ("priority", "score", "department", "who handles", "edit", "withdraw", "cancel", "help", "hi", "hello", "namaste")):
        return _handle_civic_faq(current_user, text)

    # 6. Issue description -> prefill Report Issue flow
    category, severity = _detect_category_and_severity(text)
    if category or any(k in lower for k in ("report", "file", "complain", "lodge")):
        return _handle_file_issue_helper(db, current_user, text, category or "Pothole", severity)

    # 7. Fallback help
    return _handle_civic_faq(current_user, text)


def get_starter_suggestions(role: str) -> List[str]:
    """Return role-tailored quick prompt chips for mobile or web chat UI."""
    if role in ("officer", "admin"):
        return [
            "Show overview",
            "Show critical queue",
            "Show duplicate clusters",
            "Which department handles water leaks?",
        ]
    return [
        "Show my complaints",
        "Check nearby issues",
        "There is a deep pothole on my street",
        "How is priority score calculated?",
    ]
