from datetime import datetime
from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash

db = SQLAlchemy()

# ==============================================================
# User Model - جدول المستخدمين
# ==============================================================
class User(UserMixin, db.Model):
    __tablename__ = 'users'

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    is_admin = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    last_login = db.Column(db.DateTime, nullable=True)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    def __repr__(self):
        return f'<User {self.username}>'


# ==============================================================
# Restaurant Settings - إعدادات المطعم
# ==============================================================
class RestaurantSettings(db.Model):
    __tablename__ = 'restaurant_settings'

    id = db.Column(db.Integer, primary_key=True)

    # معلومات أساسية
    name_ar = db.Column(db.String(200), nullable=False, default='مطعمي')
    name_en = db.Column(db.String(200), nullable=False, default='My Restaurant')
    description_ar = db.Column(db.Text, nullable=True)
    description_en = db.Column(db.Text, nullable=True)
    logo = db.Column(db.String(255), nullable=True)
    cover_image = db.Column(db.String(255), nullable=True)

    # معلومات التواصل
    phone = db.Column(db.String(20), nullable=True)
    whatsapp = db.Column(db.String(20), nullable=True)
    email = db.Column(db.String(120), nullable=True)
    address_ar = db.Column(db.String(500), nullable=True)
    address_en = db.Column(db.String(500), nullable=True)
    google_maps_url = db.Column(db.String(500), nullable=True)

    # روابط التواصل الاجتماعي
    facebook_url = db.Column(db.String(255), nullable=True)
    instagram_url = db.Column(db.String(255), nullable=True)
    twitter_url = db.Column(db.String(255), nullable=True)
    tiktok_url = db.Column(db.String(255), nullable=True)
    snapchat_url = db.Column(db.String(255), nullable=True)

    # إعدادات الألوان والتصميم
    primary_color = db.Column(db.String(7), default='#D4A853')
    secondary_color = db.Column(db.String(7), default='#1a1a2e')
    accent_color = db.Column(db.String(7), default='#e8b86d')
    background_color = db.Column(db.String(7), default='#0f0f1a')
    text_color = db.Column(db.String(7), default='#ffffff')

    # إعدادات اللغة
    default_language = db.Column(db.String(5), default='ar')
    currency = db.Column(db.String(10), default='ج.م')
    currency_en = db.Column(db.String(10), default='EGP')

    # إعدادات إضافية
    is_open = db.Column(db.Boolean, default=True)
    show_prices = db.Column(db.Boolean, default=True)
    show_whatsapp_button = db.Column(db.Boolean, default=True)

    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def __repr__(self):
        return f'<RestaurantSettings {self.name_en}>'


# ==============================================================
# Category Model - جدول الأقسام
# ==============================================================
class Category(db.Model):
    __tablename__ = 'categories'

    id = db.Column(db.Integer, primary_key=True)
    name_ar = db.Column(db.String(100), nullable=False)
    name_en = db.Column(db.String(100), nullable=False)
    description_ar = db.Column(db.Text, nullable=True)
    description_en = db.Column(db.Text, nullable=True)
    icon = db.Column(db.String(50), nullable=True, default='🍽️')
    image = db.Column(db.String(255), nullable=True)
    order = db.Column(db.Integer, default=0)
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # علاقة مع المنتجات
    products = db.relationship(
        'Product',
        backref='category',
        lazy='dynamic',
        cascade='all, delete-orphan'
    )

    def active_products_count(self):
        return self.products.filter_by(is_available=True).count()

    def __repr__(self):
        return f'<Category {self.name_en}>'


# ==============================================================
# Product Model - جدول المنتجات
# ==============================================================
class Product(db.Model):
    __tablename__ = 'products'

    id = db.Column(db.Integer, primary_key=True)

    # معلومات المنتج
    name_ar = db.Column(db.String(200), nullable=False)
    name_en = db.Column(db.String(200), nullable=False)
    description_ar = db.Column(db.Text, nullable=True)
    description_en = db.Column(db.Text, nullable=True)

    # السعر
    price = db.Column(db.Float, nullable=False, default=0.0)
    old_price = db.Column(db.Float, nullable=True)

    # الصورة
    image = db.Column(db.String(255), nullable=True)

    # التصنيف
    category_id = db.Column(
        db.Integer,
        db.ForeignKey('categories.id', ondelete='CASCADE'),
        nullable=False
    )

    # الحالة
    is_available = db.Column(db.Boolean, default=True)
    is_featured = db.Column(db.Boolean, default=False)
    is_daily_offer = db.Column(db.Boolean, default=False)

    # الترتيب
    order = db.Column(db.Integer, default=0)

    # معلومات إضافية
    calories = db.Column(db.String(50), nullable=True)
    preparation_time = db.Column(db.String(50), nullable=True)
    allergens = db.Column(db.String(255), nullable=True)
    tags = db.Column(db.String(255), nullable=True)

    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def has_discount(self):
        return self.old_price is not None and self.old_price > self.price

    def discount_percentage(self):
        if self.has_discount():
            return int(((self.old_price - self.price) / self.old_price) * 100)
        return 0

    def __repr__(self):
        return f'<Product {self.name_en}>'