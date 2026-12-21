from datetime import datetime
from typing import NotRequired, TypedDict


class AdminLogDoc(TypedDict):      # collection: admin_log  (audit trail of membership changes)
    actor: str                     # admin phone or "admin-key"
    action: str                    # "grant" | "revoke"
    phone: str
    at: datetime
    plan: NotRequired[str]
    until: NotRequired[datetime]
