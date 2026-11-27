from uuid import uuid4

import pytest
from sqlalchemy import inspect, select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import Base
from app.models import (
    Analysis,
    AnalysisAssignment,
    AuditLog,
    Content,
    Feedback,
    FeedbackResponse,
    RiskIndicator,
    User,
)

pytestmark = pytest.mark.integration


def related(session: Session):
    # Datos controlados de integración; sin cuenta usable ni contraseña de acceso.
    user = User(
        email=f"hu02-{uuid4().hex}@example.invalid",
        password_hash="disabled-test-account",
        role="VERIFIER",
        is_active=False,
    )
    session.add(user)
    session.flush()
    content = Content(
        created_by=user.id,
        content_type="TEXT",
        raw_text="Contenido controlado de prueba de integridad HU-02.",
    )
    session.add(content)
    session.flush()
    analysis = Analysis(
        code=f"TEST-{uuid4().hex}",
        idempotency_key=uuid4(),
        content_id=content.id,
        requested_by=user.id,
    )
    session.add(analysis)
    session.flush()
    return user, content, analysis


def test_migration_creates_all_tables_and_foreign_keys(pg_engine):
    inspector = inspect(pg_engine)
    assert set(inspector.get_table_names()) == set(Base.metadata.tables) | {"alembic_version"}
    for name in Base.metadata.tables:
        assert inspector.get_pk_constraint(name)["constrained_columns"] == ["id"]
        assert inspector.get_foreign_keys(name), name
    with pg_engine.connect() as connection:
        assert (
            connection.scalar(text("SELECT version_num FROM alembic_version"))
                == "0009_hu22_hu23_reviews"
        )
        assert "PostgreSQL" in connection.scalar(text("SELECT version()"))


def test_hu17_request_status_domain_accepts_flow_and_rejects_invalid_value(pg_engine):
    with Session(pg_engine) as session:
        _, _, analysis = related(session)
        for status in ("RECEIVED", "NORMALIZING", "REQUESTED"):
            analysis.request_status = status
            session.commit()
        analysis.priority_level = "LOW"
        analysis.priority_score = 0
        analysis.explanation = "Explicación controlada. Requiere revisión humana."
        analysis.model_name = "controlled-test"
        analysis.prompt_version = "tp1-triage-test"
        analysis.request_status = "VALIDATED"
        session.commit()
        analysis.request_status = "PERSISTED"
        session.commit()
        assert session.get(Analysis, analysis.id).request_status == "PERSISTED"
        analysis.request_status = "INVALID_STATUS"
        with pytest.raises(IntegrityError):
            session.commit()


def test_commit_and_new_connection_read_related_records(pg_engine):
    with Session(pg_engine) as session:
        user, content, analysis = related(session)
        indicator = RiskIndicator(
            analysis_id=analysis.id,
            indicator_type="INTEGRATION_TEST",
            severity="LOW",
            evidence_text="Contenido controlado",
        )
        feedback = Feedback(
            analysis_id=analysis.id,
            author_id=user.id,
            version_no=1,
            decision="COMMENT",
            comment="Prueba de persistencia, no revisión editorial.",
        )
        session.add_all([indicator, feedback])
        session.flush()
        response = FeedbackResponse(
            feedback_id=feedback.id,
            responder_id=user.id,
            response="Prueba de relación de respuesta.",
        )
        assignment = AnalysisAssignment(
            analysis_id=analysis.id, assigned_by=user.id, assigned_to=user.id
        )
        audit = AuditLog(
            user_id=user.id,
            entity_type="analysis",
            entity_id=analysis.id,
            action="INTEGRATION_TEST",
            details={"purpose": "HU-02"},
        )
        session.add_all([response, assignment, audit])
        ids = (user.id, content.id, analysis.id, indicator.id)
        session.commit()
    # Otra conexión física: los datos no provienen de objetos en memoria o de mocks.
    pg_engine.dispose()
    with Session(pg_engine) as session:
        saved = session.get(Analysis, ids[2])
        assert saved is not None and saved.content_id == ids[1] and saved.requested_by == ids[0]
        assert session.get(Content, ids[1]).raw_text.startswith("Contenido controlado")
        assert session.get(RiskIndicator, ids[3]).analysis_id == saved.id
        assert saved.created_at.tzinfo is not None
        assert saved.priority_score is None
        print(
            f"HU-02 commit/reconexión: analysis_id={saved.id}; contenido e indicador recuperados de PostgreSQL"
        )


@pytest.mark.parametrize("entity", ["feedback", "assignment", "indicator"])
def test_rejects_missing_analysis(pg_engine, entity):
    with Session(pg_engine) as session:
        user, _, _ = related(session)
        user_id = user.id
        session.commit()
        missing = uuid4()
        if entity == "feedback":
            row = Feedback(analysis_id=missing, author_id=user_id, version_no=1, decision="COMMENT")
        elif entity == "assignment":
            row = AnalysisAssignment(analysis_id=missing, assigned_by=user_id, assigned_to=user_id)
        else:
            row = RiskIndicator(
                analysis_id=missing, indicator_type="TEST", severity="LOW", evidence_text="prueba"
            )
        session.add(row)
        with pytest.raises(IntegrityError) as error:
            session.flush()
        assert error.value.orig.sqlstate == "23503"  # foreign_key_violation real
        session.rollback()


@pytest.mark.parametrize("score", [-1, 101])
def test_score_constraint_in_database(pg_engine, score):
    with Session(pg_engine) as session:
        _, _, analysis = related(session)
        analysis.priority_score = score
        with pytest.raises(IntegrityError) as error:
            session.flush()
        assert error.value.orig.sqlstate == "23514"
        session.rollback()


def test_unique_operation_and_feedback_versions(pg_engine):
    with Session(pg_engine) as session:
        user, content, analysis = related(session)
        operation = analysis.idempotency_key
        session.commit()
        duplicate = Analysis(
            code=f"TEST-{uuid4().hex}",
            idempotency_key=operation,
            content_id=content.id,
            requested_by=user.id,
        )
        session.add(duplicate)
        with pytest.raises(IntegrityError) as error:
            session.flush()
        assert error.value.orig.sqlstate == "23505"
        session.rollback()
        session.add(
            Feedback(analysis_id=analysis.id, author_id=user.id, version_no=1, decision="COMMENT")
        )
        session.commit()
        session.add(
            Feedback(analysis_id=analysis.id, author_id=user.id, version_no=1, decision="COMMENT")
        )
        with pytest.raises(IntegrityError):
            session.flush()
        session.rollback()


def test_no_binary_columns_and_pending_result_empty(pg_engine):
    for name in inspect(pg_engine).get_table_names():
        assert all(str(c["type"]).lower() != "bytea" for c in inspect(pg_engine).get_columns(name))
    with Session(pg_engine) as session:
        _, _, analysis = related(session)
        assert analysis.request_status == "RECEIVED" and analysis.priority_score is None
        analysis.request_status = "PERSISTED"
        with pytest.raises(IntegrityError):
            session.flush()
        session.rollback()


def test_single_current_assignment_and_historical_preservation(pg_engine):
    with Session(pg_engine) as session:
        user, _, analysis = related(session)
        session.add(
            AnalysisAssignment(analysis_id=analysis.id, assigned_by=user.id, assigned_to=user.id)
        )
        session.commit()
        session.add(
            AnalysisAssignment(analysis_id=analysis.id, assigned_by=user.id, assigned_to=user.id)
        )
        with pytest.raises(IntegrityError) as error:
            session.flush()
        assert error.value.orig.sqlstate == "23505"
        session.rollback()
        assert session.scalar(select(Analysis.id).where(Analysis.id == analysis.id)) == analysis.id
