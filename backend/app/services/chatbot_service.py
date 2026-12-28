import re
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.models.audit_log import ComplaintStatusHistory
from app.models.complaint import Complaint
from app.models.department import Department
from app.models.user import User
from app.schemas.chat import ChatAction, ChatContext, ChatResponse
from app.services.ai_service import CATEGORY_TO_DEPARTMENT
from app.services.duplicate_service import find_potential_duplicate
from app.services.priority_service import SEVERITY_WEIGHTS, calculate_priority_score
from app.services.realtime_hub import notify_complaint_created, notify_complaint_status_changed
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

TARGET_STATUS_MAP: Tuple[Tuple[str, Tuple[str, ...]], ...] = (
    ("resolved", ("resolve", "resolved", "close", "fixed", "completed", "done")),
    ("in_progress", ("in progress", "in_progress", "start work", "working", "dispatched")),
    ("assigned", ("assign", "assigned")),
    ("rejected", ("reject", "rejected", "invalid")),
)

GENERIC_AREA_WORDS = {"my area", "this area", "area", "here", "me", "my locality", "locality", "my place"}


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


def _extract_address(text: str) -> Optional[str]:
    """Extract location phrase like 'near FC Road' or 'at MG Road' from text."""
    match = re.search(r"\b(?:near|at|on|in)\s+([A-Za-z0-9 ,.-]{3,55})", text, re.IGNORECASE)
    if match:
        candidate = match.group(1).strip(" .,?!")
        if candidate.lower() not in GENERIC_AREA_WORDS:
            return candidate
    return None


def _build_draft_title(category: str, text: str) -> str:
    """Create a concise complaint title from the user's chat description."""
    cleaned = re.sub(r"^(?:submit|file|report|create|lodge)\s*(?:complaint|issue)?\s*[:\-]?\s*", "", text, flags=re.I).strip()
    if not cleaned:
        cleaned = f"{category} civic issue"
    if len(cleaned) <= 65:
        return cleaned[0].upper() + cleaned[1:]
    return f"{category}: {cleaned[:52].rstrip()}..."


def _format_department_name(db: Session, department_id: Optional[int], category: str) -> str:
    """Resolve department display name from DB or fallback mapping."""
    if department_id:
        dept = db.query(Department).filter(Department.id == department_id).first()
        if dept:
            return dept.name
    return CATEGORY_TO_DEPARTMENT.get(category, "General Administration")


def _get_or_route_department_id(db: Session, category: str) -> Optional[int]:
    dept_name = CATEGORY_TO_DEPARTMENT.get(category, "Road Infrastructure")
    dept = db.query(Department).filter(Department.name.ilike(f"%{dept_name}%")).first()
    return dept.id if dept else None


def _submit_complaint_from_draft(
    db: Session,
    current_user: User,
    draft: Dict[str, Any],
    context: Optional[ChatContext],
) -> ChatResponse:
    """Persist a new complaint directly from chat and emit real-time events."""
    category = draft.get("category") or "Pothole"
    severity = draft.get("severity") or "medium"
    title = draft.get("title") or f"{category} reported via Nagar Sahayak"
    description = draft.get("description") or title
    address = draft.get("address") or "Reported via Nagar Sahayak Chat"

    has_gps = bool(context and context.latitude is not None and context.longitude is not None)
    lat = context.latitude if has_gps else 18.5204
    lng = context.longitude if has_gps else 73.8567

    dup_id, dup_score, is_dup = find_potential_duplicate(
        db=db,
        latitude=lat,
        longitude=lng,
        category=category,
    )
    priority = calculate_priority_score(
        db=db,
        latitude=lat,
        longitude=lng,
        severity=severity,
    )
    dept_id = _get_or_route_department_id(db, category)

    complaint = Complaint(
        title=title,
        description=description,
        category=category,
        severity=severity,
        status="reported",
        latitude=lat,
        longitude=lng,
        address=address,
        citizen_id=current_user.id,
        department_id=dept_id,
        duplicate_of_id=dup_id,
        duplicate_score=dup_score,
        is_potential_duplicate=is_dup,
        priority_score=priority,
    )
    db.add(complaint)
    db.commit()
    db.refresh(complaint)

    audit = ComplaintStatusHistory(
        complaint_id=complaint.id,
        previous_status=None,
        new_status="reported",
        changed_by_id=current_user.id,
        comment="Complaint filed in real time via Nagar Sahayak chatbot.",
    )
    db.add(audit)
    db.commit()
    db.refresh(complaint)

    notify_complaint_created(complaint)

    dept_name = _format_department_name(db, complaint.department_id, category)
    dup_note = (
        f"\n• Duplicate Check: Linked near #{dup_id} ({round(dup_score * 100)}% match)."
        if is_dup and dup_id
        else ""
    )
    gps_note = "live device GPS" if has_gps else "Municipal Center default GPS"

    return ChatResponse(
        reply=(
            f"Complaint #{complaint.id} has been submitted!\n"
            f"• Title: {complaint.title}\n"
            f"• Category: {complaint.category} ({complaint.severity.upper()})\n"
            f"• Routed Department: {dept_name}\n"
            f"• Priority Score: {complaint.priority_score}/100\n"
            f"• Location: {address} ({gps_note})"
            f"{dup_note}"
        ),
        intent="complaint_created",
        role_scope=current_user.role,
        suggestions=[f"Status of #{complaint.id}", "Check nearby issues", "Show my complaints"],
        action=ChatAction(
            type="NAVIGATE",
            label=f"Track #{complaint.id}",
            screen="Tracking",
            params={"complaintId": complaint.id},
        ),
        data={"complaint_id": complaint.id, "refresh": True, "clear_pending_draft": True},
    )


def _handle_withdraw_via_chat(db: Session, current_user: User, complaint_id: Optional[int]) -> ChatResponse:
    """Allow a citizen to withdraw a 'reported' complaint directly through chat."""
    if complaint_id is None:
        return ChatResponse(
            reply="Please specify the complaint ID you want to withdraw (for example: Withdraw #12).",
            intent="withdraw_complaint",
            role_scope=current_user.role,
            suggestions=["Show my complaints"],
        )

    complaint = db.query(Complaint).filter(Complaint.id == complaint_id).first()
    if not complaint or (complaint.citizen_id != current_user.id and current_user.role not in ("officer", "admin")):
        return ChatResponse(
            reply=f"Complaint #{complaint_id} was not found under your account.",
            intent="withdraw_complaint",
            role_scope=current_user.role,
            suggestions=["Show my complaints"],
        )

    if complaint.status != "reported" and current_user.role not in ("officer", "admin"):
        return ChatResponse(
            reply=f"Complaint #{complaint_id} is currently {complaint.status} and can no longer be withdrawn (only reported complaints can be withdrawn).",
            intent="withdraw_complaint",
            role_scope=current_user.role,
            suggestions=[f"Status of #{complaint_id}", "Show my complaints"],
        )

    prev = complaint.status
    complaint.status = "withdrawn"
    complaint.updated_at = datetime.utcnow()
    audit = ComplaintStatusHistory(
        complaint_id=complaint.id,
        previous_status=prev,
        new_status="withdrawn",
        changed_by_id=current_user.id,
        comment="Complaint withdrawn by citizen via Nagar Sahayak chatbot.",
    )
    db.add(audit)
    db.commit()
    notify_complaint_status_changed(complaint, prev, "Complaint withdrawn via chatbot.")

    return ChatResponse(
        reply=f"Complaint #{complaint.id} ({complaint.title}) has been withdrawn.",
        intent="complaint_withdrawn",
        role_scope=current_user.role,
        suggestions=["Show my complaints", "Report a new issue"],
        action=ChatAction(type="REFRESH_DATA", label="Refresh My Complaints"),
        data={"complaint_id": complaint.id, "status": "withdrawn", "refresh": True},
    )


def _handle_authority_status_update(
    db: Session,
    current_user: User,
    complaint_id: Optional[int],
    text: str,
) -> ChatResponse:
    """Execute live status/officer assignment updates from authority chat with RBAC."""
    if current_user.role not in ("officer", "admin"):
        return ChatResponse(
            reply="Only municipal officers and admins can change complaint statuses or assign field officers.",
            intent="rbac_restricted",
            role_scope=current_user.role,
            suggestions=["Show my complaints", "Withdraw a complaint"],
        )

    if complaint_id is None:
        return ChatResponse(
            reply="Please include the complaint ID (e.g., Mark #4 in progress or Resolve #4).",
            intent="authority_update",
            role_scope=current_user.role,
            suggestions=["Show critical queue", "Show overview"],
        )

    complaint = db.query(Complaint).filter(Complaint.id == complaint_id).first()
    if not complaint:
        return ChatResponse(
            reply=f"Complaint #{complaint_id} was not found.",
            intent="authority_update",
            role_scope=current_user.role,
            suggestions=["Show overview", "Show critical queue"],
        )

    lower = text.lower()
    new_status = None
    for status_val, keywords in TARGET_STATUS_MAP:
        if any(kw in lower for kw in keywords):
            new_status = status_val
            break

    officer_match = re.search(r"officer\s*(?:id\s*)?#?(\d+)", lower)
    assigned_officer_id = int(officer_match.group(1)) if officer_match else None

    if not new_status and not assigned_officer_id:
        return ChatResponse(
            reply="Specify the target status (assigned, in progress, resolved, or rejected) or officer ID (e.g., Assign #4 to officer 2).",
            intent="authority_update",
            role_scope=current_user.role,
            suggestions=[f"Mark #{complaint.id} in progress", f"Resolve #{complaint.id}"],
        )

    prev = complaint.status
    if assigned_officer_id:
        officer = db.query(User).filter(User.id == assigned_officer_id, User.role.in_(["officer", "admin"])).first()
        if not officer:
            return ChatResponse(
                reply=f"Officer #{assigned_officer_id} was not found.",
                intent="authority_update",
                role_scope=current_user.role,
                suggestions=["List officers", "Show critical queue"],
            )
        complaint.assigned_officer_id = officer.id
        if not new_status and complaint.status == "reported":
            new_status = "assigned"

    if new_status:
        complaint.status = new_status
        if new_status == "resolved":
            complaint.resolved_at = datetime.utcnow()

    complaint.updated_at = datetime.utcnow()
    comment = f"Updated via Authority Copilot by {current_user.full_name} ({prev} -> {complaint.status})."
    audit = ComplaintStatusHistory(
        complaint_id=complaint.id,
        previous_status=prev,
        new_status=complaint.status,
        changed_by_id=current_user.id,
        comment=comment,
    )
    db.add(audit)
    db.commit()
    db.refresh(complaint)

    notify_complaint_status_changed(complaint, prev, comment)

    return ChatResponse(
        reply=(
            f"Updated #{complaint.id} ({complaint.title}):\n"
            f"• Status: {prev.upper()} -> {complaint.status.replace('_', ' ').upper()}\n"
            + (f"• Assigned Officer ID: #{complaint.assigned_officer_id}\n" if complaint.assigned_officer_id else "")
            + "Live notification pushed to the citizen."
        ),
        intent="authority_status_updated",
        role_scope=current_user.role,
        suggestions=[f"Status of #{complaint.id}", "Show critical queue", "Show overview"],
        action=ChatAction(
            type="OPEN_COMPLAINT",
            label=f"Inspect #{complaint.id}",
            params={"complaintId": complaint.id},
        ),
        data={"complaint_id": complaint.id, "status": complaint.status, "refresh": True},
    )


def _handle_explain_complaint(db: Session, current_user: User, complaint_id: Optional[int]) -> ChatResponse:
    """Explain priority score components and duplicate score for a complaint."""
    if complaint_id is None:
        return ChatResponse(
            reply="Please specify a complaint ID to explain (e.g., Explain #4).",
            intent="explain_complaint",
            role_scope=current_user.role,
            suggestions=["Show critical queue", "Show overview"],
        )

    is_authority = current_user.role in ("officer", "admin")
    query = db.query(Complaint).filter(Complaint.id == complaint_id)
    if not is_authority:
        query = query.filter(Complaint.citizen_id == current_user.id)
    complaint = query.first()

    if not complaint:
        return ChatResponse(
            reply=f"Complaint #{complaint_id} was not found.",
            intent="explain_complaint",
            role_scope=current_user.role,
            suggestions=["Show my complaints"] if not is_authority else ["Show overview"],
        )

    sev_score = SEVERITY_WEIGHTS.get((complaint.severity or "medium").lower(), 50.0)
    active = db.query(Complaint).filter(Complaint.status.notin_(["resolved", "rejected"])).all()
    cluster_count = sum(
        1
        for issue in active
        if calculate_haversine_distance(complaint.latitude, complaint.longitude, issue.latitude, issue.longitude) <= 200.0
    )
    freq_score = min(100.0, max(20.0, cluster_count * 20.0))
    loc_risk = 60.0
    dup_text = (
        f"Flagged as potential duplicate of #{complaint.duplicate_of_id} (similarity {round((complaint.duplicate_score or 0) * 100)}%)."
        if complaint.is_potential_duplicate and complaint.duplicate_of_id
        else "Unique incident (no duplicate cluster match >= 80%)."
    )

    return ChatResponse(
        reply=(
            f"Explanation for #{complaint.id} ({complaint.title}):\n"
            f"• Priority Score: {complaint.priority_score}/100\n"
            f"  - Severity ({complaint.severity}): {sev_score} × 0.5 = {round(sev_score * 0.5, 1)}\n"
            f"  - 200m Cluster Frequency ({cluster_count} active): {freq_score} × 0.3 = {round(freq_score * 0.3, 1)}\n"
            f"  - Location Risk Baseline: {loc_risk} × 0.2 = {round(loc_risk * 0.2, 1)}\n"
            f"• Duplicate Analysis: {dup_text}"
        ),
        intent="explain_complaint",
        role_scope=current_user.role,
        suggestions=(
            [f"Draft update for #{complaint.id}", f"Mark #{complaint.id} in progress"]
            if is_authority
            else [f"Status of #{complaint.id}", "Check nearby issues"]
        ),
        action=(
            ChatAction(type="OPEN_COMPLAINT", label=f"Inspect #{complaint.id}", params={"complaintId": complaint.id})
            if is_authority
            else ChatAction(type="NAVIGATE", label=f"Track #{complaint.id}", screen="Tracking", params={"complaintId": complaint.id})
        ),
        data={"complaint_id": complaint.id, "cluster_count": cluster_count},
    )


def _handle_workforce_or_departments(db: Session, current_user: User, text: str) -> ChatResponse:
    """List live department workloads or active municipal officers."""
    if current_user.role not in ("officer", "admin"):
        return _handle_civic_faq(current_user, "department routing")

    lower = text.lower()
    if any(k in lower for k in ("officer", "staff", "workforce", "field")):
        officers = db.query(User).filter(User.role == "officer", User.is_active == True).all()
        if not officers:
            return ChatResponse(
                reply="No active municipal officers found in the database.",
                intent="authority_officers",
                role_scope=current_user.role,
                suggestions=["Show overview", "Show critical queue"],
            )
        lines = []
        for off in officers:
            active_count = (
                db.query(Complaint)
                .filter(
                    Complaint.assigned_officer_id == off.id,
                    Complaint.status.in_(["assigned", "in_progress"]),
                )
                .count()
            )
            lines.append(f"• Officer #{off.id}: {off.full_name} ({off.email}) — {active_count} active task(s)")
        return ChatResponse(
            reply="Active Municipal Field Officers:\n" + "\n".join(lines),
            intent="authority_officers",
            role_scope=current_user.role,
            suggestions=["Show department workload", "Show critical queue"],
            action=ChatAction(type="NAVIGATE", label="Open Officer Dispatch", screen="workforce"),
        )

    depts = db.query(Department).all()
    if not depts:
        return ChatResponse(
            reply="No departments configured yet.",
            intent="authority_departments",
            role_scope=current_user.role,
            suggestions=["Show overview"],
        )
    lines = []
    for dept in depts:
        open_count = (
            db.query(Complaint)
            .filter(
                Complaint.department_id == dept.id,
                Complaint.status.in_(["reported", "assigned", "in_progress"]),
            )
            .count()
        )
        lines.append(f"• {dept.name} ({dept.code}): {open_count} open complaint(s)")
    return ChatResponse(
        reply="Live Department Workload:\n" + "\n".join(lines),
        intent="authority_departments",
        role_scope=current_user.role,
        suggestions=["List officers", "Show critical queue"],
        action=ChatAction(type="NAVIGATE", label="Open Departments", screen="departments"),
    )


def _handle_status_lookup(
    db: Session,
    current_user: User,
    complaint_id: Optional[int],
    text: str,
) -> ChatResponse:
    """Look up live complaint status & latest timeline entries respecting RBAC."""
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
                suggestions=["Show my complaints", "File a new issue"] if not is_authority else ["Show overview", "Show critical queue"],
                action=ChatAction(type="NAVIGATE", label="Open Tracking", screen="Tracking") if not is_authority else None,
            )

        dept_name = _format_department_name(db, complaint.department_id, complaint.category)
        hist_items = (
            db.query(ComplaintStatusHistory)
            .filter(ComplaintStatusHistory.complaint_id == complaint.id)
            .order_by(ComplaintStatusHistory.created_at.desc())
            .limit(3)
            .all()
        )
        hist_lines = ""
        if hist_items:
            hist_lines = "\nRecent Timeline:\n" + "\n".join(
                f"  - {h.new_status.upper()}: {h.comment or 'Status updated'}" for h in hist_items
            )
        dup_line = (
            f"\n• Duplicate Flag: Linked near #{complaint.duplicate_of_id} ({round((complaint.duplicate_score or 0) * 100)}% match)"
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
                f"Complaint #{complaint.id} ({complaint.title}) is currently {complaint.status.replace('_', ' ').upper()}.\n"
                f"• Category: {complaint.category} ({complaint.severity} severity)\n"
                f"• Department: {dept_name}\n"
                f"• Priority Score: {complaint.priority_score or 0}/100"
                f"{dup_line}{hist_lines}"
            ),
            intent="status_lookup",
            role_scope=current_user.role,
            suggestions=(
                [f"Mark #{complaint.id} in progress", f"Draft update for #{complaint.id}", f"Explain #{complaint.id}"]
                if is_authority
                else [f"Explain #{complaint.id}", "Check nearby issues", "Report another issue"]
            ),
            action=action,
            data={"complaint_id": complaint.id, "status": complaint.status},
        )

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
            reply="You haven't filed any civic complaints yet. Describe an issue here (e.g., Deep pothole near FC Road) to submit one right away!",
            intent="status_lookup",
            role_scope=current_user.role,
            suggestions=["Report a pothole", "Check nearby issues", "How is priority score calculated?"],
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


def _handle_nearby_check(db: Session, current_user: User, context: Optional[ChatContext], text: str) -> ChatResponse:
    """
    Scan live active civic issues near GPS coordinates, matching a named area,
    or fall back to the latest active civic complaints in the live database.
    """
    cat_filter, _ = _detect_category_and_severity(text)
    area_name = _extract_address(text)

    base_query = db.query(Complaint).filter(Complaint.status.notin_(["rejected", "withdrawn"]))
    if cat_filter:
        base_query = base_query.filter(Complaint.category == cat_filter)

    # 1. Named area lookup (e.g. "issues in Shivaji Nagar")
    if area_name:
        area_matches = (
            base_query.filter(
                or_(
                    Complaint.address.ilike(f"%{area_name}%"),
                    Complaint.title.ilike(f"%{area_name}%"),
                    Complaint.description.ilike(f"%{area_name}%"),
                )
            )
            .order_by(Complaint.created_at.desc())
            .limit(5)
            .all()
        )
        if area_matches:
            lines = [
                f"• #{c.id} {c.category} ({c.severity.upper()}): {c.title} — {c.address or 'Reported location'} [{c.status.replace('_', ' ')}]"
                for c in area_matches
            ]
            return ChatResponse(
                reply=f"Live issues matching '{area_name}':\n" + "\n".join(lines),
                intent="nearby_check",
                role_scope=current_user.role,
                suggestions=["Report a new issue", "Show my complaints"],
                action=ChatAction(type="NAVIGATE", label="View Nearby Issues", screen="Nearby"),
                data={"nearby_count": len(area_matches), "area": area_name},
            )

    # 2. Live GPS radius scan (1 km, expanding to 5 km if empty)
    if context and context.latitude is not None and context.longitude is not None:
        all_active = base_query.all()
        within_1km: List[Tuple[Complaint, float]] = []
        within_5km: List[Tuple[Complaint, float]] = []
        for item in all_active:
            dist = calculate_haversine_distance(context.latitude, context.longitude, item.latitude, item.longitude)
            if dist <= 1000.0:
                within_1km.append((item, dist))
            if dist <= 5000.0:
                within_5km.append((item, dist))

        nearby = within_1km if within_1km else within_5km
        radius_label = "1 km" if within_1km else "5 km"
        nearby.sort(key=lambda pair: pair[1])
        top = nearby[:4]

        if top:
            lines = [
                f"• #{c.id} {c.category}: {c.title} ({round(d)}m away, {c.status.replace('_', ' ')})"
                for c, d in top
            ]
            close_warning = (
                "\nNote: Reports within 150m of an existing similar issue link automatically as a duplicate cluster."
                if top[0][1] <= 150.0
                else ""
            )
            return ChatResponse(
                reply=f"Found {len(nearby)} active issue(s) within {radius_label} of your location:\n" + "\n".join(lines) + close_warning,
                intent="nearby_check",
                role_scope=current_user.role,
                suggestions=["Open Nearby tab", "Report an issue"],
                action=ChatAction(type="NAVIGATE", label="View Nearby Issues", screen="Nearby"),
                data={"nearby_count": len(nearby)},
            )

    # 3. Live DB city-wide active fallback when GPS is unavailable (e.g. emulator without GPS fix)
    recent_active = (
        base_query.filter(Complaint.status != "resolved")
        .order_by(Complaint.priority_score.desc(), Complaint.created_at.desc())
        .limit(4)
        .all()
    )
    if not recent_active:
        return ChatResponse(
            reply="There are currently no active unresolved civic issues in the database!",
            intent="nearby_check",
            role_scope=current_user.role,
            suggestions=["Report an issue", "Show my complaints"],
            action=ChatAction(type="NAVIGATE", label="Report New Issue", screen="Report"),
            data={"nearby_count": 0},
        )

    lines = [
        f"• #{c.id} {c.category} ({c.severity.upper()}): {c.title} — {c.address or 'Pune Ward'} [{c.status.replace('_', ' ')}]"
        for c in recent_active
    ]
    gps_hint = (
        ""
        if (context and context.latitude is not None)
        else "\n(Live device GPS was not available, showing top active issues across your city.)"
    )
    return ChatResponse(
        reply="Active civic issues right now:\n" + "\n".join(lines) + gps_hint,
        intent="nearby_check",
        role_scope=current_user.role,
        suggestions=["Open Nearby Map", "Show my complaints", "There is a pothole near FC Road"],
        action=ChatAction(type="NAVIGATE", label="View Nearby Map", screen="Nearby"),
        data={"nearby_count": len(recent_active)},
    )


def _handle_live_search_or_counts(db: Session, current_user: User, text: str) -> ChatResponse:
    """Answer natural-language count/search questions using live database records."""
    lower = text.lower()
    cat_filter, _ = _detect_category_and_severity(text)

    status_filter = None
    if "resolved" in lower or "closed" in lower or "fixed" in lower:
        status_filter = "resolved"
    elif "in progress" in lower or "working" in lower:
        status_filter = "in_progress"
    elif "assigned" in lower:
        status_filter = "assigned"
    elif "pending" in lower or "open" in lower or "active" in lower or "unresolved" in lower:
        status_filter = "active"

    query = db.query(Complaint).filter(Complaint.status != "withdrawn")
    if "my " in lower and current_user.role == "citizen":
        query = query.filter(Complaint.citizen_id == current_user.id)
    if cat_filter:
        query = query.filter(Complaint.category == cat_filter)
    if status_filter == "active":
        query = query.filter(Complaint.status.in_(["reported", "assigned", "in_progress"]))
    elif status_filter:
        query = query.filter(Complaint.status == status_filter)

    total_matches = query.count()
    items = query.order_by(Complaint.priority_score.desc(), Complaint.created_at.desc()).limit(4).all()

    label_parts = []
    if status_filter:
        label_parts.append(status_filter.replace("_", " "))
    if cat_filter:
        label_parts.append(cat_filter)
    scope_label = " ".join(label_parts) if label_parts else "civic"

    if total_matches == 0:
        return ChatResponse(
            reply=f"There are currently 0 {scope_label} complaints matching that filter in the live database.",
            intent="live_query",
            role_scope=current_user.role,
            suggestions=["Show my complaints", "Check nearby issues"],
            data={"count": 0},
        )

    lines = [
        f"• #{c.id} {c.category} ({c.severity.upper()}): {c.title} [{c.status.replace('_', ' ')}]"
        for c in items
    ]
    return ChatResponse(
        reply=f"Live database check — found {total_matches} {scope_label} complaint(s):\n" + "\n".join(lines),
        intent="live_query",
        role_scope=current_user.role,
        suggestions=["Check nearby issues", "Show my complaints"] if current_user.role == "citizen" else ["Show overview", "Show critical queue"],
        action=(
            ChatAction(type="NAVIGATE", label="View Nearby Map", screen="Nearby")
            if current_user.role == "citizen"
            else ChatAction(type="NAVIGATE", label="Open Queue", screen="dashboard")
        ),
        data={"count": total_matches},
    )


def _handle_file_issue_helper(
    db: Session,
    current_user: User,
    text: str,
    category: str,
    severity: str,
    context: Optional[ChatContext],
) -> ChatResponse:
    """Prepare a prefilled report draft or submit immediately if requested."""
    lower = text.lower()
    draft = {
        "category": category,
        "severity": severity,
        "title": _build_draft_title(category, text),
        "description": text.strip(),
        "address": _extract_address(text) or "Detected via Nagar Sahayak Chat",
    }

    if any(k in lower for k in ("submit now", "confirm submit", "file now", "create now")):
        return _submit_complaint_from_draft(db, current_user, draft, context)

    dept_name = _format_department_name(db, None, category)
    return ChatResponse(
        reply=(
            f"I've prepared a {category} complaint draft for you:\n"
            f"• Title: {draft['title']}\n"
            f"• Severity: {severity.upper()} | Department: {dept_name}\n"
            f"• Location: {draft['address']}\n\n"
            "Tap Submit Now via Chat to file immediately, or Open Prefilled Form to attach a photo."
        ),
        intent="file_issue_helper",
        role_scope=current_user.role,
        suggestions=["Confirm & submit", "Check nearby issues first", "Show my complaints"],
        action=ChatAction(
            type="NAVIGATE",
            label="Open Prefilled Form",
            screen="Report",
            params={
                "preselectedCategory": category,
                "prefillTitle": draft["title"],
                "prefillDescription": draft["description"],
                "prefillSeverity": severity,
            },
        ),
        secondary_action=ChatAction(
            type="CONFIRM_SUBMIT",
            label="Submit Now via Chat",
            params={"draft": draft},
        ),
        data={"category": category, "severity": severity, "department": dept_name, "pending_draft": draft},
    )


def _handle_draft_remark(db: Session, current_user: User, complaint_id: Optional[int]) -> ChatResponse:
    """Draft an actionable status update remark for an authority officer/admin."""
    if complaint_id is None:
        return ChatResponse(
            reply="Open a complaint or mention its ID (e.g., Draft update for #4) and I'll prepare an official municipal status note.",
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
        reply=f"Suggested official status remark for #{complaint.id}:\n\n\"{draft}\"",
        intent="draft_remark",
        role_scope=current_user.role,
        suggestions=[f"Mark #{complaint.id} in progress", f"Status of #{complaint.id}", "Show duplicate clusters"],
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
            reply="City-wide operations analytics are restricted to municipal officers and admins. I can help you track your own complaints, check issues in your area, or file a new report!",
            intent="rbac_restricted",
            role_scope=current_user.role,
            suggestions=["Show my complaints", "What is issue in my area?", "Report a pothole"],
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
            suggestions=[f"Explain #{pending[0].id}", f"Mark #{pending[0].id} in progress", f"Draft update for #{pending[0].id}"],
            action=ChatAction(
                type="FILTER_QUEUE",
                label="Filter Critical Queue",
                screen="dashboard",
                params={"severityFilter": "critical"},
            ),
            data={"top_ids": [c.id for c in pending]},
        )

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
        suggestions=["Show critical queue", "Show department workload", "Show duplicate clusters"],
        data={"total": total, "reported": reported, "in_progress": in_progress, "resolved": resolved},
    )


def _handle_civic_faq(current_user: User, text: str) -> ChatResponse:
    """Answer platform, department routing, priority math, and workflow FAQs."""
    lower = text.lower()
    if any(k in lower for k in ("priority", "score", "ranking")):
        return ChatResponse(
            reply=(
                "Nagar Drishti calculates Priority Score (0–100) using:\n"
                "Priority = 0.5 × Severity + 0.3 × Local Frequency (200m cluster) + 0.2 × Location Risk."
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
            reply="You can withdraw a reported complaint right here (e.g. Withdraw #12), or edit/withdraw it from the Track tab before field assignment.",
            intent="civic_faq",
            role_scope=current_user.role,
            suggestions=["Show my complaints", "Check nearby issues"],
            action=ChatAction(type="NAVIGATE", label="Open Track Tab", screen="Tracking"),
        )

    is_authority = current_user.role in ("officer", "admin")
    if is_authority:
        return ChatResponse(
            reply=(
                "I'm Nagar Sahayak (Real-Time Authority Copilot). I can:\n"
                "• Query live KPIs, critical queues, officer workloads & duplicate clusters\n"
                "• Inspect or explain any complaint (Status of #4, Explain #4)\n"
                "• Update status or assign officers live (Mark #4 in progress, Resolve #4, Assign #4 to officer 2)\n"
                "• Draft official field-dispatch remarks (Draft update for #4)"
            ),
            intent="help",
            role_scope=current_user.role,
            suggestions=["Show overview", "Show critical queue", "Show department workload", "List officers"],
        )

    return ChatResponse(
        reply=(
            "Namaste! I'm Nagar Sahayak, your real-time civic assistant. I can:\n"
            "• Show live issues in your area (What is issue in my area)\n"
            "• Draft or directly file a complaint (Deep pothole near FC Road)\n"
            "• Check live complaint status & timeline (Status of #1 or Show my complaints)\n"
            "• Withdraw a pending complaint (Withdraw #1) & explain priority scores"
        ),
        intent="help",
        role_scope=current_user.role,
        suggestions=["Show my complaints", "What is issue in my area?", "There is a deep pothole near FC Road"],
    )


def process_chat_message(
    db: Session,
    current_user: User,
    message: str,
    context: Optional[ChatContext] = None,
) -> ChatResponse:
    """Route an incoming chat message to the right DB-backed real-time handler."""
    text = message.strip()
    lower = text.lower()
    is_authority = current_user.role in ("officer", "admin")
    complaint_id = _extract_complaint_id(text, context)

    # 0. Multi-turn confirmation to submit a pending complaint draft directly
    if context and context.pending_draft and any(
        lower == kw or kw in lower
        for kw in ("confirm", "yes", "submit", "haan", "ha", "ok submit", "confirm & submit", "submit now")
    ):
        return _submit_complaint_from_draft(db, current_user, context.pending_draft, context)

    if context and context.pending_draft and any(lower == kw for kw in ("cancel", "no", "nahi", "discard")):
        return ChatResponse(
            reply="Draft discarded. Let me know anytime if you want to report another civic issue.",
            intent="draft_cancelled",
            role_scope=current_user.role,
            suggestions=["Show my complaints", "Check nearby issues"],
            data={"clear_pending_draft": True},
        )

    # 1. Authority draft remark request
    if is_authority and any(k in lower for k in ("draft", "remark", "reply text", "write note")):
        return _handle_draft_remark(db, current_user, complaint_id)

    # 2. Authority live status / assignment mutation via chat
    if any(k in lower for k in ("mark ", "resolve ", "assign ", "reject ")) and (
        complaint_id is not None or is_authority
    ):
        return _handle_authority_status_update(db, current_user, complaint_id, text)

    # 3. Citizen withdraw complaint via chat
    if any(k in lower for k in ("withdraw", "hatao", "cancel complaint")) and complaint_id is not None:
        return _handle_withdraw_via_chat(db, current_user, complaint_id)

    # 4. Explain priority / duplicate calculation
    if any(k in lower for k in ("explain", "why is", "breakdown")) and complaint_id is not None:
        return _handle_explain_complaint(db, current_user, complaint_id)

    # 5. Authority department workload & officer listing
    if is_authority and any(k in lower for k in ("workload", "departments", "list officers", "officers", "field staff")):
        return _handle_workforce_or_departments(db, current_user, text)

    # 6. Authority queue / analytics / duplicates queries
    authority_explicit = ("overview", "analytics", "kpi", "workload", "cluster", "summary", "critical queue")
    if any(k in lower for k in authority_explicit) or (
        is_authority and any(k in lower for k in ("critical", "overdue", "duplicate", "queue", "pending"))
    ):
        return _handle_authority_analytics(db, current_user, text)

    # 7. Nearby / local area / neighbourhood live scan (MUST run before generic FAQ/report fallback!)
    area_keywords = (
        "nearby", "around me", "near me", "my area", "in area", "this area",
        "around here", "neighbourhood", "neighborhood", "locality", "ward",
        "paas", "mere area", "yahan", "what is issue", "issues in", "problems in",
    )
    if any(k in lower for k in area_keywords):
        return _handle_nearby_check(db, current_user, context, text)

    # 8. Specific complaint status lookup or "my complaints"
    if complaint_id is not None or any(k in lower for k in ("status", "track", "my complaint", "my issue", "kaha tak", "update")):
        return _handle_status_lookup(db, current_user, complaint_id, text)

    # 9. Live count / search questions ("how many potholes", "show all garbage issues", "resolved issues")
    if any(k in lower for k in ("how many", "count", "kitne", "show all", "list all", "active issue", "pending issue", "resolved issue", "any issue")):
        return _handle_live_search_or_counts(db, current_user, text)

    # 10. FAQ / Routing / Priority / Edit rules
    if any(k in lower for k in ("priority", "score", "department", "who handles", "edit", "withdraw", "cancel", "help", "hi", "hello", "namaste")):
        return _handle_civic_faq(current_user, text)

    # 11. Issue description -> prefill or submit Report Issue flow
    category, severity = _detect_category_and_severity(text)
    if category or any(k in lower for k in ("report", "file", "complain", "lodge", "submit")):
        return _handle_file_issue_helper(db, current_user, text, category or "Pothole", severity, context)

    # 12. Even for open-ended queries like "what is happening" / unknown phrasing, search live DB or show live active summary + help
    if "?" in text or any(k in lower for k in ("what", "which", "show", "tell", "kya", "issue", "problem")):
        return _handle_live_search_or_counts(db, current_user, text)

    return _handle_civic_faq(current_user, text)


def get_starter_suggestions(role: str) -> List[str]:
    """Return role-tailored quick prompt chips for mobile or web chat UI."""
    if role in ("officer", "admin"):
        return [
            "Show overview",
            "Show critical queue",
            "Show department workload",
            "List officers",
            "Show duplicate clusters",
        ]
    return [
        "Show my complaints",
        "What is issue in my area?",
        "There is a deep pothole near FC Road",
        "How many active issues?",
    ]
