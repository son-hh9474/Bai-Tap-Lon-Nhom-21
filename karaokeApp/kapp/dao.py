from datetime import date, time, datetime, timedelta

from sqlalchemy import func

from kapp import app, db
from models import Room, Policy, RoomOrder, Service, TypeService, OrderServices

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

# customer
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

def count_room():
    return Room.query.count()


def get_room_by_id(id):
    return Room.query.get(int(id))

def get_order_by_user_id(id):
    return RoomOrder.query.filter(RoomOrder.user_id==id).order_by(RoomOrder.create_order_time.desc()).all()

def get_order_in_service(user_id):
    return RoomOrder.query.filter(RoomOrder.user_id==user_id,
                                  RoomOrder.start_time <= datetime.now(),
                                  datetime.now() <= RoomOrder.end_time).all()

def check_order_in_service(order_id):
    return RoomOrder.query.filter(RoomOrder.id == order_id, datetime.now() >= RoomOrder.start_time, datetime.now() <= RoomOrder.end_time).first()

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

def process_order_service(service_id, order_id, quantity):
    service = get_service_by_id(service_id)
    order_service = OrderServices(service_id=service_id, room_order_id=order_id, unit_price=service.price, quantity=quantity)
    db.session.add(order_service)
    db.session.commit()


def get_policy():
    return Policy.query.first()


def get_idle_time(room_id, booking_date):
    policy = get_policy()

    if booking_date != datetime.now().date():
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
    if (datetime.now() + timedelta(hours=1)).hour >= policy.time_close.hour:
        return []
    order_list = (
        RoomOrder
        .query
        .filter(RoomOrder.room_id == int(room_id),
                func.date(RoomOrder.start_time) == booking_date,
                func.hour(RoomOrder.end_time) <= policy.time_close.hour,
                func.hour(RoomOrder.end_time) >= policy.time_open.hour,
                func.hour(RoomOrder.start_time) >= datetime.now().hour,
                datetime.now().hour <= func.hour(RoomOrder.end_time))
        .order_by(RoomOrder.start_time)
        .all()
    )
    if order_list:
        res = []
        # Trường hợp 1: now = 8, time_open = 10, first_order = 12 -> 15 => output = 10 -> 12
        if datetime.now().hour < policy.time_open.hour < order_list[0].start_time.hour:
            res.append({
                'start_time': policy.time_open,
                'end_time': order_list[0].start_time.time()
            })
        # Trường hợp 2: now = 10, time_open = 10, first_order = 12 -> 15 => output = 11 -> 12
        if policy.time_open.hour < (datetime.now() + timedelta(hours=1)).hour < order_list[0].start_time.hour:
            res.append({
                'start_time': time((datetime.now() + timedelta(hours=1)).hour, 0, 0),
                'end_time': order_list[0].start_time.time()
            })
        for i in range(len(order_list) - 1):
            if order_list[i].end_time.time().hour != order_list[i + 1].start_time.time().hour:
                res.append({
                    'start_time': order_list[i].end_time.time(),
                    'end_time': order_list[i + 1].start_time.time()
                })
        # Trường hợp 3: last_order = 18 -> 20, time_close = 22 => output = 20 -> 22
        if order_list[len(order_list) - 1].end_time.time().hour < policy.time_close.hour:
            res.append({
                'start_time': order_list[len(order_list) - 1].end_time.time(),
                'end_time': policy.time_close
            })
        return res
    return [{
        'start_time': time((datetime.now() + timedelta(hours=1)).hour, 0,
                           0) if datetime.now().hour > policy.time_open.hour else policy.time_open,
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

def process_booking(room_id, user_id, number_of_people, booking_date, start_time, end_time):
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
                user_id=int(user_id),
                room_id=int(room_id),
                price_per_hour=room.price_per_hour,
                number_of_people=int(number_of_people),
                start_time=datetime.combine(booking_date, start_time),
                end_time=datetime.combine(booking_date, end_time))
            db.session.add(order)
            db.session.commit()
            return True
    return False

def calculate_total_cost(start_time_hour, end_time_hour, room_id):
    price_per_hour = get_room_by_id(room_id).price_per_hour
    return (end_time_hour - start_time_hour) * price_per_hour


# cashier


# manager

if __name__ == '__main__':
    with app.app_context():
        print(check_order_in_service(1))