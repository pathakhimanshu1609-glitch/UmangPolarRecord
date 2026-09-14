from datetime import datetime
from flask_login import UserMixin
from project import db, login_manager


@login_manager.user_loader
def load_user(admin_id):
    return Admin.query.get(int(admin_id))


class Admin(db.Model, UserMixin):
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password = db.Column(db.String(120), nullable=False)
    role = db.Column(db.String(15), nullable=False)

    def __repr__(self):
        return f"Admin('{self.id}','{self.email}','{self.role}')"


class Expedition(db.Model):
    """Reports and their metadata. One report = one Expedition record."""
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    expedition_number = db.Column(db.String(50))
    season = db.Column(db.String(20))
    lead_pi = db.Column(db.String(100))
    location_name = db.Column(db.String(150))
    region = db.Column(db.String(30))
    latitude = db.Column(db.String(30))
    longitude = db.Column(db.String(30))
    description = db.Column(db.Text)   # raw extracted text fed to the AI
    summary = db.Column(db.Text)       # AI-generated, shown publicly, editable by staff
    status = db.Column(db.String(20), default='pending')

    assets = db.relationship('Asset', backref='expedition', lazy=True, cascade='all, delete-orphan')
    content_drafts = db.relationship('ContentDraft', backref='expedition', lazy=True, cascade='all, delete-orphan')
    home_feed_items = db.relationship('HomeFeed', backref='expedition', lazy=True, cascade='all, delete-orphan')


class Asset(db.Model):
    """A single uploaded file: report attachment, dataset, photo, or video.
    expedition_id is nullable now — photos/videos/datasets can stand alone,
    not every file needs a parent report."""
    __tablename__ = "asset"
    id = db.Column(db.Integer, primary_key=True)
    expedition_id = db.Column(db.Integer, db.ForeignKey("expedition.id"), nullable=True)
    file_path = db.Column(db.String(300), nullable=False)
    original_filename = db.Column(db.String(200))
    asset_type = db.Column(db.String(20), nullable=False)  # photo | video | dataset | report_attachment
    title = db.Column(db.String(200))
    category = db.Column(db.String(50))   # for photos/videos: 'wildlife' | 'station_life' etc, for datasets: main category
    subcategory = db.Column(db.String(50)) # for datasets: topic/subcategory (e.g. atmospheric_winds)
    region = db.Column(db.String(30))     # for datasets — datasets filter by region, independent of any expedition
    tags = db.Column(db.String(300))      # comma-separated, free search
    plain_explanation = db.Column(db.Text)  # AI-generated plain-language explanation (shown when a dataset file is clicked)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


class ContentDraft(db.Model):
    __tablename__ = "content_draft"
    id = db.Column(db.Integer, primary_key=True)
    expedition_id = db.Column(db.Integer, db.ForeignKey("expedition.id"), nullable=False)
    platform = db.Column(db.String(30), nullable=False)
    text = db.Column(db.Text, nullable=False)
    status = db.Column(db.String(20), default='draft')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


class HomeFeed(db.Model):
    __tablename__ = "home_feed"
    id = db.Column(db.Integer, primary_key=True)
    section = db.Column(db.String(20), nullable=False)  # 'news' | 'did_you_know' | 'whats_new'
    title = db.Column(db.String(200), nullable=False)
    text = db.Column(db.Text, nullable=False)
    source_type = db.Column(db.String(20))   # 'report' | 'dataset' | 'publication' | 'institutional_activity'
    expedition_id = db.Column(db.Integer, db.ForeignKey("expedition.id"), nullable=True)
    asset_id = db.Column(db.Integer, db.ForeignKey("asset.id"), nullable=True)
    publication_id = db.Column(db.Integer, db.ForeignKey("publication.id"), nullable=True)
    activity_id = db.Column(db.Integer, db.ForeignKey("institutional_activity.id"), nullable=True)
    status = db.Column(db.String(20), default='draft')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


class Publication(db.Model):
    __tablename__ = "publication"
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(300), nullable=False)
    authors = db.Column(db.String(300))
    year = db.Column(db.Integer)
    pub_type = db.Column(db.String(30))
    abstract = db.Column(db.Text)
    doi = db.Column(db.String(100))
    source_url = db.Column(db.String(300))
    file_path = db.Column(db.String(300))
    region = db.Column(db.String(30))
    discipline = db.Column(db.String(50))
    expedition_id = db.Column(db.Integer, db.ForeignKey("expedition.id"), nullable=True)
    status = db.Column(db.String(20), default='pending')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


class InstitutionalActivity(db.Model):
    """Annual reports, news releases, lectures/exhibitions, workshops, school outreach."""
    __tablename__ = "institutional_activity"
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    activity_type = db.Column(db.String(30), nullable=False)  # annual_report | news_release | lecture | workshop | school_outreach
    date = db.Column(db.Date)
    venue = db.Column(db.String(150))
    organiser = db.Column(db.String(150))
    summary = db.Column(db.Text)
    file_path = db.Column(db.String(300))   # e.g. the annual report PDF itself
    image_path = db.Column(db.String(300))  # legacy single hero image — kept for old rows, no longer written to
    status = db.Column(db.String(20), default='pending')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    images = db.relationship('InstitutionalActivityImage', backref='activity', lazy=True,
                              cascade='all, delete-orphan', order_by='InstitutionalActivityImage.id')

    @property
    def all_images(self):
        """All images for this activity — the new multi-image list, plus the legacy
        single image_path if this is an older row that predates multi-image support."""
        paths = [img.image_path for img in self.images]
        if self.image_path and self.image_path not in paths:
            paths.insert(0, self.image_path)
        return paths


class InstitutionalActivityImage(db.Model):
    """One of possibly several images attached to a single institutional activity."""
    __tablename__ = "institutional_activity_image"
    id = db.Column(db.Integer, primary_key=True)
    activity_id = db.Column(db.Integer, db.ForeignKey("institutional_activity.id"), nullable=False)
    image_path = db.Column(db.String(300), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
