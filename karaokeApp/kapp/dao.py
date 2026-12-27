import hashlib
from datetime import datetime, timedelta, date
from math import ceil
from kapp import app, db
from kapp.models import Room, RoomOrder, Policy, Bill, User, TypeUserEnum
from sqlalchemy import text, func, desc

# user
def get_user_by_id(user_id):
    return db.session.get(User, int(user_id))

def authenticate(email, password):
    password = str(hashlib.md5(password.encode('utf-8')).hexdigest())

    return User.query.filter(User.email == email.strip(), User.password == password).first()

def check_existing_email(email):
    return User.query.filter(User.email == email.strip()).first()

def add_user(full_name, email, password):
    password = str(hashlib.md5(password.encode('utf-8')).hexdigest())

    u = User(full_name=full_name.strip(), email=email.strip(), password=password)

    db.session.add(u)
    db.session.commit()

# customer
def load_room(booking_date=None, check_in=None, check_out=None, page=1):
    q = Room.query
    page_size = app.config['PAGE_SIZE']
    start = (page - 1) * page_size
    q = q.slice(start, start + page_size)

    return q.all()

def count_room():
    return Room.query.count()

def get_room_by_id(id):
    return Room.query.get(int(id))


# cashier


#manager
def check_room_time_conflict(room_id, start_time, end_time, exclude_order_id=None):
    query = RoomOrder.query.filter(
        room_id == RoomOrder.room_id,
        RoomOrder.start_time < end_time,
        RoomOrder.end_time > start_time,
    )

    if exclude_order_id is not None:
        query = query.filter(RoomOrder.id != exclude_order_id)

    return query.first()

def get_policy():
    return Policy.query.first()

def get_report_by_room(from_date, to_date):
    start = datetime.combine(from_date, datetime.min.time())
    end = datetime.combine(to_date + timedelta(days=1), datetime.min.time())

    total_hours = func.coalesce(
        func.sum(func.timestampdiff(text("MINUTE"), RoomOrder.start_time, RoomOrder.end_time) / 60.0), 0
    )
    hour_revenue = func.coalesce(
        func.sum(Bill.hour_amount), 0
    )
    service_revenue = func.coalesce(
        func.sum(Bill.service_amount), 0
    )
    discount_total = func.coalesce(
        func.sum(Bill.discount_amount), 0
    )
    vat_total = func.coalesce(
        func.sum(Bill.vat_amount), 0
    )

    total_revenue = func.coalesce(
        func.sum(Bill.hour_amount + Bill.service_amount + Bill.vat_amount - Bill.discount_amount), 0
    )

    query = (
        db.session.query(
            Room.room_code.label("room_code"),
            total_hours.label("total_hours"),
            hour_revenue.label("hour_revenue"),
            service_revenue.label("service_revenue"),
            discount_total.label("discount_total"),
            vat_total.label("vat_total"),
            total_revenue.label("total_revenue"),
        ).join(
            RoomOrder, Room.id == RoomOrder.room_id
        ).join(
            Bill, Bill.room_order_id == RoomOrder.id
        ).filter(
            Bill.paid_at >= start, Bill.paid_at < end
        ).group_by(
            Room.id, Room.room_code
        ).order_by(desc(total_revenue))
    )
    return query.all()

def get_revenue_month(year):

    total = func.coalesce(
        func.sum(Bill.hour_amount + Bill.service_amount + Bill.vat_amount - Bill.discount_amount), 0
    )
    return (db.session.query(
        func.extract("month", Bill.paid_at).label("month"),
        total.label("revenue")
    ).filter(
        func.extract("year", Bill.paid_at) == year
    ).group_by(func.extract("month", Bill.paid_at))).order_by(
        func.extract("month", Bill.paid_at)
    ).all()

def count_customer():
    return User.query.filter(User.user_role == TypeUserEnum.CUSTOMER).count()

if __name__ == '__main__':
    with app.app_context():
        print(count_customer())
