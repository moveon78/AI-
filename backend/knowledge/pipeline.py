from __future__ import annotations

import asyncio
import inspect
import json
import uuid
from collections.abc import Awaitable, Callable
from typing import Any

from .errors import (
    KnowledgeConfigurationError,
    KnowledgeError,
    KnowledgeJobPaused,
    XfyunAPIError,
    XfyunAuthorizationError,
    XfyunQuotaError,
    XfyunTransientError,
)
from .classifier import SubjectClassifier
from .repository import PENDING_SUBJECT


STAGES = (
    "queued",
    "uploading",
    "parsing",
    "summarizing",
    "chunking",
    "classifying",
    "assigning_repository",
    "vectorizing",
    "analyzing",
    "generating_resources",
    "generating_graph",
    "publishing",
    "ready",
)

DOCUMENT_ANALYSIS_SCHEMA = {
    "type": "object",
    "properties": {
        "title": {"type": "string"},
        "concepts": {"type": "array", "items": {"type": "string"}, "maxItems": 12},
        "prerequisites": {"type": "array", "items": {"type": "string"}, "maxItems": 8},
        "learning_objectives": {"type": "array", "items": {"type": "string"}, "maxItems": 10},
        "difficulty": {"type": "string"},
        "estimated_minutes": {"type": "integer"},
    },
    "required": ["title", "concepts", "prerequisites", "learning_objectives"],
}

LEARNING_PACK_SCHEMA = {
    "type": "object",
    "properties": {
        "resources": {
            "type": "array",
            "maxItems": 3,
            "items": {
                "type": "object",
                "properties": {
                    "type": {"type": "string"},
                    "title": {"type": "string"},
                    "content": {"type": "string"},
                    "tags": {"type": "array", "items": {"type": "string"}},
                    "difficulty": {"type": "string"},
                },
                "required": ["type", "title", "content"],
            },
        },
        "questions": {
            "type": "array",
            "maxItems": 6,
            "items": {
                "type": "object",
                "properties": {
                    "title": {"type": "string"},
                    "content": {"type": "string"},
                    "question_type": {"type": "string"},
                    "options": {"type": "array", "items": {"type": "string"}},
                    "answer": {"type": "string"},
                    "explanation": {"type": "string"},
                    "difficulty": {"type": "string"},
                    "citations": {"type": "array", "items": {"type": "integer"}},
                },
                "required": ["title", "answer"],
            },
        },
    },
    "required": ["resources", "questions"],
}

LEARNING_RESOURCES_SCHEMA = {
    "type": "object",
    "properties": {"resources": LEARNING_PACK_SCHEMA["properties"]["resources"]},
    "required": ["resources"],
}

LEARNING_QUESTIONS_SCHEMA = {
    "type": "object",
    "properties": {"questions": LEARNING_PACK_SCHEMA["properties"]["questions"]},
    "required": ["questions"],
}

KNOWLEDGE_GRAPH_SCHEMA = {
    "type": "object",
    "properties": {
        "nodes": {
            "type": "array",
            "maxItems": 18,
            "items": {
                "type": "object",
                "properties": {
                    "key": {"type": "string"},
                    "label": {"type": "string"},
                    "type": {"type": "string"},
                    "description": {"type": "string"},
                    "importance": {"type": "number"},
                },
                "required": ["key", "label", "type"],
            },
        },
        "edges": {
            "type": "array",
            "maxItems": 28,
            "items": {
                "type": "object",
                "properties": {
                    "source_key": {"type": "string"},
                    "target_key": {"type": "string"},
                    "relation": {"type": "string"},
                    "label": {"type": "string"},
                    "evidence": {"type": "string"},
                },
                "required": ["source_key", "target_key", "relation"],
            },
        },
    },
    "required": ["nodes", "edges"],
}


class KnowledgePipeline:
    """Two-worker, checkpointed document-to-learning-material state machine."""

    stages = STAGES

    def __init__(
        self,
        repository,
        chatdoc,
        spark,
        publisher,
        *,
        concurrency: int = 2,
        poll_interval: float = 1.5,
        max_poll_attempts: int = 80,
        max_stage_attempts: int = 3,
        retry_delays: tuple[float, ...] = (0.5, 1.0),
    ):
        self.repository = repository
        self.chatdoc = chatdoc
        self.spark = spark
        self.publisher = publisher
        self.poll_interval = poll_interval
        self.max_poll_attempts = max_poll_attempts
        self.max_stage_attempts = max(1, max_stage_attempts)
        self.retry_delays = retry_delays
        self.classifier = SubjectClassifier(spark)
        self.queue: asyncio.Queue[int | None] = asyncio.Queue()
        self._queued: set[int] = set()
        self._active: set[int] = set()
        self._state_lock = asyncio.Lock()
        self._semaphore = asyncio.Semaphore(concurrency)
        self._workers: list[asyncio.Task] = []
        self.handlers: dict[str, Callable[[int], Awaitable[None]]] = {
            "uploading": self._upload,
            "parsing": self._parse,
            "summarizing": self._summarize,
            "chunking": self._chunk,
            "classifying": self._classify_subject,
            "assigning_repository": self._assign_repository,
            "vectorizing": self._vectorize,
            "analyzing": self._analyze,
            "generating_resources": self._generate_resources,
            "generating_graph": self._generate_graph,
            "publishing": self._publish,
            "ready": self._ready,
        }

    async def enqueue(self, job_id: int) -> bool:
        async with self._state_lock:
            if job_id in self._queued or job_id in self._active:
                return False
            self._queued.add(job_id)
            await self.queue.put(job_id)
            return True

    async def run(self, job_id: int) -> None:
        async with self._state_lock:
            if job_id in self._active:
                return
            self._active.add(job_id)
            self._queued.discard(job_id)
        try:
            async with self._semaphore:
                job = self.repository.claim_job(job_id)
                if not job:
                    return
                start_stage = getattr(job, "last_successful_stage", None) or job.stage
                try:
                    start = STAGES.index(start_stage)
                except ValueError:
                    start = 0
                try:
                    for stage in STAGES[start + 1 :]:
                        await self._execute_stage(stage, job.document_id, job.id)
                        self.repository.update_job_stage(
                            job.id, stage, checkpoint={"completed_stage": stage}
                        )
                except KnowledgeJobPaused:
                    pass
                except KnowledgeError as exc:
                    code, message, retryable = self._classify_error(exc)
                    self.repository.record_failure(
                        job.id,
                        error_code=code,
                        message=message,
                        retryable=retryable,
                    )
                except Exception:
                    self.repository.record_failure(
                        job.id,
                        error_code="internal_error",
                        message="知识资料处理出现内部错误，请重试。",
                        retryable=True,
                    )
        finally:
            async with self._state_lock:
                self._active.discard(job_id)

    async def _execute_stage(self, stage: str, document_id: int, job_id: int) -> None:
        for attempt in range(self.max_stage_attempts):
            try:
                await self.handlers[stage](document_id)
                return
            except XfyunTransientError:
                if attempt + 1 >= self.max_stage_attempts:
                    if stage == "classifying":
                        self.repository.save_classification(
                            document_id,
                            subject=None,
                            category=None,
                            confidence=0,
                            candidates=[],
                            evidence="AI 科目识别暂时不可用，请手动确认科目。",
                            language=None,
                        )
                        self.repository.pause_for_subject(job_id)
                        raise KnowledgeJobPaused()
                    raise
                delay = self.retry_delays[min(attempt, len(self.retry_delays) - 1)] if self.retry_delays else 0
                if delay:
                    await asyncio.sleep(delay)

    async def retry(self, job_id: int, *, run_immediately: bool = False) -> bool:
        if not self.repository.requeue_retryable_job(job_id):
            return False
        if run_immediately:
            await self.run(job_id)
        else:
            await self.enqueue(job_id)
        return True

    async def recover_pending(self) -> list[int]:
        if hasattr(self.repository, "requeue_recoverable_provider_failures"):
            self.repository.requeue_recoverable_provider_failures()
        job_ids = self.repository.recoverable_job_ids()
        for job_id in job_ids:
            await self.enqueue(job_id)
        return job_ids

    async def start_workers(self, count: int = 2) -> None:
        if self._workers:
            return
        await self.recover_pending()
        self._workers = [
            asyncio.create_task(self._worker(), name=f"knowledge-worker-{index + 1}")
            for index in range(count)
        ]

    async def stop_workers(self) -> None:
        workers, self._workers = self._workers, []
        for _ in workers:
            await self.queue.put(None)
        if workers:
            await asyncio.gather(*workers, return_exceptions=True)

    async def _worker(self) -> None:
        while True:
            job_id = await self.queue.get()
            try:
                if job_id is None:
                    return
                await self.run(job_id)
            finally:
                self.queue.task_done()

    @staticmethod
    def _classify_error(exc: KnowledgeError) -> tuple[str, str, bool]:
        if isinstance(exc, XfyunTransientError):
            return "provider_transient", "讯飞服务暂时不可用，任务可重试。", True
        if isinstance(exc, XfyunQuotaError):
            return "provider_quota", "讯飞服务额度不足或能力未开通。", False
        if isinstance(exc, (XfyunAuthorizationError, KnowledgeConfigurationError)):
            return "provider_authorization", "讯飞服务鉴权失败或能力未开通。", False
        return "provider_error", "讯飞服务处理失败。", False

    def _document(self, document_id: int):
        document = (
            self.repository.get_document_internal(document_id)
            if hasattr(self.repository, "get_document_internal")
            else self.repository.get_document(document_id, 1)
        )
        if not document:
            raise KnowledgeError("document not found")
        return document

    def _spark_for_document(self, document, *, task: str = "general"):
        if hasattr(self.spark, "for_model"):
            requested = getattr(document, "processing_model", None) or "lite"
            if requested == "hybrid":
                # Classification and grounded analysis are compact Lite jobs.
                # Questions and large graph contracts are measured hotspots.
                requested = "spark-x" if task in {"questions", "graph"} else "lite"
            return self.spark.for_model(requested)
        return self.spark

    async def _upload(self, document_id: int) -> None:
        document = self._document(document_id)
        if document.remote_file_id:
            return
        uploaded = await self.chatdoc.upload_document(
            document.file_name,
            bytes(document.file_content or b""),
            None,
        )
        self.repository.set_remote_document(
            document.id, uploaded.file_id, uploaded.parse_type
        )

    async def _wait_for_file_status(
        self,
        document_id: int,
        accepted: set[str],
        *,
        failed_is_terminal: bool = True,
    ) -> str:
        for _ in range(self.max_poll_attempts):
            document = self._document(document_id)
            statuses = await self.chatdoc.get_file_status([document.remote_file_id])
            status = statuses[0].status if statuses else "unknown"
            if status in accepted:
                return status
            if status == "failed" and failed_is_terminal:
                raise KnowledgeError("remote document processing failed")
            await asyncio.sleep(self.poll_interval)
        raise XfyunTransientError("remote document processing timed out")

    async def _parse(self, document_id: int) -> None:
        await self._wait_for_file_status(document_id, {"splited", "vectored"})

    async def _summarize(self, document_id: int) -> None:
        document = self._document(document_id)
        summary = await self.chatdoc.query_summary(document.remote_file_id)
        if summary.status == "unsummary":
            await self.chatdoc.start_summary(document.remote_file_id)
        for _ in range(self.max_poll_attempts):
            summary = await self.chatdoc.query_summary(document.remote_file_id)
            if summary.status == "done":
                self.repository.update_document_analysis(document.id, summary=summary.content)
                return
            if summary.status in {"failed", "illegal"}:
                raise KnowledgeError("remote summary failed")
            await asyncio.sleep(self.poll_interval)
        raise XfyunTransientError("remote summary timed out")

    async def _chunk(self, document_id: int) -> None:
        document = self._document(document_id)
        accepted = {"splited", "vectored"}
        statuses = await self.chatdoc.get_file_status([document.remote_file_id])
        if statuses and statuses[0].status in accepted:
            return
        try:
            await self.chatdoc.split_document(
                document.remote_file_id,
                chunk_size=1600,
                min_chunk_size=200,
            )
        except (XfyunAuthorizationError, XfyunQuotaError):
            raise
        except XfyunAPIError:
            await self._wait_for_file_status(
                document_id, accepted, failed_is_terminal=False
            )
            return
        await self._wait_for_file_status(
            document_id, accepted, failed_is_terminal=False
        )

    async def _classify_subject(self, document_id: int) -> None:
        document = self._document(document_id)
        if document.subject != PENDING_SUBJECT and document.subject_source == "user":
            return
        chunks = await self.chatdoc.list_chunks(document.remote_file_id)
        classification = await self.classifier.classify(
            document.file_name,
            document.summary or "",
            [chunk.content for chunk in chunks[:24]],
            spark=self._spark_for_document(document),
        )
        self.repository.save_classification(
            document.id,
            subject=classification.subject,
            category=classification.category,
            confidence=classification.confidence,
            candidates=classification.alternatives,
            evidence=classification.evidence,
            language=classification.language,
        )
        self._record_usage(document.id, classification.usage)
        if not classification.auto_confirm:
            job = self.repository.get_latest_job(document.id, document.user_id)
            self.repository.pause_for_subject(job.id)
            raise KnowledgeJobPaused()
        self.repository.confirm_subject_locally(
            document.id, document.user_id, classification.subject, source="ai"
        )

    async def _assign_repository(self, document_id: int) -> None:
        document = self._document(document_id)
        if document.subject == PENDING_SUBJECT:
            raise KnowledgeJobPaused("subject is not confirmed")
        repository = self.repository.get_repository(document.repository_id)
        if not repository.remote_repo_id:
            try:
                remote_repo_id = await self.chatdoc.create_repository(
                    repository.name,
                    description=f"{repository.subject} 学习资料",
                    tags=[repository.subject, "智能学习平台"],
                )
            except XfyunAPIError as exc:
                if str(getattr(exc, "code", "")) != "64001":
                    raise
                repository = self.repository.rename_repository(
                    repository.id,
                    f"{repository.name}-{uuid.uuid4().hex[:8]}",
                )
                remote_repo_id = await self.chatdoc.create_repository(
                    repository.name,
                    description=f"{repository.subject} 学习资料",
                    tags=[repository.subject, "智能学习平台"],
                )
            self.repository.set_remote_repository(repository.id, remote_repo_id)
            repository = self.repository.get_repository(repository.id)
        failed = await self.chatdoc.add_files_to_repository(
            repository.remote_repo_id, [document.remote_file_id]
        )
        if failed:
            raise XfyunTransientError("remote repository rejected document")

    async def _vectorize(self, document_id: int) -> None:
        document = self._document(document_id)
        statuses = await self.chatdoc.get_file_status([document.remote_file_id])
        if not statuses or statuses[0].status != "vectored":
            await self.chatdoc.vectorize([document.remote_file_id])
            await self._wait_for_file_status(document_id, {"vectored"})

    async def _analyze(self, document_id: int) -> None:
        document = self._document(document_id)
        chunks = await self.chatdoc.list_chunks(document.remote_file_id)
        self.repository.replace_chunks(
            document.id,
            document.user_id,
            [
                {
                    "index": chunk.index,
                    "content": chunk.content,
                    "remote_chunk_id": chunk.chunk_id,
                    "source_key": f"{document.remote_file_id}:{chunk.index}",
                    "metadata": chunk.metadata,
                }
                for chunk in chunks
            ],
        )
        spark = self._spark_for_document(document, task="analysis")
        excerpt_limit = 6500 if getattr(spark, "model_id", None) == "lite" else 48000
        excerpt = "\n\n".join(
            f"[分段 {chunk.index}] {chunk.content}" for chunk in chunks
        )[:excerpt_limit]
        result = await spark.structured(
            messages=[
                {
                    "role": "system",
                    "content": "你是课程知识工程师。只依据文档分段分析，不得补造事实；prerequisites 只能填写正文明确出现的前置知识，否则返回空数组。",
                },
                {"role": "user", "content": excerpt},
            ],
            tool_name="submit_document_analysis",
            schema=DOCUMENT_ANALYSIS_SCHEMA,
            thinking="auto",
            max_tokens=3000,
        )
        self.repository.update_document_analysis(document.id, analysis=result.data)
        self._record_usage(document.id, result.usage)

    async def _generate_resources(self, document_id: int) -> None:
        document = self._document(document_id)
        chunks = self.repository.list_chunks(document.id, document.user_id)
        context = {
            "summary": document.summary,
            "analysis": document.analysis,
            "source_chunks": [
                {"index": chunk.chunk_index, "content": chunk.content}
                for chunk in chunks[:20]
            ],
        }
        spark = self._spark_for_document(document, task="resources")
        resource_result = await spark.structured(
            messages=[
                {
                    "role": "system",
                    "content": "只生成不超过3份可直接学习的精简资料。每份正文不超过500字，结论需能回溯到分段编号。",
                },
                {"role": "user", "content": json.dumps(context, ensure_ascii=False)},
            ],
            tool_name="submit_learning_pack",
            schema=LEARNING_RESOURCES_SCHEMA,
            thinking="auto",
            max_tokens=2200,
        )
        question_spark = self._spark_for_document(document, task="questions")
        question_result = await question_spark.structured(
            messages=[
                {
                    "role": "system",
                    "content": "只生成不超过6道私有练习题。题目必须依据分段，答案与解析简短，每题都给出 citations 分段编号。",
                },
                {"role": "user", "content": json.dumps(context, ensure_ascii=False)},
            ],
            tool_name="submit_learning_pack",
            schema=LEARNING_QUESTIONS_SCHEMA,
            thinking="auto",
            max_tokens=2200,
        )
        analysis = dict(document.analysis or {})
        analysis["learning_pack"] = {
            "resources": list(resource_result.data.get("resources") or [])[:3],
            "questions": list(question_result.data.get("questions") or [])[:6],
        }
        self.repository.update_document_analysis(document.id, analysis=analysis)
        self._record_usage(document.id, resource_result.usage)
        self._record_usage(document.id, question_result.usage)

    async def _generate_graph(self, document_id: int) -> None:
        document = self._document(document_id)
        chunks = self.repository.list_chunks(document.id, document.user_id)
        context = {
            "analysis": document.analysis,
            "chunks": [
                {"index": chunk.chunk_index, "content": chunk.content}
                for chunk in chunks[:30]
            ],
        }
        result = await self._spark_for_document(document, task="graph").structured(
            messages=[
                {
                    "role": "system",
                    "content": "抽取不超过18个核心概念及不超过28条关系。节点 label 必须是正文中原样出现的学科术语；禁止把“前置、组成、关系、方法、概念”等关系词单独当节点。键名稳定，不得产生孤立伪概念。",
                },
                {"role": "user", "content": json.dumps(context, ensure_ascii=False)},
            ],
            tool_name="submit_knowledge_graph",
            schema=KNOWLEDGE_GRAPH_SCHEMA,
            thinking="auto",
            max_tokens=3000,
        )
        blocked_labels = {"前置", "组成", "关系", "方法", "概念", "应用"}
        nodes = [
            item for item in list(result.data.get("nodes") or [])
            if isinstance(item, dict)
            and str(item.get("key") or "").strip()
            and str(item.get("label") or "").strip() not in blocked_labels
        ]
        valid_keys = {str(item.get("key")) for item in nodes}
        edges = [
            item for item in list(result.data.get("edges") or [])
            if isinstance(item, dict)
            and str(item.get("source_key")) in valid_keys
            and str(item.get("target_key")) in valid_keys
            and str(item.get("source_key")) != str(item.get("target_key"))
        ]
        self.repository.replace_graph(
            document.id,
            document.user_id,
            nodes,
            edges,
        )
        self._record_usage(document.id, result.usage)

    async def _publish(self, document_id: int) -> None:
        document = self._document(document_id)
        for method_name in ("publish_resources", "publish_questions", "publish_graph"):
            result = getattr(self.publisher, method_name)(document.id, document.user_id)
            if inspect.isawaitable(result):
                await result

    async def _ready(self, document_id: int) -> None:
        return None

    def _record_usage(self, document_id: int, usage) -> None:
        self.repository.add_token_usage(
            document_id,
            provider="spark",
            prompt_tokens=usage.prompt_tokens,
            completion_tokens=usage.completion_tokens,
            total_tokens=usage.total_tokens,
        )
