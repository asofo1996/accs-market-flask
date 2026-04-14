from datetime import datetime
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import UniqueConstraint

db = SQLAlchemy()


class TimestampMixin(object):
    created_at = db.Column(
        db.DateTime,
        nullable=False,
        default=datetime.utcnow
    )
    updated_at = db.Column(
        db.DateTime,
        nullable=False,
        default=datetime.utcnow,
        onupdate=datetime.utcnow
    )


class Watch(TimestampMixin, db.Model):
    __tablename__ = "watches"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False, default="My Watch")

    topics_csv = db.Column(db.String(255), nullable=True)
    subscribers_from = db.Column(db.Integer, nullable=True)
    subscribers_to = db.Column(db.Integer, nullable=True)
    price_from = db.Column(db.Integer, nullable=True)
    price_to = db.Column(db.Integer, nullable=True)
    income_from = db.Column(db.Integer, nullable=True)
    income_to = db.Column(db.Integer, nullable=True)
    monetization = db.Column(db.Boolean, nullable=False, default=False)

    interval_min = db.Column(db.Integer, nullable=False, default=60)
    max_pages = db.Column(db.Integer, nullable=False, default=3)

    filter_url = db.Column(db.String(1024), nullable=True)

    last_parsed = db.Column(db.Integer, nullable=False, default=0)
    last_saved = db.Column(db.Integer, nullable=False, default=0)
    last_skipped = db.Column(db.Integer, nullable=False, default=0)
    last_run_at = db.Column(db.DateTime, nullable=True, default=None)

    channels = db.relationship(
        "Channel",
        backref="watch",
        lazy=True,
        cascade="all, delete-orphan",
        passive_deletes=True,
    )

    def topics_list(self):
        if not self.topics_csv:
            return []
        return [int(t) for t in self.topics_csv.split(",") if t.strip().isdigit()]

    def __repr__(self) -> str:
        return f"<Watch id={self.id} name={self.name!r}>"


class Channel(TimestampMixin, db.Model):
    __tablename__ = "channels"

    id = db.Column(db.Integer, primary_key=True)

    watch_id = db.Column(
        db.Integer,
        db.ForeignKey("watches.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    source_id = db.Column(db.String(255), nullable=False)

    title = db.Column(db.String(512), nullable=True)
    topic = db.Column(db.String(128), nullable=True)
    subscribers = db.Column(db.Integer, nullable=True)
    income_usd_month = db.Column(db.Integer, nullable=True)
    price_usd = db.Column(db.Integer, nullable=True)
    listing_url = db.Column(db.String(1024), nullable=True)

    fetched_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    __table_args__ = (
        UniqueConstraint("watch_id", "source_id", name="uq_watch_source"),
    )

    def __repr__(self) -> str:
        return f"<Channel id={self.id} watch_id={self.watch_id} title={self.title!r}>"
