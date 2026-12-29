import hashlib
from datetime import datetime, timedelta, date, time

from flask_login import current_user

from kapp import app, db
from kapp.models import Room, RoomOrder, Policy, Bill, User, TypeUserEnum, Service, TypeService, OrderServices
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
def check_time_slot_input(booking_date, start_time, end_time):
    if start_time >= end_time:
        return False
    policy = get_policy()
    if start_time < policy.time_open or end_time > policy.time_close:
        return False
    if booking_date < datetime.now().date():
        return False
    if booking_date == datetime.now().date() and datetime.now().time() > start_time:
        return False
    return True


def load_room(booking_date=None, start_time=None, end_time=None, page=1):
    q = Room.query
    page_size = app.config['PAGE_SIZE']
    start = (page - 1) * page_size

    if booking_date and start_time and end_time:
        if not check_time_slot_input(booking_date, start_time, end_time):
            return False
        busy_room_ids = (
            db.session
            .query(Room.id)
            .join(RoomOrder, RoomOrder.room_id == Room.id)
            .filter(func.date(RoomOrder.start_time) == booking_date,
                    func.time(RoomOrder.start_time) < end_time,
                    func.time(RoomOrder.end_time) > start_time)
            .group_by(Room.id)
            .scalar_subquery()
        )
        q = q.filter(Room.id.not_in(busy_room_ids))
    q = q.slice(start, start + page_size)
    return q.all()


def get_featured_room(limit=6):
    return (
        db.session
        .query(Room)
        .join(RoomOrder, Room.id == RoomOrder.room_id, isouter=True)
        .group_by(Room.id)
        .order_by(func.count(RoomOrder.room_id).desc(), Room.id)
        .limit(limit)
        .all()
    )


def count_room():
    return Room.query.count()


def get_room_by_id(id):
    return Room.query.get(int(id))


def get_order_by_user_id(id):
    return RoomOrder.query.filter(RoomOrder.user_id == id).order_by(RoomOrder.create_order_time.desc()).all()


def get_order_in_service():
    return RoomOrder.query.filter(RoomOrder.user_id == current_user.id,
                                  RoomOrder.start_time <= datetime.now(),
                                  datetime.now() <= RoomOrder.end_time).all()


def check_order_in_service(order_id):
    return RoomOrder.query.filter(RoomOrder.id == order_id, datetime.now() >= RoomOrder.start_time,
                                  datetime.now() <= RoomOrder.end_time).first()


def get_order_by_id(order_id):
    return RoomOrder.query.get(order_id)


def get_types_of_service():
    return TypeService.query.all()


def get_services_by_type(type_service_id):
    return Service.query.filter(Service.type_service_id == type_service_id).all()


def get_service_by_id(service_id):
    return Service.query.get(service_id)


def get_service_list_of_order(order_id):
    return OrderServices.query.filter(OrderServices.room_order_id == order_id).all()


def add_service_to_bill(service_id, order_id, quantity, unit_price):
    order_service = OrderServices(service_id=service_id, room_order_id=order_id, unit_price=unit_price,
                                  quantity=quantity)
    db.session.add(order_service)
    db.session.commit()


def get_policy():
    return Policy.query.first()


def get_idle_time(room_id, booking_date):
    policy = get_policy()
    order_list = (
        RoomOrder
        .query
        .filter(RoomOrder.room_id == int(room_id),
                func.date(RoomOrder.start_time) == booking_date,
                func.hour(RoomOrder.end_time) <= policy.time_close.hour,
                func.hour(RoomOrder.end_time) >= policy.time_open.hour)
        .order_by(RoomOrder.start_time)
        .all()
    )
    if order_list:
        res = []
        if policy.time_open.hour < order_list[0].start_time.hour:
            res.append({
                'start_time': policy.time_open,
                'end_time': order_list[0].start_time.time()
            })
        for i in range(len(order_list) - 1):
            if order_list[i].end_time.time().hour < order_list[i + 1].start_time.time().hour:
                res.append({
                    'start_time': order_list[i].end_time.time(),
                    'end_time': order_list[i + 1].start_time.time()
                })
        if order_list[len(order_list) - 1].end_time.time().hour < policy.time_close.hour:
            res.append({
                'start_time': order_list[len(order_list) - 1].end_time.time(),
                'end_time': policy.time_close
            })
        return res
    return [{
        'start_time': policy.time_open,
        'end_time': policy.time_close
    }]


def check_time_slot_free(room_id, booking_date, start_time, end_time):
    if not check_time_slot_input(booking_date, start_time, end_time):
        return False
    matched_time_slot_orders = RoomOrder.query.filter(RoomOrder.room_id == room_id,
                                                      func.date(RoomOrder.start_time) == booking_date,
                                                      func.time(RoomOrder.start_time) < end_time,
                                                      func.time(RoomOrder.end_time) > start_time).all()
    if matched_time_slot_orders:
        return False
    return True


def process_booking(room_id, number_of_people, booking_date, start_time, end_time):
    room = Room.query.get(room_id)
    if room:
        try:
            booking_date = date.fromisoformat(booking_date)
        except ValueError:
            return False
        start_time = time.fromisoformat(start_time)
        end_time = time.fromisoformat(end_time)
        if int(number_of_people) <= room.capacity and check_time_slot_free(room_id, booking_date, start_time, end_time):
            order = RoomOrder(
                user=current_user,
                room_id=int(room_id),
                price_per_hour=room.price_per_hour,
                number_of_people=int(number_of_people),
                start_time=datetime.combine(booking_date, start_time),
                end_time=datetime.combine(booking_date, end_time))
            db.session.add(order)
            db.session.commit()
            return True
    return False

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
