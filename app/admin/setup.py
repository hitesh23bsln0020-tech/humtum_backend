from fastapi import FastAPI
from sqladmin import Admin, ModelView
from sqladmin.authentication import AuthenticationBackend
from starlette.middleware.sessions import SessionMiddleware

from app.core.config import settings
from app.db.session import engine
from app.models.profile import Profile


class AdminAuth(AuthenticationBackend):
    async def login(self, request) -> bool:
        form = await request.form()
        username = form.get("username")
        password = form.get("password")

        if username == settings.ADMIN_USERNAME and password == settings.ADMIN_PASSWORD:
            request.session.update({"admin_logged_in": True})
            return True

        return False

    async def logout(self, request) -> bool:
        request.session.clear()
        return True

    async def authenticate(self, request) -> bool:
        return bool(request.session.get("admin_logged_in"))


class ProfileAdmin(ModelView, model=Profile):
    name = "Profile"
    name_plural = "Profiles"
    icon = "fa-solid fa-id-card"

    can_create = True
    can_edit = True
    can_delete = True
    can_export = True

    column_list = [
        Profile.id,
        Profile.full_name,
        Profile.email,
        Profile.phone,
        Profile.gender,
        Profile.age,
        Profile.nationality,
        Profile.city,
        Profile.bio,
        Profile.is_verified,
        Profile.created_at,
    ]
    column_searchable_list = [Profile.full_name, Profile.email, Profile.phone, Profile.city, Profile.gender]
    column_sortable_list = [Profile.id, Profile.full_name, Profile.email, Profile.age, Profile.created_at]
    form_excluded_columns = [Profile.created_at, Profile.updated_at]


def setup_admin(app: FastAPI) -> None:
    if getattr(app.state, "admin_ready", False):
        return

    app.add_middleware(SessionMiddleware, secret_key=settings.SECRET_KEY)
    authentication_backend = AdminAuth(secret_key=settings.SECRET_KEY)

    admin = Admin(
        app=app,
        engine=engine,
        title=f"{settings.APP_NAME} Admin",
        authentication_backend=authentication_backend,
    )
    admin.add_view(ProfileAdmin)

    app.state.admin_ready = True
