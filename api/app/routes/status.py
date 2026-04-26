from litestar import Controller, get
from litestar.response import ServerSentEvent
from litestar.response.sse import ServerSentEventMessage
from litestar.di import Provide
import json

from app.core.models import User
from app.routes.auth import get_current_user_from_query
from app.core.broadcaster import broadcaster

class StatusController(Controller):
    path = "/status"
    dependencies = {"current_user": Provide(get_current_user_from_query)}

    @get("/tasks")
    async def sse_tasks_status(self, current_user: User) -> ServerSentEvent:
        """
        Push-модель обновлений!
        Отдает события ровно в тот момент, когда они происходят.
        """
        async def event_generator():
            async for message in broadcaster.subscribe(current_user.access_level):
                yield ServerSentEventMessage(data=json.dumps(message))

        return ServerSentEvent(event_generator())