"""Historical imports for the Coding Hosted Goal read projection."""

from loushang.apphost.integrations.session_control import (
    read_interactive_goal_recovery as read_interactive_goal_recovery,
)
from loushang.apphost.integrations.session_control import (
    unavailable_goal_recovery,
)

unavailable_recovery = unavailable_goal_recovery
