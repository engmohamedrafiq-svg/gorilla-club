import os
from flask import Flask
from flask_login import LoginManager
from flask_migrate import Migrate
from .models import db, User, RestaurantSettings
from config import config

login_manager = LoginManager()
migrate = Migrate()


def create_app(config_name='default'):
    app = Flask(__name__)
    app.config.from_object(config[config_name])

    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

    db.init_app(app)
    login_manager.init_app(app)
    migrate.init_app(app, db)

    login_manager.login_view = 'admin.login'
    login_manager.login_message = 'يرجى تسجيل الدخول للوصول لهذه الصفحة'
    login_manager.login_message_category = 'warning'

    @login_manager.user_loader
    def load_user(user_id):
        return User.query.get(int(user_id))

    from .routes import menu_bp
    from .admin_routes import admin_bp

    app.register_blueprint(menu_bp)
    app.register_blueprint(admin_bp, url_prefix='/admin')

    with app.app_context():
        db.create_all()
        reset_admin(app)
        seed_data(app)

    return app


def reset_admin(app):
    """إعادة تعيين بيانات الأدمن من Variables"""
    admin_username = app.config['ADMIN_USERNAME']
    admin_password = app.config['ADMIN_PASSWORD']
    admin_email = app.config['ADMIN_EMAIL']

    # امسح كل المستخدمين
    User.query.delete()
    db.session.commit()

    # اعمل مستخدم جديد
    admin = User(
        username=admin_username,
        email=admin_email,
        is_admin=True
    )
    admin.set_password(admin_password)
    db.session.add(admin)
    db.session.commit()
    print(f"✅ Admin reset: {admin_username}")


def seed_data(app):
    """إنشاء بيانات أولية"""

    if RestaurantSettings.query.count() == 0:
        settings = RestaurantSettings(
            name_ar='مطعم النخبة',
            name_en='Elite Restaurant',
            description_ar='أفضل المأكولات الشرقية والغربية',
            description_en='The best Eastern and Western cuisine',
            phone='+20 100 000 0000',
            whatsapp='+201000000000',
            address_ar='القاهرة، مصر',
            address_en='Cairo, Egypt',
            primary_color='#D4A853',
            secondary_color='#1a1a2e',
            currency='ج.م',
            currency_en='EGP',
            default_language='ar'
        )
        db.session.add(settings)
        db.session.commit()
        print("✅ Restaurant settings created")

    from .models import Category, Product
    if Category.query.count() == 0:
        categories_data = [
            {'name_ar': 'المشويات', 'name_en': 'Grills', 'icon': '🔥', 'order': 1},
            {'name_ar': 'المقبلات', 'name_en': 'Appetizers', 'icon': '🥗', 'order': 2},
            {'name_ar': 'المشروبات', 'name_en': 'Drinks', 'icon': '🥤', 'order': 3},
            {'name_ar': 'الحلويات', 'name_en': 'Desserts', 'icon': '🍰', 'order': 4},
        ]
        for cat_data in categories_data:
            db.session.add(Category(**cat_data))
        db.session.commit()
        print("✅ Categories created")

    if Product.query.count() == 0:
        grills = Category.query.filter_by(name_en='Grills').first()
        appetizers = Category.query.filter_by(name_en='Appetizers').first()
        drinks = Category.query.filter_by(name_en='Drinks').first()
        desserts = Category.query.filter_by(name_en='Desserts').first()

        products_data = [
            {'name_ar': 'كباب مشوي', 'name_en': 'Grilled Kebab',
             'description_ar': 'كباب لحم بقري طازج', 'description_en': 'Fresh beef kebab',
             'price': 85.0, 'old_price': 100.0, 'category_id': grills.id,
             'is_featured': True, 'is_available': True, 'order': 1},
            {'name_ar': 'دجاج مشوي', 'name_en': 'Grilled Chicken',
             'description_ar': 'نصف دجاجة مشوية', 'description_en': 'Half grilled chicken',
             'price': 65.0, 'category_id': grills.id, 'is_available': True, 'order': 2},
            {'name_ar': 'حمص بالطحينة', 'name_en': 'Hummus',
             'description_ar': 'حمص كريمي', 'description_en': 'Creamy hummus',
             'price': 25.0, 'category_id': appetizers.id, 'is_available': True, 'order': 1},
            {'name_ar': 'عصير برتقال', 'name_en': 'Orange Juice',
             'description_ar': 'عصير طبيعي', 'description_en': 'Fresh juice',
             'price': 20.0, 'category_id': drinks.id, 'is_available': True, 'order': 1},
            {'name_ar': 'كنافة بالجبن', 'name_en': 'Kunafa',
             'description_ar': 'كنافة شرقية', 'description_en': 'Oriental kunafa',
             'price': 35.0, 'category_id': desserts.id, 'is_featured': True,
             'is_available': True, 'order': 1},
        ]
        for prod_data in products_data:
            db.session.add(Product(**prod_data))
        db.session.commit()
        print("✅ Products created")