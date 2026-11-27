import secrets

from sqladmin import Admin, ModelView
from sqladmin.authentication import AuthenticationBackend
from starlette.requests import Request

from app.core.config import get_settings
from app.models.booking import Booking
from app.models.master import Master
from app.models.master_service import MasterService
from app.models.schedule_exception import ScheduleException
from app.models.service import Service
from app.models.working_hours import WorkingHours

settings = get_settings()


class AdminAuth(AuthenticationBackend):
    async def login(self, request: Request) -> bool:
        form = await request.form()
        username, password = form.get("username"), form.get("password")
        valid = secrets.compare_digest(str(username), settings.admin_username) and secrets.compare_digest(
            str(password), settings.admin_password
        )
        if not valid:
            return False
        request.session.update({"authenticated": True})
        return True

    async def logout(self, request: Request) -> bool:
        request.session.clear()
        return True

    async def authenticate(self, request: Request) -> bool:
        return bool(request.session.get("authenticated"))


class MasterAdmin(ModelView, model=Master):
    column_list = [Master.id, Master.name, Master.is_active]
    form_columns = [Master.name, Master.is_active]
    column_searchable_list = [Master.name]


class ServiceAdmin(ModelView, model=Service):
    column_list = [Service.id, Service.name, Service.duration_minutes]
    form_columns = [Service.name, Service.duration_minutes]
    column_searchable_list = [Service.name]


class MasterServiceAdmin(ModelView, model=MasterService):
    name = "Master ↔ Service"
    name_plural = "Master ↔ Service"
    column_list = [MasterService.master_id, MasterService.service_id, MasterService.price]
    form_columns = [MasterService.master, MasterService.service, MasterService.price]


class WorkingHoursAdmin(ModelView, model=WorkingHours):
    column_list = [
        WorkingHours.id,
        WorkingHours.master_id,
        WorkingHours.weekday,
        WorkingHours.start_time,
        WorkingHours.end_time,
        WorkingHours.valid_from,
    ]
    form_columns = [
        WorkingHours.master,
        WorkingHours.weekday,
        WorkingHours.start_time,
        WorkingHours.end_time,
        WorkingHours.valid_from,
    ]
    column_default_sort = [(WorkingHours.master_id, False), (WorkingHours.valid_from, True)]


class ScheduleExceptionAdmin(ModelView, model=ScheduleException):
    column_list = [
        ScheduleException.id,
        ScheduleException.master_id,
        ScheduleException.date,
        ScheduleException.is_day_off,
        ScheduleException.start_time,
        ScheduleException.end_time,
    ]
    form_columns = [
        ScheduleException.master,
        ScheduleException.date,
        ScheduleException.is_day_off,
        ScheduleException.start_time,
        ScheduleException.end_time,
    ]


class BookingAdmin(ModelView, model=Booking):
    column_list = [
        Booking.id,
        Booking.master_id,
        Booking.service_id,
        Booking.start_time,
        Booking.end_time,
        Booking.status,
    ]
    form_columns = [Booking.master, Booking.service, Booking.start_time, Booking.end_time, Booking.status]
    column_default_sort = [(Booking.start_time, True)]


def register_admin(app, engine) -> Admin:
    admin = Admin(
        app,
        engine,
        authentication_backend=AdminAuth(secret_key=settings.admin_secret_key),
        title="Agregator Admin",
    )
    admin.add_view(MasterAdmin)
    admin.add_view(ServiceAdmin)
    admin.add_view(MasterServiceAdmin)
    admin.add_view(WorkingHoursAdmin)
    admin.add_view(ScheduleExceptionAdmin)
    admin.add_view(BookingAdmin)
    return admin
