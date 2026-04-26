import asyncio

class StatusBroadcaster:
    def __init__(self):
        # Кортеж: (Queue, access_level_пользователя)
        self.clients: set[tuple[asyncio.Queue, int]] = set()

    async def subscribe(self, user_access_level: int):
        """Подписываемся, указывая уровень доступа клиента"""
        q = asyncio.Queue()
        client = (q, user_access_level)
        self.clients.add(client)
        try:
            while True:
                yield await q.get()
        except asyncio.CancelledError:
            pass
        finally:
            self.clients.remove(client)

    def publish(self, task_id: str, task_access_level: int, **kwargs):
        """
        Пушит обновление только тем клиентам, 
        чей уровень доступа >= уровню секретности задачи.
        """
        payload = {"task_id": task_id}
        payload.update(kwargs)
        msg = [payload]
        
        for q, client_access_level in self.clients:
            if client_access_level >= task_access_level:
                q.put_nowait(msg)

broadcaster = StatusBroadcaster()