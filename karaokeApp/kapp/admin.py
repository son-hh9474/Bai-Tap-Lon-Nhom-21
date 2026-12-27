from datetime import datetime, date
from hashlib import md5

from flask_admin import Admin, expose, BaseView, AdminIndexView
from flask_admin.contrib.sqla import ModelView
from wtforms import FileField, ValidationError, StringField, Form
from wtforms.fields.numeric import FloatField, IntegerField

from kapp import app, db, dao
from kapp.models import (Room, Service, Policy, RoomOrder, Bill, OrderServices
, TypeUserEnum, TypeService, UnitService, Bill, OTPCode, User)
from flask_login import logout_user, current_user
from flask import render_template, redirect, request
import cloudinary.uploader

class MyAdminIndexView(AdminIndexView):
    @expose('/')
    def index(self):

        year = datetime.today().year
        rows = dao.get_revenue_month(year)
        number_customers = dao.count_customer()
        return self.render('admin/index.html', rows = rows, number_customers = number_customers)

    def is_visible(self):
        return False

    def is_accessible(self):
        return (
                current_user.is_authenticated
                and current_user.user_role == TypeUserEnum.MANAGER
        )

class AuthenticatedView(ModelView):
    def is_accessible(self):
        return (
                current_user.is_authenticated
                and current_user.user_role == TypeUserEnum.MANAGER
        )

admin = Admin(app=app, name="Karaoke app's Admin", index_view=MyAdminIndexView(name=" "))

def get_public_id(image_url):
    file_name = image_url.split("/")[-1]
    public_id = file_name.rsplit(".", 1)[0]
    return public_id


def delete_image_cloudinary(public_id):
    if public_id:
        cloudinary.uploader.destroy(public_id)

def upload_image_cloudinary(image):
    if image:
        return cloudinary.uploader.upload(image)
    return None

class RoomView(AuthenticatedView):

    column_list = ['room_code', 'description', 'capacity', 'price_per_hour', 'is_active']
    column_searchable_list = ['room_code', 'description']
    column_labels = {
        'room_code': 'Mã phòng',
        'description': 'Mô tả',
        'capacity': 'Sức chứa',
        'price_per_hour': 'Giá mỗi giờ',
        'is_active': 'Hoạt động'
    }
    column_filters = ['is_active']
    form_excluded_columns = ['room_orders', 'image']
    form_extra_fields = {
        'upload_image' : FileField('Hình ảnh phòng')
    }
    form_overrides = {
        'price_per_hour': FloatField
    }

    def on_model_change(self, form, model, is_created: bool):
        if model.capacity <= 0:
            raise ValidationError('Sức chứa phải lớn hơn 0!')
        if model.price_per_hour <= 0:
            raise ValidationError('Giá phòng phải lớn hơn 0!')

        if form.upload_image.data:
            if model.image:
                public_id = get_public_id(model.image)
                if public_id:
                    delete_image_cloudinary(public_id)
            res = upload_image_cloudinary(form.upload_image.data)
            model.image = res['secure_url']
        elif is_created:
            raise ValidationError('vui lòng chọn ảnh cho phòng mới!')

    def after_model_delete(self, model):
        if model.image:
            public_id = get_public_id(model.image)
            if public_id:
                delete_image_cloudinary(public_id)

class ServiceView(AuthenticatedView):
    column_list = ['service_code', 'name_service',
            'price', 'type_service', 'unit_service', 'is_active']
    column_searchable_list = ['service_code', 'name_service']
    column_labels = {
        'service_code': 'Mã dịch vụ',
        'name_service': 'Tên dịch vụ',
        'price': 'Giá',
        'type_service': 'Loại dịch vụ',
        'unit_service': 'Đơn vị',
        'is_active': 'Hoạt động'
    }
    column_filters = ['is_active']
    form_excluded_columns = ['order_services', 'image']
    form_overrides = {
        'price': FloatField
    }
    form_extra_fields = {
        'upload_image': FileField("Chọn ảnh dịch vụ")
    }

    def on_model_change(self, form, model, is_created: bool):
        if model.price <= 0:
            raise ValidationError("Vui lòng nhập giá lớn hơn 0!")

        if form.upload_image.data:
            if model.image:
                public_id = get_public_id(model.image)
                if public_id:
                    delete_image_cloudinary(public_id)

            res = upload_image_cloudinary(form.upload_image.data)
            model.image = res['secure_url']
        elif is_created:
            raise ValidationError("vui lòng chọn ảnh cho dịch vụ mới!")

    def after_model_delete(self, model):
        if model.image:
            public_id = get_public_id(model.image)
            if public_id:
                delete_image_cloudinary(public_id)


class PolicyView(AuthenticatedView):
    column_list = ['vat_percent', 'discount_percent', 'number_orders_for_discount', 'updated_at',
                   'time_open', 'time_close']
    column_labels = {
        'vat_percent': '% thuế',
        'discount_percent': '% giảm giá',
        'number_orders_for_discount': 'số lượt hát để giảm giá',
        'updated_at': 'cập nhật',
        'time_open': 'thời gian mở cửa',
        'time_close': 'thời gian đóng cửa'
    }

    form_overrides = {
        'vat_percent': FloatField,
        'discount_percent': FloatField
    }

    form_excluded_columns = ['updated_at']

    can_delete = False
    can_create = False

    def on_model_change(self, form, model, is_created: bool):

        if model.vat_percent < 0:
            raise ValidationError("Thuế tối thiểu 0%!")

        if model.discount_percent < 0:
            raise ValidationError("Giảm giá tối thiểu 0%!")

        if model.discount_percent > 100:
            raise ValidationError("Giảm giá tối đa 100%!")

        if model.number_orders_for_discount < 0:
            raise ValidationError("số lượt đặt phòng hát để được giảm giá tối thiểu là 0!")

        if model.time_open >= model.time_close:
            raise ValidationError("Thời gian mở cửa phải trước thời gian đóng cửa!")

        model.updated_at = datetime.now()

class RoomOrderView(AuthenticatedView):
    column_list = ['start_time', 'end_time', 'number_of_people', 'create_order_time', 'price_per_hour']
    column_labels = {
        'start_time': 'Thời gian bắt đầu',
        'end_time': 'Thời gian kết thúc',
        'number_of_people': 'Số người',
        'create_order_time': 'Thời gian đặt phòng',
        'price_per_hour': 'Giá mỗi giờ'
    }

    form_excluded_columns = ['bill', 'order_services', 'create_order_time', 'price_per_hour', 'user', 'room']
    can_delete = False
    can_create = False

    def on_model_change(self, form, model, is_created: bool):

        if model.bill:
            raise ValidationError("Hóa đơn đã được thanh toán! Vui lòng không chỉnh sửa hóa đơn này!!!")

        policy = dao.get_policy()

        if model.start_time.time() < policy.time_open:
            raise ValidationError(f"Chúng tui mở cửa vào lúc {policy.time_open}, vui lòng chọn giờ khác!")

        if model.end_time.time() > policy.time_close:
            raise ValidationError(f"Chúng tui đóng cửa vào lúc {policy.time_close}, vui lòng chọn giờ khác!")

        if model.start_time < datetime.now():
            raise ValidationError("Thời gian bắt đầu phải tối thiểu bắt đầu thời điểm hiện tại")

        if model.start_time.date() != model.end_time.date():
            raise ValidationError("Thời gian bắt đầu và thời gian kết thúc phải cùng một ngày!")

        if model.start_time >= model.end_time:
            raise ValidationError("Thời gian bắt đầu phải sớm hơn thời gian kết thúc!")

        if model.number_of_people <= 0:
            raise ValidationError("Số người phải lớn hơn 0!")

        if model.number_of_people > model.room.capacity:
            raise ValidationError(f"Phòng chứa tối đa {model.room.capacity} người")

        trung_lich = dao.check_room_time_conflict(
            room_id=model.room.id,
            start_time=model.start_time,
            end_time=model.end_time,
            exclude_order_id=model.id
        )

        if trung_lich:
            raise ValidationError(f"Khung giờ bạn chọn phòng này đã trùng với "
                                  f"khung giờ {trung_lich.start_time.time()} - {trung_lich.end_time.time()}")

class BillView(AuthenticatedView):

    can_view_details = True
    # form_excluded_columns = ['room_order', 'cashier', 'bill_code']
    column_list = ['id', 'paid_at', 'hour_amount', 'service_amount', 'discount_amount',
                   'vat_amount', 'discount_percent', 'vat_percent']
    # form_overrides = {
    #     'hour_amount': FloatField, 'service_amount': FloatField, 'discount_amount': FloatField,
    #     'vat_amount': FloatField, 'discount_percent': FloatField, 'vat_percent': FloatField
    # }
    column_labels = {
        'id': 'Mã HĐ',
        'paid_at': 'thanh toán',
        'hour_amount': 'tiền giờ',
        'service_amount': 'tiền dịch vụ',
        'discount_amount': 'tiền giảm giá',
        'vat_amount': 'tiền thuế',
        'discount_percent': '% giảm giá',
        'vat_percent': '% thuế'
    }
    can_create = False
    can_edit = False
    can_delete = False

class OrderSericeView(AuthenticatedView):

    # form_overrides = {
    #     'unit_price': FloatField
    # }
    form_excluded_columns = ['unit_price', 'room_order', 'service', 'order_service_time']
    column_list = ['quantity', 'order_service_time', 'unit_price']
    column_labels = {
        'quantity': 'số lượng',
        'order_service_time': 'thời gian đặt',
        'unit_price': 'giá mỗi đơn vị'
    }
    can_create = False

    def on_model_change(self, form, model, is_created: bool):

        if model.quantity < 1:
            raise ValidationError("Số lượng đặt tối thiểu là 1")

class UserView(AuthenticatedView):

    column_list = ['full_name', 'email', 'user_role', 'is_active']
    column_labels = {
        'full_name': 'Họ tên',
        'user_role': 'Loại người dùng',
        'is_active': 'Hoạt động',
    }

    form_excluded_columns = ['otp_codes', 'room_orders', 'bills']

    form_extra_fields = {
        "update_password": StringField("Mật khẩu mới")
    }

    def create_form(self, obj=None):
        form = super().create_form(obj=obj)
        if hasattr(form, 'update_password'):
            delattr(form, 'update_password')
        return form

    def edit_form(self, obj=None):
        form = super().edit_form(obj=obj)
        if hasattr(form, 'password'):
            delattr(form, 'password')
        return form

    def on_model_change(self, form, model, is_created: bool):

        if is_created:
            model.password = str(md5(model.password.strip().encode('utf-8')).hexdigest())
        else:
            if form.update_password.data:
                model.password = str(md5(form.update_password.data.strip().encode('utf-8')).hexdigest())


class LogoutView(BaseView):
    @expose('/')
    def index(self):
        logout_user()
        return redirect('/')

class StatsView(BaseView):
    @expose("/")
    def index(self):

        today = date.today()
        from_str = request.args.get('from_date')
        to_str = request.args.get('to_date')

        from_date = datetime.strptime(from_str, '%Y-%m-%d').date() if from_str else today
        to_date = datetime.strptime(to_str, '%Y-%m-%d').date() if to_str else today

        error_msg = ""
        rows = []

        if from_date > today or to_date > today:
            error_msg = "Không thể chọn ngày ở tương lai!"
        elif from_date > to_date:
            error_msg = "Ngày bắt đầu phải nhỏ hơn hoặc bằng ngày kết thúc!"
        else:
            rows = dao.get_report_by_room(from_date, to_date)

        return self.render(
            'admin/stats.html',
            rows = rows,
            from_date = from_date.strftime("%Y-%m-%d"),
            to_date = to_date.strftime("%Y-%m-%d"),
            today = today.strftime("%Y-%m-%d"),
            error_msg = error_msg
        )

admin.add_view(RoomView(Room, db.session, name="Quản lý phòng hát", category="Phòng và dịch vụ"))
admin.add_view(AuthenticatedView(TypeService, db.session, name="Quản lý loại dịch vụ", category="Phòng và dịch vụ"))
admin.add_view(AuthenticatedView(UnitService, db.session, name="Quản lý Đơn vị dịch vụ", category="Phòng và dịch vụ"))
admin.add_view(ServiceView(Service, db.session, name="Quản lý dịch vụ", category="Phòng và dịch vụ"))

admin.add_view(RoomOrderView(RoomOrder, db.session, category="Quản lý giao dịch", name="Đơn đặt phòng"))
admin.add_view(BillView(Bill, db.session, category="Quản lý giao dịch", name="Hóa đơn"))
admin.add_view(OrderSericeView(OrderServices, db.session, category="Quản lý giao dịch", name="Đơn đặt dịch vụ"))

admin.add_view(UserView(User, db.session, name="Quản lý tài khoản"))
admin.add_view(PolicyView(Policy, db.session,name='Quản lý quy định'))
admin.add_view(StatsView(name='Báo cáo tổng hợp'))
admin.add_view(LogoutView(name='Đăng xuất'))
