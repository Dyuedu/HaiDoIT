"""Merge the user-data and language-share Alembic branches."""

revision = "0016_merge_user_data_language"
down_revision = ("0015_extract_usage", "0012_haido_language_shares")
branch_labels = None
depends_on = None


def upgrade() -> None:
    pass


def downgrade() -> None:
    pass
