"""Shapes of the documents stored in MongoDB (one module per collection). Used for type hints; MongoDB itself is schemaless."""
from .admin_log import AdminLogDoc
from .block import BlockDoc
from .match import MatchDoc
from .message import MessageDoc
from .profile import ProfileDoc
from .swipe import SwipeDoc, SwipeQuotaDoc
from .user import UserDoc

__all__ = ["AdminLogDoc", "BlockDoc", "MatchDoc", "MessageDoc", "ProfileDoc", "SwipeDoc", "SwipeQuotaDoc", "UserDoc"]
