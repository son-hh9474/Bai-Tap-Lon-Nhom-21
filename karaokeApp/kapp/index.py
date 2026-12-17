from kapp import app, dao
from flask import render_template

# customer
@app.route("/")
def customer_view():
    return render_template("customer/customer_booking.html", room_list=dao.load_room())
# cashier


#manager



if __name__ == '__main__':
    with app.app_context():
        from admin import admin
        app.run(debug=True)