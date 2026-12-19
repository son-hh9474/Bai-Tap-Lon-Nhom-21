from math import ceil
from kapp import app
from kapp.models import Room, RoomOrder, Policy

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


if __name__ == '__main__':
    with app.app_context():
        print(ceil(count_room() / app.config['PAGE_SIZE']))