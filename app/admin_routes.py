import os
from datetime import datetime
from flask import (
    Blueprint, render_template, request, redirect,
    url_for, flash, jsonify, current_app, send_file
)
from flask_login import login_user, logout_user, login_required, current_user

from .models import db, User, Category, Product, RestaurantSettings
from .utils import (
    save_image, save_logo, save_cover,
    save_category_image, delete_image,
    generate_qr_code, get_image_url, get_settings
)

admin_bp = Blueprint('admin', __name__)


# ==============================================================
# Helper
# ==============================================================
def admin_context():
    return {
        'settings': get_settings(),
        'get_image_url': get_image_url,
        'now': datetime.utcnow(),
    }


# ==============================================================
# Login / Logout
# ==============================================================
@admin_bp.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('admin.dashboard'))

    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '').strip()
        remember = request.form.get('remember', False)

        if not username or not password:
            flash('يرجى إدخال اسم المستخدم وكلمة المرور', 'error')
            return render_template('admin/login.html')

        user = User.query.filter_by(username=username).first()

        if user and user.check_password(password):
            login_user(user, remember=bool(remember))
            user.last_login = datetime.utcnow()
            db.session.commit()
            flash(f'مرحباً {user.username}!', 'success')
            next_page = request.args.get('next')
            return redirect(next_page or url_for('admin.dashboard'))

        flash('اسم المستخدم أو كلمة المرور غير صحيحة', 'error')

    return render_template('admin/login.html')


@admin_bp.route('/logout')
@login_required
def logout():
    logout_user()
    flash('تم تسجيل الخروج بنجاح', 'success')
    return redirect(url_for('admin.login'))


# ==============================================================
# Dashboard
# ==============================================================
@admin_bp.route('/')
@login_required
def dashboard():
    context = admin_context()

    total_categories = Category.query.count()
    active_categories = Category.query.filter_by(is_active=True).count()
    total_products = Product.query.count()
    available_products = Product.query.filter_by(is_available=True).count()
    featured_products = Product.query.filter_by(is_featured=True).count()
    daily_offers = Product.query.filter_by(is_daily_offer=True).count()

    recent_products = Product.query.order_by(Product.created_at.desc()).limit(5).all()

    context.update({
        'total_categories': total_categories,
        'active_categories': active_categories,
        'total_products': total_products,
        'available_products': available_products,
        'featured_products': featured_products,
        'daily_offers': daily_offers,
        'recent_products': recent_products,
        'page_title': 'لوحة التحكم',
    })
    return render_template('admin/dashboard.html', **context)


# ==============================================================
# Categories
# ==============================================================
@admin_bp.route('/categories')
@login_required
def categories():
    context = admin_context()
    all_categories = Category.query.order_by(Category.order.asc()).all()
    context.update({
        'categories': all_categories,
        'page_title': 'إدارة الأقسام',
    })
    return render_template('admin/categories.html', **context)


@admin_bp.route('/categories/add', methods=['GET', 'POST'])
@login_required
def add_category():
    context = admin_context()

    if request.method == 'POST':
        name_ar = request.form.get('name_ar', '').strip()
        name_en = request.form.get('name_en', '').strip()
        description_ar = request.form.get('description_ar', '').strip()
        description_en = request.form.get('description_en', '').strip()
        icon = request.form.get('icon', '🍽️').strip()
        order = request.form.get('order', 0)
        is_active = request.form.get('is_active') == 'on'

        if not name_ar or not name_en:
            flash('يرجى إدخال اسم القسم بالعربية والإنجليزية', 'error')
            context['page_title'] = 'إضافة قسم جديد'
            return render_template('admin/category_form.html', **context)

        image_filename = None
        if 'image' in request.files and request.files['image'].filename:
            image_filename = save_category_image(request.files['image'])

        try:
            category = Category(
                name_ar=name_ar,
                name_en=name_en,
                description_ar=description_ar or None,
                description_en=description_en or None,
                icon=icon,
                image=image_filename,
                order=int(order),
                is_active=is_active,
            )
            db.session.add(category)
            db.session.commit()
            flash(f'تم إضافة القسم "{name_ar}" بنجاح', 'success')
            return redirect(url_for('admin.categories'))
        except Exception as e:
            db.session.rollback()
            flash(f'حدث خطأ: {str(e)}', 'error')

    context['page_title'] = 'إضافة قسم جديد'
    return render_template('admin/category_form.html', **context)


@admin_bp.route('/categories/edit/<int:id>', methods=['GET', 'POST'])
@login_required
def edit_category(id):
    context = admin_context()
    category = Category.query.get_or_404(id)

    if request.method == 'POST':
        name_ar = request.form.get('name_ar', '').strip()
        name_en = request.form.get('name_en', '').strip()
        description_ar = request.form.get('description_ar', '').strip()
        description_en = request.form.get('description_en', '').strip()
        icon = request.form.get('icon', '🍽️').strip()
        order = request.form.get('order', 0)
        is_active = request.form.get('is_active') == 'on'

        if not name_ar or not name_en:
            flash('يرجى إدخال اسم القسم بالعربية والإنجليزية', 'error')
            context.update({'category': category, 'page_title': 'تعديل قسم'})
            return render_template('admin/category_form.html', **context)

        if 'image' in request.files and request.files['image'].filename:
            new_image = save_category_image(request.files['image'])
            if new_image:
                delete_image(category.image)
                category.image = new_image

        try:
            category.name_ar = name_ar
            category.name_en = name_en
            category.description_ar = description_ar or None
            category.description_en = description_en or None
            category.icon = icon
            category.order = int(order)
            category.is_active = is_active
            category.updated_at = datetime.utcnow()

            db.session.commit()
            flash('تم حفظ التعديلات بنجاح', 'success')
            return redirect(url_for('admin.categories'))
        except Exception as e:
            db.session.rollback()
            flash(f'حدث خطأ: {str(e)}', 'error')

    context.update({
        'category': category,
        'page_title': f'تعديل القسم: {category.name_ar}',
    })
    return render_template('admin/category_form.html', **context)


@admin_bp.route('/categories/delete/<int:id>', methods=['POST'])
@login_required
def delete_category(id):
    category = Category.query.get_or_404(id)
    try:
        delete_image(category.image)
        db.session.delete(category)
        db.session.commit()
        flash(f'تم حذف القسم "{category.name_ar}"', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'حدث خطأ: {str(e)}', 'error')
    return redirect(url_for('admin.categories'))


@admin_bp.route('/categories/toggle/<int:id>', methods=['POST'])
@login_required
def toggle_category(id):
    category = Category.query.get_or_404(id)
    category.is_active = not category.is_active
    db.session.commit()
    status = 'مفعل' if category.is_active else 'معطل'
    return jsonify({'success': True, 'is_active': category.is_active, 'message': f'القسم {status} الآن'})


@admin_bp.route('/categories/reorder', methods=['POST'])
@login_required
def reorder_categories():
    data = request.get_json()
    if not data or 'order' not in data:
        return jsonify({'success': False, 'message': 'بيانات غير صحيحة'})
    try:
        for item in data['order']:
            cat = Category.query.get(item['id'])
            if cat:
                cat.order = item['order']
        db.session.commit()
        return jsonify({'success': True, 'message': 'تم حفظ الترتيب'})
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'message': str(e)})


# ==============================================================
# Products
# ==============================================================
@admin_bp.route('/products')
@login_required
def products():
    context = admin_context()
    category_id = request.args.get('category_id', None)
    all_categories = Category.query.order_by(Category.order.asc()).all()

    query = Product.query
    if category_id:
        query = query.filter_by(category_id=int(category_id))

    all_products = query.order_by(Product.category_id.asc(), Product.order.asc()).all()

    context.update({
        'products': all_products,
        'categories': all_categories,
        'selected_category': int(category_id) if category_id else None,
        'page_title': 'إدارة المنتجات',
    })
    return render_template('admin/products.html', **context)


@admin_bp.route('/products/add', methods=['GET', 'POST'])
@login_required
def add_product():
    context = admin_context()
    categories = Category.query.filter_by(is_active=True).order_by(Category.order.asc()).all()

    if request.method == 'POST':
        name_ar = request.form.get('name_ar', '').strip()
        name_en = request.form.get('name_en', '').strip()
        description_ar = request.form.get('description_ar', '').strip()
        description_en = request.form.get('description_en', '').strip()
        price = request.form.get('price', 0)
        old_price = request.form.get('old_price', '').strip()
        category_id = request.form.get('category_id')
        is_available = request.form.get('is_available') == 'on'
        is_featured = request.form.get('is_featured') == 'on'
        is_daily_offer = request.form.get('is_daily_offer') == 'on'
        order = request.form.get('order', 0)
        calories = request.form.get('calories', '').strip()
        preparation_time = request.form.get('preparation_time', '').strip()

        errors = []
        if not name_ar:
            errors.append('اسم المنتج بالعربية مطلوب')
        if not name_en:
            errors.append('اسم المنتج بالإنجليزية مطلوب')
        if not category_id:
            errors.append('يرجى اختيار القسم')
        try:
            price = float(price)
        except Exception:
            errors.append('السعر غير صحيح')

        if errors:
            for err in errors:
                flash(err, 'error')
            context.update({'categories': categories, 'page_title': 'إضافة منتج جديد'})
            return render_template('admin/product_form.html', **context)

        image_filename = None
        if 'image' in request.files and request.files['image'].filename:
            image_filename = save_image(request.files['image'], folder='products')

        try:
            product = Product(
                name_ar=name_ar,
                name_en=name_en,
                description_ar=description_ar or None,
                description_en=description_en or None,
                price=price,
                old_price=float(old_price) if old_price else None,
                category_id=int(category_id),
                is_available=is_available,
                is_featured=is_featured,
                is_daily_offer=is_daily_offer,
                order=int(order),
                image=image_filename,
                calories=calories or None,
                preparation_time=preparation_time or None,
            )
            db.session.add(product)
            db.session.commit()
            flash('تم إضافة المنتج بنجاح', 'success')
            return redirect(url_for('admin.products'))
        except Exception as e:
            db.session.rollback()
            flash(f'حدث خطأ: {str(e)}', 'error')

    context.update({'categories': categories, 'page_title': 'إضافة منتج جديد'})
    return render_template('admin/product_form.html', **context)


@admin_bp.route('/products/edit/<int:id>', methods=['GET', 'POST'])
@login_required
def edit_product(id):
    context = admin_context()
    product = Product.query.get_or_404(id)
    categories = Category.query.filter_by(is_active=True).order_by(Category.order.asc()).all()

    if request.method == 'POST':
        name_ar = request.form.get('name_ar', '').strip()
        name_en = request.form.get('name_en', '').strip()
        description_ar = request.form.get('description_ar', '').strip()
        description_en = request.form.get('description_en', '').strip()
        price = request.form.get('price', 0)
        old_price = request.form.get('old_price', '').strip()
        category_id = request.form.get('category_id')
        is_available = request.form.get('is_available') == 'on'
        is_featured = request.form.get('is_featured') == 'on'
        is_daily_offer = request.form.get('is_daily_offer') == 'on'
        order = request.form.get('order', 0)
        calories = request.form.get('calories', '').strip()
        preparation_time = request.form.get('preparation_time', '').strip()
        remove_image = request.form.get('remove_image') == 'on'

        errors = []
        if not name_ar:
            errors.append('اسم المنتج بالعربية مطلوب')
        if not name_en:
            errors.append('اسم المنتج بالإنجليزية مطلوب')
        if not category_id:
            errors.append('يرجى اختيار القسم')
        try:
            price = float(price)
        except Exception:
            errors.append('السعر غير صحيح')

        if errors:
            for err in errors:
                flash(err, 'error')
            context.update({'product': product, 'categories': categories, 'page_title': f'تعديل: {product.name_ar}'})
            return render_template('admin/product_form.html', **context)

        if remove_image and product.image:
            delete_image(product.image)
            product.image = None

        if 'image' in request.files and request.files['image'].filename:
            new_image = save_image(request.files['image'], folder='products')
            if new_image:
                delete_image(product.image)
                product.image = new_image

        try:
            product.name_ar = name_ar
            product.name_en = name_en
            product.description_ar = description_ar or None
            product.description_en = description_en or None
            product.price = price
            product.old_price = float(old_price) if old_price else None
            product.category_id = int(category_id)
            product.is_available = is_available
            product.is_featured = is_featured
            product.is_daily_offer = is_daily_offer
            product.order = int(order)
            product.calories = calories or None
            product.preparation_time = preparation_time or None
            product.updated_at = datetime.utcnow()

            db.session.commit()
            flash('تم حفظ التعديلات بنجاح', 'success')
            return redirect(url_for('admin.products'))
        except Exception as e:
            db.session.rollback()
            flash(f'حدث خطأ: {str(e)}', 'error')

    context.update({'product': product, 'categories': categories, 'page_title': f'تعديل: {product.name_ar}'})
    return render_template('admin/product_form.html', **context)


@admin_bp.route('/products/delete/<int:id>', methods=['POST'])
@login_required
def delete_product(id):
    product = Product.query.get_or_404(id)
    try:
        delete_image(product.image)
        db.session.delete(product)
        db.session.commit()
        flash('تم حذف المنتج', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'حدث خطأ: {str(e)}', 'error')
    return redirect(url_for('admin.products'))


@admin_bp.route('/products/toggle/<int:id>', methods=['POST'])
@login_required
def toggle_product(id):
    product = Product.query.get_or_404(id)
    product.is_available = not product.is_available
    db.session.commit()
    status = 'متاح' if product.is_available else 'غير متاح'
    return jsonify({'success': True, 'is_available': product.is_available, 'message': f'المنتج {status} الآن'})


@admin_bp.route('/products/toggle-featured/<int:id>', methods=['POST'])
@login_required
def toggle_featured(id):
    product = Product.query.get_or_404(id)
    product.is_featured = not product.is_featured
    db.session.commit()
    status = 'مميز' if product.is_featured else 'غير مميز'
    return jsonify({'success': True, 'is_featured': product.is_featured, 'message': f'المنتج {status} الآن'})


@admin_bp.route('/products/toggle-daily/<int:id>', methods=['POST'])
@login_required
def toggle_daily_offer(id):
    product = Product.query.get_or_404(id)
    product.is_daily_offer = not product.is_daily_offer
    db.session.commit()
    status = 'عرض يومي' if product.is_daily_offer else 'غير عرض يومي'
    return jsonify({'success': True, 'is_daily_offer': product.is_daily_offer, 'message': f'المنتج {status} الآن'})


@admin_bp.route('/products/reorder', methods=['POST'])
@login_required
def reorder_products():
    data = request.get_json()
    if not data or 'order' not in data:
        return jsonify({'success': False})
    try:
        for item in data['order']:
            prod = Product.query.get(item['id'])
            if prod:
                prod.order = item['order']
        db.session.commit()
        return jsonify({'success': True})
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'message': str(e)})


# ==============================================================
# Settings
# ==============================================================
@admin_bp.route('/settings', methods=['GET', 'POST'])
@login_required
def settings():
    context = admin_context()
    restaurant = RestaurantSettings.query.first()

    if not restaurant:
        restaurant = RestaurantSettings()
        db.session.add(restaurant)
        db.session.commit()

    if request.method == 'POST':
        tab = request.form.get('tab', 'general')

        try:
            if tab == 'general':
                restaurant.name_ar = request.form.get('name_ar', '').strip()
                restaurant.name_en = request.form.get('name_en', '').strip()
                restaurant.description_ar = request.form.get('description_ar', '').strip() or None
                restaurant.description_en = request.form.get('description_en', '').strip() or None
                restaurant.currency = request.form.get('currency', 'ج.م').strip()
                restaurant.currency_en = request.form.get('currency_en', 'EGP').strip()
                restaurant.default_language = request.form.get('default_language', 'ar')
                restaurant.is_open = request.form.get('is_open') == 'on'
                restaurant.show_prices = request.form.get('show_prices') == 'on'
                restaurant.show_whatsapp_button = request.form.get('show_whatsapp_button') == 'on'

                if 'logo' in request.files and request.files['logo'].filename:
                    new_logo = save_logo(request.files['logo'])
                    if new_logo:
                        delete_image(restaurant.logo)
                        restaurant.logo = new_logo

                if 'cover_image' in request.files and request.files['cover_image'].filename:
                    new_cover = save_cover(request.files['cover_image'])
                    if new_cover:
                        delete_image(restaurant.cover_image)
                        restaurant.cover_image = new_cover

            elif tab == 'contact':
                restaurant.phone = request.form.get('phone', '').strip() or None
                restaurant.whatsapp = request.form.get('whatsapp', '').strip() or None
                restaurant.email = request.form.get('email', '').strip() or None
                restaurant.address_ar = request.form.get('address_ar', '').strip() or None
                restaurant.address_en = request.form.get('address_en', '').strip() or None
                restaurant.google_maps_url = request.form.get('google_maps_url', '').strip() or None

            elif tab == 'social':
                restaurant.facebook_url = request.form.get('facebook_url', '').strip() or None
                restaurant.instagram_url = request.form.get('instagram_url', '').strip() or None
                restaurant.twitter_url = request.form.get('twitter_url', '').strip() or None
                restaurant.tiktok_url = request.form.get('tiktok_url', '').strip() or None
                restaurant.snapchat_url = request.form.get('snapchat_url', '').strip() or None

            elif tab == 'design':
                restaurant.primary_color = request.form.get('primary_color', '#D4A853')
                restaurant.secondary_color = request.form.get('secondary_color', '#1a1a2e')
                restaurant.accent_color = request.form.get('accent_color', '#e8b86d')
                restaurant.background_color = request.form.get('background_color', '#0f0f1a')
                restaurant.text_color = request.form.get('text_color', '#ffffff')

            restaurant.updated_at = datetime.utcnow()
            db.session.commit()
            flash('تم حفظ الإعدادات بنجاح', 'success')
        except Exception as e:
            db.session.rollback()
            flash(f'حدث خطأ: {str(e)}', 'error')

        return redirect(url_for('admin.settings', tab=tab))

    context.update({
        'restaurant': restaurant,
        'active_tab': request.args.get('tab', 'general'),
        'page_title': 'إعدادات المطعم',
    })
    return render_template('admin/settings.html', **context)


# ==============================================================
# QR Code
# ==============================================================
@admin_bp.route('/qrcode')
@login_required
def qrcode_page():
    context = admin_context()
    s = context['settings']
    menu_url = request.host_url.rstrip('/')

    qr_path = generate_qr_code(menu_url, s.name_en or 'restaurant')

    context.update({
        'menu_url': menu_url,
        'qr_path': qr_path,
        'page_title': 'QR Code المطعم',
    })
    return render_template('admin/qrcode.html', **context)


@admin_bp.route('/qrcode/download')
@login_required
def download_qrcode():
    s = get_settings()
    menu_url = request.host_url.rstrip('/')
    qr_path = generate_qr_code(menu_url, s.name_en or 'restaurant')

    if qr_path:
        upload_folder = current_app.config['UPLOAD_FOLDER']
        full_path = os.path.join(upload_folder, qr_path)
        if os.path.exists(full_path):
            return send_file(
                full_path,
                as_attachment=True,
                download_name='menu-qrcode.png',
                mimetype='image/png'
            )

    flash('حدث خطأ في تحميل QR Code', 'error')
    return redirect(url_for('admin.qrcode_page'))


# ==============================================================
# Change Password
# ==============================================================
@admin_bp.route('/change-password', methods=['GET', 'POST'])
@login_required
def change_password():
    context = admin_context()

    if request.method == 'POST':
        current_password = request.form.get('current_password', '')
        new_password = request.form.get('new_password', '')
        confirm_password = request.form.get('confirm_password', '')

        if not current_user.check_password(current_password):
            flash('كلمة المرور الحالية غير صحيحة', 'error')
        elif len(new_password) < 6:
            flash('كلمة المرور الجديدة يجب أن تكون 6 أحرف على الأقل', 'error')
        elif new_password != confirm_password:
            flash('كلمة المرور الجديدة غير متطابقة', 'error')
        else:
            current_user.set_password(new_password)
            db.session.commit()
            flash('تم تغيير كلمة المرور بنجاح', 'success')
            return redirect(url_for('admin.dashboard'))

    context['page_title'] = 'تغيير كلمة المرور'
    return render_template('admin/change_password.html', **context)