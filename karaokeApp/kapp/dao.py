from datetime import date, time, datetime, timedelta

from sqlalchemy import func, true

from kapp import app, db
from models import Room, Policy, RoomOrder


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


def get_policy():
    return Policy.query.first()


def get_idle_time(room_id, booking_date):
    policy = get_policy()
    order_list = (RoomOrder
                  .query
                  .filter(RoomOrder.room_id == int(room_id), func.date(RoomOrder.start_time) == booking_date)
                  .order_by(RoomOrder.start_time)
                  .all())
    if booking_date != datetime.now().date():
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
    if order_list:
        res = []
        # Trường hợp 1: now = 8, time_open = 10, first_order = 12 -> 15 => output = 10 -> 12
        if datetime.now().hour < policy.time_open.hour < order_list[0].start_time.hour:
            res.append({
                'start_time': policy.time_open,
                'end_time': order_list[0].start_time.time()
            })
        # Trường hợp 2: now = 10, time_open = 10, first_order = 12 -> 15 => output = 11 -> 12
        elif policy.time_open.hour < (datetime.now() + timedelta(hours=1)).hour < order_list[0].start_time.hour:
            res.append({
                'start_time': time((datetime.now() + timedelta(hours=1)).hour, 0, 0),
                'end_time': order_list[0].start_time.time()
            })
        else:
            # Trường hợp 3: now = 10, time_open = 8, first_order = 8 -> 9, second_order = 12 -> 15 => output = 11 -> 12
            for i in range(1, len(order_list) - 1):
                if (datetime.now() + timedelta(hours=1)).hour < order_list[i].start_time.hour:
                    res.append({
                        'start_time': time((datetime.now() + timedelta(hours=1)).hour, 0, 0),
                        'end_time': order_list[i].start_time.time()
                    })
                    break
        for i in range(len(order_list) - 1):
            # Loại bỏ khung giờ đè lên trường hợp 3, VD: first_order = 8 -> 9, second_order = 12 -> 15 => output = 9 -> 12 (lẽ ra phải là 11 -> 12)
            if order_list[i].end_time.time().hour > datetime.now().time().hour:
                res.append({
                    'start_time': order_list[i].end_time.time(),
                    'end_time': order_list[i + 1].start_time.time()
                })
        # Trường hợp 4: now = 19, last_order = 18 -> 20, time_close = 22 => output = 20 -> 22
        if datetime.now().time().hour < order_list[len(order_list) - 1].end_time.time().hour < policy.time_close.hour:
            res.append({
                'start_time': order_list[len(order_list) - 1].end_time.time(),
                'end_time': policy.time_close
            })
        # Trường hợp 5: now = 20, last_order = 18 -> 20, time_close = 22 => output = 21 -> 22
        elif (datetime.now() + timedelta(hours=1)).hour < policy.time_close.hour:
            res.append({
                'start_time': time((datetime.now() + timedelta(hours=1)).hour, 0, 0),
                'end_time': policy.time_close
            })
        # Trường hợp 6: now = 21, last_order = 18 -> 20, time_close = 22 => Không làm gì
        else:
            pass
        return res
    return [{
        'start_time': time((datetime.now() + timedelta(hours=1)).hour, 0, 0) if datetime.now().hour > policy.time_open.hour else policy.time_open,
        'end_time': policy.time_close
    }]

def process_booking(room_id, user_id, number_of_people, booking_date, start_time, end_time):
    room = Room.query.get(room_id)
    policy = get_policy()
    if room:
        booking_date = date.fromisoformat(booking_date)
        start_time = time.fromisoformat(start_time)
        end_time = time.fromisoformat(end_time)
        idle_time = get_idle_time(int(room_id), booking_date)
        for i in idle_time:
            if i['start_time'].hour <= start_time.hour < i['end_time'].hour and start_time.hour < end_time.hour <= i['end_time'].hour and policy.time_open.hour <= start_time.hour < policy.time_close.hour and end_time.hour <= policy.time_close.hour:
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

# cashier


# manager

if __name__ == '__main__':
    with app.app_context():
        process_booking('2', '2026-12-21', '21:00', '22:00')
