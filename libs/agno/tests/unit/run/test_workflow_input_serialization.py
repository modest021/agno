"""Workflow inputs must remain JSON serializable without losing decimal precision."""

import json
from datetime import date
from decimal import Decimal
from typing import Optional
from uuid import UUID

import pytest
from pydantic import BaseModel

from agno.run.workflow import WorkflowRunOutput


class InvoiceLine(BaseModel):
    amount: Decimal
    note: Optional[str] = None


class InvoiceInput(BaseModel):
    invoice_id: UUID
    due_date: date
    line: InvoiceLine
    note: Optional[str] = None


@pytest.mark.parametrize("amount", ["12.50", "12345678901234567890.12345678901234567890"])
def test_pydantic_input_serializes_json_types_without_losing_precision(amount: str):
    invoice = InvoiceInput(
        invoice_id=UUID("8d311bf0-0b26-4663-8205-247c152a893d"),
        due_date=date(2026, 12, 1),
        line=InvoiceLine(amount=Decimal(amount)),
    )
    run = WorkflowRunOutput(input=invoice)

    serialized = run.to_dict()

    assert serialized["input"] == {
        "invoice_id": "8d311bf0-0b26-4663-8205-247c152a893d",
        "due_date": "2026-12-01",
        "line": {"amount": amount},
    }
    assert json.loads(json.dumps(serialized))["input"] == serialized["input"]
    assert run.input is invoice
    assert invoice.line.amount == Decimal(amount)
