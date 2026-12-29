from kapp.models import TypeUserEnum
from math import ceil
from kapp import app, dao,login, utils
from flask import render_template, request, redirect, flash, url_for, session, abort
from flask_login import login_user, logout_user, login_required, current_user
from datetime import datetime, date, time


@app.route("/login")
def login_view():
    return render_template("account/login.html")

@app.route("/login", methods=["post"])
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
        return redirect("/")

    flash("Email hoặc mật khẩu không đúng!", "danger")
    return redirect("/login")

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
        utils.remove_otp()
        flash("Đăng ký thành công! Vui lòng đăng nhập!", "success")
        return redirect("/login")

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

    utils.remove_otp()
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

def pagination_url(page):
    params = request.args.to_dict()

    params['page'] = page

    return url_for(request.endpoint, **params)


@app.context_processor
def common_responses():
    return {
        'policy': dao.get_policy()
    }


@app.route('/')
def customer_home_view():
    return render_template('customer/customer_home.html', featured_rooms=dao.get_featured_room(6))


@app.route("/booking")
def customer_booking_view():
    page = int(request.args.get('page', 1))
    booking_date = request.args.get('booking_date')
    start_time = request.args.get('start_time')
    end_time = request.args.get('end_time')
    if booking_date and start_time and end_time:
        room_list = dao.load_room(
            booking_date=date.fromisoformat(booking_date), start_time=time.fromisoformat(start_time),
            end_time=time.fromisoformat(end_time), page=page)
    else:
        room_list = dao.load_room(page=page)

    return render_template("customer/customer_booking.html",
                           pagination_url=pagination_url,
                           room_list=room_list,
                           today=date.today(),
                           page=page, pages=ceil(dao.count_room() / app.config['PAGE_SIZE']))


@app.route("/booking/room/<room_id>")
def customer_room_view(room_id):
    return render_template("customer/customer_room.html",
                           room=dao.get_room_by_id(int(room_id)),
                           today=date.today())


@app.route('/api/booking/room/get_idle_time', methods=['post'])
def update_booking_date():
    booking_date = date.fromisoformat(request.json.get('booking_date')).strftime('%d/%m/%Y')
    idle_time = dao.get_idle_time(int(request.json.get('room_id')), date.fromisoformat(request.json.get('booking_date')))
    if idle_time:
        idle_time_str = ", ".join(
            f"{i['start_time'].strftime('%H:%M')} - {i['end_time'].strftime('%H:%M')}" for i in idle_time)
    else:
        idle_time_str = "..."
    return {
        'booking_date': booking_date,
        'idle_time': idle_time_str
    }


@app.route('/api/booking/room/process_booking', methods=['post'])
@login_required
def process_booking():
    res, order_id = dao.process_booking(room_id=request.json.get('room_id'),
                                              booking_date=request.json.get('booking_date'),
                                              start_time=request.json.get('start_time'),
                                              end_time=request.json.get('end_time'),
                                              number_of_people=request.json.get('number_of_people'))
    return {
        'result_process': res,
        'order_id': order_id
    }

@app.route('/api/booking/room/send_booking_notification/<int:order_id>')
def send_booking_notification(order_id):
    order = dao.get_order_by_id(order_id)
    email = current_user.email
    subject = 'Đăng ký phòng hát thành công'
    html = (f"<h4 class='mb-0'>Kính gửi Quý khách,</h4>"
            f"<p class='mb-0'>Trước tiên, Karaoke 498 xin chân thành cảm ơn Quý khách đã quan tâm và lựa chọn tìm hiểu dịch vụ đặt phòng Karaoke của chúng tôi.</p>"
            f"<p class='mb-0'>Chúng tôi rất vui khi có cơ hội được phục vụ và mang đến cho Quý khách những giây phút giải trí, thư giãn tuyệt vời bên gia đình, bạn bè và người thân.</p>"
            f"<p class='mb-4'>Nếu Quý khách cần thêm thông tin về phòng hát, giá dịch vụ hoặc muốn được hỗ trợ trong quá trình đặt phòng, đội ngũ nhân viên của chúng tôi luôn sẵn sàng tư vấn và hỗ trợ.</p>"
            f"<h4 class='mb-0'>Thông tin đặt phòng:</h4>"
            f"<p class='mb-0'>Tên phòng: {order.room.room_code}</p>"
            f"<p class='mb-0'>Giá thuê: {"{:,.0f}".format(order.price_per_hour)}đ / giờ</p>"
            f"<p class='mb-0'>Khung giờ thuê: {order.start_time.strftime('%H:%M')} - {order.end_time.strftime('%H:%M')} ({order.start_time.strftime('%d/%m/%Y')})</p>"
            f"<p class='mb-0'>Số lượng khách: {order.number_of_people}</p>"
            f"<p class='mb-4'>Tổng giá thuê: {"{:,.0f}".format(order.price_per_hour * (order.end_time.hour - order.start_time.hour))}đ</p>"
            f"<p class='mb-0'>Một lần nữa, xin chân thành cảm ơn sự quan tâm và tin tưởng của Quý khách. Hy vọng sẽ sớm được đón tiếp Quý khách tại quán!</p>"
            f"<p class='mb-0'>Trân trọng,</p>"
            f"<p class='mb-4'>Karaoke 498</p>"
            f"<p class='mb-0'>Hotline: 0958 473 859</p>"
            f"<p class='mb-0'>Địa chỉ: 94 Đường 15, Phường Bình Trưng, Thành phố Hồ Chí Minh</p>")
    utils.send_email(to_email=email, subject=subject, html_body=html)

    return {}

@app.route('/services')
def customer_services_view():
    if current_user.is_authenticated:
        return render_template('customer/customer_services.html', orders=dao.get_order_in_service())
    return render_template('account/login.html')


@app.route('/services/order/<order_id>')
@login_required
def customer_order_services_view(order_id):
    order = dao.get_order_by_id(int(order_id))
    if order.user_id != current_user.id:
        abort(403)
    if dao.check_order_in_service(order_id):
        return render_template('customer/customer_order_services.html', types_of_service=dao.get_types_of_service(),
                               order=dao.get_order_by_id(order_id))
    return render_template('customer/customer_services.html', orders=dao.get_order_in_service())


@app.route('/api/services/order/load_service/<type_service_id>', methods=['get'])
@login_required
def load_service(type_service_id):
    res = dao.get_services_by_type(type_service_id)

    services = [
        {
            'id': s.id,
            'unit_service_id': s.unit_service_id,
            'type_service_id': s.type_service_id,
            'name_service': s.name_service,
            'price': s.price,
            'room_image': s.image,
            'service_code': s.service_code,
            'is_active': s.is_active
        }
        for s in res
    ]

    return {
        'services': services
    }


@app.route('/services/order/<order_id>/cart')
@login_required
def customer_order_service_cart_view(order_id):
    order = dao.get_order_by_id(int(order_id))
    if order.user_id != current_user.id:
        abort(403)
    if dao.check_order_in_service(order_id):
        return render_template('customer/customer_order_services_cart.html',
                               types_of_service=dao.get_types_of_service(),
                               carts=utils.count_cart(cart=session.get('cart'), order_id=order_id), order_id=order_id)
    return render_template('customer/customer_services.html', orders=dao.get_order_in_service(), date=date, time=time)


@app.route('/api/services/order/add_service_to_cart', methods=['post'])
@login_required
def add_service_to_cart():
    service_id = int(request.json.get('service_id'))
    order_id = int(request.json.get('order_id'))
    quantity = int(request.json.get('quantity'))

    cart = session.get('cart')
    service = dao.get_service_by_id(service_id)
    if not cart:
        cart = {}
    key = f"{order_id}_{service_id}"
    if key in cart:
        cart[key]['quantity'] += quantity
    else:
        cart[key] = {
            'id': key,
            'service_name': service.name_service,
            'unit_price': service.price,
            'quantity': quantity
        }

    session['cart'] = cart

    return {'status': 200}


@app.route('/api/services/order/<order_service_id>', methods=['delete'])
@login_required
def delete_service_from_cart(order_service_id):
    cart = session.get('cart')
    order_id = order_service_id.split('_')[0]

    if cart and order_service_id in cart:
        del cart[order_service_id]
        session['cart'] = cart

    return utils.count_cart(cart=cart, order_id=order_id)


@app.route('/api/services/order/<order_service_id>', methods=['put'])
@login_required
def update_service_quantity(order_service_id):
    cart = session.get('cart')
    quantity = int(request.json.get('quantity'))
    order_id = order_service_id.split('_')[0]

    if cart and order_service_id in cart:
        cart[order_service_id]['quantity'] = quantity
        session['cart'] = cart

    return utils.count_cart(cart=cart, order_id=order_id)


@app.route('/api/services/order/confirm', methods=['post'])
@login_required
def confirm_order_services():
    cart = session.get('cart')
    order_id = request.json.get('order_id')
    order = dao.get_order_by_id(int(order_id))
    if order.user_id != current_user.id:
        abort(403)
    try:
        for key, c in list(cart.items()):
            if c['id'].split('_')[0] == order_id:
                dao.add_service_to_bill(service_id=int(c['id'].split('_')[1]),
                                        order_id=int(order_id),
                                        quantity=c['quantity'],
                                        unit_price=c['unit_price'])
                del cart[key]
    except Exception as ex:
        return {'status': 500, 'err_msg': str(ex)}
    else:
        session['cart'] = cart
        return {'status': 200}

@app.route("/cashier")
def cashier_view():

    if not current_user.is_authenticated or current_user.user_role != TypeUserEnum.CASHIER:
        return redirect("/")

    order_date = request.args.get("date", type=date.fromisoformat)
    start_hour = request.args.get("start_time", type=int)
    end_hour = request.args.get("end_time", type=int)

    orders = dao.load_unpaid_orders(order_date, start_hour, end_hour)
    return render_template("cashier/cashier.html", orders=orders, now=datetime.now())

if __name__ == '__main__':
    with app.app_context():
        from kapp.admin import admin
        app.run(debug=True)