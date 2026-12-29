import hashlib
from datetime import datetime, timedelta, date
from math import ceil

from flask_login import current_user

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
def load_unpaid_orders(order_date=None, start_hour=None, end_hour=None):
    if not order_date:
        order_date = date.today()

    day_start = datetime.combine(order_date, datetime.min.time())

    if start_hour is None:
        window_start = day_start
    else:
        window_start = day_start + timedelta(hours=start_hour)

    if end_hour is None:
        window_end = day_start + timedelta(hours=23, minutes=59, seconds=59)
    else:
        window_end = day_start + timedelta(hours=end_hour)

    return (RoomOrder.query
            .outerjoin(Bill, Bill.room_order_id == RoomOrder.id)
            .filter(Bill.id.is_(None),
                    RoomOrder.start_time >= window_start,
                    RoomOrder.end_time <= window_end)
            .order_by(RoomOrder.start_time)
            .all())

def get_room_order_by_id(order_id):
    return RoomOrder.query.get(int(order_id))

def calc_bill(order):
    hours = (order.end_time - order.start_time).total_seconds() / 3600
    hour_amount = hours * order.price_per_hour

    policy = get_policy()
    service_amount = sum(item.quantity * item.unit_price for item in order.order_services)

    monthly_bills = count_monthly_paid_bills(
        order.user_id,
        order.start_time
    )

    discount_percent = policy.discount_percent if monthly_bills + 1 >= policy.number_orders_for_discount else 0

    vat_percent = policy.vat_percent if policy else 0

    discount_amount = (hour_amount + service_amount) * discount_percent / 100
    vat_amount = (hour_amount + service_amount - discount_amount) * vat_percent / 100
    total_amount = hour_amount + service_amount - discount_amount + vat_amount

    return {
        "hour_amount": hour_amount,
        "service_amount": service_amount,
        "discount_percent": discount_percent,
        "discount_amount": discount_amount,
        "vat_percent": vat_percent,
        "vat_amount": vat_amount,
        "total_amount": total_amount,
    }

def create_bill(order):
    existing_bill = Bill.query.filter_by(
        room_order_id=order.id
    ).first()

    if existing_bill:
        return False

    bill_data = calc_bill(order)

    bill = Bill(
        paid_at=datetime.now(),
        hour_amount=bill_data["hour_amount"],
        service_amount=bill_data["service_amount"],
        discount_amount=bill_data["discount_amount"],
        vat_amount=bill_data["vat_amount"],
        discount_percent=bill_data["discount_percent"],
        vat_percent=bill_data["vat_percent"],
        room_order_id=order.id,
        cashier_id=current_user.id
    )

    db.session.add(bill)
    db.session.commit()

    return True

def count_monthly_paid_bills(user_id, order_time):
    return (Bill.query
            .join(RoomOrder, Bill.room_order_id == RoomOrder.id)
            .filter(
                RoomOrder.user_id == user_id,
                func.month(Bill.paid_at) == order_time.month,
                func.year(Bill.paid_at) == order_time.year
            )
            .count())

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
