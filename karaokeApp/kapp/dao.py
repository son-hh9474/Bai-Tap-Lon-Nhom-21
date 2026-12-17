from models import Room

# customer
def load_room(booking_date=None, check_in=None, check_out=None, page=None):
    return Room.query.all()

# cashier


# manager