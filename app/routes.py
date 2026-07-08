from flask import (
    Blueprint, render_template, request,
    jsonify, abort, current_app
)
from .models import db, Category, Product, RestaurantSettings
from .utils import get_settings, get_image_url

menu_bp = Blueprint('menu', __name__)


# ==============================================================
# Helper - تحميل الإعدادات مع كل request
# ==============================================================
def get_base_context():
    """بيانات مشتركة في كل الصفحات"""
    settings = get_settings()
    lang = request.args.get('lang', settings.default_language or 'ar')
    return {
        'settings': settings,
        'lang': lang,
        'get_image_url': get_image_url,
    }


# ==============================================================
# Main Menu Page - الصفحة الرئيسية للمنيو
# ==============================================================
@menu_bp.route('/')
def index():
    context = get_base_context()
    settings = context['settings']
    lang = context['lang']

    # تحميل الأقسام النشطة مرتبة
    categories = Category.query.filter_by(
        is_active=True
    ).order_by(Category.order.asc()).all()

    # تحميل المنتجات المميزة
    featured_products = Product.query.filter_by(
        is_featured=True,
        is_available=True
    ).order_by(Product.order.asc()).limit(6).all()

    # تحميل العروض اليومية
    daily_offers = Product.query.filter_by(
        is_daily_offer=True,
        is_available=True
    ).order_by(Product.order.asc()).limit(6).all()

    # تحميل كل المنتجات المتاحة
    all_products = Product.query.filter_by(
        is_available=True
    ).order_by(Product.order.asc()).all()

    context.update({
        'categories': categories,
        'featured_products': featured_products,
        'daily_offers': daily_offers,
        'all_products': all_products,
        'page_title': settings.name_ar if lang == 'ar' else settings.name_en,
    })

    return render_template('menu/index.html', **context)


# ==============================================================
# Category Page - صفحة القسم
# ==============================================================
@menu_bp.route('/category/<int:category_id>')
def category(category_id):
    context = get_base_context()
    lang = context['lang']

    cat = Category.query.filter_by(
        id=category_id,
        is_active=True
    ).first_or_404()

    products = Product.query.filter_by(
        category_id=category_id,
        is_available=True
    ).order_by(Product.order.asc()).all()

    categories = Category.query.filter_by(
        is_active=True
    ).order_by(Category.order.asc()).all()

    context.update({
        'current_category': cat,
        'products': products,
        'categories': categories,
        'page_title': cat.name_ar if lang == 'ar' else cat.name_en,
    })

    return render_template('menu/index.html', **context)


# ==============================================================
# Search - البحث
# ==============================================================
@menu_bp.route('/search')
def search():
    context = get_base_context()
    lang = context['lang']
    query = request.args.get('q', '').strip()

    products = []
    if query:
        products = Product.query.filter(
            Product.is_available == True,
            db.or_(
                Product.name_ar.ilike(f'%{query}%'),
                Product.name_en.ilike(f'%{query}%'),
                Product.description_ar.ilike(f'%{query}%'),
                Product.description_en.ilike(f'%{query}%'),
            )
        ).order_by(Product.order.asc()).all()

    categories = Category.query.filter_by(
        is_active=True
    ).order_by(Category.order.asc()).all()

    context.update({
        'products': products,
        'categories': categories,
        'search_query': query,
        'page_title': f'بحث: {query}' if lang == 'ar' else f'Search: {query}',
        'is_search': True,
    })

    return render_template('menu/index.html', **context)


# ==============================================================
# API - للبحث الفوري
# ==============================================================
@menu_bp.route('/api/search')
def api_search():
    query = request.args.get('q', '').strip()
    lang = request.args.get('lang', 'ar')

    if not query:
        return jsonify({'products': [], 'count': 0})

    products = Product.query.filter(
        Product.is_available == True,
        db.or_(
            Product.name_ar.ilike(f'%{query}%'),
            Product.name_en.ilike(f'%{query}%'),
            Product.description_ar.ilike(f'%{query}%'),
            Product.description_en.ilike(f'%{query}%'),
        )
    ).limit(20).all()

    results = []
    for p in products:
        results.append({
            'id': p.id,
            'name': p.name_ar if lang == 'ar' else p.name_en,
            'description': p.description_ar if lang == 'ar' else p.description_en,
            'price': p.price,
            'old_price': p.old_price,
            'image': get_image_url(p.image),
            'category_id': p.category_id,
            'is_featured': p.is_featured,
            'is_daily_offer': p.is_daily_offer,
            'has_discount': p.has_discount(),
            'discount_percentage': p.discount_percentage(),
        })

    return jsonify({
        'products': results,
        'count': len(results)
    })


# ==============================================================
# API - تحميل منتجات قسم معين
# ==============================================================
@menu_bp.route('/api/category/<int:category_id>/products')
def api_category_products(category_id):
    lang = request.args.get('lang', 'ar')

    products = Product.query.filter_by(
        category_id=category_id,
        is_available=True
    ).order_by(Product.order.asc()).all()

    results = []
    for p in products:
        results.append({
            'id': p.id,
            'name': p.name_ar if lang == 'ar' else p.name_en,
            'description': p.description_ar if lang == 'ar' else p.description_en,
            'price': p.price,
            'old_price': p.old_price,
            'image': get_image_url(p.image),
            'is_featured': p.is_featured,
            'is_daily_offer': p.is_daily_offer,
            'has_discount': p.has_discount(),
            'discount_percentage': p.discount_percentage(),
        })

    return jsonify({
        'products': results,
        'count': len(results)
    })


# ==============================================================
# API - كل المنتجات
# ==============================================================
@menu_bp.route('/api/products')
def api_all_products():
    lang = request.args.get('lang', 'ar')
    category_id = request.args.get('category_id', None)

    query = Product.query.filter_by(is_available=True)

    if category_id:
        query = query.filter_by(category_id=int(category_id))

    products = query.order_by(Product.order.asc()).all()

    results = []
    for p in products:
        results.append({
            'id': p.id,
            'name': p.name_ar if lang == 'ar' else p.name_en,
            'description': p.description_ar if lang == 'ar' else p.description_en,
            'price': p.price,
            'old_price': p.old_price,
            'image': get_image_url(p.image),
            'category_id': p.category_id,
            'is_featured': p.is_featured,
            'is_daily_offer': p.is_daily_offer,
            'has_discount': p.has_discount(),
            'discount_percentage': p.discount_percentage(),
        })

    return jsonify({
        'products': results,
        'count': len(results)
    })


# ==============================================================
# Error Handlers
# ==============================================================
@menu_bp.app_errorhandler(404)
def not_found(e):
    context = get_base_context()
    return render_template('menu/404.html', **context), 404


@menu_bp.app_errorhandler(500)
def server_error(e):
    context = get_base_context()
    return render_template('menu/404.html', **context), 500