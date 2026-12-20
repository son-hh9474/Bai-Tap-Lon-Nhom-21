from datetime import date, time, datetime, timedelta

from sqlalchemy import func, null

from kapp import app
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
            # if datetime.now().time().hour > policy.time_open.hour and (datetime.now() + timedelta(hours=1)).time().hour < order_list[0].start_time.time().hour:
            #     res.append({
            #         'start_time': (datetime.now() + timedelta(hours=1)).time(),
            #         'end_time': order_list[0].start_time.time()
            #     })
            if policy.time_open.hour < order_list[0].start_time.hour:
                res.append({
                    'start_time': policy.time_open,
                    'end_time': order_list[0].start_time.time()
                })
            for i in range(len(order_list) - 1):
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
        return []
    return [{
        'start_time': time((datetime.now() + timedelta(hours=1)).hour, 0, 0) if datetime.now().hour > policy.time_open.hour else policy.time_open,
        'end_time': policy.time_close
    }]


# cashier


# manager

if __name__ == '__main__':
    with app.app_context():
        print(get_idle_time(2, date(2026, 12, 21)))
