"""create the core application schema

Revision ID: 20260514_0000
Revises:
Create Date: 2026-05-14 00:00:00
"""

from __future__ import annotations

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision = "20260514_0000"
down_revision = None
branch_labels = None
depends_on = None


def _create_enum(name: str, values: str) -> None:
    op.execute(
        f"""
        DO $$ BEGIN
            CREATE TYPE {name} AS ENUM ({values});
        EXCEPTION WHEN duplicate_object THEN NULL;
        END $$;
        """
    )


VEHICLE_TYPE = postgresql.ENUM(
    "oil", "electric", "hybrid", name="vehicletype", create_type=False,
)
ROAD_PREFERENCE = postgresql.ENUM(
    "highway", "national", "any", name="roadpreference", create_type=False,
)
TRIP_STATUS = postgresql.ENUM(
    "draft", "confirmed", "ongoing", "completed",
    name="tripstatus", create_type=False,
)
POI_TYPE = postgresql.ENUM(
    "gas_station", "charging", "restaurant", "attraction", "service_area", "restroom",
    name="poitype", create_type=False,
)
ROADBOOK_STYLE = postgresql.ENUM(
    "practical", "literary", "fun", name="roadbookstyle", create_type=False,
)
AGENT_TYPE = postgresql.ENUM(
    "planner", "roadbook", "qa", name="agenttype", create_type=False,
)
CHAT_ROLE = postgresql.ENUM(
    "user", "assistant", "system", name="chatrole", create_type=False,
)


def upgrade() -> None:
    _create_enum("vehicletype", "'oil', 'electric', 'hybrid'")
    _create_enum("roadpreference", "'highway', 'national', 'any'")
    _create_enum("tripstatus", "'draft', 'confirmed', 'ongoing', 'completed'")
    _create_enum(
        "poitype",
        "'gas_station', 'charging', 'restaurant', 'attraction', 'service_area', 'restroom'",
    )
    _create_enum("roadbookstyle", "'practical', 'literary', 'fun'")
    _create_enum("agenttype", "'planner', 'roadbook', 'qa'")
    _create_enum("chatrole", "'user', 'assistant', 'system'")

    op.create_table(
        "users",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("phone", sa.String(length=20), nullable=False),
        sa.Column("nickname", sa.String(length=50), nullable=True),
        sa.Column("avatar_url", sa.String(length=500), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("phone"),
    )
    op.create_index("idx_users_phone", "users", ["phone"])

    op.create_table(
        "vehicles",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("type", VEHICLE_TYPE, nullable=False),
        sa.Column("brand", sa.String(length=50), nullable=True),
        sa.Column("model", sa.String(length=50), nullable=True),
        sa.Column("range_km", sa.Integer(), nullable=True),
        sa.Column("is_default", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("idx_vehicles_user_id", "vehicles", ["user_id"])

    op.create_table(
        "user_preferences",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("daily_max_distance", sa.Integer(), server_default="400", nullable=False),
        sa.Column("daily_max_drive_hours", sa.Numeric(4, 1), server_default="6.0", nullable=False),
        sa.Column("road_preference", ROAD_PREFERENCE, server_default="any", nullable=False),
        sa.Column("interest_tags", postgresql.JSONB(), server_default=sa.text("'[]'::jsonb"), nullable=True),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("user_id"),
    )

    op.create_table(
        "trips",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("title", sa.String(length=100), nullable=False),
        sa.Column("origin_name", sa.String(length=100), nullable=False),
        sa.Column("origin_lat", sa.Numeric(10, 7), nullable=True),
        sa.Column("origin_lng", sa.Numeric(10, 7), nullable=True),
        sa.Column("destination_name", sa.String(length=100), nullable=False),
        sa.Column("destination_lat", sa.Numeric(10, 7), nullable=True),
        sa.Column("destination_lng", sa.Numeric(10, 7), nullable=True),
        sa.Column("start_date", sa.Date(), nullable=True),
        sa.Column("end_date", sa.Date(), nullable=True),
        sa.Column("total_distance_km", sa.Integer(), nullable=True),
        sa.Column("total_duration_hours", sa.Numeric(6, 1), nullable=True),
        sa.Column("budget", sa.Numeric(10, 2), nullable=True),
        sa.Column("status", TRIP_STATUS, server_default="draft", nullable=False),
        sa.Column("constraints", postgresql.JSONB(), nullable=True),
        sa.Column("raw_plan", postgresql.JSONB(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("idx_trips_user_id", "trips", ["user_id"])
    op.create_index("idx_trips_status", "trips", ["status"])
    op.create_index("idx_trips_start_date", "trips", ["start_date"])

    op.create_table(
        "trip_days",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("trip_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("day_index", sa.Integer(), nullable=False),
        sa.Column("date", sa.Date(), nullable=True),
        sa.Column("summary", sa.Text(), nullable=True),
        sa.Column("total_distance_km", sa.Integer(), nullable=True),
        sa.Column("total_duration_hours", sa.Numeric(6, 1), nullable=True),
        sa.Column("stay_city", sa.String(length=50), nullable=True),
        sa.ForeignKeyConstraint(["trip_id"], ["trips.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("idx_trip_days_trip_id", "trip_days", ["trip_id"])

    op.create_table(
        "trip_segments",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("trip_day_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("segment_index", sa.Integer(), nullable=False),
        sa.Column("origin_name", sa.String(length=100), nullable=False),
        sa.Column("origin_lat", sa.Numeric(10, 7), nullable=True),
        sa.Column("origin_lng", sa.Numeric(10, 7), nullable=True),
        sa.Column("destination_name", sa.String(length=100), nullable=False),
        sa.Column("destination_lat", sa.Numeric(10, 7), nullable=True),
        sa.Column("destination_lng", sa.Numeric(10, 7), nullable=True),
        sa.Column("distance_km", sa.Integer(), nullable=True),
        sa.Column("duration_minutes", sa.Integer(), nullable=True),
        sa.Column("route_polyline", sa.Text(), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.ForeignKeyConstraint(["trip_day_id"], ["trip_days.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("idx_trip_segments_trip_day_id", "trip_segments", ["trip_day_id"])

    op.create_table(
        "poi_recommendations",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("trip_segment_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("name", sa.String(length=100), nullable=False),
        sa.Column("type", POI_TYPE, nullable=False),
        sa.Column("lat", sa.Numeric(10, 7), nullable=True),
        sa.Column("lng", sa.Numeric(10, 7), nullable=True),
        sa.Column("rating", sa.Numeric(2, 1), nullable=True),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("detour_distance_km", sa.Integer(), nullable=True),
        sa.ForeignKeyConstraint(["trip_segment_id"], ["trip_segments.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("idx_poi_trip_segment_id", "poi_recommendations", ["trip_segment_id"])
    op.create_index("idx_poi_type", "poi_recommendations", ["type"])

    op.create_table(
        "roadbooks",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("trip_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("style", ROADBOOK_STYLE, nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["trip_id"], ["trips.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("trip_id"),
    )

    op.create_table(
        "roadbook_segments",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("roadbook_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("trip_segment_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("title", sa.String(length=100), nullable=False),
        sa.Column("content", sa.Text(), nullable=True),
        sa.Column("tips", sa.Text(), nullable=True),
        sa.ForeignKeyConstraint(["roadbook_id"], ["roadbooks.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["trip_segment_id"], ["trip_segments.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("idx_roadbook_segments_roadbook_id", "roadbook_segments", ["roadbook_id"])

    op.create_table(
        "chat_sessions",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("trip_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("title", sa.String(length=100), nullable=True),
        sa.Column("agent_type", AGENT_TYPE, nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["trip_id"], ["trips.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("idx_chat_sessions_user_id", "chat_sessions", ["user_id"])
    op.create_index("idx_chat_sessions_trip_id", "chat_sessions", ["trip_id"])

    op.create_table(
        "chat_messages",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("session_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("role", CHAT_ROLE, nullable=False),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("tool_calls", postgresql.JSONB(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["session_id"], ["chat_sessions.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("idx_chat_messages_session_id", "chat_messages", ["session_id"])
    op.create_index("idx_chat_messages_created_at", "chat_messages", ["created_at"])

    op.create_table(
        "recommended_routes",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("title", sa.String(length=100), nullable=False),
        sa.Column("subtitle", sa.String(length=200), nullable=True),
        sa.Column("origin_name", sa.String(length=100), nullable=False),
        sa.Column("destination_name", sa.String(length=100), nullable=False),
        sa.Column("origin_lat", sa.Numeric(10, 7), nullable=True),
        sa.Column("origin_lng", sa.Numeric(10, 7), nullable=True),
        sa.Column("destination_lat", sa.Numeric(10, 7), nullable=True),
        sa.Column("destination_lng", sa.Numeric(10, 7), nullable=True),
        sa.Column("total_distance_km", sa.Integer(), nullable=True),
        sa.Column("total_days", sa.Integer(), nullable=True),
        sa.Column("cover_image", sa.String(length=500), nullable=True),
        sa.Column("highlights", postgresql.JSONB(), nullable=True),
        sa.Column("tags", postgresql.JSONB(), nullable=True),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("polyline", sa.Text(), nullable=True),
        sa.Column("sort_order", sa.Integer(), server_default="0", nullable=False),
        sa.Column("is_active", sa.Boolean(), server_default=sa.text("true"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("idx_recommended_routes_sort", "recommended_routes", ["sort_order"])
    op.create_index("idx_recommended_routes_active", "recommended_routes", ["is_active"])


def downgrade() -> None:
    op.drop_index("idx_recommended_routes_active", table_name="recommended_routes")
    op.drop_index("idx_recommended_routes_sort", table_name="recommended_routes")
    op.drop_table("recommended_routes")
    op.drop_index("idx_chat_messages_created_at", table_name="chat_messages")
    op.drop_index("idx_chat_messages_session_id", table_name="chat_messages")
    op.drop_table("chat_messages")
    op.drop_index("idx_chat_sessions_trip_id", table_name="chat_sessions")
    op.drop_index("idx_chat_sessions_user_id", table_name="chat_sessions")
    op.drop_table("chat_sessions")
    op.drop_index("idx_roadbook_segments_roadbook_id", table_name="roadbook_segments")
    op.drop_table("roadbook_segments")
    op.drop_table("roadbooks")
    op.drop_index("idx_poi_type", table_name="poi_recommendations")
    op.drop_index("idx_poi_trip_segment_id", table_name="poi_recommendations")
    op.drop_table("poi_recommendations")
    op.drop_index("idx_trip_segments_trip_day_id", table_name="trip_segments")
    op.drop_table("trip_segments")
    op.drop_index("idx_trip_days_trip_id", table_name="trip_days")
    op.drop_table("trip_days")
    op.drop_index("idx_trips_start_date", table_name="trips")
    op.drop_index("idx_trips_status", table_name="trips")
    op.drop_index("idx_trips_user_id", table_name="trips")
    op.drop_table("trips")
    op.drop_table("user_preferences")
    op.drop_index("idx_vehicles_user_id", table_name="vehicles")
    op.drop_table("vehicles")
    op.drop_index("idx_users_phone", table_name="users")
    op.drop_table("users")

    bind = op.get_bind()
    CHAT_ROLE.drop(bind, checkfirst=True)
    AGENT_TYPE.drop(bind, checkfirst=True)
    ROADBOOK_STYLE.drop(bind, checkfirst=True)
    POI_TYPE.drop(bind, checkfirst=True)
    TRIP_STATUS.drop(bind, checkfirst=True)
    ROAD_PREFERENCE.drop(bind, checkfirst=True)
    VEHICLE_TYPE.drop(bind, checkfirst=True)
