"""Compatibility exports for private_data.journal."""

from .private_data import journal as _owner
from .private_data.journal import _EventT as _EventT
from .private_data.journal import _JournalContra as _JournalContra
from .private_data.journal import _JournalOptions as _JournalOptions
from .private_data.journal import _JournalT as _JournalT
from .private_data.journal import _RecordT as _RecordT

ClassVar = _owner.ClassVar
TYPE_CHECKING = _owner.TYPE_CHECKING
bind_product_state_journal = _owner.bind_product_state_journal
_DEFAULT_MAX_RECORDS = _owner._DEFAULT_MAX_RECORDS
_NumberedPrivateEvent = _owner._NumberedPrivateEvent
_PrivateDataJournalStorage = _owner._PrivateDataJournalStorage
_StateJournalInitializer = _owner._StateJournalInitializer
_WindowsPrivateEventHistory = _owner._WindowsPrivateEventHistory
_WindowsPrivateEventLifetime = _owner._WindowsPrivateEventLifetime
_WindowsPrivateEventReader = _owner._WindowsPrivateEventReader
