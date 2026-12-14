from flask_admin import Admin, expose, BaseView, AdminIndexView
from flask_admin.contrib.sqla import ModelView

from kapp import app, db, dao
from models import Room, Service, Policy, RoomOrder, Bill, OrderServices, TypeUserEnum
from flask_login import logout_user, current_user
from flask import render_template, redirect, request

class MyAdminIndexView(AdminIndexView):
    @expose('/')
    def index(self):
        return self.render('admin/index.html')

    def is_visible(self):
        return False


admin = Admin(app=app, name="Karaoke app's Admin", index_view=MyAdminIndexView(name=" "))

class LogoutView(BaseView):
    @expose('/')
    def index(self):
        logout_user()
        return redirect('/')


admin.add_view(LogoutView(name='Đăng xuất'))