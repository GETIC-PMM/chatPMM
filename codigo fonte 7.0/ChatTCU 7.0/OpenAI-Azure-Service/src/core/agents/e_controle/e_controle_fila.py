import asyncio
import json
import logging
import threading
import uuid
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Awaitable, Callable, Generic, Optional, TypeVar

from pydantic import BaseModel, Field
from redis.exceptions import RedisError

from src.infrastructure.redis.redis_chattcu import RedisClient

logger = logging.getLogger(__name__)

T = TypeVar("T")

FILA_ECONTROLE_KEY = "e_controle:fila"
TASK_KEY_PREFIX = "e_controle:task:"
TASK_TTL_SECONDS = 24 * 60 * 60


class TaskStatus(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    SUCESS = "sucess"
    FAILED = "failed"
    CANCELLED = "cancelled"


class QueueTask(BaseModel, Generic[T]):
    task_id: str = Field(default_factory=lambda: uuid.uuid4().hex)
    type: str
    message: T
    status: TaskStatus = TaskStatus.PENDING
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: Optional[datetime] = None
    error: Optional[str] = None


TaskHandler = Callable[[dict[str, Any]], Awaitable[None]]


class EControleFilaService:
    _instance: Optional["EControleFilaService"] = None
    _instance_lock = threading.Lock()

    def __new__(cls, *args, **kwargs):
        with cls._instance_lock:
            if cls._instance is None:
                cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self) -> None:
        # Evita reinit do singleton em chamadas repetidas
        if getattr(self, "_initialized", False):
            return

        self._worker_task: Optional[asyncio.Task] = None
        self._handler: Optional[TaskHandler] = None

        # Fallback em memória (process-local)
        self._memory_queue: asyncio.Queue[str] = asyncio.Queue()
        self._memory_tasks: dict[str, dict[str, Any]] = {}

        self._redis_down = False
        self._initialized = True

    def _redis(self):
        return RedisClient().connection

    def _task_key(self, task_id: str) -> str:
        return f"{TASK_KEY_PREFIX}{task_id}"

    def _task_to_dict(self, task: QueueTask[Any]) -> dict[str, Any]:
        return json.loads(task.model_dump_json())

    def _mark_redis_up(self) -> None:
        if self._redis_down:
            logger.info("[EControleFila] Redis recuperado.")
        self._redis_down = False

    def _mark_redis_down(self, exc: Exception) -> None:
        if not self._redis_down:
            logger.warning(
                "[EControleFila] Redis indisponivel. Ativando fallback em memoria. erro=%s",
                exc,
            )
        self._redis_down = True

    def register_handler(self, handler: TaskHandler) -> None:
        self._handler = handler

    def enqueue(self, task: QueueTask[Any]) -> str:
        self._ensure_worker_started()

        task_dict = self._task_to_dict(task)
        task_id = task.task_id

        try:
            redis_conn = self._redis()
            redis_conn.set(
                self._task_key(task_id),
                json.dumps(task_dict, ensure_ascii=True),
                ex=TASK_TTL_SECONDS,
            )
            redis_conn.rpush(FILA_ECONTROLE_KEY, task_id)
            self._mark_redis_up()

            logger.info(
                "[EControleFila] task enfileirada no redis task_id=%s type=%s",
                task_id,
                task.type,
            )
            return task_id

        except RedisError as exc:
            self._mark_redis_down(exc)

            self._memory_tasks[task_id] = task_dict
            self._memory_queue.put_nowait(task_id)

            logger.info(
                "[EControleFila] task enfileirada em memoria task_id=%s type=%s",
                task_id,
                task.type,
            )
            return task_id

    def get_task(self, task_id: str) -> Optional[dict[str, Any]]:
        # Prioriza estado em memória quando existir
        if task_id in self._memory_tasks:
            return self._memory_tasks.get(task_id)

        try:
            raw = self._redis().get(self._task_key(task_id))
            self._mark_redis_up()
            return json.loads(raw) if raw else None
        except RedisError as exc:
            self._mark_redis_down(exc)
            return self._memory_tasks.get(task_id)

    def update_task_status(
        self,
        task_id: str,
        status: TaskStatus,
        error: Optional[str] = None,
    ) -> None:
        task = self.get_task(task_id)
        if not task:
            logger.warning("[EControleFila] task nao encontrada task_id=%s", task_id)
            return

        task["status"] = status.value
        task["updated_at"] = datetime.now(timezone.utc).isoformat()
        if error is not None:
            task["error"] = error

        # Sempre mantém estado local atualizado
        self._memory_tasks[task_id] = task

        # Tenta espelhar no Redis; se falhar, mantém apenas memória
        try:
            self._redis().set(
                self._task_key(task_id),
                json.dumps(task, ensure_ascii=True),
                ex=TASK_TTL_SECONDS,
            )
            self._mark_redis_up()
        except RedisError as exc:
            self._mark_redis_down(exc)

    def cancel_task(self, task_id: str) -> None:
        self.update_task_status(task_id, TaskStatus.CANCELLED)

    def _ensure_worker_started(self) -> None:
        if self._worker_task and not self._worker_task.done():
            return

        if not self._handler:
            raise RuntimeError(
                "[EControleFila] handler nao registrado antes do enqueue."
            )

        loop = asyncio.get_running_loop()
        self._worker_task = loop.create_task(self._worker_loop())
        logger.info("[EControleFila] worker iniciado (lazy).")

    async def _pop_next_task_id(self, loop: asyncio.AbstractEventLoop) -> Optional[str]:
        # 1) Tenta Redis primeiro
        try:
            redis_conn = self._redis()
            item = await loop.run_in_executor(
                None,
                lambda: redis_conn.blpop(FILA_ECONTROLE_KEY, timeout=2),
            )
            if item:
                _, task_id = item
                if isinstance(task_id, bytes):
                    task_id = task_id.decode("utf-8")
                self._mark_redis_up()
                return task_id
        except RedisError as exc:
            self._mark_redis_down(exc)

        # 2) Fallback memória
        try:
            return await asyncio.wait_for(self._memory_queue.get(), timeout=1.0)
        except asyncio.TimeoutError:
            return None

    async def _worker_loop(self) -> None:
        logger.info("[EControleFila] worker aguardando fila %s", FILA_ECONTROLE_KEY)
        loop = asyncio.get_running_loop()

        while True:
            try:
                task_id = await self._pop_next_task_id(loop)
                if not task_id:
                    continue

                task_data = self.get_task(task_id)
                if not task_data:
                    logger.warning(
                        "[EControleFila] dados ausentes para task_id=%s", task_id
                    )
                    continue

                if task_data.get("status") == TaskStatus.CANCELLED.value:
                    logger.info("[EControleFila] task cancelada task_id=%s", task_id)
                    continue

                self.update_task_status(task_id, TaskStatus.RUNNING)

                try:
                    await self._handler(task_data)  # type: ignore[misc]
                    self.update_task_status(task_id, TaskStatus.SUCESS)
                except Exception as exc:
                    logger.exception(
                        "[EControleFila] erro processando task_id=%s",
                        task_id,
                    )
                    self.update_task_status(task_id, TaskStatus.FAILED, error=str(exc))

            except Exception as exc:
                logger.exception("[EControleFila] erro no worker loop: %s", exc)
                await asyncio.sleep(2)
