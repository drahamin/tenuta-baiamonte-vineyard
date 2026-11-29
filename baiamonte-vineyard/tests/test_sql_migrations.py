from app.sql_migrations import split_sql_statements
from pathlib import Path
import os
from unittest.mock import patch

import pytest

from app.db import configured_migration_allowlist


def test_semicolons_inside_strings_do_not_split_migrations():
    statements = split_sql_statements(
        "INSERT INTO notes (body) VALUES ('Labor evidence only; payment not verified');"
        "UPDATE notes SET body='It''s confirmed; keep it';"
    )
    assert len(statements) == 2
    assert "payment not verified" in statements[0]
    assert "keep it" in statements[1]


def test_semicolons_inside_comments_do_not_split_migrations():
    source = "-- explanation; still one statement\nSELECT 1; /* follow-up; note */ SELECT 2;"
    statements = split_sql_statements(source)
    assert len(statements) == 2
    assert statements[0].endswith("SELECT 1")
    assert statements[1].endswith("SELECT 2")


def test_multi_service_startup_serializes_schema_migrations():
    source = (Path(__file__).resolve().parents[1] / "app" / "db.py").read_text(encoding="utf-8")
    assert "GET_LOCK(%s,60)" in source
    assert "baiamonte_schema_migrations" in source
    assert "RELEASE_LOCK(%s)" in source
    assert source.index("GET_LOCK(%s,60)") < source.index("SELECT version FROM schema_migrations")
    assert "Database migration failed:" in source
    assert "statement_number" in source


def test_intake_release_sets_exact_migration_allowlist_before_app_imports():
    source = (Path(__file__).resolve().parents[1] / "entrypoint.py").read_text(encoding="utf-8")
    assert source.index('os.environ["BAIAMONTE_MIGRATION_ALLOWLIST"]') < source.index("from app.fully_kiosk")
    assert '"232_mobile_intake_source_drafts.sql"' in source
    assert '"233_mobile_intake_result_upgrade.sql"' in source
    assert '"237_separate_grecanico_demijohn_placements.sql"' in source
    assert 'if options.get("mobile_site_session_schema_enabled") is True:' in source
    assert 'approved_migrations.append("234_direct_mobile_sessions.sql")' in source
    assert '"233_mobile_directory_projection.sql"' not in source
    config = (Path(__file__).resolve().parents[1] / "config.yaml").read_text(encoding="utf-8")
    assert "mobile_site_session_schema_enabled: false" in config


def test_migration_allowlist_is_exact_and_rejects_paths():
    with patch.dict(
        os.environ,
        {"BAIAMONTE_MIGRATION_ALLOWLIST": "232_mobile_intake_source_drafts.sql,233_mobile_intake_result_upgrade.sql"},
        clear=False,
    ):
        assert configured_migration_allowlist() == {
            "232_mobile_intake_source_drafts.sql",
            "233_mobile_intake_result_upgrade.sql",
        }
    with patch.dict(os.environ, {"BAIAMONTE_MIGRATION_ALLOWLIST": "../233_mobile_directory_projection.sql"}):
        with pytest.raises(ValueError, match="Invalid migration allowlist"):
            configured_migration_allowlist()
