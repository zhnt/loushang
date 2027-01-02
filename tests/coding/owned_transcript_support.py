"""An independent application Writer or maintenance owner for transcript tests."""

from loushang.coding.composition.plan import CODING_PRODUCT_ID
from loushang.coding.session.manager import SessionManager


def create_owned_session_factory():
    return SessionManager._session_factory()._for_layout(owned_product_id=CODING_PRODUCT_ID)


def bind_owned_session_manager(factory):
    return SessionManager._bind_application_session_type(
        factory, template=SessionManager._session_factory(),
    )
