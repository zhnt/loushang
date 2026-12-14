"""Frozen original record values, field order and malformed-input outcomes."""

from __future__ import annotations

import importlib
import json
from pathlib import Path

import pytest

_REFERENCE = json.loads(
    (
        Path(__file__).parent / "fixtures" / "private_data_record_contracts_v1.json"
    ).read_text()
)["records"]


# The fixture records historical import identities as well as wire values.
# Replay these rows through the owner that now implements those contracts.
_RETIRED_RECORD_MODULES = frozenset({
    "loushang.coding.package_private_data_restore_records",
    "loushang.coding.package_private_data_restore_journal",
    "loushang.coding.package_private_data_restore_confirmation",
    "loushang.coding.package_private_data_backup_expiry_journal",
})
_RECORD_OWNER = "loushang.harness.plugin_management._arch_private_data_records"


@pytest.mark.parametrize("reference", _REFERENCE, ids=lambda row: row["class"])
def test_original_private_record_contracts(reference) -> None:
    module = reference["module"]
    if module in _RETIRED_RECORD_MODULES:
        module = _RECORD_OWNER
    constructor = getattr(importlib.import_module(module), reference["class"])
    for index, case in enumerate(reference["cases"]):
        expected = case["expected"]
        document = (
            case["document"]
            if "document" in case
            else {**reference["valid"], **case["changes"]}
        )
        if "value" in expected:
            value = constructor.from_dict(document).to_dict()
            assert value == expected["value"], index
            assert list(value) == expected["keys"], index
        else:
            with pytest.raises(Exception) as result:
                constructor.from_dict(document)
            error = result.value
            assert (
                type(error).__module__ + "." + type(error).__qualname__
                == expected["error_type"]
            ), index
            assert getattr(error, "code", None) == expected["code"], index
            assert str(error) == expected["message"], index
