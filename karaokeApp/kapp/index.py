from kapp.models import TypeUserEnum
from math import ceil
from kapp import app, dao,login, utils
from flask import render_template, request, redirect, flash
from flask_login import login_user, logout_user, current_user
from datetime import datetime, date
# user

@app.route("/")
def login_view():
    return render_template("account/login.html")

@app.route("/", methods=["post"])
def login_process():
    email = request.form.get("email")
    password = request.form.get("password")

    u = dao.authenticate(email=email, password=password)
    if u:
        login_user(user=u)

        if u.user_role == TypeUserEnum.MANAGER:
            return redirect("/admin")
        if u.user_role == TypeUserEnum.CASHIER:
            return redirect("/cashier")
        return redirect("/booking")

    flash("Email hoặc mật khẩu không đúng!", "danger")
    return redirect("/")

@app.route("/register")
def register_view():
    return render_template("account/register.html")

@app.route("/register", methods=["post"])
def register_process():
    full_name = request.form.get("full_name")
    password = request.form.get("password")
    confirm = request.form.get("confirm")
    email = request.form.get("email")
    code = request.form.get("code")

    if not utils.is_name_valid(full_name):
        flash("Họ tên chỉ gồm chữ cái và dấu cách, dài từ 6 đến 50 ký tự!", "danger")
    elif not utils.is_password_valid(password):
        flash("Mật khẩu phải có ít nhất 8 ký tự, gồm 1 chữ thường, 1 chữ hoa và 1 ký tự đặc biệt!", "danger")
    elif password != confirm:
        flash("Mật khẩu không khớp !", "danger")
    elif dao.check_existing_email(email=email):
        flash(f"Email {email} đã được đăng ký!", "danger")
    elif not utils.verify_otp(email, code or ""):
        flash("Sai mã xác thực hoặc mã đã hết hạn!", "danger")
    else:
        dao.add_user(full_name=full_name, email=email, password=password)
        utils.remove_otp(email)
        flash("Đăng ký thành công! Vui lòng đăng nhập!", "success")
        return redirect("/")

    return redirect("/register")


@app.route("/api/send-code", methods=["post"])
def send_code():
    email = (request.json.get("email") or "").strip()

    if not email:
        return {"status": 400, "msg": "Vui lòng điền thông tin email!"}

    if dao.check_existing_email(email=email):
        return {"status": 400, "msg": f"Email {email} đã được đăng ký!"}

    code = utils.create_otp(email)
    html = (f"<h3>Xác thực đăng ký</h3>"
            f"<p>Mã xác thực của bạn là <b style='font-size:24px'>{code}</b></p>"
            f"<p>Mã có hiệu lực trong 5 phút.</p>")

    if utils.send_email(email, "Mã xác thực đăng ký", html):
        return {"status": 200, "msg": "Đã gửi mã xác thực tới email của bạn. Vui lòng kiểm tra hộp thư! (Thư rác)"}

    return {"status": 500, "msg": "Không gửi được email, vui lòng kiểm tra lại địa chỉ email!"}

@app.route("/api/register", methods=["post"])
def register_api():
    info = request.json
    full_name = info.get("full_name") or ""
    email = (info.get("email") or "").strip()
    password = info.get("password") or ""
    confirm = info.get("confirm") or ""
    code = (info.get("code") or "").strip()

    if not email:
        return {"status": 400, "msg": "Vui lòng điền thông tin email!"}

    if not utils.is_name_valid(full_name):
        return {"status": 400, "msg": "Họ tên chỉ gồm chữ cái và dấu cách, dài từ 6 đến 50 ký tự!"}

    if not utils.is_password_valid(password):
        return {"status": 400,
                "msg": "Mật khẩu phải có ít nhất 8 ký tự, gồm 1 chữ thường, 1 chữ hoa và 1 ký tự đặc biệt!"}

    if password != confirm:
        return {"status": 400, "msg": "Mật khẩu không khớp!"}

    if dao.check_existing_email(email=email):
        return {"status": 400, "msg": f"Email {email} đã được đăng ký!"}

    if not utils.verify_otp(email, code):
        return {"status": 400, "msg": "Sai mã xác thực hoặc mã đã hết hạn!", "field": "code"}

    try:
        dao.add_user(full_name=full_name, email=email, password=password)
    except Exception as ex:
        return {"status": 500, "msg": f"Đăng ký thất bại, lý do: {str(ex)}"}

    utils.remove_otp(email)
    flash("Đăng ký thành công! Vui lòng đăng nhập!", "success")
    return {"status": 200, "msg": "Đăng ký thành công!"}

@app.route("/logout")
def logout_process():
    logout_user()
    return redirect("/")

@login.user_loader
def get_user(user_id):
    return dao.get_user_by_id(user_id)

@app.route("/cashier/bill/<int:order_id>")
def cashier_bill_view(order_id):

    if not current_user.is_authenticated or current_user.user_role != TypeUserEnum.CASHIER:
        return redirect("/")

    order = dao.get_room_order_by_id(order_id)

    if not order:
        flash("Không tìm thấy phòng!", "danger")
        return redirect("/cashier")

    bill_data = dao.calc_bill(order)

    return render_template(
        "cashier/bill.html",
        order=order,
        bill_data=bill_data,
        now = datetime.now()
    )

@app.route("/cashier/pay/<int:order_id>", methods=["POST"])
def cashier_pay_process(order_id):

    if not current_user.is_authenticated or current_user.user_role != TypeUserEnum.CASHIER:
        return redirect("/")

    order = dao.get_room_order_by_id(order_id)

    if not order:
        flash("Không tìm thấy đơn đặt phòng!", "danger")
        return redirect("/cashier")

    result = dao.create_bill(
        order=order
    )

    if result:
        flash("Xác nhận thanh toán thành công!", "success")
    else:
        flash("Đơn đặt phòng này đã được thanh toán!", "warning")

    return redirect("/cashier")

# customer
@app.route("/booking")
def customer_booking_view():
    page = int(request.args.get('page', 1))
    room_list = dao.load_room(page=page)

    return render_template("customer/customer_booking.html", room_list=room_list, page=page, pages=ceil(dao.count_room() / app.config['PAGE_SIZE']))

@app.route("/booking/room")
def customer_room_view():
    room = dao.get_room_by_id(request.args.get('id'))
    return render_template("customer/customer_room.html", room=room)
# cashier
@app.route("/cashier")
def cashier_view():
    order_date = request.args.get("date", type=date.fromisoformat)
    start_hour = request.args.get("start_time", type=int)
    end_hour = request.args.get("end_time", type=int)

    orders = dao.load_unpaid_orders(order_date, start_hour, end_hour)
    return render_template("cashier/cashier.html", orders=orders, now=datetime.now())

#manager



if __name__ == '__main__':
    with app.app_context():
        from kapp.admin import admin
        app.run(debug=True)