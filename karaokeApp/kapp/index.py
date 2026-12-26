from datetime import date, time, datetime
from math import ceil

from kapp import app, dao
from flask import render_template, request, url_for

def pagination_url(page):
    params = request.args.to_dict()

    params['page'] = page

    return url_for(request.endpoint, **params)

# customer
@app.route("/booking")
def customer_booking_view():
    page = int(request.args.get('page', 1))
    booking_date = request.args.get('booking_date')
    start_time = request.args.get('start_time')
    end_time = request.args.get('end_time')
    if booking_date and start_time and end_time:
        room_list = dao.load_room(
            booking_date=date.fromisoformat(booking_date), start_time=time.fromisoformat(start_time), end_time=time.fromisoformat(end_time), page=page)
    else:
        room_list = dao.load_room(page=page)

    return render_template("customer/customer_booking.html",
                           pagination_url=pagination_url,
                           room_list=room_list, policy=dao.get_policy(),
                           time=time, date=date, datetime=datetime,
                           page=page, pages=ceil(dao.count_room() / app.config['PAGE_SIZE']))

@app.route("/booking/room")
def customer_room_view():
    return render_template("customer/customer_room.html",
                           room=dao.get_room_by_id(request.args.get('id')),
                           policy=dao.get_policy(),
                           date=date, time=time)

@app.route('/api/booking/room/get_idle_time', methods=['post'])
def update_booking_date():
    booking_date = date.fromisoformat(request.json.get('booking_date')).strftime('%d/%m/%Y')
    idle_time = dao.get_idle_time(request.json.get('room_id'), date.fromisoformat(request.json.get('booking_date')))
    if idle_time:
        idle_time_str = ", ".join(f"{i['start_time'].strftime('%H:%M')} - {i['end_time'].strftime('%H:%M')}" for i in idle_time)
    else:
        idle_time_str = "..."
    return {
        'booking_date': booking_date,
        'idle_time': idle_time_str
    }

@app.route('/api/booking/room/process_booking', methods=['post'])
def process_booking():
    return {
        'result_process': dao.process_booking(room_id=request.json.get('room_id'),
                        user_id=request.json.get('user_id'),
                        booking_date=request.json.get('booking_date'),
                        start_time=request.json.get('start_time'),
                        end_time=request.json.get('end_time'),
                        number_of_people=request.json.get('number_of_people'))
    }

@app.route('/api/booking/room/calculate_total_cost', methods=['post'])
def calculate_total_cost():
    start_time_hour = time.fromisoformat(request.json.get('start_time')).hour
    end_time_hour = time.fromisoformat(request.json.get('end_time')).hour
    return {

        'result_process': "{:,.0f}".format(dao.calculate_total_cost(start_time_hour=start_time_hour,
                                                                    end_time_hour=end_time_hour,
                                                                    room_id=int(request.json.get('room_id'))))
    }


@app.route('/services')
def customer_services_view():
    return render_template('customer/customer_services.html', orders=dao.get_order_in_service(1), date=date, time=time)

@app.route('/services/order')
def customer_order_services_view():
    order_id = request.args.get('id')
    if not order_id:
        return render_template('customer/customer_services.html', orders=dao.get_order_in_service(1), date=date, time=time)
    if dao.check_order_in_service(int(order_id)):
        return render_template('customer/customer_order_services.html', types_of_service=dao.get_types_of_service(), order=dao.get_order_by_id(int(order_id)))
    return render_template('customer/customer_services.html', orders=dao.get_order_in_service(1), date=date, time=time)

@app.route('/api/services/order', methods=['post'])
def load_service():
    type_service_id = int(request.json.get('type_service_id'))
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

@app.route('/api/services/order/process_order_service', methods=['post'])
def process_order_service():
    service_id = int(request.json.get('service_id'))
    order_id = int(request.json.get('order_id'))
    quantity = int(request.json.get('quantity'))
    try:
        dao.process_order_service(service_id, order_id, quantity)
    except Exception as ex:
        return {'status': 500, 'err_msg': str(ex)}
    else:
        return {'status': 200}

@app.route('/services/order/list')
def customer_order_service_list_view():
    order_id = request.args.get('id')
    if not order_id:
        return render_template('customer/customer_services.html', orders=dao.get_order_in_service(1), date=date, time=time)
    if dao.check_order_in_service(int(order_id)):
        ordered_service_list = dao.get_service_list_of_order(int(order_id))
        total_amount = 0
        for os in ordered_service_list:
            total_amount += os.unit_price * os.quantity
        return render_template('customer/customer_order_services_list.html', types_of_service=dao.get_types_of_service(), list=ordered_service_list, total_amount=total_amount, order_id=order_id)
    return render_template('customer/customer_services.html', orders=dao.get_order_in_service(1), date=date, time=time)

# cashier


#manager



if __name__ == '__main__':
    with app.app_context():
        from admin import admin
        app.run(debug=True)