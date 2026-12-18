from math import ceil

from kapp import app
from models import Room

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


# manager

if __name__ == '__main__':
    with app.app_context():
        print(ceil(count_room() / app.config['PAGE_SIZE']))