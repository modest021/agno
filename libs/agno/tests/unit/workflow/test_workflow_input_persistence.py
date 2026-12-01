"""Regression for #11542: completed workflows with Decimal inputs must survive a database reload."""

from decimal import Decimal
from pathlib import Path

import pytest
from pydantic import BaseModel

from agno.db.sqlite import AsyncSqliteDb, SqliteDb
from agno.run.base import RunStatus
from agno.workflow import StepInput, StepOutput, Workflow


class ReportInput(BaseModel):
    amount: Decimal


def make_report(step_input: StepInput) -> StepOutput:
    return StepOutput(content="Report ready")


@pytest.fixture(params=["dict", "model"])
def report_input(request):
    data = {"amount": "12345678901234567890.12345678901234567890"}
    return ReportInput(**data) if request.param == "model" else data


def test_sync_workflow_persists_decimal_input(tmp_path: Path, report_input):
    db_file = str(tmp_path / "workflow.db")
    db = SqliteDb(db_file=db_file)
    reader_db = SqliteDb(db_file=db_file)
    try:
        workflow = Workflow(id="report", steps=[make_report], input_schema=ReportInput, db=db, telemetry=False)
        result = workflow.run(input=report_input, session_id="reports")
        assert result.status == RunStatus.completed

        reader = Workflow(id="report", db=reader_db, telemetry=False)
        saved = reader.get_run(result.run_id, session_id="reports")

        assert saved is not None
        assert saved.status == RunStatus.completed
        assert saved.content == "Report ready"
        assert saved.input == {"amount": "12345678901234567890.12345678901234567890"}
    finally:
        db.close()
        reader_db.close()


@pytest.mark.asyncio
async def test_async_workflow_persists_decimal_input(tmp_path: Path, report_input):
    db_file = str(tmp_path / "workflow.db")
    db = AsyncSqliteDb(db_file=db_file)
    reader_db = AsyncSqliteDb(db_file=db_file)
    try:
        workflow = Workflow(id="report", steps=[make_report], input_schema=ReportInput, db=db, telemetry=False)
        result = await workflow.arun(input=report_input, session_id="reports")
        assert result.status == RunStatus.completed

        reader = Workflow(id="report", db=reader_db, telemetry=False)
        saved = await reader.aget_run(result.run_id, session_id="reports")

        assert saved is not None
        assert saved.status == RunStatus.completed
        assert saved.content == "Report ready"
        assert saved.input == {"amount": "12345678901234567890.12345678901234567890"}
    finally:
        await db.close()
        await reader_db.close()
