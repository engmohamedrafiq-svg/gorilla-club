import os
import uuid
import qrcode
import qrcode.image.svg
from PIL import Image
from flask import current_app
from werkzeug.utils import secure_filename


# ==============================================================
# Image Upload Functions
# ==============================================================

def allowed_file(filename):
    """التحقق من نوع الملف"""
    ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'webp'}
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


def save_image(file, folder='products', max_size=(800, 800)):
    """
    حفظ الصورة مع ضغطها وتحسينها
    Returns: filename or None
    """
    if not file or file.filename == '':
        return None

    if not allowed_file(file.filename):
        return None

    try:
        # إنشاء اسم فريد للملف
        ext = file.filename.rsplit('.', 1)[1].lower()
        unique_filename = f"{uuid.uuid4().hex}.{ext}"

        # إنشاء مجلد الحفظ
        upload_folder = current_app.config['UPLOAD_FOLDER']
        folder_path = os.path.join(upload_folder, folder)
        os.makedirs(folder_path, exist_ok=True)

        file_path = os.path.join(folder_path, unique_filename)

        # فتح الصورة وضغطها
        img = Image.open(file)

        # تحويل RGBA إلى RGB لو لازم
        if img.mode in ('RGBA', 'P'):
            img = img.convert('RGB')
            ext = 'jpg'
            unique_filename = f"{uuid.uuid4().hex}.jpg"
            file_path = os.path.join(folder_path, unique_filename)

        # تصغير الصورة لو كبيرة
        img.thumbnail(max_size, Image.Resampling.LANCZOS)

        # حفظ الصورة
        if ext in ['jpg', 'jpeg']:
            img.save(file_path, 'JPEG', quality=85, optimize=True)
        elif ext == 'png':
            img.save(file_path, 'PNG', optimize=True)
        elif ext == 'webp':
            img.save(file_path, 'WEBP', quality=85)
        else:
            img.save(file_path)

        return f"{folder}/{unique_filename}"

    except Exception as e:
        print(f"❌ Error saving image: {e}")
        return None


def delete_image(filename):
    """حذف صورة من السيرفر"""
    if not filename:
        return False

    try:
        upload_folder = current_app.config['UPLOAD_FOLDER']
        file_path = os.path.join(upload_folder, filename)

        if os.path.exists(file_path):
            os.remove(file_path)
            return True
    except Exception as e:
        print(f"❌ Error deleting image: {e}")

    return False


def save_logo(file):
    """حفظ لوجو المطعم"""
    return save_image(file, folder='logos', max_size=(400, 400))


def save_cover(file):
    """حفظ صورة الغلاف"""
    return save_image(file, folder='covers', max_size=(1200, 600))


def save_category_image(file):
    """حفظ صورة القسم"""
    return save_image(file, folder='categories', max_size=(600, 400))


# ==============================================================
# QR Code Generation
# ==============================================================

def generate_qr_code(url, restaurant_name='restaurant'):
    """
    توليد QR Code للمطعم
    Returns: filepath للصورة
    """
    try:
        # إعدادات QR Code
        qr = qrcode.QRCode(
            version=1,
            error_correction=qrcode.constants.ERROR_CORRECT_H,
            box_size=10,
            border=4,
        )

        qr.add_data(url)
        qr.make(fit=True)

        # إنشاء الصورة
        img = qr.make_image(
            fill_color="#1a1a2e",
            back_color="white"
        )

        # حفظ QR Code
        upload_folder = current_app.config['UPLOAD_FOLDER']
        qr_folder = os.path.join(upload_folder, 'qrcodes')
        os.makedirs(qr_folder, exist_ok=True)

        # اسم الملف
        safe_name = secure_filename(restaurant_name.lower().replace(' ', '_'))
        filename = f"qr_{safe_name}.png"
        file_path = os.path.join(qr_folder, filename)

        img.save(file_path)

        return f"qrcodes/{filename}"

    except Exception as e:
        print(f"❌ Error generating QR code: {e}")
        return None


def get_qr_code_path(restaurant_name='restaurant'):
    """الحصول على مسار QR Code الموجود"""
    try:
        upload_folder = current_app.config['UPLOAD_FOLDER']
        safe_name = secure_filename(restaurant_name.lower().replace(' ', '_'))
        filename = f"qr_{safe_name}.png"
        file_path = os.path.join(upload_folder, 'qrcodes', filename)

        if os.path.exists(file_path):
            return f"qrcodes/{filename}"
    except Exception as e:
        print(f"❌ Error getting QR code: {e}")

    return None


# ==============================================================
# Helper Functions
# ==============================================================

def format_price(price, currency='ج.م'):
    """تنسيق السعر"""
    if price is None:
        return f"0 {currency}"
    return f"{price:.2f} {currency}"


def get_image_url(filename, default='images/no-image.png'):
    """الحصول على رابط الصورة"""
    if filename:
        return f"/static/uploads/{filename}"
    return f"/static/{default}"


def truncate_text(text, length=100):
    """اختصار النص"""
    if not text:
        return ''
    if len(text) <= length:
        return text
    return text[:length] + '...'


def validate_color(color):
    """التحقق من صحة كود اللون"""
    if not color:
        return False
    if not color.startswith('#'):
        return False
    if len(color) not in [4, 7]:
        return False
    try:
        int(color[1:], 16)
        return True
    except ValueError:
        return False


def get_settings():
    """الحصول على إعدادات المطعم"""
    from .models import RestaurantSettings
    settings = RestaurantSettings.query.first()
    if not settings:
        settings = RestaurantSettings()
    return settings