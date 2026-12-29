import smtplib
import secrets
import re
import hmac
import hashlib
from flask import session
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.utils import formataddr
from kapp import app
from datetime import datetime, timedelta

#email
def send_email(to_email, subject, html_body):
    msg = MIMEMultipart()
    msg["From"] = formataddr(("HỆ THỐNG ĐẶT PHÒNG KARAOKE", app.config["MAIL_SENDER"]))
    msg["To"] = to_email
    msg["Subject"] = subject
    msg.attach(MIMEText(html_body, "html", "utf-8"))

    try:
        with smtplib.SMTP("smtp.gmail.com", 587) as server:
            server.starttls()
            server.login(app.config["MAIL_SENDER"], app.config["MAIL_PASSWORD"])
            server.send_message(msg)
        print(f"Đã gửi mã xác thưc ")
        return True
    except Exception as e:
        print("Lỗi gửi email:", e)
        return False

def _hash_code(email, code):
    key = app.secret_key.encode("utf-8")
    message = f"{email}:{code}".encode("utf-8")
    return hmac.new(key, message, hashlib.sha256).hexdigest()

def create_otp(email):
    code = str(secrets.randbelow(900000) + 100000)
    session["otp"] = {
        "email": email,
        "hash": _hash_code(email, code),
        "expire_at": (datetime.now() + timedelta(minutes=5)).timestamp()
    }
    return code

def verify_otp(email, code):
    info = session.get("otp")

    if not info or info["email"] != email:
        return False
    if datetime.now().timestamp() > info["expire_at"]:
        session.pop("otp", None)
        return False

    return hmac.compare_digest(info["hash"], _hash_code(email, code.strip()))

def remove_otp(email):
    session.pop("otp", None)

# kiểm tra dữ liệu

def is_name_valid(value):
    name = (value or "").strip()
    return 6 <= len(name) <= 50 and all(ch.isalpha() or ch == ' ' for ch in name) and not re.search(' {2,}', name)

def is_password_valid(value):
    password = value or ""
    return (len(password) >= 8
            and any(ch.islower() for ch in password)
            and any(ch.isupper() for ch in password)
            and any(not ch.isalnum() and not ch.isspace() for ch in password))

# customer
def count_cart(cart, order_id):
    total_amount, total_quantity = 0, 0

    if cart:
        for c in cart.values():
            if c['id'].split('_')[0] == order_id:
                total_quantity += c['quantity']
                total_amount += c['quantity'] * c['unit_price']

    return {
        'total_amount': total_amount,
        'total_quantity': total_quantity
    }

# cashier


#manager