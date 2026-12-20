from datetime import datetime, time
from sqlalchemy import Column, Boolean, Integer, String, Text, Enum, Double, ForeignKey, Time, DateTime
from sqlalchemy.orm import relationship
from kapp import db, app
from enum import Enum as PyEnum


class TypeUserEnum(PyEnum):
    MANAGER = 1
    CASHIER = 2
    CUSTOMER = 3


class BaseModel(db.Model):
    __abstract__ = True

    id = Column(Integer, primary_key=True, autoincrement=True)


class TypeService(BaseModel):
    __tablename__ = "TypeService"

    name = Column(String(100), nullable=False, unique=True)

    services = relationship("Service", backref="type_service", lazy=True)

    def __str__(self):
        return self.name


class UnitService(BaseModel):
    __tablename__ = "UnitService"

    name = Column(String(100), nullable=False, unique=True)

    services = relationship("Service", backref="unit_service", lazy=True)

    def __str__(self):
        return self.name


class User(BaseModel):
    __tablename__ = "User"

    full_name = Column(String(100), nullable=False)
    email = Column(String(100), nullable=False, unique=True)
    user_role = Column(Enum(TypeUserEnum), nullable=False, default=TypeUserEnum.CUSTOMER)
    is_active = Column(Boolean, default=True, nullable=False)
    password = Column(String(100), nullable=False)

    otp_codes = relationship("OTPCode", backref="user", lazy=True)
    room_orders = relationship("RoomOrder", backref="user", lazy=True)
    bills = relationship("Bill", backref="cashier", lazy=True)

    def __str__(self):
        return self.full_name


class OTPCode(BaseModel):
    __tablename__ = "OTPCode"

    code = Column(String(10), nullable=False)
    expires_at = Column(DateTime, nullable=False)
    is_used = Column(Boolean, nullable=False, default=False)

    user_id = Column(Integer, ForeignKey('User.id'), nullable=False)


class Room(BaseModel):
    __tablename__ = "Room"

    room_code = Column(String(100), nullable=False, unique=True)
    description = Column(Text)
    capacity = Column(Integer, nullable=False)
    price_per_hour = Column(Double, nullable=False)
    is_active = Column(Boolean, nullable=False, default=True)
    image = Column(String(255), nullable=False)

    room_orders = relationship("RoomOrder", backref="room", lazy=True)

    def __str__(self):
        return self.room_code


class RoomOrder(BaseModel):
    __tablename__ = "RoomOrder"

    start_time = Column(DateTime, nullable=False)
    end_time = Column(DateTime, nullable=False)
    number_of_people = Column(Integer, nullable=False)
    create_order_time = Column(DateTime, nullable=False, default=datetime.now)
    price_per_hour = Column(Double, nullable=False, default=0)

    room_id = Column(Integer, ForeignKey("Room.id"), nullable=False)
    user_id = Column(Integer, ForeignKey('User.id'), nullable=False)
    bill = relationship("Bill", backref="room_order", uselist=False, lazy=True)
    order_services = relationship("OrderServices", backref="room_order", lazy=True)


class Bill(BaseModel):
    __tablename__ = "Bill"

    bill_code = Column(String(100), nullable=False, unique=True)
    paid_at = Column(DateTime, nullable=False)
    hour_amount = Column(Double, nullable=False, default=0)
    service_amount = Column(Double, nullable=False, default=0)
    discount_amount = Column(Double, nullable=False, default=0)
    vat_amount = Column(Double, nullable=False, default=0)
    discount_percent = Column(Double, nullable=False, default=0)
    vat_percent = Column(Double, nullable=False, default=0)

    room_order_id = Column(Integer, ForeignKey("RoomOrder.id"), nullable=False, unique=True)
    cashier_id = Column(Integer, ForeignKey("User.id"), nullable=False)


class Service(BaseModel):
    __tablename__ = "Service"

    service_code = Column(String(100), nullable=False, unique=True)
    name_service = Column(String(100), nullable=False)

    price = Column(Double, nullable=False, default=0)
    is_active = Column(Boolean, nullable=False, default=True)
    image = Column(String(100), nullable=False)

    order_services = relationship("OrderServices", backref="service", lazy=True)
    type_service_id = Column(Integer, ForeignKey("TypeService.id"), nullable=False)
    unit_service_id = Column(Integer, ForeignKey("UnitService.id"), nullable=False)

    def __str__(self):
        return self.service_code


class OrderServices(BaseModel):
    __tablename__ = "OrderServices"

    quantity = Column(Integer, nullable=False, default=1)
    order_service_time = Column(DateTime, nullable=False, default=datetime.now)
    unit_price = Column(Double, nullable=False, default=0)

    service_id = Column(Integer, ForeignKey("Service.id"), nullable=False)
    room_order_id = Column(Integer, ForeignKey("RoomOrder.id"), nullable=False)


class Policy(BaseModel):
    __tablename__ = "Policy"

    vat_percent = Column(Double, nullable=False, default=0)
    discount_percent = Column(Double, nullable=False, default=0)
    number_orders_for_discount = Column(Integer, nullable=False, default=0)
    updated_at = Column(DateTime, nullable=False, default=datetime.now)
    time_open = Column(Time, nullable=False)
    time_close = Column(Time, nullable=False)


if __name__ == "__main__":
    with app.app_context():
        db.create_all()
        # start_time = Column(DateTime, nullable=False)
        # end_time = Column(DateTime, nullable=False)
        # number_of_people = Column(Integer, nullable=False)
        # create_order_time = Column(DateTime, nullable=False, default=datetime.now)
        # price_per_hour = Column(Double, nullable=False, default=0)
        order = RoomOrder(
            room_id=2,
            user_id=1,
            start_time=datetime(2026, 12, 21, 12),
            end_time=datetime(2026, 12, 21, 15),
            number_of_people=8,
            price_per_hour=100000)
        db.session.add(order)
        db.session.commit()
        # u = User(full_name='Phan An Phú', email='anphu498@gmail.com', password=123456)
        # db.session.add(u)
        # db.session.commit()

        # policy = Policy(
        #     vat_percent=10,
        #     discount_percent=10,
        #     number_orders_for_discount=10,
        #     time_open=time(8, 0, 0),
        #     time_close=time(22, 0, 0))
        # db.session.add(policy)
        # db.session.commit()
        # r = Room(room_code='100', capacity=8, price_per_hour=100000,
        #          image='https://noithatkaraoke.vn/images/library/2025/09/17/original/phong-karaoke-hien-dai-2025-msa007-v2_1758147635.jpg')
        # r1 = Room(room_code='101', capacity=10, price_per_hour=150000,
        #          image='https://noithatkaraoke.vn/images/library/2025/09/17/original/phong-karaoke-hien-dai-2025-msa007-v2_1758147635.jpg')
        # r2 = Room(room_code='102', capacity=4, price_per_hour=50000,
        #          image='https://noithatkaraoke.vn/images/library/2025/09/17/original/phong-karaoke-hien-dai-2025-msa007-v2_1758147635.jpg')
        # r3 = Room(room_code='103', capacity=6, price_per_hour=75000,
        #          image='https://noithatkaraoke.vn/images/library/2025/09/17/original/phong-karaoke-hien-dai-2025-msa007-v2_1758147635.jpg')
        # r4 = Room(room_code='104', capacity=16, price_per_hour=200000,
        #          image='https://noithatkaraoke.vn/images/library/2025/09/17/original/phong-karaoke-hien-dai-2025-msa007-v2_1758147635.jpg')
        # r5 = Room(room_code='105', capacity=14, price_per_hour=175000,
        #          image='https://noithatkaraoke.vn/images/library/2025/09/17/original/phong-karaoke-hien-dai-2025-msa007-v2_1758147635.jpg')
        # r6 = Room(room_code='106', capacity=10, price_per_hour=150000,
        #          image='https://noithatkaraoke.vn/images/library/2025/09/17/original/phong-karaoke-hien-dai-2025-msa007-v2_1758147635.jpg')
        # db.session.add_all([r1, r2, r3, r4, r5, r6])
        # db.session.commit()
        # db.drop_all()