"""Imports every model module so its tables are registered on
`Base.metadata`. Used by Alembic and by tests that build the schema
from metadata instead of running migrations.

Add a line here whenever a new app's models.py is created.
"""

# Blog
from src.apps.blog.models import Blog, BlogStat, blog_tag  # noqa: F401

# Category (blog / photo)
from src.apps.category.models import Category  # noqa: F401

# CMS menu
from src.apps.cms_menu.models import CmsMenu  # noqa: F401

# Comment
from src.apps.comment.models import Comment  # noqa: F401

# Friend link
from src.apps.friend_link.models import FriendLink  # noqa: F401

# Media
from src.apps.media.models import Media  # noqa: F401

# Notification
from src.apps.notification.models import Notification  # noqa: F401

# Logs
from src.apps.operation_log.models import (  # noqa: F401
    ExceptionLog,
    LoginLog,
    OperationLog,
    VisitorLog,
)

# Photo
from src.apps.photo.models import Photo, photo_tag  # noqa: F401

# Profile (site facade)
from src.apps.profile.models import (  # noqa: F401
    Profile,
    ProfileContact,
    ProfileTag,
)

# Scheduled task
from src.apps.scheduled_task.models import ScheduledTask, ScheduledTaskRun  # noqa: F401

# Site config
from src.apps.site_config.models import SiteConfig  # noqa: F401

# Tag (shared by blog / photo / profile)
from src.apps.tag.models import Tag  # noqa: F401

# RBAC
from src.apps.user.models import (  # noqa: F401
    Permission,
    Role,
    User,
    role_permission,
    user_role,
)
from src.core.database import Base  # noqa: F401

__all__ = ["Base"]
