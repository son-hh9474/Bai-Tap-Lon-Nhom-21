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
    return render_template("customer/customer_room.html", room=room)
# cashier


#manager



if __name__ == '__main__':
    with app.app_context():
        from kapp.admin import admin
        app.run(debug=True)