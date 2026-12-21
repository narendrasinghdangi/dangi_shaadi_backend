from datetime import datetime

from ..core.database import db, now

col = db.admin_log


def record(actor: str, action: str, phone: str, plan: str | None = None, until: datetime | None = None,
           detail: str | None = None) -> None:
    doc = {"actor": actor, "action": action, "phone": phone, "at": now()}
    if plan:
        doc["plan"] = plan
    if detail:
        doc["detail"] = detail
    if until:
        doc["until"] = until
    col.insert_one(doc)
