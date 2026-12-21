from datetime import date, time
from math import ceil
from kapp import app, dao
from flask import render_template, request


# customer
@app.route("/booking")
def customer_booking_view():
    page = int(request.args.get('page', 1))
    room_list = dao.load_room(page=page)

    return render_template("customer/customer_booking.html", room_list=room_list, page=page, pages=ceil(dao.count_room() / app.config['PAGE_SIZE']))

@app.route("/booking/room")
def customer_room_view():
    room = dao.get_room_by_id(request.args.get('id'))
    return render_template("customer/customer_room.html", room=room, policy=dao.get_policy(), date=date, time=time)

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


# cashier


#manager



if __name__ == '__main__':
    with app.app_context():
        from admin import admin
        app.run(debug=True)