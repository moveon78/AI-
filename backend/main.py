from fastapi import FastAPI, Depends, HTTPException, Request, status, UploadFile, File, Form
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse, StreamingResponse
from sqlalchemy.orm import Session
from sqlalchemy import case, func, text
from passlib.context import CryptContext
from datetime import datetime, timedelta
from typing import List, Optional
import json
import csv
import io
import random
import re
import uuid
from pathlib import Path
import zipfile
import shutil
import subprocess
import tempfile

from database import (
    get_db, init_db, SessionLocal, User, Question, QuestionBank, PracticeRecord, LearningProgress, LearningDiagnosis, ReviewTask, ReviewHistory,
    StudentProfile, LearningPath, GeneratedResource, ImportRecord,
    CourseMaterial, KnowledgeChunk, AgentWorkflowLog, LearningEvaluation, ChatConversation, WrongQuestion, TutorAttachment,
    KnowledgeTree, KnowledgeCard, KnowledgeCardMessage, TutorKnowledgeCard, KnowledgeGraphAnnotation
)
from question_bank_seed import ensure_extended_question_bank, backfill_question_categories, infer_question_category
from schemas import (
    UserCreate, UserLogin, UserResponse,
    QuestionCreate, QuestionResponse, QuestionWithAnswer,
    PracticeSubmit, PracticeResponse, ReviewTaskCreate, ReviewAnswerCheck, ReviewSubmit,
    LearningProgressResponse
)
from agents.orchestrator import orchestrator
from agents.safety_agent import SafetyAgent
from agents.base import XFYunServiceError, ai_client
from review_scheduler import ReviewScheduler
from question_grading import answer_display, canonical_answer_data, grade_question, normalize_question_type as normalize_question_type_value
from learning_analytics import VALID_DIMENSIONS, VALID_RANGE_KEYS, build_learning_analytics
from learning_path_service import (
    build_direct_directory_scope,
    build_directory_outline,
    get_owned_directory,
    merge_unfinished_stages,
    normalize_stage,
)

app = FastAPI(title="智能刷题学习平台 - 多智能体版")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
safety_checker = SafetyAgent()
review_scheduler = ReviewScheduler()


@app.exception_handler(XFYunServiceError)
async def handle_xfyun_service_error(_: Request, exc: XFYunServiceError):
    return JSONResponse(status_code=503, content={"detail": str(exc)})


@app.get("/api/integrations/xfyun/status")
def get_xfyun_integration_status():
    """Report configuration state only; credentials are never exposed."""
    return ai_client.status()


def _serialize_knowledge_graph_annotation(item: KnowledgeGraphAnnotation) -> dict:
    return {
        "id": item.id,
        "course_key": item.course_key,
        "entry_key": item.entry_key,
        "entry_type": item.entry_type,
        "payload": item.payload or {},
        "source": item.source,
        "confidence": round(float(item.confidence or 0), 2),
        "review_status": item.review_status,
        "created_at": item.created_at.isoformat() if item.created_at else None,
        "updated_at": item.updated_at.isoformat() if item.updated_at else None,
    }


@app.get("/api/knowledge-graph/{user_id}/annotations")
def get_knowledge_graph_annotations(user_id: int, course_key: str, db: Session = Depends(get_db)):
    items = db.query(KnowledgeGraphAnnotation).filter(
        KnowledgeGraphAnnotation.user_id == user_id,
        KnowledgeGraphAnnotation.course_key == course_key,
        KnowledgeGraphAnnotation.review_status != "rejected",
    ).order_by(KnowledgeGraphAnnotation.updated_at.desc()).all()
    return {"items": [_serialize_knowledge_graph_annotation(item) for item in items]}


@app.post("/api/knowledge-graph/{user_id}/annotations")
def upsert_knowledge_graph_annotation(user_id: int, body: dict, db: Session = Depends(get_db)):
    course_key = str(body.get("course_key") or "").strip()
    entry_key = str(body.get("entry_key") or "").strip()
    entry_type = str(body.get("entry_type") or "node").strip()
    if not course_key or not entry_key or entry_type not in {"node", "relation"}:
        raise HTTPException(status_code=400, detail="请提供课程、节点或关系标识")
    if not db.query(User.id).filter(User.id == user_id).first():
        raise HTTPException(status_code=404, detail="用户不存在")
    item = db.query(KnowledgeGraphAnnotation).filter(
        KnowledgeGraphAnnotation.user_id == user_id,
        KnowledgeGraphAnnotation.course_key == course_key,
        KnowledgeGraphAnnotation.entry_key == entry_key,
    ).first()
    if not item:
        item = KnowledgeGraphAnnotation(user_id=user_id, course_key=course_key, entry_key=entry_key)
        db.add(item)
    item.entry_type = entry_type
    item.payload = body.get("payload") if isinstance(body.get("payload"), dict) else {}
    item.source = str(body.get("source") or "AI 生成")[:300]
    item.confidence = max(0.0, min(float(body.get("confidence") or 0.5), 1.0))
    requested_status = str(body.get("review_status") or "pending_review")
    item.review_status = requested_status if requested_status in {"pending_review", "approved", "rejected"} else "pending_review"
    item.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(item)
    return _serialize_knowledge_graph_annotation(item)

FALLBACK_RECOMMENDATION_LIBRARY = {
    "Python": {
        "starter_topics": ["变量与数据类型", "列表与字典", "函数与参数", "循环与条件判断", "异常处理"],
        "route_steps": ["先完成基础语法题", "再做集合与函数题", "最后进入综合编程题"],
        "resources": ["从 10 道简单单选开始", "配合 1 份讲解文档", "完成 1 次列表与函数专项练习"],
    },
    "数学": {
        "starter_topics": ["函数基础", "方程与不等式", "数列", "导数入门", "概率基础"],
        "route_steps": ["先做公式识别题", "再做计算题", "最后做综合应用题"],
        "resources": ["优先补公式卡片", "每天做 8-10 道基础题", "错题单独复算一遍"],
    },
    "英语": {
        "starter_topics": ["基础语法", "高频词汇", "时态", "从句", "阅读理解"],
        "route_steps": ["先做语法判断题", "再做词汇填空题", "最后做短文理解"],
        "resources": ["先刷高频语法点", "整理 20 个高频词组", "每天完成 1 组阅读题"],
    },
    "物理": {
        "starter_topics": ["受力分析", "运动学", "电学基础", "能量守恒", "热学基础"],
        "route_steps": ["先做概念判断题", "再做公式代入题", "最后做情境综合题"],
        "resources": ["优先完成受力与运动专题", "边画图边做题", "错题按公式来源复盘"],
    },
    "化学": {
        "starter_topics": ["元素与化学式", "化学方程式", "酸碱盐", "氧化还原", "实验基础"],
        "route_steps": ["先做概念记忆题", "再做方程式配平题", "最后做实验分析题"],
        "resources": ["先背常见反应规律", "每天 1 组基础选择题", "整理易混元素符号"],
    },
    "数据结构": {
        "starter_topics": ["数组与链表", "栈与队列", "树与遍历", "查找与排序", "图基础"],
        "route_steps": ["先做复杂度判断题", "再做结构特性题", "最后做算法应用题"],
        "resources": ["先刷数组/链表入门题", "配合 1 份排序总结", "把复杂度单独做成表"],
    },
}


def build_recommendation_fallback(subject: str, stats: dict | None = None, weak_points: list | None = None):
    library = FALLBACK_RECOMMENDATION_LIBRARY.get(subject) or {
        "starter_topics": ["基础概念", "核心方法", "典型题型", "综合应用"],
        "route_steps": ["先基础", "再专项", "后综合"],
        "resources": ["先完成基础题", "配合讲解资源", "整理错题本"],
    }
    weak_points = weak_points or []
    stats = stats or {}
    total_questions = int(stats.get("total_questions", 0) or 0)
    accuracy_rate = float(stats.get("accuracy_rate", 0) or 0)
    starter_topics = library["starter_topics"][:]
    random.shuffle(starter_topics)
    route_steps = library["route_steps"][:]
    random.shuffle(route_steps)
    resources = library["resources"][:]
    random.shuffle(resources)

    if total_questions > 0:
        level_text = "继续强化"
        if accuracy_rate >= 0.8:
            level_text = "进入进阶提升"
        elif accuracy_rate < 0.6:
            level_text = "先回补基础"
        recommendation = (
            f"你在 {subject} 已完成 {total_questions} 道练习，当前正确率约为 {accuracy_rate * 100:.1f}%。"
            f" 建议本周先{level_text}：优先处理 {('、'.join(weak_points[:3])) if weak_points else starter_topics[0]}，"
            f" 然后按“{route_steps[0]} -> {route_steps[1]} -> {route_steps[2]}”推进。"
            f" 每次练习后挑 2 道错题做复盘，配合 {resources[0]}。"
        )
        mode = "progress_based"
    else:
        recommendation = (
            f"你在 {subject} 还没有正式做题记录，我先给你一条适合起步的推荐路线。"
            f" 建议先从 {starter_topics[0]} 和 {starter_topics[1]} 入手，"
            f" 按“{route_steps[0]} -> {route_steps[1]} -> {route_steps[2]}”推进。"
            f" 今天可以直接执行：{resources[0]}，完成后再开始第一轮专项练习。"
        )
        mode = "starter_route"

    return {
        "mode": mode,
        "recommendations": recommendation,
        "weak_points": weak_points,
        "route_topics": starter_topics[:3],
        "route_steps": route_steps[:3],
        "resource_suggestions": resources[:3],
        "has_progress": total_questions > 0,
    }


STOPWORDS = {
    "the", "and", "for", "with", "this", "that", "from", "into", "about",
    "一个", "一种", "以及", "如果", "因为", "所以", "进行", "通过", "可以",
    "需要", "相关", "学习", "知识", "内容", "学生", "课程"
}


def extract_keywords(text: str, limit: int = 12) -> list:
    words = re.findall(r"[A-Za-z][A-Za-z0-9_]{2,}|[\u4e00-\u9fff]{2,}", text or "")
    scores = {}
    for word in words:
        normalized = word.lower()
        if normalized in STOPWORDS or len(normalized) < 2:
            continue
        scores[normalized] = scores.get(normalized, 0) + 1
    return [word for word, _ in sorted(scores.items(), key=lambda item: item[1], reverse=True)[:limit]]


def extract_chapters(text: str) -> list:
    chapters = []
    for match in re.finditer(r"(?m)^(#{1,4})\s+(.+)$", text or ""):
        chapters.append({"title": match.group(2).strip(), "level": len(match.group(1)), "offset": match.start()})
    if not chapters:
        for match in re.finditer(r"(?m)^第[一二三四五六七八九十\d]+[章节讲]\s*[:：]?\s*(.+)$", text or ""):
            chapters.append({"title": match.group(0).strip(), "level": 1, "offset": match.start()})
    if not chapters:
        chapters.append({"title": "全文", "level": 1, "offset": 0})
    return chapters[:80]


def chunk_material_text(text: str, chapters: list, chunk_size: int = 900, overlap: int = 120) -> list:
    clean = re.sub(r"\n{3,}", "\n\n", (text or "").strip())
    if not clean:
        return []
    chunks = []
    chapter_index = 0
    start = 0
    while start < len(clean):
        end = min(start + chunk_size, len(clean))
        if end < len(clean):
            paragraph_break = clean.rfind("\n\n", start, end)
            if paragraph_break > start + 300:
                end = paragraph_break
        while chapter_index + 1 < len(chapters) and chapters[chapter_index + 1]["offset"] <= start:
            chapter_index += 1
        content = clean[start:end].strip()
        if content:
            chunks.append({
                "chapter_title": chapters[chapter_index]["title"] if chapters else "全文",
                "content": content,
                "keywords": extract_keywords(content)
            })
        if end >= len(clean):
            break
        start = max(end - overlap, start + 1)
    return chunks


def decode_text_file(content: bytes) -> str:
    for encoding in ("utf-8-sig", "utf-8", "gb18030"):
        try:
            return content.decode(encoding)
        except UnicodeDecodeError:
            continue
    return content.decode("utf-8", errors="ignore")


def extract_upload_text(filename: str, content: bytes) -> tuple[str, str]:
    lowered = (filename or "").lower()
    if lowered.endswith(".pdf"):
        try:
            from pypdf import PdfReader
            reader = PdfReader(io.BytesIO(content))
            pages = [page.extract_text() or "" for page in reader.pages]
            return "\n\n".join(pages).strip(), "pdf"
        except Exception as exc:
            raise HTTPException(status_code=400, detail=f"PDF解析失败: {exc}")
    if lowered.endswith(".md") or lowered.endswith(".markdown"):
        return decode_text_file(content), "markdown"
    if lowered.endswith(".txt"):
        return decode_text_file(content), "txt"
    if lowered.endswith(".docx") or lowered.endswith(".pptx"):
        try:
            with zipfile.ZipFile(io.BytesIO(content)) as archive:
                names = [name for name in archive.namelist() if name.endswith(".xml") and (
                    name.startswith("word/") or name.startswith("ppt/slides/")
                )]
                xml_text = "\n".join(archive.read(name).decode("utf-8", errors="ignore") for name in names)
            plain = re.sub(r"<[^>]+>", " ", xml_text)
            plain = re.sub(r"\s+", " ", plain).strip()
            return plain, "docx" if lowered.endswith(".docx") else "pptx"
        except Exception as exc:
            raise HTTPException(status_code=400, detail=f"Office 文档解析失败: {exc}")
    raise HTTPException(status_code=400, detail="仅支持 .md / .markdown / .txt / .pdf / .docx / .pptx 课程资料")


def search_knowledge_chunks(db: Session, user_id: int | None, query: str,
                            subject: str | None = None, limit: int = 5) -> list:
    tokens = set(extract_keywords(query, 16))
    if query:
        tokens.update([part.lower() for part in re.findall(r"[A-Za-z0-9_]+|[\u4e00-\u9fff]{2,}", query)])
    q = db.query(KnowledgeChunk)
    if user_id:
        q = q.filter(KnowledgeChunk.user_id == user_id)
    if subject:
        q = q.filter(KnowledgeChunk.subject == subject)
    candidates = q.order_by(KnowledgeChunk.created_at.desc()).limit(500).all()
    ranked = []
    for chunk in candidates:
        haystack = f"{chunk.source_title} {chunk.chapter_title or ''} {chunk.content}".lower()
        keywords = set((chunk.keywords or []))
        score = sum(3 for token in tokens if token in keywords)
        score += sum(1 for token in tokens if token and token in haystack)
        if subject and chunk.subject == subject:
            score += 2
        if score > 0:
            ranked.append((score, chunk))
    ranked.sort(key=lambda item: item[0], reverse=True)
    return [chunk for _, chunk in ranked[:limit]]


def serialize_citations(chunks: list) -> list:
    citations = []
    for chunk in chunks:
        citations.append({
            "chunk_id": chunk.id,
            "material_id": chunk.material_id,
            "title": chunk.source_title,
            "chapter": chunk.chapter_title,
            "subject": chunk.subject,
            "snippet": (chunk.content or "")[:180]
        })
    return citations


def build_rag_context(chunks: list) -> str:
    if not chunks:
        return ""
    parts = ["以下是课程知识库检索到的可引用资料，请优先基于这些资料回答，并在必要处标注来源："]
    for index, chunk in enumerate(chunks, start=1):
        parts.append(
            f"[资料{index}] 标题：{chunk.source_title}；章节：{chunk.chapter_title or '未分章'}；"
            f"内容：{(chunk.content or '')[:900]}"
        )
    return "\n\n".join(parts)


async def get_chatdoc_ready_file_ids(db: Session, user_id: int | None,
                                     subject: str | None = None) -> list[str]:
    """Return only ChatDoc documents that have finished vectorization."""
    if not user_id or not ai_client.chatdoc_configured:
        return []
    query = db.query(CourseMaterial).filter(
        CourseMaterial.user_id == user_id,
        CourseMaterial.chatdoc_file_id.isnot(None)
    )
    if subject:
        query = query.filter(CourseMaterial.subject == subject)
    materials = query.order_by(CourseMaterial.updated_at.desc()).limit(12).all()
    ready_ids = []
    changed = False
    for material in materials:
        try:
            remote_status = await ai_client.get_document_status(material.chatdoc_file_id)
        except XFYunServiceError:
            continue
        if material.chatdoc_status != remote_status:
            material.chatdoc_status = remote_status
            changed = True
        if remote_status.lower() == "vectored":
            ready_ids.append(material.chatdoc_file_id)
    if changed:
        db.commit()
    return ready_ids


def add_workflow_log(db: Session, workflow_id: str, user_id: int | None,
                     scenario: str, step_name: str, agent_name: str,
                     input_summary: str = "", output_summary: str = "",
                     citations: list | None = None, status: str = "completed"):
    db.add(AgentWorkflowLog(
        workflow_id=workflow_id,
        user_id=user_id,
        scenario=scenario,
        step_name=step_name,
        agent_name=agent_name,
        status=status,
        input_summary=input_summary[:1000] if input_summary else "",
        output_summary=output_summary[:1000] if output_summary else "",
        citations=citations or []
    ))


def derive_resource_status(progress_percent: int) -> str:
    if progress_percent >= 100:
        return "completed"
    if progress_percent > 0:
        return "in_progress"
    return "active"


def normalize_evaluation_payload(evaluation: dict | None, quick_stats: dict | None = None) -> dict:
    payload = dict(evaluation or {})
    quick = quick_stats or {}
    dimensions = payload.get("dimensions")
    if not isinstance(dimensions, dict):
        dimensions = {}
    quick_dimensions = quick.get("dimensions") if isinstance(quick.get("dimensions"), dict) else {}

    def as_number(value, default=0.0):
        try:
            return float(value)
        except Exception:
            return float(default)

    def as_text(value, default=""):
        if value is None:
            return default
        if isinstance(value, (dict, list)):
            return json.dumps(value, ensure_ascii=False, indent=2)
        text = str(value).strip()
        return text or default

    def as_list(value):
        if isinstance(value, list):
            return [str(item).strip() for item in value if str(item).strip()]
        if isinstance(value, str) and value.strip():
            return [item.strip("- ").strip() for item in re.split(r"[\n,;；]", value) if item.strip()]
        return []

    normalized = {
        "overall_score": as_number(payload.get("overall_score"), quick.get("overall_score", 0)),
        "dimensions": {
            "accuracy_score": as_number(dimensions.get("accuracy_score"), quick_dimensions.get("accuracy_score", 0)),
            "efficiency_score": as_number(dimensions.get("efficiency_score"), quick_dimensions.get("efficiency_score", 0)),
            "stability_score": as_number(dimensions.get("stability_score"), quick_dimensions.get("stability_score", 0)),
            "progress_score": as_number(dimensions.get("progress_score"), quick_dimensions.get("progress_score", 0)),
            "coverage_score": as_number(dimensions.get("coverage_score"), quick_dimensions.get("coverage_score", 0)),
        },
        "strengths": as_list(payload.get("strengths") or quick.get("strengths")),
        "weaknesses_to_address": as_list(payload.get("weaknesses_to_address") or quick.get("weaknesses_to_address")),
        "specific_feedback": as_text(payload.get("specific_feedback"), quick.get("specific_feedback", "")),
        "next_focus_recommendations": as_list(payload.get("next_focus_recommendations") or quick.get("next_focus_recommendations")),
        "motivational_message": as_text(payload.get("motivational_message"), quick.get("motivational_message", "继续努力！")),
    }

    if normalized["overall_score"] <= 0:
        dim_values = list(normalized["dimensions"].values())
        if any(score > 0 for score in dim_values):
            normalized["overall_score"] = round(sum(dim_values) / len(dim_values), 1)

    return normalized


def normalize_chat_messages(messages: list | None) -> list:
    normalized = []
    for message in messages or []:
        if not isinstance(message, dict):
            continue
        role = str(message.get("role", "")).strip()
        content = message.get("content", "")
        if role not in {"assistant", "user", "system"}:
            continue
        normalized.append({
            "role": role,
            "content": str(content or "").strip(),
            "citations": message.get("citations") or [],
            "workflow_id": message.get("workflow_id") or None
        })
    return normalized


def extract_json_payload(text: str):
    cleaned = (text or "").strip()
    cleaned = re.sub(r"```(?:json)?", "", cleaned, flags=re.IGNORECASE).replace("```", "").strip()
    cleaned = cleaned.replace("“", '"').replace("”", '"').replace("‘", '"').replace("’", '"')
    cleaned = cleaned.replace("：", ":")
    candidates = [cleaned]
    for pattern in (r"\[[\s\S]*\]", r"\{[\s\S]*\}"):
        match = re.search(pattern, cleaned)
        if match:
            candidates.insert(0, match.group(0))
    expanded_candidates = []
    for candidate in candidates:
        expanded_candidates.append(candidate)
        repaired = re.sub(r'""([A-Za-z0-9_\u4e00-\u9fff]+)"\s*:', r'"\1":', candidate)
        repaired = re.sub(r",(\s*[}\]])", r"\1", repaired)
        if repaired != candidate:
            expanded_candidates.append(repaired)
    for candidate in expanded_candidates:
        try:
            return json.loads(candidate)
        except Exception:
            continue
    return None


def normalize_learning_path_payload(path: dict | None) -> dict:
    payload = dict(path or {})
    embedded = None

    for field in ("description", "title"):
        value = payload.get(field)
        if isinstance(value, str):
            parsed = extract_json_payload(value)
            if isinstance(parsed, dict) and any(key in parsed for key in ("stages", "title", "description", "total_estimated_hours")):
                embedded = parsed
                break

    def as_text(value, default=""):
        if value is None:
            return default
        if isinstance(value, (dict, list)):
            return json.dumps(value, ensure_ascii=False, indent=2)
        text = str(value).strip()
        return text or default

    def as_float(value, default=0.0):
        try:
            return float(value)
        except Exception:
            return float(default)

    def as_list(value):
        if isinstance(value, list):
            return [str(item).strip() for item in value if str(item).strip()]
        if isinstance(value, str) and value.strip():
            return [item.strip("- ").strip() for item in re.split(r"[\n,;；]", value) if item.strip()]
        return []

    if embedded:
        if embedded.get("title"):
            payload["title"] = embedded.get("title")
        if embedded.get("description"):
            payload["description"] = embedded.get("description")
        if embedded.get("stages") is not None:
            payload["stages"] = embedded.get("stages")
        if embedded.get("total_estimated_hours") is not None:
            payload["total_estimated_hours"] = embedded.get("total_estimated_hours")
        if embedded.get("adaptation_rules") is not None and not payload.get("adaptation_rules"):
            payload["adaptation_rules"] = embedded.get("adaptation_rules")

    raw_stages = payload.get("stages")
    if isinstance(raw_stages, str):
        parsed_stages = extract_json_payload(raw_stages)
        raw_stages = parsed_stages if isinstance(parsed_stages, list) else []

    normalized_stages = []
    for index, stage in enumerate(raw_stages or [], start=1):
        if isinstance(stage, str):
            parsed_stage = extract_json_payload(stage)
            stage = parsed_stage if isinstance(parsed_stage, dict) else {"name": stage}
        if not isinstance(stage, dict):
            continue
        normalized_stages.append({
            "stage": int(stage.get("stage") or index),
            "name": as_text(stage.get("name"), f"阶段 {index}"),
            "goals": as_list(stage.get("goals")),
            "topics": as_list(stage.get("topics")),
            "resources": as_list(stage.get("resources")),
            "estimated_hours": as_float(stage.get("estimated_hours"), 0.0),
            "prerequisites": as_list(stage.get("prerequisites")),
        })

    total_estimated_hours = as_float(payload.get("total_estimated_hours"), 0.0)
    if total_estimated_hours <= 0 and normalized_stages:
        total_estimated_hours = round(sum(stage.get("estimated_hours", 0.0) for stage in normalized_stages), 1)

    stage_count = len(normalized_stages)
    try:
        current_stage = int(payload.get("current_stage") or 1)
    except Exception:
        current_stage = 1
    if stage_count > 0:
        current_stage = max(1, min(current_stage, stage_count))
    else:
        current_stage = 1

    return {
        **payload,
        "title": as_text(payload.get("title"), "学习路径"),
        "description": as_text(payload.get("description"), ""),
        "stages": normalized_stages,
        "total_estimated_hours": total_estimated_hours,
        "current_stage": current_stage,
        "status": as_text(payload.get("status"), "active"),
    }


def normalize_question_type(value: str | None, fallback: str = "single_choice") -> str:
    return normalize_question_type_value(value, fallback)


def normalize_difficulty(value: str | None, fallback: str = "medium") -> str:
    text = str(value or fallback or "medium").strip().lower()
    aliases = {
        "简单": "easy",
        "中等": "medium",
        "困难": "hard",
    }
    return aliases.get(text, text if text in {"easy", "medium", "hard"} else fallback)


def normalize_choice_options(options, max_options: int = 4) -> list[str]:
    if not isinstance(options, list):
        return []
    normalized = []
    for index, raw in enumerate(options[:max_options]):
        text = str(raw or "").strip()
        if not text:
            continue
        text = re.sub(r"^[A-DＡ-Ｄa-d][\.\、\)\s:：-]*", "", text).strip()
        normalized.append(f"{chr(65 + index)}. {text}")
    return normalized


def normalize_correct_answer(answer, question_type: str) -> str:
    text = str(answer or "").strip().upper()
    if question_type == "single_choice":
        match = re.search(r"[A-D]", text)
        return match.group(0) if match else ""
    if question_type == "multiple_choice":
        picks = sorted({char for char in text if char in "ABCD"})
        return "".join(picks)
    return text


def build_fallback_question_item(subject: str, topic: str, difficulty: str, question_type: str, index: int) -> dict:
    normalized_type = normalize_question_type(question_type)
    normalized_difficulty = normalize_difficulty(difficulty)
    keywords = extract_keywords(topic, 6)
    core_topic = keywords[0] if keywords else (topic.strip() or "核心知识点")
    category = infer_question_category(subject, core_topic, topic)
    title_prefix = {
        "single_choice": "概念理解",
        "multiple_choice": "综合判断",
        "true_false": "正误判断",
        "fill_blank": "关键填空",
        "short_answer": "思路表达",
    }.get(normalized_type, "专项练习")
    focus_map = {
        "Python": "语法规则、运行机制与典型代码场景",
        "数学": "定义、条件、公式与推导关系",
        "英语": "语法、语义和固定搭配的使用场景",
        "物理": "概念辨析、公式条件与情境分析",
        "化学": "核心概念、反应规律与实验理解",
        "数据结构": "结构特性、时间复杂度与算法过程",
    }
    focus = focus_map.get(subject, "核心概念、适用条件与典型例题")

    if normalized_type == "single_choice":
        return {
            "title": f"{subject}·{core_topic}·{title_prefix}{index + 1}",
            "content": f"关于 {subject} 中“{core_topic}”的学习，下列说法最恰当的是？",
            "question_type": "single_choice",
            "difficulty": normalized_difficulty,
            "subject": subject,
            "category": category,
            "options": [
                f"A. 只要记住结论即可，不需要理解 {core_topic} 的应用条件",
                f"B. 需要结合 {focus} 来理解 {core_topic}，再配合题目练习巩固",
                f"C. {core_topic} 只会在特别偏门的题目中出现",
                f"D. 学习 {core_topic} 时可以完全跳过例题和错因分析",
            ],
            "correct_answer": "B",
            "explanation": f"{core_topic} 不适合只背结论。更有效的方式是把定义、条件、典型例题和错因放在一起理解，再通过练习形成稳定掌握。"
        }
    if normalized_type == "multiple_choice":
        return {
            "title": f"{subject}·{core_topic}·{title_prefix}{index + 1}",
            "content": f"关于 {subject} 中“{core_topic}”的高效复习方式，下列哪些说法更合理？",
            "question_type": "multiple_choice",
            "difficulty": normalized_difficulty,
            "subject": subject,
            "category": category,
            "options": [
                f"A. 先明确 {core_topic} 的定义和适用条件",
                f"B. 完全脱离题目，只背一个固定模板即可",
                f"C. 结合典型例题与错题复盘理解 {core_topic}",
                f"D. 遇到变化题型时直接放弃分析",
            ],
            "correct_answer": "AC",
            "explanation": f"学习 {core_topic} 时，先抓住定义和条件，再通过例题、变式题和错题复盘进行迁移，通常比机械套模板更稳。"
        }
    if normalized_type == "fill_blank":
        return {
            "title": f"{subject}·{core_topic}·{title_prefix}{index + 1}",
            "content": f"学习 {subject} 中“{core_topic}”时，通常应先明确它的 ______ 、适用条件和典型例题。",
            "question_type": "fill_blank",
            "difficulty": normalized_difficulty,
            "subject": subject,
            "category": category,
            "options": None,
            "correct_answer": "定义",
            "answer_config": {"blanks": [{"answers": ["定义"]}]},
            "explanation": f"无论是 {core_topic} 还是其它知识点，先抓住定义，再看条件和例题，学习路径会更清晰。"
        }
    if normalized_type == "true_false":
        return {
            "title": f"{subject}·{core_topic}·{title_prefix}{index + 1}",
            "content": f"判断：学习“{core_topic}”时，只记结论而不理解适用条件也能稳定解决变式题。",
            "question_type": "true_false",
            "difficulty": normalized_difficulty,
            "subject": subject,
            "category": category,
            "options": None,
            "correct_answer": "false",
            "explanation": f"错误。学习 {core_topic} 时必须同时理解概念、适用条件和典型例题，才能处理变式题。"
        }
    return {
        "title": f"{subject}·{core_topic}·{title_prefix}{index + 1}",
        "content": f"请围绕 {subject} 中“{core_topic}”说明：它的核心概念是什么？应如何判断适用场景？学习时最容易犯的错误有哪些？",
        "question_type": "short_answer",
        "difficulty": normalized_difficulty,
        "subject": subject,
        "category": category,
        "options": None,
        "correct_answer": f"示例要点：先说明 {core_topic} 的核心定义，再概括其适用条件，最后结合一个典型易错点说明如何避免误用。",
        "answer_config": {
            "reference_answer": f"说明 {core_topic} 的核心定义、适用条件和一个典型易错点。",
            "rubric": [
                {"point": "核心定义", "score": 2},
                {"point": "适用条件", "score": 2},
                {"point": "易错点", "score": 1},
            ],
            "total_score": 5,
        },
        "explanation": f"这类问答题重点不在唯一措辞，而在是否能把 {core_topic} 的定义、条件、例题和易错点讲清楚。"
    }


def merge_generated_question_item(item, subject: str, topic: str, difficulty: str, question_type: str, index: int) -> dict:
    fallback = build_fallback_question_item(subject, topic, difficulty, question_type, index)
    if not isinstance(item, dict):
        return fallback

    merged = fallback.copy()
    # 用户已经在界面明确选择题型，模型偶尔返回其它题型时必须按该选择补全，
    # 否则生成数量会被前端题型筛选隐藏，表现为“选 5 道只看到 2 道”。
    merged_type = normalize_question_type(question_type, fallback["question_type"])
    merged["question_type"] = merged_type
    merged["difficulty"] = normalize_difficulty(item.get("difficulty"), fallback["difficulty"])
    merged["title"] = str(item.get("title") or fallback["title"])[:200]
    merged["content"] = str(item.get("content") or fallback["content"]).strip()
    merged["subject"] = str(item.get("subject") or subject or fallback["subject"]).strip() or fallback["subject"]
    merged["category"] = str(
        item.get("category")
        or infer_question_category(subject, merged["title"], merged["content"])
        or fallback["category"]
    )[:120]
    merged["explanation"] = str(item.get("explanation") or fallback["explanation"]).strip()
    merged["type_config"] = item.get("type_config") if isinstance(item.get("type_config"), dict) else fallback.get("type_config")
    merged["answer_config"] = item.get("answer_config") if isinstance(item.get("answer_config"), dict) else fallback.get("answer_config")

    if merged_type in {"single_choice", "multiple_choice"}:
        normalized_options = normalize_choice_options(item.get("options"))
        merged["options"] = normalized_options if normalized_options else fallback["options"]
        merged["correct_answer"] = normalize_correct_answer(item.get("correct_answer"), merged_type) or fallback["correct_answer"]
    else:
        merged["options"] = None
        merged["correct_answer"] = str(item.get("correct_answer") or fallback["correct_answer"]).strip()
        if merged_type == "fill_blank" and not merged.get("answer_config"):
            merged["answer_config"] = {"blanks": [{"answers": [merged["correct_answer"]]}]}

    if not merged["content"]:
        merged["content"] = fallback["content"]
    if not merged["correct_answer"]:
        merged["correct_answer"] = fallback["correct_answer"]

    return merged


def get_or_create_conversation(db: Session, user_id: int, scenario: str,
                               conversation_key: str | None = None,
                               title: str | None = None,
                               subject: str | None = None,
                               context_summary: str | None = None,
                               initial_messages: list | None = None,
                               extra: dict | None = None) -> ChatConversation:
    query = db.query(ChatConversation).filter(
        ChatConversation.user_id == user_id,
        ChatConversation.scenario == scenario
    )
    if conversation_key is None:
        query = query.filter(ChatConversation.conversation_key.is_(None))
    else:
        query = query.filter(ChatConversation.conversation_key == conversation_key)
    conversation = query.order_by(ChatConversation.updated_at.desc()).first()
    if conversation:
        if title:
            conversation.title = title
        if subject:
            conversation.subject = subject
        if context_summary:
            conversation.context_summary = context_summary[:1000]
        if extra:
            merged_extra = dict(conversation.extra or {})
            merged_extra.update(extra)
            conversation.extra = merged_extra
        return conversation

    conversation = ChatConversation(
        user_id=user_id,
        scenario=scenario,
        conversation_key=conversation_key,
        subject=subject,
        title=title,
        context_summary=(context_summary or "")[:1000] or None,
        messages=normalize_chat_messages(initial_messages),
        extra=extra or {}
    )
    db.add(conversation)
    db.flush()
    return conversation


# --- 题目知识探索树 ---

MAX_KNOWLEDGE_CARD_CHILDREN = 5
TUTOR_KNOWLEDGE_CARD_SUMMARY_LIMIT = 120
TUTOR_KNOWLEDGE_CARD_MATERIAL_LIMIT = 16000


def _normalize_tutor_card_messages(raw_messages) -> list[dict]:
    messages = []
    for item in raw_messages if isinstance(raw_messages, list) else []:
        if not isinstance(item, dict):
            continue
        role = str(item.get("role") or "").strip()
        content = str(item.get("content") or "").strip()
        if role not in {"user", "assistant"} or not content:
            continue
        messages.append({"role": role, "content": content})
    return messages


def _tutor_card_material(messages: list[dict]) -> str:
    if not messages:
        return ""
    prepared_messages = []
    for index, item in enumerate(messages, start=1):
        role_label = "学生" if item["role"] == "user" else "AI 导师"
        label = f"第 {index} 轮 {role_label}："
        prepared_messages.append((label, re.sub(r"\s+", " ", item["content"]).strip()))
    reserved_length = sum(len(label) for label, _ in prepared_messages) + max(0, len(prepared_messages) - 1)
    max_per_message = max(1, (TUTOR_KNOWLEDGE_CARD_MATERIAL_LIMIT - reserved_length) // len(prepared_messages))
    parts = []
    for label, content in prepared_messages:
        if len(content) > max_per_message:
            content = f"{content[:max_per_message - 1]}…"
        parts.append(f"{label}{content}")
    return "\n".join(parts)


def _serialize_tutor_knowledge_card(card: TutorKnowledgeCard, include_source: bool = False) -> dict:
    payload = {
        "id": card.id,
        "conversation_key": card.conversation_key,
        "subject": card.subject or "",
        "title": card.title or "本轮知识概括",
        "summary": card.summary or "",
        "keywords": card.keywords or [],
        "created_at": str(card.created_at),
        "updated_at": str(card.updated_at),
    }
    if include_source:
        payload["source_messages"] = card.source_messages or []
    return payload


async def _build_tutor_knowledge_card_metadata(messages: list[dict], subject: str) -> dict:
    material = _tutor_card_material(messages)
    title_hint = f"{subject} · 本轮知识概括" if subject else "本轮知识概括"
    metadata = _knowledge_metadata(material, title_hint)
    try:
        prompt = (
            "请根据下面完整的 AI 辅导问答，生成一张简短学习知识卡片。"
            "必须综合所有轮次，不要只复述最后一句。只输出 JSON："
            "title（不超过18字）、keywords（1-3个字符串）、summary（不超过120字）。\n\n"
            f"会话记录：\n{material}"
        )
        result = await ai_client.chat("你是学习内容整理助手。", prompt, temperature=0.2)
        parsed = extract_json_payload(result) or {}
        if isinstance(parsed, dict):
            title = str(parsed.get("title") or "").strip()
            summary = str(parsed.get("summary") or "").strip()
            raw_keywords = parsed.get("keywords")
            if title:
                metadata["title"] = title[:48]
            if summary:
                metadata["summary"] = summary
            if isinstance(raw_keywords, list):
                keywords = [str(item).strip() for item in raw_keywords if str(item).strip()]
                if keywords:
                    metadata["keywords"] = keywords[:3]
    except Exception:
        pass
    metadata["summary"] = re.sub(r"\s+", " ", metadata["summary"]).strip()[:TUTOR_KNOWLEDGE_CARD_SUMMARY_LIMIT]
    metadata["title"] = str(metadata["title"] or "本轮知识概括").strip()[:48] or "本轮知识概括"
    metadata["keywords"] = list(metadata.get("keywords") or [])[:3]
    return metadata


def _tutor_card_query(db: Session, user_id: int, conversation_key: str | None):
    query = db.query(TutorKnowledgeCard).filter(TutorKnowledgeCard.user_id == user_id)
    if conversation_key is None:
        return query.filter(TutorKnowledgeCard.conversation_key.is_(None))
    return query.filter(TutorKnowledgeCard.conversation_key == conversation_key)


@app.post("/api/tutor/knowledge-cards")
async def create_tutor_knowledge_card(body: dict, db: Session = Depends(get_db)):
    user_id = int(body.get("user_id") or 0)
    if not user_id or not db.query(User.id).filter(User.id == user_id).first():
        raise HTTPException(status_code=404, detail="用户不存在")
    messages = _normalize_tutor_card_messages(body.get("messages"))
    if not any(item["role"] == "user" for item in messages) or not any(item["role"] == "assistant" for item in messages):
        raise HTTPException(status_code=400, detail="请先完成至少一轮问答后再生成知识卡片")

    conversation_key = str(body.get("conversation_key") or "").strip() or None
    subject = str(body.get("subject") or "").strip()[:80] or None
    metadata = await _build_tutor_knowledge_card_metadata(messages, subject or "")
    card = TutorKnowledgeCard(
        user_id=user_id,
        conversation_key=conversation_key,
        subject=subject,
        title=metadata["title"],
        summary=metadata["summary"],
        keywords=metadata["keywords"],
        source_messages=messages,
    )
    db.add(card)
    db.commit()
    db.refresh(card)
    return {"card": _serialize_tutor_knowledge_card(card, include_source=True)}


@app.get("/api/tutor/knowledge-cards")
def list_tutor_knowledge_cards(user_id: int, conversation_key: Optional[str] = None, db: Session = Depends(get_db)):
    cards = _tutor_card_query(db, user_id, conversation_key).order_by(
        TutorKnowledgeCard.updated_at.desc(), TutorKnowledgeCard.id.desc()
    ).all()
    return {"cards": [_serialize_tutor_knowledge_card(card) for card in cards]}


@app.delete("/api/tutor/knowledge-cards/{card_id}")
def delete_tutor_knowledge_card(card_id: int, user_id: int, db: Session = Depends(get_db)):
    card = db.query(TutorKnowledgeCard).filter(
        TutorKnowledgeCard.id == card_id,
        TutorKnowledgeCard.user_id == user_id,
    ).first()
    if not card:
        raise HTTPException(status_code=404, detail="知识卡片不存在或无权访问")
    db.delete(card)
    db.commit()
    return {"deleted_id": card_id}


def _knowledge_metadata(text_value: str, title_hint: str = "") -> dict:
    clean = re.sub(r"\s+", " ", str(text_value or "")).strip()
    keywords = extract_keywords(clean, 3)
    title = (title_hint or "").strip()
    if not title:
        first_sentence = re.split(r"[。！？.!?]\s*", clean)[0].strip()
        title = first_sentence[:22] if first_sentence else "知识探索"
    return {
        "title": title[:48] or "知识探索",
        "keywords": keywords[:3],
        "summary": clean[:180] or "围绕当前知识点继续深入探索。"
    }


def _serialize_knowledge_card(card: KnowledgeCard, latest_message: KnowledgeCardMessage | None = None) -> dict:
    return {
        "id": card.id,
        "tree_id": card.tree_id,
        "question_id": card.question_id,
        "parent_id": card.parent_id,
        "title": card.title or "知识探索",
        "summary": card.summary or "",
        "keywords": card.keywords or [],
        "source_content": card.source_content or "",
        "source_message_id": card.source_message_id,
        "depth": card.depth or 0,
        "child_count": card.child_count or 0,
        "sort_order": card.sort_order or 0,
        "status": card.status or "active",
        "created_at": str(card.created_at),
        "updated_at": str(card.updated_at),
        "has_unanswered_question": bool(latest_message and latest_message.role == "user"),
    }


def _get_user_tree(db: Session, user_id: int, question_id: int) -> KnowledgeTree | None:
    return db.query(KnowledgeTree).filter(
        KnowledgeTree.user_id == user_id,
        KnowledgeTree.question_id == question_id
    ).first()


def _get_user_card(db: Session, card_id: int, user_id: int) -> KnowledgeCard:
    card = db.query(KnowledgeCard).filter(
        KnowledgeCard.id == card_id,
        KnowledgeCard.user_id == user_id,
        KnowledgeCard.deleted_at.is_(None)
    ).first()
    if not card:
        raise HTTPException(status_code=404, detail="知识卡片不存在或无权访问")
    return card


def _next_card_sequence(db: Session, card_id: int) -> int:
    last = db.query(KnowledgeCardMessage).filter(
        KnowledgeCardMessage.card_id == card_id
    ).order_by(KnowledgeCardMessage.sequence.desc()).first()
    return (last.sequence if last else 0) + 1


def _root_card_messages(raw_messages, fallback_content: str) -> list[dict]:
    """Normalize the source follow-up conversation for a root knowledge card."""
    result = []
    for item in raw_messages if isinstance(raw_messages, list) else []:
        if not isinstance(item, dict):
            continue
        role = str(item.get("role") or "").strip()
        content = str(item.get("content") or "").strip()
        if role not in {"user", "assistant"} or not content:
            continue
        result.append({
            "role": role,
            "content": content,
            "citations": item.get("citations") if isinstance(item.get("citations"), list) else [],
            "status": "failed" if item.get("status") == "failed" else "completed",
        })
    return result or [{"role": "assistant", "content": fallback_content, "citations": [], "status": "completed"}]


def _save_root_card_messages(db: Session, card_id: int, user_id: int, messages: list[dict]) -> None:
    for sequence, item in enumerate(messages, start=1):
        db.add(KnowledgeCardMessage(
            card_id=card_id, user_id=user_id, role=item["role"], content=item["content"],
            sequence=sequence, context_snapshot="题后复盘对话（根节点）",
            citations=item.get("citations") or [], status=item.get("status") or "completed",
        ))


def _card_descendants(db: Session, root_id: int, user_id: int) -> list[KnowledgeCard]:
    pending = [root_id]
    result = []
    while pending:
        current_id = pending.pop()
        children = db.query(KnowledgeCard).filter(
            KnowledgeCard.parent_id == current_id,
            KnowledgeCard.user_id == user_id,
            KnowledgeCard.deleted_at.is_(None)
        ).all()
        result.extend(children)
        pending.extend(child.id for child in children)
    return result


def _build_card_context(db: Session, card: KnowledgeCard) -> str:
    question = db.query(Question).filter(Question.id == card.question_id).first()
    root = db.query(KnowledgeCard).filter(KnowledgeCard.id == card.tree.root_node_id).first()
    parent_summary = card.parent.summary if card.parent else ""
    recent = db.query(KnowledgeCardMessage).filter(
        KnowledgeCardMessage.card_id == card.id
    ).order_by(KnowledgeCardMessage.sequence.desc()).limit(6).all()
    recent.reverse()
    history = "\n".join(
        f"{'学习者' if item.role == 'user' else 'AI'}：{(item.content or '')[:800]}"
        for item in recent
    )
    return "\n\n".join(part for part in [
        f"原题：{question.title if question else ''}\n题干：{question.content if question else ''}\n标准答案：{question.correct_answer if question else ''}\n标准解析：{question.explanation if question else ''}",
        f"原始 AI 详解：{(root.source_content if root else '')[:1400]}",
        f"父卡片摘要：{parent_summary[:500]}",
        f"当前卡片来源：{(card.source_content or '')[:1200]}",
        f"当前卡片摘要：{(card.summary or '')[:500]}\n关键词：{'、'.join(card.keywords or [])}",
        f"当前分支最近对话：\n{history}"
    ] if part)


def _tree_payload(db: Session, tree: KnowledgeTree) -> dict:
    cards = db.query(KnowledgeCard).filter(
        KnowledgeCard.tree_id == tree.id,
        KnowledgeCard.deleted_at.is_(None)
    ).order_by(KnowledgeCard.depth, KnowledgeCard.sort_order, KnowledgeCard.id).all()
    latest_by_card = {}
    if cards:
        for message in db.query(KnowledgeCardMessage).filter(
            KnowledgeCardMessage.card_id.in_([card.id for card in cards])
        ).order_by(KnowledgeCardMessage.card_id, KnowledgeCardMessage.sequence.desc()).all():
            latest_by_card.setdefault(message.card_id, message)
    return {
        "id": tree.id,
        "question_id": tree.question_id,
        "root_node_id": tree.root_node_id,
        "last_viewed_card_id": tree.last_viewed_card_id,
        "created_at": str(tree.created_at),
        "updated_at": str(tree.updated_at),
        "cards": [_serialize_knowledge_card(card, latest_by_card.get(card.id)) for card in cards]
    }

@app.on_event("startup")
async def startup_event():
    init_db()
    db = next(get_db())
    if db.query(Question).count() == 0:
        sample_questions = [
            # ==================== Python（15题）====================
            Question(
                title="Python基础：列表操作",
                content="以下哪个方法可以在列表末尾添加元素？",
                question_type="single_choice", difficulty="easy", subject="Python",
                options=json.dumps(["A. insert()", "B. append()", "C. extend()", "D. add()"]),
                correct_answer="B", explanation="append()方法用于在列表末尾添加单个元素"
            ),
            Question(
                title="Python：字典遍历",
                content="以下哪种方式可以同时获取字典的键和值？",
                question_type="single_choice", difficulty="easy", subject="Python",
                options=json.dumps(["A. for k in d:", "B. for v in d.values():", "C. for k,v in d.items():", "D. for k,v in d.keys():"]),
                correct_answer="C", explanation="dict.items()返回键值对的元组迭代器"
            ),
            Question(
                title="Python：装饰器",
                content="关于Python装饰器，下列说法正确的是？",
                question_type="single_choice", difficulty="hard", subject="Python",
                options=json.dumps(["A. 装饰器只能接收一个参数", "B. 装饰器本质上是一个返回函数的高阶函数", "C. 装饰器不能嵌套使用", "D. 装饰器只能用于类的方法"]),
                correct_answer="B", explanation="装饰器是接受函数作为参数并返回新函数的高阶函数，支持嵌套和带参"
            ),
            Question(
                title="Python：生成器与yield",
                content="yield关键字在Python中的作用是什么？",
                question_type="single_choice", difficulty="medium", subject="Python",
                options=json.dumps(["A. 终止函数执行", "B. 返回一个生成器对象", "C. 定义匿名函数", "D. 抛出异常"]),
                correct_answer="B", explanation="yield将普通函数变为生成器函数，每次调用next()时从yield处恢复"
            ),
            Question(
                title="Python：GIL锁",
                content="什么是GIL（全局解释器锁）？",
                question_type="single_choice", difficulty="hard", subject="Python",
                options=json.dumps(["A. 用于保护数据库连接的锁", "B. 同一时刻只允许一个线程执行Python字节码的互斥锁", "C. 文件读写时的排他锁", "D. 网络请求的并发控制"]),
                correct_answer="B", explanation="GIL是CPython解释器的机制，使得同一时刻只有一个线程能执行Python字节码，多线程无法利用多核CPU进行CPU密集型计算"
            ),
            Question(
                title="Python：异常处理",
                content="try-except-finally中finally块一定会执行吗？",
                question_type="single_choice", difficulty="medium", subject="Python",
                options=json.dumps(["A. 是的，除非程序被强制终止", "B. 只有发生异常时才执行", "C. 只有没发生异常时才执行", "D. 永远不会执行"]),
                correct_answer="A", explanation="finally块无论是否发生异常都会执行，除非进程被kill或系统崩溃"
            ),
            Question(
                title="Python：列表推导式",
                content="[x*2 for x in range(5) if x%2==0] 的结果是什么？",
                question_type="single_choice", difficulty="easy", subject="Python",
                options=json.dumps(["A. [0,2,4,6,8]", "B. [0,4,8]", "C. [1,3,5,7,9]", "D. [2,4,6,8]"]),
                correct_answer="B", explanation="range(5)产生[0,1,2,3,4]，过滤偶数后为[0,2,4]，乘2得[0,4,8]"
            ),
            Question(
                title="Python：深拷贝vs浅拷贝",
                content="copy.deepcopy()和copy.copy()的主要区别是什么？",
                question_type="single_choice", difficulty="medium", subject="Python",
                options=json.dumps(["A. 没有区别", "B. deepcopy递归复制所有嵌套对象，copy只复制顶层引用", "C. copy更快但功能相同", "D. deepcopy只能用于基本类型"]),
                correct_answer="B", explanation="浅拷贝只复制容器本身，内部元素仍是引用；深拷贝递归创建所有对象的独立副本"
            ),
            Question(
                title="Python：__init__ vs __new__",
                content="__new__和__init__的区别是什么？",
                question_type="single_choice", difficulty="hard", subject="Python",
                options=json.dumps(["A. 完全相同", "B. __new__负责创建实例并返回，__init__负责初始化已创建的实例", "C. __init__先于__new__执行", "D. __new__只能用于元类"]),
                correct_answer="B", explanation="__new__是构造方法，负责分配内存和返回实例；__init__是初始化方法，在实例创建后设置属性"
            ),
            Question(
                title="Python：lambda表达式",
                content="lambda x,y: x+y 这个表达式的返回类型是什么？",
                question_type="fill_blank", difficulty="easy", subject="Python",
                options=None, correct_answer="function", explanation="lambda表达式返回的是一个函数对象"
            ),
            Question(
                title="Python：类变量vs实例变量",
                content="类变量和实例变量的主要区别是？",
                question_type="multiple_choice", difficulty="medium", subject="Python",
                options=json.dumps(["A. 类变量所有实例共享", "B. 实例变量每个实例独立", "C. 类变量通过self定义", "D. 实例变量修改不影响其他实例"]),
                correct_answer="ABD", explanation="类变量属于类本身，所有实例共享同一个值；实例变量属于各实例独立。类变量不在__init__中通过self定义"
            ),
            Question(
                title="Python：上下文管理器",
                content="实现上下文管理器需要定义哪两个特殊方法？",
                question_type="fill_blank", difficulty="medium", subject="Python",
                options=None, correct_answer="__enter__和__exit__", explanation="with语句会先调用__enter__获取资源，离开时自动调用__exit__释放资源"
            ),
            Question(
                title="Python：切片操作",
                content="s='Python', s[::-1]的结果是？",
                question_type="fill_blank", difficulty="easy", subject="Python",
                options=None, correct_answer="nohtyP", explanation="步长为-1表示反转序列"
            ),
            Question(
                title="Python：集合运算",
                content="{1,2,3} & {2,3,4}的结果是？",
                question_type="fill_blank", difficulty="easy", subject="Python",
                options=None, correct_answer="{2,3}", explanation="&运算符对集合求交集"
            ),
            Question(
                title="Python：闭包",
                content="关于闭包(closure)，以下说法正确的是？",
                question_type="single_choice", difficulty="hard", subject="Python",
                options=json.dumps(["A. 闭包只能包含一个外部变量", "B. 闭包是指引用了外部作用域变量的内部函数", "C. 闭包中的变量不能被修改", "D. Python不支持闭包"]),
                correct_answer="B", explanation="闭包是一个函数对象，它记住了其定义时所处作用域中的环境变量"
            ),

            # ==================== 数学（12题）====================
            Question(
                title="数学：二次方程",
                content="求解方程 x² - 5x + 6 = 0 的解",
                question_type="single_choice", difficulty="medium", subject="数学",
                options=json.dumps(["A. x=1或x=6", "B. x=2或x=3", "C. x=-2或x=-3", "D. x=1或x=5"]),
                correct_answer="B", explanation="使用因式分解：(x-2)(x-3)=0，所以x=2或x=3"
            ),
            Question(
                title="数学：三角函数",
                content="sin(30°)的值等于多少？",
                question_type="single_choice", difficulty="easy", subject="数学",
                options=json.dumps(["A. √2/2", "B. 1/2", "C. √3/2", "D. 1"]),
                correct_answer="B", explanation="30°角的正弦值为1/2"
            ),
            Question(
                title="数学：导数计算",
                content="f(x) = x³ + 2x² - x + 1，则f'(x) = ?",
                question_type="single_choice", difficulty="medium", subject="数学",
                options=json.dumps(["A. 3x² + 4x - 1", "B. 3x² + 2x - 1", "C. x³ + 4x - 1", "D. 3x³ + 4x² - x"]),
                correct_answer="A", explanation="根据幂次法则求导：d/dx(x^n)=nx^(n-1)，所以f'(x)=3x²+4x-1"
            ),
            Question(
                title="数学：概率论",
                content="掷一枚均匀硬币3次，恰好出现2次正面的概率是多少？",
                question_type="single_choice", difficulty="medium", subject="数学",
                options=json.dumps(["A. 1/8", "B. 3/8", "C. 1/2", "D. 3/4"]),
                correct_answer="B", explanation="C(3,2)×(1/2)³ = 3 × 1/8 = 3/8"
            ),
            Question(
                title="数学：矩阵运算",
                content="若A是3×2矩阵，B是2×4矩阵，则AB的维度是？",
                question_type="single_choice", difficulty="easy", subject="数学",
                options=json.dumps(["A. 2×3", "B. 3×4", "C. 4×3", "D. 无法相乘"]),
                correct_answer="B", explanation="矩阵乘法规则：m×n 与 n×p 相乘结果为 m×p，即3×4"
            ),
            Question(
                title="数学：极限",
                content="lim(x→0) sin(x)/x 的值是？",
                question_type="fill_blank", difficulty="medium", subject="数学",
                options=None, correct_answer="1", explanation="这是重要极限之一，当x趋近于0时sin(x)/x→1"
            ),
            Question(
                title="数学：等差数列",
                content="等差数列首项a₁=2，公差d=3，第10项a₁₀=?",
                question_type="fill_blank", difficulty="easy", subject="数学",
                options=None, correct_answer="29", explanation="通项公式 aₙ=a₁+(n-1)d=2+(10-1)×3=29"
            ),
            Question(
                title="数学：积分",
                content="∫(2x+1)dx 在区间[0,1]上的定积分值是？",
                question_type="single_choice", difficulty="medium", subject="数学",
                options=json.dumps(["A. 1", "B. 2", "C. 3", "D. 4"]),
                correct_answer="B", explanation="原函数F(x)=x²+x，定积分=F(1)-F(0)=(1+1)-(0+0)=2"
            ),
            Question(
                title="数学：向量点积",
                content="向量a=(1,2,3)与b=(4,-1,0)的点积a·b=?",
                question_type="fill_blank", difficulty="easy", subject="数学",
                options=None, correct_answer="2", explanation="点积公式：a·b=1×4+2×(-1)+3×0=4-2+0=2"
            ),
            Question(
                title="数学：排列组合",
                content="从5个人中选3人组成小组，有多少种选法？",
                question_type="single_choice", difficulty="easy", subject="数学",
                options=json.dumps(["A. 60", "B. 20", "C. 10", "D. 120"]),
                correct_answer="C", explanation="组合数 C(5,3)=5!/(3!×2!)=120/(6×2)=10"
            ),
            Question(
                title="数学：对数运算",
                content="log₂(8) + log₃(27) = ?",
                question_type="fill_blank", difficulty="easy", subject="数学",
                options=None, correct_answer="6", explanation="log₂(8)=3（因为2³=8），log₃(27)=3（因为3³=27），所以3+3=6"
            ),
            Question(
                title="数学：复数",
                content="(2+3i)(1-2i)的实部是多少？（i为虚数单位）",
                question_type="fill_blank", difficulty="medium", subject="数学",
                options=None, correct_answer="8", explanation="(2+3i)(1-2i)=2-4i+3i-6i²=2-i+6=8-i，实部为8"
            ),

            # ==================== 英语（10题）====================
            Question(
                title="英语：时态选择",
                content="I ___ to the park yesterday.",
                question_type="single_choice", difficulty="easy", subject="英语",
                options=json.dumps(["A. go", "B. goes", "C. went", "D. going"]),
                correct_answer="C", explanation="yesterday表示过去时间，应使用过去式went"
            ),
            Question(
                title="英语：虚拟语气",
                content="If I ___ you, I would accept the offer.",
                question_type="single_choice", difficulty="medium", subject="英语",
                options=json.dumps(["A. am", "B. was", "C. were", "D. be"]),
                correct_answer="C", explanation="虚拟语气中if从句表示与现在事实相反时，be动词统一用were"
            ),
            Question(
                title="英语：定语从句",
                content="The man ___ car was stolen called the police.",
                question_type="single_choice", difficulty="medium", subject="英语",
                options=json.dumps(["A. who", "B. whom", "C. whose", "D. which"]),
                correct_answer="C", explanation="whose表示所属关系，相当于the man's"
            ),
            Question(
                title="英语：非谓语动词",
                content="___ from the top of the hill, the city looks beautiful.",
                question_type="single_choice", difficulty="medium", subject="英语",
                options=json.dumps(["A. See", "B. Seeing", "C. Seen", "D. To see"]),
                correct_answer="C", explanation="city与see之间是被动关系，且位于句首作状语，用过去分词Seen"
            ),
            Question(
                title="英语：介词搭配",
                content="She is good ___ playing the piano.",
                question_type="fill_blank", difficulty="easy", subject="英语",
                options=None, correct_answer="at", explanation="be good at doing sth. 擅长做某事"
            ),
            Question(
                title="英语：冠词用法",
                content="___ United Nations was founded in 1945.",
                question_type="single_choice", difficulty="easy", subject="英语",
                options=json.dumps(["A. A", "B. An", "C. The", "D. /"]),
                correct_answer="C", explanation="专有名词前通常加the，如the UN, the USA"
            ),
            Question(
                title="英语：倒装句",
                content="Only when he arrived ___ that she had left.",
                question_type="single_choice", difficulty="hard", subject="英语",
                options=json.dumps(["A. he realized", "B. did he realize", "C. he did realize", "D. realizes he"]),
                correct_answer="B", explanation="Only+状语置于句首时主句需要部分倒装，助动词did提前"
            ),
            Question(
                title="英语：词汇辨析",
                content="The company has ___ a new policy to reduce carbon emissions.",
                question_type="single_choice", difficulty="medium", subject="英语",
                options=json.dumps(["A. adapted", "B. adopted", "C. adepted", "D. addicted"]),
                correct_answer="B", explanation="adopted意为\"采纳、采用\"；adapted意为\"适应\"；addicted意为\"上瘾的\""
            ),
            Question(
                title="英语：名词性从句",
                content="___ he will come is still uncertain.",
                question_type="single_choice", difficulty="medium", subject="英语",
                options=json.dumps(["A. That", "B. What", "C. Which", "D. If"]),
                correct_answer="A", explanation="that引导的主语从句，that不充当成分但不能省略"
            ),
            Question(
                title="英语：情态动词",
                content="You ___ have finished the work already; you started only an hour ago!",
                question_type="single_choice", difficulty="hard", subject="英语",
                options=json.dumps(["A. mustn't", "B. shouldn't", "C. can't", "D. needn't"]),
                correct_answer="C", explanation="can't have done表示对过去的否定推测，意为\"不可能已经做完\""
            ),

            # ==================== 物理（10题）====================
            Question(
                title="物理：牛顿第二定律",
                content="一个质量为2kg的物体受到10N的力，其加速度是多少？",
                question_type="fill_blank", difficulty="medium", subject="物理",
                options=None, correct_answer="5m/s²", explanation="根据F=ma，a=F/m=10/2=5m/s²"
            ),
            Question(
                title="物理：动能定理",
                content="一个2kg物体速度从4m/s增加到8m/s，动能变化量是多少焦耳？",
                question_type="single_choice", difficulty="medium", subject="物理",
                options=json.dumps(["A. 16J", "B. 24J", "C. 48J", "D. 64J"]),
                correct_answer="C", explanation="ΔEk = ½mv₂² - ½mv₁² = ½×2×64 - ½×2×16 = 64-16=48J"
            ),
            Question(
                title="物理：电磁感应",
                content="法拉第电磁感应定律的核心内容是什么？",
                question_type="single_choice", difficulty="hard", subject="物理",
                options=json.dumps(["A. 感应电流方向由楞次定律决定", "B. 感应电动势大小与磁通量变化率成正比", "C. 通电导线周围存在磁场", "D. 电荷间的作用力与距离平方成反比"]),
                correct_answer="B", explanation="法拉第电磁感应定律：ε=-dΦ/dt，感应电动势与磁通量变化率成正比"
            ),
            Question(
                title="物理：光的干涉",
                content="双缝干涉实验中，相邻亮条纹间距公式是？",
                question_type="fill_blank", difficulty="hard", subject="物理",
                options=None, correct_answer="Δx=Lλ/d", explanation="其中L为缝到屏距离，λ为波长，d为双缝间距"
            ),
            Question(
                title="物理：热力学第一定律",
                content="热力学第一定律的表达式 ΔU = Q + W 中，W代表什么？",
                question_type="single_choice", difficulty="medium", subject="物理",
                options=json.dumps(["A. 系统对外做功", "B. 外界对系统做功", "C. 功率", "D. 内能变化"]),
                correct_answer="B", explanation="在此约定下，Q为系统吸热，W为外界对系统做功，两者均使内能增加"
            ),
            Question(
                title="物理：简谐运动",
                content="弹簧振子的周期T与什么因素有关？",
                question_type="multiple_choice", difficulty="medium", subject="物理",
                options=json.dumps(["A. 振幅", "B. 弹簧劲度系数k", "C. 振子质量m", "D. 初始位置"]),
                correct_answer="BC", explanation="T=2π√(m/k)，仅取决于质量和劲度系数，与振幅无关（等时性）"
            ),
            Question(
                title="物理：理想气体状态方程",
                content="PV=nRT中R的理想气体常数值约为？",
                question_type="fill_blank", difficulty="easy", subject="物理",
                options=None, correct_answer="8.31 J/(mol·K)", explanation="R≈8.314 J/(mol·K) 或 0.082 L·atm/(mol·K)"
            ),
            Question(
                title="物理：相对论",
                content="狭义相对论的质能方程E=mc²中c的含义是？",
                question_type="single_choice", difficulty="hard", subject="物理",
                options=json.dumps(["A. 声速", "B. 光速", "C. 引力常数", "D. 电荷量"]),
                correct_answer="B", explanation="c是真空中的光速，约3×10⁸ m/s"
            ),
            Question(
                title="物理：电路分析",
                content="三个10Ω电阻并联后的总电阻是？",
                question_type="fill_blank", difficulty="easy", subject="物理",
                options=None, correct_answer="10/3 Ω 或约3.33Ω", explanation="并联电阻公式：1/R总=1/R1+1/R2+1/R3=3/10，R总=10/3Ω"
            ),
            Question(
                title="物理：动量守恒",
                content="一个静止的物体爆炸成两块，质量比为1:2，速度之比为？",
                question_type="single_choice", difficulty="medium", subject="物理",
                options=json.dumps(["A. 1:2", "B. 2:1", "C. 1:1", "D. 4:1"]),
                correct_answer="B", explanation="动量守恒：m₁v₁+m₂v₂=0 → m₁v₁=-m₂v₂ → |v₁/v₂|=m₂/m₁=2:1"
            ),

            # ==================== 化学（10题）====================
            Question(
                title="化学：元素周期表",
                content="氧元素的化学符号是什么？",
                question_type="fill_blank", difficulty="easy", subject="化学",
                options=None, correct_answer="O", explanation="氧元素的化学符号是O"
            ),
            Question(
                title="化学：氧化还原反应",
                content="在反应 2Na + Cl₂ → 2NaCl 中，Cl₂的作用是什么？",
                question_type="single_choice", difficulty="medium", subject="化学",
                options=json.dumps(["A. 还原剂", "B. 氧化剂", "C. 催化剂", "D. 溶剂"]),
                correct_answer="B", explanation="Cl₂中Cl的化合价从0降到-1，得到电子被还原，故Cl₂是氧化剂"
            ),
            Question(
                title="化学：摩尔概念",
                content="1摩尔水(H₂O)约含多少个分子？",
                question_type="fill_blank", difficulty="easy", subject="化学",
                options=None, correct_answer="6.02×10²³", explanation="阿伏伽德罗常数 NA ≈ 6.02×10²³ mol⁻¹"
            ),
            Question(
                title="化学：pH值",
                content="pH=3的溶液中H⁺浓度是pH=5溶液的多少倍？",
                question_type="single_choice", difficulty="medium", subject="化学",
                options=json.dumps(["A. 2倍", "B. 10倍", "C. 100倍", "D. 1000倍"]),
                correct_answer="C", explanation="pH每降低1个单位，H⁺浓度增大10倍。pH差2，浓度差100倍"
            ),
            Question(
                title="化学：有机化学命名",
                content="CH₃CH₂CH₃的系统命名是？",
                question_type="fill_blank", difficulty="easy", subject="化学",
                options=None, correct_answer="丙烷", explanation="3个碳原子的烷烃称为丙烷(propane)"
            ),
            Question(
                title="化学：化学平衡",
                content="勒夏特列原理的核心思想是什么？",
                question_type="single_choice", difficulty="medium", subject="化学",
                options=json.dumps(["A. 平衡永远不变", "B. 平衡会向减弱外界改变的方向移动", "C. 反应速率始终相等", "D. 催化剂改变平衡位置"]),
                correct_answer="B", explanation="改变条件时，平衡向抵消该改变的方向移动"
            ),
            Question(
                title="化学：离子方程式",
                content="HCl与NaOH中和反应的离子方程式是？",
                question_type="fill_blank", difficulty="easy", subject="化学",
                options=None, correct_answer="H⁺ + OH⁻ = H₂O", explanation="强酸强碱中和的本质是H⁺与OH⁻结合生成水"
            ),
            Question(
                title="化学：电化学",
                content="原电池中电子流动的方向是？",
                question_type="single_choice", difficulty="medium", subject="化学",
                options=json.dumps(["A. 从负极经外电路到正极", "B. 从正极经外电路到负极", "C. 通过电解质溶液", "D. 不流动"]),
                correct_answer="A", explanation="负极失电子，电子经外电路流向正极（得电子）"
            ),
            Question(
                title="化学：同分异构体",
                content="丁醇(C₄H₉OH)的同分异构体共有几种？",
                question_type="single_choice", difficulty="hard", subject="化学",
                options=json.dumps(["A. 2种", "B. 4种", "C. 6种", "D. 8种"]),
                correct_answer="B", explanation="丁基有4种异构体(-nBu, -iso-Bu, -sec-Bu, -tert-Bu)，每种对应一种丁醇"
            ),
            Question(
                title="化学：配位化合物",
                content="[Cu(NH₃)₄]SO₄中中心离子的配位数是？",
                question_type="fill_blank", difficulty="hard", subject="化学",
                options=None, correct_answer="4", explanation="Cu²⁺与4个NH₃配位形成配位数为4的配位络合物"
            ),

            # ==================== 数据结构与算法（8题）====================
            Question(
                title="数据结构：二叉树遍历",
                content="前序遍历结果是ABC，中序遍历结果是BAC的二叉树形态是？",
                question_type="single_choice", difficulty="medium", subject="数据结构",
                options=json.dumps(["A. 根节点只有左孩子", "B. 根节点只有右孩子", "C. 根节点有两个孩子", "D. 不存在这样的树"]),
                correct_answer="B", explanation="前序根-左-右=ABC，中序左-根-右=BAC，说明A是根，B在A左边，C在A右边"
            ),
            Question(
                title="算法：时间复杂度",
                content="快速排序的平均时间复杂度是？",
                question_type="single_choice", difficulty="easy", subject="数据结构",
                options=json.dumps(["A. O(n)", "B. O(n log n)", "C. O(n²)", "D. O(log n)"]),
                correct_answer="B", explanation="快排平均O(n log n)，最坏O(n²)"
            ),
            Question(
                title="数据结构：哈希表",
                content="解决哈希冲突的开链法（链地址法）的时间复杂度最坏情况是？",
                question_type="single_choice", difficulty="medium", subject="数据结构",
                options=json.dumps(["A. O(1)", "B. O(log n)", "C. O(n)", "D. O(n²)"]),
                correct_answer="C", explanation="最坏情况下所有元素冲突到同一个桶，退化为链表查找O(n)"
            ),
            Question(
                title="算法：动态规划",
                content="斐波那契数列第n项用动态规划的空间优化解法空间复杂度是？",
                question_type="single_choice", difficulty="medium", subject="数据结构",
                options=json.dumps(["A. O(1)", "B. O(n)", "C. O(log n)", "D. O(n²)"]),
                correct_answer="A", explanation="只需保存前两项即可，滚动数组优化后空间复杂度为O(1)"
            ),
            Question(
                title="数据结构：图论",
                content="有V个顶点E条边的无向图中，邻接矩阵存储需要的空间是？",
                question_type="single_choice", difficulty="easy", subject="数据结构",
                options=json.dumps(["A. O(V+E)", "B. O(V²)", "C. O(E)", "D. O(V×E)"]),
                correct_answer="B", explanation="邻接矩阵是V×V的二维数组，空间复杂度O(V²)"
            ),
            Question(
                title="算法：排序稳定性",
                content="以下哪个排序算法是稳定的？",
                question_type="multiple_choice", difficulty="medium", subject="数据结构",
                options=json.dumps(["A. 快速排序", "B. 归并排序", "C. 堆排序", "D. 插入排序"]),
                correct_answer="BD", explanation="归并排序和插入排序是稳定排序；快速排序和堆排序不稳定"
            ),
            Question(
                title="数据结构：栈的应用",
                content="表达式求值中，操作符栈的作用不包括？",
                question_type="single_choice", difficulty="easy", subject="数据结构",
                options=json.dumps(["A. 保存待处理的操作符", "B. 处理优先级关系", "C. 存储中间结果", "D. 存储操作数"]),
                correct_answer="D", explanation="操作符栈只处理操作符，操作数另外用操作数栈存储"
            ),
            Question(
                title="算法：贪心算法",
                content=" Huffman编码使用的策略是？",
                question_type="single_choice", difficulty="medium", subject="数据结构",
                options=json.dumps(["A. 分治法", "B. 贪心算法", "C. 回溯法", "D. 动态规划"]),
                correct_answer="B", explanation="Huffman编码每次合并频率最小的两个节点，是典型的贪心策略"
            )
        ]
        db.add_all(sample_questions)
        db.commit()
    ensure_extended_question_bank(db)
    backfill_question_categories(db)
    db.close()


# ========== 用户相关API ==========

@app.post("/api/register", response_model=UserResponse)
def register(user: UserCreate, db: Session = Depends(get_db)):
    if db.query(User).filter(User.username == user.username).first():
        raise HTTPException(status_code=400, detail="用户名已存在")
    if db.query(User).filter(User.email == user.email).first():
        raise HTTPException(status_code=400, detail="邮箱已被注册")
    hashed_password = pwd_context.hash(user.password)
    db_user = User(username=user.username, email=user.email, hashed_password=hashed_password)
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    return db_user

@app.post("/api/login")
def login(user: UserLogin, db: Session = Depends(get_db)):
    db_user = db.query(User).filter(User.username == user.username).first()
    if not db_user or not pwd_context.verify(user.password, db_user.hashed_password):
        raise HTTPException(status_code=401, detail="用户名或密码错误")
    return {"message": "登录成功", "user": {"id": db_user.id, "username": db_user.username, "email": db_user.email}}

@app.get("/api/users/{user_id}", response_model=UserResponse)
def get_user(user_id: int, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="用户不存在")
    return user


# ========== 题目相关API ==========

@app.get("/api/questions", response_model=List[QuestionResponse])
def get_questions(subject: Optional[str] = None, difficulty: Optional[str] = None,
                  category: Optional[str] = None,
                  question_type: Optional[str] = None,
                  question_bank_id: Optional[int] = None,
                  bank_scope: Optional[str] = None,
                  user_id: Optional[int] = None,
                  skip: int = 0, limit: int = 20, db: Session = Depends(get_db)):
    query = db.query(Question).filter(Question.deleted_at.is_(None))
    if subject:
        query = query.filter(Question.subject == subject)
    if difficulty:
        query = query.filter(Question.difficulty == difficulty)
    if category:
        query = query.filter(Question.category == category)
    if question_type:
        query = query.filter(Question.question_type == normalize_question_type(question_type))
    if bank_scope == "system":
        query = query.filter(Question.question_bank_id.is_(None))
    elif bank_scope == "custom":
        if not user_id:
            raise HTTPException(status_code=400, detail="请选择用户后查看自建题库")
        bank_ids = [item[0] for item in db.query(QuestionBank.id).filter(QuestionBank.user_id == user_id).all()]
        query = query.filter(Question.question_bank_id.in_(bank_ids) if bank_ids else False)
    if question_bank_id:
        bank = db.query(QuestionBank).filter(QuestionBank.id == question_bank_id).first()
        if not bank or not user_id or bank.user_id != user_id:
            raise HTTPException(status_code=404, detail="自建题库不存在或无权访问")
        query = query.filter(Question.question_bank_id == question_bank_id)
    if user_id:
        practiced_question_ids = db.query(PracticeRecord.question_id).filter(
            PracticeRecord.user_id == user_id
        )
        # 未练习题排在前面；每个分组内优先展示较新的题目，避免固定从同几道开始。
        query = query.order_by(
            case((Question.id.in_(practiced_question_ids), 1), else_=0),
            Question.id.desc()
        )
    else:
        query = query.order_by(Question.id.desc())
    return query.offset(skip).limit(limit).all()


def _serialize_question_bank(bank: QuestionBank, question_count: int = 0) -> dict:
    return {
        "id": bank.id,
        "name": bank.name,
        "subject": bank.subject,
        "topic": bank.topic or "",
        "difficulty": bank.difficulty,
        "question_type": bank.question_type,
        "parent_id": bank.parent_id,
        "node_type": bank.node_type or "bank",
        "question_count": question_count,
        "created_at": bank.created_at,
    }


def _active_user_bank(db: Session, node_id: int, user_id: int) -> QuestionBank:
    node = db.query(QuestionBank).filter(
        QuestionBank.id == node_id, QuestionBank.user_id == user_id, QuestionBank.deleted_at.is_(None)
    ).first()
    if not node:
        raise HTTPException(status_code=404, detail="题库目录不存在或无权访问")
    return node


def _user_bank_descendant_ids(db: Session, node_id: int, user_id: int) -> list[int]:
    nodes = db.query(QuestionBank.id, QuestionBank.parent_id).filter(QuestionBank.user_id == user_id).all()
    children = {}
    for child_id, parent_id in nodes:
        children.setdefault(parent_id, []).append(child_id)
    result, stack = [], [node_id]
    while stack:
        current = stack.pop()
        result.append(current)
        stack.extend(children.get(current, []))
    return result


def _build_bank_tree(nodes: list[QuestionBank], counts: dict[int, int]) -> list[dict]:
    node_map = {node.id: {**_serialize_question_bank(node, counts.get(node.id, 0)), "children": []} for node in nodes}
    roots = []
    for node in nodes:
        item = node_map[node.id]
        if node.parent_id and node.parent_id in node_map:
            node_map[node.parent_id]["children"].append(item)
        else:
            roots.append(item)
    def sort_items(items):
        items.sort(key=lambda item: (item["node_type"] != "directory", item["name"].lower(), item["id"]))
        for item in items:
            sort_items(item["children"])
    sort_items(roots)
    return roots


@app.get("/api/question-banks/tree")
def get_question_bank_tree(user_id: int, db: Session = Depends(get_db)):
    if not db.query(User.id).filter(User.id == user_id).first():
        raise HTTPException(status_code=404, detail="用户不存在")
    nodes = db.query(QuestionBank).filter(
        QuestionBank.user_id == user_id, QuestionBank.deleted_at.is_(None)
    ).all()
    node_ids = [node.id for node in nodes]
    counts = dict(db.query(Question.question_bank_id, func.count(Question.id)).filter(
        Question.question_bank_id.in_(node_ids) if node_ids else False,
        Question.deleted_at.is_(None)
    ).group_by(Question.question_bank_id).all()) if node_ids else {}
    return {"nodes": _build_bank_tree(nodes, counts)}


@app.get("/api/question-banks")
def get_user_question_banks(user_id: int, db: Session = Depends(get_db)):
    if not db.query(User.id).filter(User.id == user_id).first():
        raise HTTPException(status_code=404, detail="用户不存在")
    banks = db.query(QuestionBank).filter(
        QuestionBank.user_id == user_id, QuestionBank.deleted_at.is_(None)
    ).order_by(QuestionBank.id.desc()).all()
    counts = dict(db.query(Question.question_bank_id, func.count(Question.id)).filter(
        Question.question_bank_id.in_([bank.id for bank in banks]) if banks else False,
        Question.deleted_at.is_(None)
    ).group_by(Question.question_bank_id).all()) if banks else {}
    return {"banks": [_serialize_question_bank(bank, counts.get(bank.id, 0)) for bank in banks]}


@app.post("/api/question-banks")
async def create_question_bank(body: dict, db: Session = Depends(get_db)):
    user_id = int(body.get("user_id") or 0)
    name = str(body.get("name") or "").strip()
    subject = str(body.get("subject") or "").strip()
    topic = str(body.get("topic") or "").strip()
    difficulty = normalize_difficulty(body.get("difficulty"), "medium")
    question_type = normalize_question_type(body.get("question_type"), "single_choice")
    parent_id = body.get("parent_id")
    node_type = str(body.get("node_type") or "bank").strip().lower()
    generate_initial_questions = bool(body.get("generate_initial_questions"))
    count = max(1, min(int(body.get("count", 5) or 5), 10))

    if not db.query(User.id).filter(User.id == user_id).first():
        raise HTTPException(status_code=404, detail="用户不存在")
    if not name:
        raise HTTPException(status_code=400, detail="请输入题库名称")
    if not subject:
        raise HTTPException(status_code=400, detail="请选择科目")
    if node_type not in {"directory", "bank"}:
        raise HTTPException(status_code=400, detail="目录类型无效")
    if parent_id is not None:
        parent_id = int(parent_id)
        _active_user_bank(db, parent_id, user_id)

    bank = QuestionBank(
        user_id=user_id, name=name[:80], subject=subject[:80], parent_id=parent_id, node_type=node_type, topic=topic[:120] or None,
        difficulty=difficulty, question_type=question_type
    )
    db.add(bank)
    db.flush()

    generated_count = 0
    if generate_initial_questions and node_type == "bank":
        result = await generate_ai_questions({
            "user_id": user_id,
            "subject": subject,
            "topic": topic or name,
            "difficulty": difficulty,
            "question_type": question_type,
            "count": count,
            "question_bank_id": bank.id,
        }, db)
        generated_count = len(result.get("questions") or [])
    else:
        db.commit()
    db.refresh(bank)
    return {
        "bank": _serialize_question_bank(bank, generated_count),
        "generated_count": generated_count,
        "message": f"已创建题库“{bank.name}”" + (f"，并生成 {generated_count} 道题目" if generated_count else "")
    }


@app.patch("/api/question-banks/{node_id}")
def update_question_bank_node(node_id: int, body: dict, db: Session = Depends(get_db)):
    user_id = int(body.get("user_id") or 0)
    node = _active_user_bank(db, node_id, user_id)
    if "name" in body:
        name = str(body.get("name") or "").strip()
        if not name:
            raise HTTPException(status_code=400, detail="名称不能为空")
        node.name = name[:80]
    if "parent_id" in body:
        parent_id = body.get("parent_id")
        if parent_id is None:
            node.parent_id = None
        else:
            parent_id = int(parent_id)
            if parent_id == node.id or parent_id in _user_bank_descendant_ids(db, node.id, user_id):
                raise HTTPException(status_code=400, detail="不能移动到自身或子目录中")
            _active_user_bank(db, parent_id, user_id)
            node.parent_id = parent_id
    node.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(node)
    return {"node": _serialize_question_bank(node)}


@app.delete("/api/question-banks/{node_id}")
def delete_question_bank_node(node_id: int, user_id: int, db: Session = Depends(get_db)):
    _active_user_bank(db, node_id, user_id)
    descendant_ids = _user_bank_descendant_ids(db, node_id, user_id)
    deleted_at = datetime.utcnow()
    db.query(QuestionBank).filter(QuestionBank.id.in_(descendant_ids)).update(
        {QuestionBank.deleted_at: deleted_at}, synchronize_session=False
    )
    question_count = db.query(Question).filter(
        Question.question_bank_id.in_(descendant_ids), Question.deleted_at.is_(None)
    ).update({Question.deleted_at: deleted_at}, synchronize_session=False)
    db.commit()
    return {"deleted_count": len(descendant_ids), "question_count": question_count}


@app.get("/api/question-banks/trash")
def get_question_bank_trash(user_id: int, db: Session = Depends(get_db)):
    nodes = db.query(QuestionBank).filter(
        QuestionBank.user_id == user_id, QuestionBank.deleted_at.is_not(None)
    ).order_by(QuestionBank.deleted_at.desc()).all()
    deleted_ids = {node.id for node in nodes}
    roots = [node for node in nodes if not node.parent_id or node.parent_id not in deleted_ids]
    return {"items": [_serialize_question_bank(node) for node in roots]}


@app.post("/api/question-banks/{node_id}/restore")
def restore_question_bank_node(node_id: int, body: dict, db: Session = Depends(get_db)):
    user_id = int(body.get("user_id") or 0)
    node = db.query(QuestionBank).filter(
        QuestionBank.id == node_id, QuestionBank.user_id == user_id, QuestionBank.deleted_at.is_not(None)
    ).first()
    if not node:
        raise HTTPException(status_code=404, detail="回收站中未找到该题库")
    descendant_ids = _user_bank_descendant_ids(db, node_id, user_id)
    db.query(QuestionBank).filter(QuestionBank.id.in_(descendant_ids)).update(
        {QuestionBank.deleted_at: None, QuestionBank.updated_at: datetime.utcnow()}, synchronize_session=False
    )
    question_count = db.query(Question).filter(Question.question_bank_id.in_(descendant_ids)).update(
        {Question.deleted_at: None}, synchronize_session=False
    )
    db.commit()
    return {"restored_count": len(descendant_ids), "question_count": question_count}


@app.post("/api/questions/{question_id}/move")
def move_question_to_bank(question_id: int, body: dict, db: Session = Depends(get_db)):
    user_id = int(body.get("user_id") or 0)
    target_id = int(body.get("target_id") or 0)
    target = _active_user_bank(db, target_id, user_id)
    question = db.query(Question).filter(Question.id == question_id, Question.deleted_at.is_(None)).first()
    if not question:
        raise HTTPException(status_code=404, detail="题目不存在")
    if not question.question_bank_id:
        raise HTTPException(status_code=403, detail="系统题目不可移动")
    _active_user_bank(db, question.question_bank_id, user_id)
    question.question_bank_id = target.id
    db.commit()
    return {"question_id": question.id, "target_id": target.id}

@app.get("/api/questions/{question_id}", response_model=QuestionResponse)
def get_question(question_id: int, db: Session = Depends(get_db)):
    question = db.query(Question).filter(Question.id == question_id, Question.deleted_at.is_(None)).first()
    if not question:
        raise HTTPException(status_code=404, detail="题目不存在")
    return question

@app.get("/api/questions/{question_id}/full", response_model=QuestionWithAnswer)
def get_question_with_answer(question_id: int, db: Session = Depends(get_db)):
    question = db.query(Question).filter(Question.id == question_id, Question.deleted_at.is_(None)).first()
    if not question:
        raise HTTPException(status_code=404, detail="题目不存在")
    return question

@app.get("/api/subjects")
def get_subjects(db: Session = Depends(get_db)):
    question_subjects = {s[0] for s in db.query(Question.subject).filter(Question.deleted_at.is_(None)).distinct().all() if s[0]}
    material_subjects = {s[0] for s in db.query(CourseMaterial.subject).distinct().all() if s[0]}
    return {"subjects": sorted(question_subjects | material_subjects)}

@app.get("/api/question-categories")
def get_question_categories(db: Session = Depends(get_db)):
    # 分类卡片仅代表系统题库；用户自建题库在“我的题库”一级入口单独展示。
    questions = db.query(Question).filter(Question.question_bank_id.is_(None)).all()
    stats = {}
    for question in questions:
        subject_stats = stats.setdefault(question.subject, {
            "subject": question.subject,
            "total": 0,
            "easy": 0,
            "medium": 0,
            "hard": 0,
            "single_choice": 0,
            "fill_blank": 0,
            "multiple_choice": 0,
            "true_false": 0,
            "short_answer": 0,
            "specializations": {},
        })
        subject_stats["total"] += 1
        if question.difficulty in ("easy", "medium", "hard"):
            subject_stats[question.difficulty] += 1
        if question.question_type in ("single_choice", "fill_blank", "multiple_choice", "true_false", "short_answer"):
            subject_stats[question.question_type] += 1
        specialization_name = question.category or infer_question_category(question.subject, question.title, question.content)
        specialization_stats = subject_stats["specializations"].setdefault(specialization_name, {
            "name": specialization_name,
            "total": 0,
            "easy": 0,
            "medium": 0,
            "hard": 0,
        })
        specialization_stats["total"] += 1
        if question.difficulty in ("easy", "medium", "hard"):
            specialization_stats[question.difficulty] += 1
    categories = sorted(stats.values(), key=lambda item: item["subject"])
    for item in categories:
        item["specializations"] = sorted(item["specializations"].values(), key=lambda spec: (-spec["total"], spec["name"]))
    return {"categories": categories}


@app.post("/api/questions/generate")
async def generate_ai_questions(body: dict, db: Session = Depends(get_db)):
    user_id = body.get("user_id")
    subject = (body.get("subject") or "").strip()
    topic = (body.get("topic") or "").strip()
    difficulty = normalize_difficulty(body.get("difficulty"), "medium")
    question_type = normalize_question_type(body.get("question_type"), "single_choice")
    count = max(1, min(int(body.get("count", 5) or 5), 10))
    question_bank_id = body.get("question_bank_id")
    if question_bank_id is not None:
        try:
            question_bank_id = int(question_bank_id)
        except (TypeError, ValueError):
            raise HTTPException(status_code=400, detail="题库编号无效")
        bank = db.query(QuestionBank).filter(QuestionBank.id == question_bank_id).first()
        if not bank or not user_id or bank.user_id != user_id:
            raise HTTPException(status_code=404, detail="自建题库不存在或无权访问")

    if not subject:
        raise HTTPException(status_code=400, detail="请选择课程/科目")
    if not topic:
        raise HTTPException(status_code=400, detail="请输入知识点或练习主题")

    prompt = f"""请为学习平台生成 {count} 道{subject}练习题，知识点主题为：{topic}。
难度：{difficulty}
题型优先：{question_type}

请严格输出 JSON 数组，每个元素都包含以下字段：
- title
- content
- question_type（single_choice / multiple_choice / true_false / fill_blank / short_answer）
- difficulty（easy / medium / hard）
- subject
- category
- options（选择题必须提供字符串数组，非选择题可为 null）
- correct_answer
- type_config（可选 JSON 对象）
- answer_config（填空题提供 blanks；简答题提供 reference_answer、rubric、total_score）
- explanation

要求：
1. 题目要清晰、可直接用于练习
2. 输出保持紧凑：题干不超过 100 字、每题解析不超过 120 字、简答题最多 3 个评分点
3. 如果是 single_choice，options 必须为 4 个选项，答案用 A/B/C/D
4. 如果是 multiple_choice，答案用如 AC / BD
5. 如果是 true_false，correct_answer 用 true 或 false
6. fill_blank 的 answer_config 必须包含 blanks 数组；每一项包含 answers 字符串数组
7. short_answer 的 answer_config 必须包含评分点 rubric（每项含 point 和 score）以及 total_score
8. category 尽量贴近主题
9. 不要输出 JSON 以外的说明文字"""

    generated_with_fallback = False
    try:
        result = await ai_client.chat(
            system_prompt="你是一位专业的出题老师，擅长为大学课程和相关知识点生成高质量练习题。",
            user_message=prompt,
            temperature=0.5,
            # 批量题目需要比普通问答更长的响应时间，避免前端先超时而误报失败。
            timeout=180.0,
        )
        parsed = extract_json_payload(result)
    except XFYunServiceError:
        # 模型服务偶发超时或临时繁忙时，仍保留本次学习任务，避免用户白等后只能看到“生成失败”。
        # 下次点击会继续优先调用讯飞；这里仅使用现有的题型模板补足题目。
        parsed = []
        generated_with_fallback = True
    parsed_items = parsed if isinstance(parsed, list) else []
    merged_items = []
    for index in range(count):
        raw_item = parsed_items[index] if index < len(parsed_items) else None
        merged_items.append(merge_generated_question_item(raw_item, subject, topic, difficulty, question_type, index))

    created_questions = []
    for item in merged_items:
        generated_type = item.get("question_type") or question_type or "single_choice"
        options = item.get("options")
        question = Question(
            title=str(item.get("title") or f"{subject}：{topic}练习题")[:200],
            content=str(item.get("content") or "").strip(),
            question_type=generated_type,
            difficulty=normalize_difficulty(item.get("difficulty"), difficulty or "medium"),
            subject=str(item.get("subject") or subject),
            category=str(item.get("category") or topic or infer_question_category(subject, str(item.get("title") or ""), str(item.get("content") or "")))[:120],
            question_bank_id=question_bank_id,
            ai_generated=True,
            source_topic=topic[:120],
            options=json.dumps(options, ensure_ascii=False) if isinstance(options, list) else None,
            type_config=json.dumps(item.get("type_config"), ensure_ascii=False) if isinstance(item.get("type_config"), dict) else None,
            answer_config=json.dumps(item.get("answer_config"), ensure_ascii=False) if isinstance(item.get("answer_config"), dict) else None,
            correct_answer=str(item.get("correct_answer") or "").strip(),
            explanation=str(item.get("explanation") or "").strip()
        )
        if not question.content or not question.correct_answer:
            continue
        db.add(question)
        created_questions.append(question)

    if not created_questions:
        raise HTTPException(status_code=400, detail="当前主题暂时无法生成有效习题，请换一个知识点试试")

    db.commit()
    for question in created_questions:
        db.refresh(question)

    message = f"已生成 {len(created_questions)} 道 AI 习题"
    if generated_with_fallback:
        message += "（讯飞响应超时，已用练习模板补齐）"

    return {
        "message": message,
        "questions": [{
            "id": question.id,
            "title": question.title,
            "subject": question.subject,
            "category": question.category,
            "difficulty": question.difficulty,
            "question_type": question.question_type,
            "ai_generated": question.ai_generated,
            "source_topic": question.source_topic
        } for question in created_questions]
    }


# ========== 练习相关API ==========

def _review_source_payload(db: Session, user_id: int, source_type: str, source_id: str) -> dict:
    source_type = (source_type or "").strip().lower()
    try:
        numeric_id = int(source_id)
    except (TypeError, ValueError):
        raise HTTPException(status_code=400, detail="复盘内容标识无效")

    if source_type in {"question", "knowledge_detail"}:
        question = db.query(Question).filter(Question.id == numeric_id).first()
        if not question:
            raise HTTPException(status_code=404, detail="题目不存在")
        return {
            "question_id": question.id,
            "title": question.title if source_type == "question" else f"知识详解：{question.title}",
            "subject": question.subject,
            "source_content": question.content if source_type == "question" else (question.explanation or question.content),
            "correct_answer": question.correct_answer,
            "explanation": question.explanation or "",
            "options": question.options,
            "question_type": normalize_question_type(question.question_type),
            "type_config": question.type_config,
            "answer_config": question.answer_config,
        }

    if source_type == "knowledge_card":
        card = db.query(KnowledgeCard).filter(
            KnowledgeCard.id == numeric_id,
            KnowledgeCard.user_id == user_id,
            KnowledgeCard.deleted_at.is_(None)
        ).first()
        if not card:
            raise HTTPException(status_code=404, detail="知识卡片不存在或无权访问")
        return {
            "question_id": card.question_id,
            "title": card.title or "知识探索卡片",
            "subject": card.question.subject if card.question else "",
            "source_content": card.source_content or card.summary or "请回忆这个知识点的核心内容。",
            "correct_answer": None,
            "explanation": card.summary or "",
            "options": None,
            "question_type": "short_answer",
            "type_config": None,
            "answer_config": None,
        }

    if source_type == "resource":
        resource = db.query(GeneratedResource).filter(
            GeneratedResource.id == numeric_id,
            GeneratedResource.user_id == user_id,
        ).first()
        if not resource:
            raise HTTPException(status_code=404, detail="学习资源不存在或无权访问")
        knowledge_points = "、".join(resource.related_knowledge_points or [])
        return {
            "question_id": None,
            "title": f"资源复盘：{resource.title or '学习资源'}",
            "subject": resource.subject or "",
            "source_content": resource.content or f"请回忆资源《{resource.title or '学习资源'}》的核心内容。",
            "correct_answer": None,
            "explanation": resource.generation_reason or (f"关联知识点：{knowledge_points}" if knowledge_points else "请用自己的话复述核心内容。"),
            "options": None,
            "question_type": "short_answer",
            "type_config": None,
            "answer_config": None,
        }

    raise HTTPException(status_code=400, detail="暂不支持该复盘内容类型")


def _serialize_review_task(task: ReviewTask, include_solution: bool = False) -> dict:
    now = datetime.utcnow()
    payload = {
        "id": task.id,
        "user_id": task.user_id,
        "question_id": task.question_id,
        "source_type": task.source_type,
        "source_id": task.source_id,
        "title": task.title,
        "subject": task.subject,
        "source_content": task.source_content,
        "options": task.options,
        "question_type": normalize_question_type(task.question_type),
        "type_config": task.type_config,
        "answer_config": task.answer_config,
        "review_stage": task.review_stage,
        "current_interval": task.current_interval,
        "last_review_at": task.last_review_at.isoformat() if task.last_review_at else None,
        "next_review_at": task.next_review_at.isoformat() if task.next_review_at else None,
        "lapse_count": task.lapse_count,
        "status": task.status,
        "is_overdue": bool(task.status == "active" and task.next_review_at and task.next_review_at < now),
        "history_count": len(task.histories),
    }
    if include_solution:
        payload.update({"correct_answer": task.correct_answer, "explanation": task.explanation})
    return payload


def _ensure_review_task(db: Session, user_id: int, source_type: str, source_id: str, force_due: bool = False) -> ReviewTask:
    source_type = (source_type or "").strip().lower()
    source_id = str(source_id)
    task = db.query(ReviewTask).filter(
        ReviewTask.user_id == user_id,
        ReviewTask.source_type == source_type,
        ReviewTask.source_id == source_id,
    ).first()
    now = datetime.utcnow()
    source = _review_source_payload(db, user_id, source_type, source_id)
    if task:
        task.title = source["title"]
        task.subject = source["subject"]
        task.source_content = source["source_content"]
        task.correct_answer = source["correct_answer"]
        task.explanation = source["explanation"]
        task.options = source["options"]
        task.question_type = source["question_type"]
        task.type_config = source["type_config"]
        task.answer_config = source["answer_config"]
        if task.status == "completed" or force_due:
            task.status = "active"
            task.review_stage = 0
            task.current_interval = ReviewScheduler.INTERVALS_MINUTES[0]
            task.next_review_at = now + timedelta(minutes=ReviewScheduler.INTERVALS_MINUTES[0])
        return task

    task = ReviewTask(
        user_id=user_id,
        source_type=source_type,
        source_id=source_id,
        next_review_at=now + timedelta(minutes=ReviewScheduler.INTERVALS_MINUTES[0]),
        review_stage=0,
        current_interval=ReviewScheduler.INTERVALS_MINUTES[0],
        status="active",
        **source,
    )
    db.add(task)
    return task


@app.post("/api/reviews")
def create_review_task(payload: ReviewTaskCreate, db: Session = Depends(get_db)):
    task = _ensure_review_task(db, payload.user_id, payload.source_type, payload.source_id)
    db.commit()
    db.refresh(task)
    return {"task": _serialize_review_task(task), "created": len(task.histories) == 0}


@app.get("/api/reviews/{user_id}")
def get_review_tasks(user_id: int, scope: str = "today", db: Session = Depends(get_db)):
    now = datetime.utcnow()
    today_end = now.replace(hour=23, minute=59, second=59, microsecond=999999)
    query = db.query(ReviewTask).filter(ReviewTask.user_id == user_id)
    if scope == "completed":
        query = query.filter(ReviewTask.status == "completed")
    elif scope == "overdue":
        query = query.filter(ReviewTask.status == "active", ReviewTask.next_review_at < now)
    elif scope == "upcoming":
        query = query.filter(ReviewTask.status == "active", ReviewTask.next_review_at > today_end)
    else:
        query = query.filter(ReviewTask.status == "active", ReviewTask.next_review_at <= today_end)
    tasks = query.order_by(ReviewTask.next_review_at.asc()).all()
    due_today = db.query(ReviewTask).filter(ReviewTask.user_id == user_id, ReviewTask.status == "active", ReviewTask.next_review_at <= today_end).count()
    overdue = db.query(ReviewTask).filter(ReviewTask.user_id == user_id, ReviewTask.status == "active", ReviewTask.next_review_at < now).count()
    return {"tasks": [_serialize_review_task(task) for task in tasks], "summary": {"due_today": due_today, "overdue": overdue, "estimated_minutes": due_today * 3}}


@app.get("/api/reviews/task/{task_id}")
def get_review_task(task_id: int, user_id: int, db: Session = Depends(get_db)):
    task = db.query(ReviewTask).filter(ReviewTask.id == task_id, ReviewTask.user_id == user_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="复盘任务不存在或无权访问")
    return {"task": _serialize_review_task(task)}


@app.post("/api/reviews/{task_id}/check")
def check_review_answer(task_id: int, payload: ReviewAnswerCheck, db: Session = Depends(get_db)):
    task = db.query(ReviewTask).filter(ReviewTask.id == task_id, ReviewTask.user_id == payload.user_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="复盘任务不存在或无权访问")
    grading = grade_question(task, payload.answer_data, payload.user_answer)
    return {
        "is_correct": grading["is_correct"],
        "score": grading["score"],
        "answer_data": grading["answer_data"],
        "grading_detail": grading["grading_detail"],
        "correct_answer": task.correct_answer,
        "explanation": task.explanation,
    }


@app.post("/api/reviews/{task_id}/submit")
def submit_review_task(task_id: int, payload: ReviewSubmit, db: Session = Depends(get_db)):
    task = db.query(ReviewTask).filter(ReviewTask.id == task_id, ReviewTask.user_id == payload.user_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="复盘任务不存在或无权访问")
    grading = grade_question(task, payload.answer_data, payload.user_answer)
    is_correct = grading["is_correct"]
    rating = (payload.rating or "mastered").lower()
    schedule = review_scheduler.schedule(task.review_stage, rating, is_correct, datetime.utcnow())
    task.review_stage = schedule.stage
    task.current_interval = schedule.interval_minutes
    task.last_review_at = datetime.utcnow()
    task.next_review_at = schedule.next_review_at
    task.lapse_count += schedule.lapse_increment
    task.status = "completed" if schedule.completed else "active"
    history = ReviewHistory(
        task_id=task.id, user_id=payload.user_id,
        user_answer=answer_display(grading["answer_data"], task.question_type),
        answer_data=json.dumps(grading["answer_data"], ensure_ascii=False),
        is_correct=is_correct, score=grading["score"],
        grading_detail=json.dumps(grading["grading_detail"], ensure_ascii=False),
        rating="forgot" if is_correct is False else rating,
        time_spent=max(0, int(payload.time_spent or 0)),
    )
    db.add(history)
    if task.source_type == "question" and task.question_id:
        archived = db.query(WrongQuestion).filter(
            WrongQuestion.user_id == payload.user_id, WrongQuestion.question_id == task.question_id
        ).first()
        if archived and is_correct is True:
            archived.correct_streak = max(int(archived.correct_streak or 0), 1)
            archived.last_correct_at = datetime.utcnow()
            archived.mastery_status = "mastered" if schedule.completed else "pending_consolidation"
    # 复盘完成后立即补充未确认画像；已确认结论会由画像保护策略保留。
    db.flush()
    student_profile = db.query(StudentProfile).filter(StudentProfile.user_id == payload.user_id).first()
    if student_profile and (student_profile.portrait_settings or {}).get("auto_update", True):
        if _refresh_profile_from_learning_data(student_profile, payload.user_id, db):
            student_profile.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(task)
    db.refresh(history)
    return {"task": _serialize_review_task(task, include_solution=True), "history": {"id": history.id, "user_answer": history.user_answer, "answer_data": grading["answer_data"], "is_correct": history.is_correct, "score": history.score, "grading_detail": grading["grading_detail"], "rating": history.rating, "time_spent": history.time_spent, "reviewed_at": history.reviewed_at.isoformat()}}

def _question_bank_path(db: Session, user_id: int, question: Question) -> str:
    if not question.question_bank_id:
        return f"系统题库 / {question.subject or '未分类'}"
    node = db.query(QuestionBank).filter(
        QuestionBank.id == question.question_bank_id,
        QuestionBank.user_id == user_id,
        QuestionBank.deleted_at.is_(None),
    ).first()
    if not node:
        return f"我的题库 / {question.subject or '未分类'}"
    names, current = [node.name], node
    while current.parent_id:
        current = db.query(QuestionBank).filter(QuestionBank.id == current.parent_id).first()
        if not current:
            break
        names.append(current.name)
    return "我的题库 / " + " / ".join(reversed(names))


def _is_unsatisfactory_answer(question: Question, grading: dict) -> bool:
    if normalize_question_type(question.question_type) != "short_answer":
        return grading.get("is_correct") is False
    detail = grading.get("grading_detail") or {}
    total = float(detail.get("total_score") or 0)
    return total <= 0 or float(grading.get("score") or 0) < total * 0.6


def _wrong_reason(question: Question, grading: dict) -> str:
    detail = grading.get("grading_detail") or {}
    if detail.get("subjective"):
        missing = [item.get("point") for item in detail.get("rubric_results") or [] if not item.get("matched")]
        return f"简答题未达到及格标准，遗漏评分点：{'、'.join(filter(None, missing[:3])) or '请对照参考答案补全关键步骤'}"
    rule = detail.get("rule") or "基础判分未通过"
    return f"本次未通过{rule}判分，请对照标准答案与解析检查知识点。"


def _sync_wrong_question_archive(db: Session, user_id: int, question: Question, grading: dict, user_answer: str) -> WrongQuestion | None:
    entry = db.query(WrongQuestion).filter(
        WrongQuestion.user_id == user_id, WrongQuestion.question_id == question.id
    ).first()
    unsatisfactory = _is_unsatisfactory_answer(question, grading)
    now = datetime.utcnow()
    if unsatisfactory:
        if not entry:
            entry = WrongQuestion(user_id=user_id, question_id=question.id, error_count=0)
            db.add(entry)
        entry.user_answer = user_answer
        entry.correct_answer = question.correct_answer or ""
        entry.error_time = now
        entry.question_type = normalize_question_type(question.question_type)
        entry.subject = question.subject or ""
        entry.question_bank_path = _question_bank_path(db, user_id, question)
        entry.knowledge_point = question.category or question.source_topic or question.title or ""
        entry.error_count = int(entry.error_count or 0) + 1
        entry.latest_error_reason = _wrong_reason(question, grading)
        entry.mastery_status = "needs_reinforcement"
        entry.correct_streak = 0
        return entry
    if entry:
        entry.correct_streak = int(entry.correct_streak or 0) + 1
        entry.last_correct_at = now
        entry.mastery_status = "mastered" if entry.correct_streak >= 2 else "pending_consolidation"
    return entry


def _serialize_wrong_question(entry: WrongQuestion) -> dict:
    question = entry.question
    return {
        "id": entry.id, "question_id": entry.question_id,
        "title": question.title if question else "已删除题目",
        "content": question.content if question else "",
        "explanation": question.explanation if question else "",
        "user_answer": entry.user_answer, "correct_answer": entry.correct_answer,
        "error_time": entry.error_time.isoformat() if entry.error_time else None,
        "question_type": entry.question_type, "subject": entry.subject or "",
        "question_bank_path": entry.question_bank_path or "", "knowledge_point": entry.knowledge_point or "",
        "error_count": entry.error_count or 0, "latest_error_reason": entry.latest_error_reason or "",
        "mastery_status": entry.mastery_status or "needs_reinforcement", "correct_streak": entry.correct_streak or 0,
    }


@app.get("/api/wrong-questions/{user_id}")
def get_wrong_questions(user_id: int, subject: Optional[str] = None, question_bank_path: Optional[str] = None,
                        knowledge_point: Optional[str] = None, question_type: Optional[str] = None,
                        mastery_status: Optional[str] = None, db: Session = Depends(get_db)):
    query = db.query(WrongQuestion).filter(WrongQuestion.user_id == user_id)
    for column, value in ((WrongQuestion.subject, subject), (WrongQuestion.question_bank_path, question_bank_path),
                          (WrongQuestion.knowledge_point, knowledge_point), (WrongQuestion.question_type, question_type),
                          (WrongQuestion.mastery_status, mastery_status)):
        if value:
            query = query.filter(column == value)
    items = query.order_by(WrongQuestion.error_time.desc()).all()
    return {"items": [_serialize_wrong_question(item) for item in items]}


@app.post("/api/wrong-questions/{wrong_id}/review")
def add_wrong_question_to_review(wrong_id: int, user_id: int, db: Session = Depends(get_db)):
    entry = db.query(WrongQuestion).filter(WrongQuestion.id == wrong_id, WrongQuestion.user_id == user_id).first()
    if not entry:
        raise HTTPException(status_code=404, detail="错题不存在或无权访问")
    task = _ensure_review_task(db, user_id, "question", str(entry.question_id), force_due=True)
    db.commit()
    return {"task": _serialize_review_task(task)}


@app.post("/api/wrong-questions/{wrong_id}/analyze")
async def analyze_wrong_question(wrong_id: int, user_id: int, db: Session = Depends(get_db)):
    entry = db.query(WrongQuestion).filter(WrongQuestion.id == wrong_id, WrongQuestion.user_id == user_id).first()
    if not entry or not entry.question:
        raise HTTPException(status_code=404, detail="错题不存在或无权访问")
    prompt = f"题目：{entry.question.content}\n学生答案：{entry.user_answer}\n标准答案：{entry.correct_answer}\n请用三句话分析错误原因、相关知识点和改进方法。"
    analysis = await ai_client.chat("你是学习错因分析助手，只依据题目和答案给出简洁建议。", prompt, temperature=0.3, user_id=user_id)
    entry.latest_error_reason = analysis[:1200]
    db.commit()
    return {"analysis": entry.latest_error_reason}


@app.delete("/api/wrong-questions/{wrong_id}")
def remove_wrong_question(wrong_id: int, user_id: int, db: Session = Depends(get_db)):
    entry = db.query(WrongQuestion).filter(WrongQuestion.id == wrong_id, WrongQuestion.user_id == user_id).first()
    if not entry:
        raise HTTPException(status_code=404, detail="错题不存在或无权访问")
    db.delete(entry)
    db.commit()
    return {"message": "已移出错题库"}


@app.post("/api/practice/submit", response_model=PracticeResponse)
async def submit_practice(practice: PracticeSubmit, user_id: int, db: Session = Depends(get_db)):
    question = db.query(Question).filter(Question.id == practice.question_id).first()
    if not question:
        raise HTTPException(status_code=404, detail="题目不存在")
    grading = grade_question(question, practice.answer_data, practice.user_answer)
    is_correct = grading["is_correct"]
    serialized_answer_data = json.dumps(grading["answer_data"], ensure_ascii=False)
    serialized_grading_detail = json.dumps(grading["grading_detail"], ensure_ascii=False)
    stored_answer = answer_display(grading["answer_data"], question.question_type)
    initial_ai_feedback = "AI 辅助评价将在基础评分后生成。" if normalize_question_type(question.question_type) == "short_answer" else None

    _sync_wrong_question_archive(db, user_id, question, grading, stored_answer)

    # 先保存记录（不含AI分析），立即返回
    practice_record = PracticeRecord(
        user_id=user_id, question_id=practice.question_id,
        user_answer=stored_answer, answer_data=serialized_answer_data,
        is_correct=is_correct, score=grading["score"],
        grading_detail=serialized_grading_detail, ai_feedback=initial_ai_feedback,
        time_spent=max(0, int(practice.time_spent or 0)), ai_analysis=None
    )
    db.add(practice_record)
    progress = db.query(LearningProgress).filter(
        LearningProgress.user_id == user_id,
        LearningProgress.subject == question.subject
    ).first()
    if not progress:
        progress = LearningProgress(user_id=user_id, subject=question.subject,
                                     total_questions=0, correct_count=0)
        db.add(progress)
    progress.total_questions += 1
    if is_correct:
        progress.correct_count += 1
    progress.accuracy_rate = progress.correct_count / progress.total_questions if progress.total_questions > 0 else 0
    progress.updated_at = datetime.utcnow()
    db.flush()
    student_profile = db.query(StudentProfile).filter(StudentProfile.user_id == user_id).first()
    if student_profile and (student_profile.portrait_settings or {}).get("auto_update", True):
        if _refresh_profile_from_learning_data(student_profile, user_id, db):
            student_profile.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(practice_record)

    if _is_unsatisfactory_answer(question, grading):
        _ensure_review_task(db, user_id, "question", str(question.id), force_due=True)
        db.commit()

    record_id = practice_record.id

    # 后台异步执行AI分析，不阻塞响应
    async def run_ai_analysis():
        try:
            analysis_prompt = f"""作为专业教育导师，请分析学生答题：
题目：{question.title}\n{question.content}
正确答案：{question.correct_answer}
学生答案：{stored_answer}
答题结果：{'正确' if is_correct else '错误'}
基础判分结果：{serialized_grading_detail}

请简洁说明答案分析、相关知识点、解题思路和易错点。"""
            if normalize_question_type(question.question_type) == "short_answer":
                analysis_prompt = f"""你是简答题的 AI 辅助评价员。只能依据已给出的评分点基础判分结果提供文字反馈，绝不能修改或重新决定分数。
题目：{question.title}\n{question.content}
参考答案：{question.correct_answer}
学生答案：{stored_answer}
评分点基础判分结果：{serialized_grading_detail}

请严格输出 JSON 对象，字段为 coverage（评分点覆盖情况）、missing（遗漏内容）、suggestion（改进建议）、comment（参考评价）、confidence（0到1）。"""
            analysis = await ai_client.chat(
                "你是一位经验丰富的教育专家，擅长分析学生学习情况并提供个性化指导。",
                analysis_prompt,
                temperature=0.7,
                user_id=user_id,
            )
            local_db = SessionLocal()
            try:
                rec = local_db.query(PracticeRecord).filter(PracticeRecord.id == record_id).first()
                if rec:
                    rec.ai_analysis = analysis
                    if normalize_question_type(question.question_type) == "short_answer":
                        rec.ai_feedback = analysis
                    local_db.commit()
            finally:
                local_db.close()
        except Exception as e:
            local_db = SessionLocal()
            try:
                rec = local_db.query(PracticeRecord).filter(PracticeRecord.id == record_id).first()
                if rec:
                    if normalize_question_type(question.question_type) == "short_answer":
                        rec.ai_analysis = "AI 辅助评价暂不可用，已保留评分点基础判分结果。"
                        rec.ai_feedback = "AI 辅助评价暂不可用，已保留评分点基础判分结果。"
                    else:
                        rec.ai_analysis = f"AI分析暂时不可用（{'正确' if is_correct else '错误'}）"
                    local_db.commit()
            finally:
                local_db.close()

    import asyncio
    asyncio.create_task(run_ai_analysis())

    return {
        "id": practice_record.id,
        "question_id": practice_record.question_id,
        "user_answer": practice_record.user_answer,
        "answer_data": grading["answer_data"],
        "is_correct": practice_record.is_correct,
        "score": practice_record.score,
        "grading_detail": grading["grading_detail"],
        "ai_analysis": practice_record.ai_analysis,
        "ai_feedback": practice_record.ai_feedback,
        "created_at": practice_record.created_at,
    }


@app.get("/api/practice/records/{record_id}")
def get_practice_record(record_id: int, user_id: int, db: Session = Depends(get_db)):
    """Restore one submitted attempt for its owner when returning from review pages."""
    record = db.query(PracticeRecord).filter(
        PracticeRecord.id == record_id,
        PracticeRecord.user_id == user_id
    ).first()
    if not record:
        raise HTTPException(status_code=404, detail="答题记录不存在或无权访问")
    return {
        "id": record.id,
        "question_id": record.question_id,
        "user_answer": record.user_answer,
        "answer_data": json.loads(record.answer_data) if record.answer_data else None,
        "is_correct": record.is_correct,
        "score": record.score,
        "grading_detail": json.loads(record.grading_detail) if record.grading_detail else None,
        "ai_feedback": record.ai_feedback,
        "time_spent": record.time_spent,
        "ai_analysis": record.ai_analysis,
        "created_at": str(record.created_at),
    }

@app.get("/api/practice/history/{user_id}")
def get_practice_history(user_id: int, skip: int = 0, limit: int = 50, db: Session = Depends(get_db)):
    records = db.query(PracticeRecord).filter(PracticeRecord.user_id == user_id)\
        .order_by(PracticeRecord.created_at.desc()).offset(skip).limit(limit).all()
    return {"records": [{"id": r.id, "question_id": r.question_id, "user_answer": r.user_answer,
                         "answer_data": json.loads(r.answer_data) if r.answer_data else None,
                         "is_correct": r.is_correct, "score": r.score,
                         "grading_detail": json.loads(r.grading_detail) if r.grading_detail else None,
                         "ai_analysis": r.ai_analysis, "ai_feedback": r.ai_feedback, "created_at": str(r.created_at),
                         "question": {
                             "id": r.question.id,
                             "title": r.question.title,
                             "subject": r.question.subject,
                             "content": r.question.content,
                             "category": r.question.category,
                             "difficulty": r.question.difficulty,
                             "question_type": r.question.question_type,
                             "type_config": r.question.type_config,
                             "answer_config": r.question.answer_config,
                             "correct_answer": r.question.correct_answer,
                             "explanation": r.question.explanation,
                             "ai_generated": bool(r.question.ai_generated),
                             "source_topic": r.question.source_topic
                         } if r.question else None} for r in records]}

@app.get("/api/practice/statistics/{user_id}")
def get_practice_statistics(user_id: int, db: Session = Depends(get_db)):
    total = db.query(PracticeRecord).filter(PracticeRecord.user_id == user_id).count()
    correct = db.query(PracticeRecord).filter(PracticeRecord.user_id == user_id, PracticeRecord.is_correct == True).count()
    accuracy = (correct / total * 100) if total > 0 else 0
    subject_stats = {}
    progresses = db.query(LearningProgress).filter(LearningProgress.user_id == user_id).all()
    for p in progresses:
        subject_stats[p.subject] = {"total": p.total_questions, "correct": p.correct_count, "accuracy": p.accuracy_rate * 100}
    return {"total_questions": total, "correct_count": correct, "accuracy": accuracy, "subject_stats": subject_stats}


def _analytics_scope_or_400(dimension: str, range_key: str):
    if dimension not in VALID_DIMENSIONS or range_key not in VALID_RANGE_KEYS:
        raise HTTPException(status_code=400, detail="学习分析筛选条件无效")


def _serialize_learning_diagnosis(record: LearningDiagnosis) -> dict:
    return {
        "id": record.id,
        "dimension": record.dimension,
        "range_key": record.range_key,
        "snapshot": json.loads(record.data_snapshot),
        "diagnosis": json.loads(record.diagnosis),
        "created_at": record.created_at.isoformat() if record.created_at else None,
    }


def _normalize_learning_diagnosis(payload: dict, snapshot: dict) -> dict:
    """Keep model prose useful, but only allow actionable targets found in the data snapshot."""
    if not isinstance(payload, dict):
        raise ValueError("讯飞诊断结果格式异常")
    overview = str(payload.get("overview") or "").strip()[:600]
    if not overview:
        raise ValueError("讯飞诊断未返回学习状态概述")

    source_weak_points = snapshot.get("weak_points") or []
    known_targets = {
        (str(item.get("subject") or ""), str(item.get("topic") or ""), item.get("question_bank_id")): item
        for item in source_weak_points
    }
    known_question_ids = {question_id for item in source_weak_points for question_id in (item.get("question_ids") or [])}
    weak_points = []
    for item in (payload.get("weak_points") or []):
        if not isinstance(item, dict):
            continue
        key = (str(item.get("subject") or ""), str(item.get("topic") or ""), item.get("question_bank_id"))
        if key not in known_targets:
            continue
        source = known_targets[key]
        weak_points.append({
            "subject": source["subject"], "topic": source["topic"], "question_bank_id": source["question_bank_id"],
            "wrong_count": source["wrong_count"], "accuracy": source["accuracy"],
        })
        if len(weak_points) == 3:
            break
    if not weak_points:
        weak_points = [{
            "subject": item["subject"], "topic": item["topic"], "question_bank_id": item["question_bank_id"],
            "wrong_count": item["wrong_count"], "accuracy": item["accuracy"],
        } for item in source_weak_points[:3]]

    reasons = [str(item).strip()[:300] for item in (payload.get("reasons") or []) if str(item).strip()][:3]
    recommendations = []
    for item in (payload.get("recommendations") or []):
        if not isinstance(item, dict) or item.get("action") not in {"practice", "review"}:
            continue
        subject = str(item.get("subject") or "")
        topic = str(item.get("topic") or "")
        bank_id = item.get("question_bank_id")
        key = (subject, topic, bank_id)
        target = known_targets.get(key)
        if not target:
            continue
        review_ids = [value for value in (item.get("review_question_ids") or []) if value in known_question_ids][:5]
        recommendations.append({
            "action": item["action"], "subject": target["subject"], "topic": target["topic"],
            "question_bank_id": target["question_bank_id"],
            "recommended_count": max(1, min(20, int(item.get("recommended_count") or 5))),
            "review_question_ids": review_ids,
            "text": str(item.get("text") or "").strip()[:300] or f"完成 {target['topic']} 专项练习",
        })
        if len(recommendations) == 3:
            break
    return {"overview": overview, "weak_points": weak_points, "reasons": reasons, "recommendations": recommendations}


@app.get("/api/learning-analytics/{user_id}")
def get_learning_analytics(user_id: int, dimension: str = "subject", range_key: str = "7d", db: Session = Depends(get_db)):
    _analytics_scope_or_400(dimension, range_key)
    if not db.query(User).filter(User.id == user_id).first():
        raise HTTPException(status_code=404, detail="用户不存在")
    return build_learning_analytics(db, user_id, dimension, range_key)


@app.get("/api/learning-diagnoses/{user_id}")
def get_learning_diagnosis(user_id: int, dimension: str = "subject", range_key: str = "7d", db: Session = Depends(get_db)):
    _analytics_scope_or_400(dimension, range_key)
    if not db.query(User).filter(User.id == user_id).first():
        raise HTTPException(status_code=404, detail="用户不存在")
    record = db.query(LearningDiagnosis).filter(
        LearningDiagnosis.user_id == user_id,
        LearningDiagnosis.dimension == dimension,
        LearningDiagnosis.range_key == range_key,
    ).order_by(LearningDiagnosis.created_at.desc()).first()
    if not record:
        return {"cached": False, "diagnosis": None, "snapshot": build_learning_analytics(db, user_id, dimension, range_key), "created_at": None}
    payload = _serialize_learning_diagnosis(record)
    return {"cached": True, **payload}


@app.post("/api/learning-diagnoses/{user_id}")
async def generate_learning_diagnosis(user_id: int, payload: dict, db: Session = Depends(get_db)):
    dimension = str(payload.get("dimension") or "subject")
    range_key = str(payload.get("range_key") or "7d")
    _analytics_scope_or_400(dimension, range_key)
    if not db.query(User).filter(User.id == user_id).first():
        raise HTTPException(status_code=404, detail="用户不存在")
    snapshot = build_learning_analytics(db, user_id, dimension, range_key)
    prompt = (
        "请严格依据以下数据快照生成学习诊断。不得补造任何学习记录、题目、正确率、耗时或复盘信息。"
        "仅输出 JSON 对象：overview（字符串）、weak_points（最多3项，含subject、topic、question_bank_id）、"
        "reasons（最多3条字符串）、recommendations（最多3项，含action=practice/review、subject、topic、"
        "question_bank_id、recommended_count、review_question_ids、text）。"
        "建议必须具体到现有学科/知识点、题量或真实错题；没有依据时返回空数组。\n\n数据快照：\n"
        + json.dumps(snapshot, ensure_ascii=False)
    )
    result = await ai_client.chat(
        "你是严谨的学习数据分析助手，只能依据提供的数据快照作答。",
        prompt,
        temperature=0.2,
        user_id=user_id,
    )
    parsed = extract_json_payload(result)
    try:
        diagnosis = _normalize_learning_diagnosis(parsed or {}, snapshot)
    except (TypeError, ValueError) as exc:
        raise HTTPException(status_code=502, detail="讯飞诊断结果格式异常，请重新生成") from exc
    record = LearningDiagnosis(
        user_id=user_id, dimension=dimension, range_key=range_key,
        data_snapshot=json.dumps(snapshot, ensure_ascii=False), diagnosis=json.dumps(diagnosis, ensure_ascii=False),
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return {"cached": False, **_serialize_learning_diagnosis(record), "data_limited": snapshot["data_limited"]}

@app.get("/api/progress/{user_id}", response_model=List[LearningProgressResponse])
def get_learning_progress(user_id: int, db: Session = Depends(get_db)):
    return db.query(LearningProgress).filter(LearningProgress.user_id == user_id).all()


# ========== 原有AI接口（兼容保留）==========

@app.post("/api/recommendations/{user_id}")
async def get_recommendations(user_id: int, subject: str, db: Session = Depends(get_db)):
    progress = db.query(LearningProgress).filter(LearningProgress.user_id == user_id, LearningProgress.subject == subject).first()
    weak_records = db.query(PracticeRecord).join(Question).filter(
        PracticeRecord.user_id == user_id, Question.subject == subject, PracticeRecord.is_correct == False
    ).limit(10).all()
    weak_points = [f"{record.question.title}" for record in weak_records]
    progress_stats = None
    if progress:
        progress_stats = {
            "subject": subject,
            "total_questions": progress.total_questions,
            "correct_count": progress.correct_count,
            "accuracy_rate": progress.accuracy_rate,
        }

    fallback = build_recommendation_fallback(subject, progress_stats, weak_points)

    if not progress:
        return fallback
    progress.weak_points = json.dumps(weak_points, ensure_ascii=False)
    progress.recommendations = fallback["recommendations"]
    db.commit()
    return fallback

@app.get("/api/explain/{question_id}")
async def explain_question(question_id: int, db: Session = Depends(get_db)):
    question = db.query(Question).filter(Question.id == question_id).first()
    if not question:
        raise HTTPException(status_code=404, detail="题目不存在")
    explanation = await ai_client.chat(
        "你是一位耐心的老师，擅长用简单的语言讲解复杂的问题。",
        f"""请详细讲解这道题：
题目：{question.title}\n{question.content}
答案：{question.correct_answer}

请说明考查知识点、解题步骤、关键思路和常见易错点。""",
        temperature=0.7,
    )
    return {"explanation": explanation}


# ========== 多智能体新API ==========

# --- 学生画像 ---

PORTRAIT_DIMENSIONS = {
    "knowledge_base": {"label": "知识基础", "field": "knowledge_base"},
    "cognitive_style": {"label": "认知风格", "field": "cognitive_style"},
    "learning_pace": {"label": "学习节奏", "field": "learning_pace"},
    "goal_orientation": {"label": "学习目标", "field": "goal_orientation"},
    "error_tendency": {"label": "易错倾向", "field": "weak_points"},
    "explanation_preference": {"label": "讲解偏好", "field": None},
    "resource_preference": {"label": "资源偏好", "field": None},
    "study_time": {"label": "学习时间", "field": None},
}

PORTRAIT_VALUE_TRANSLATIONS = {
    "visual": "偏好图示与结构化呈现", "verbal": "偏好文字讲解", "active": "偏好边练边学",
    "reflective": "偏好先理解再练习", "fast": "偏好快速推进", "slow": "偏好稳步吃透",
    "exam": "以考试巩固为目标", "competition": "以竞赛提升为目标", "project": "以项目应用为目标",
    "beginner": "基础起步阶段", "intermediate": "正在巩固基础", "advanced": "可进入综合应用",
    "document": "偏好结构化文档", "mind_map": "偏好知识导图", "code": "偏好可运行示例",
    "reading": "偏好短篇拓展阅读", "animation": "偏好分步动画演示",
}


def _portrait_defaults() -> dict:
    return {
        key: {"value": "待了解", "evidence": [], "confidence": 0.0, "confirmed": False, "updated_at": None}
        for key in PORTRAIT_DIMENSIONS
    }


def _portrait_dimensions(profile: StudentProfile) -> dict:
    dimensions = _portrait_defaults()
    saved = profile.portrait_dimensions or {}
    for key in dimensions:
        if isinstance(saved.get(key), dict):
            dimensions[key].update(saved[key])
    # 兼容原有画像数据，并让老用户无需重新填写即可看到已有结论。
    for key, meta in PORTRAIT_DIMENSIONS.items():
        field = meta["field"]
        legacy = getattr(profile, field, None) if field else None
        if dimensions[key]["value"] == "待了解" and legacy:
            if isinstance(legacy, list):
                legacy = "、".join(str(item) for item in legacy if item)
            elif isinstance(legacy, dict):
                legacy = "；".join(f"{name}：{value}" for name, value in legacy.items())
            dimensions[key]["value"] = _portrait_display_value(legacy)
            dimensions[key]["evidence"] = ["来自已保存的学习画像"]
            dimensions[key]["confidence"] = 0.55
    return dimensions


def _portrait_display_value(value) -> str:
    if value is None or value == "":
        return "待了解"
    raw = str(value).strip()
    return PORTRAIT_VALUE_TRANSLATIONS.get(raw.lower(), raw)


def _apply_portrait_dimension_update(profile: StudentProfile, dimension: str, value, reason: str,
                                      confidence: float, source: str = "auto", confirmed: Optional[bool] = None) -> bool:
    """写入画像并保留依据。已确认维度仅允许用户主动修改，自动推断只留作历史建议。"""
    if dimension not in PORTRAIT_DIMENSIONS:
        raise ValueError("不支持的画像维度")
    dimensions = _portrait_dimensions(profile)
    current = dimensions[dimension]
    display_value = _portrait_display_value(value)
    history = list(profile.portrait_history or [])
    protected = bool(current.get("confirmed")) and source != "manual"
    event = {
        "at": datetime.utcnow().isoformat(), "dimension": dimension, "source": source,
        "reason": reason, "from": current.get("value", "待了解"), "to": display_value,
        "applied": not protected,
    }
    if protected:
        history.append(event)
        profile.portrait_history = history[-80:]
        return False
    if current.get("value") == display_value and reason in (current.get("evidence") or []):
        return False
    current.update({
        "value": display_value,
        "evidence": [reason] + [item for item in current.get("evidence", []) if item != reason][:3],
        "confidence": max(0.0, min(float(confidence or 0), 1.0)),
        "updated_at": datetime.utcnow().isoformat(),
    })
    if confirmed is not None:
        current["confirmed"] = bool(confirmed)
    dimensions[dimension] = current
    profile.portrait_dimensions = dimensions
    history.append(event)
    profile.portrait_history = history[-80:]
    legacy_field = PORTRAIT_DIMENSIONS[dimension]["field"]
    if legacy_field:
        if dimension == "error_tendency":
            profile.weak_points = [display_value] if display_value != "待了解" else []
        else:
            setattr(profile, legacy_field, display_value)
    return True


def _refresh_profile_from_learning_data(profile: StudentProfile, user_id: int, db: Session) -> bool:
    """从既有学习流程提炼画像；不把单次行为覆盖用户确认的结论。"""
    changed = False
    practices = db.query(PracticeRecord).filter(PracticeRecord.user_id == user_id).order_by(PracticeRecord.created_at.desc()).limit(30).all()
    wrongs = db.query(WrongQuestion).filter(WrongQuestion.user_id == user_id).order_by(WrongQuestion.error_time.desc()).limit(8).all()
    reviews = db.query(ReviewHistory).filter(ReviewHistory.user_id == user_id).order_by(ReviewHistory.reviewed_at.desc()).limit(12).all()
    resources = db.query(GeneratedResource).filter(GeneratedResource.user_id == user_id).order_by(GeneratedResource.created_at.desc()).limit(12).all()
    path = db.query(LearningPath).filter(LearningPath.user_id == user_id, LearningPath.status == "active").order_by(LearningPath.updated_at.desc()).first()
    tutor_messages = db.query(ChatConversation).filter(ChatConversation.user_id == user_id, ChatConversation.scenario == "tutor").count()

    if practices:
        correct = sum(1 for record in practices if record.is_correct)
        level = "可进入综合应用" if correct / len(practices) >= 0.8 else "正在巩固基础" if correct / len(practices) >= 0.5 else "建议先补齐基础概念"
        changed |= _apply_portrait_dimension_update(profile, "knowledge_base", level, "来自近期练习表现的综合判断", 0.62, "practice")
        hour = practices[0].created_at.hour if practices[0].created_at else None
        if hour is not None:
            period = "上午" if hour < 12 else "下午" if hour < 18 else "晚上"
            changed |= _apply_portrait_dimension_update(profile, "study_time", f"近期更常在{period}学习", "来自最近练习时间", 0.48, "practice")
    if wrongs:
        topics = []
        for item in wrongs:
            topic = item.knowledge_point or item.question_type or "同类知识点"
            if topic and topic not in topics:
                topics.append(topic)
        changed |= _apply_portrait_dimension_update(profile, "error_tendency", f"易在{ '、'.join(topics[:2]) }出现疏漏", "来自错题库的近期归档", min(0.45 + len(wrongs) * 0.05, 0.85), "wrong_question")
    if reviews:
        mastered = sum(1 for item in reviews if item.rating in {"mastered", "easy"})
        pace = "适合稳步拆分任务" if mastered < len(reviews) / 2 else "可以保持当前复盘节奏"
        changed |= _apply_portrait_dimension_update(profile, "learning_pace", pace, "来自近期复盘完成情况", 0.58, "review")
    if resources:
        type_labels = {"document": "结构化文档", "mind_map": "知识导图", "code": "可运行代码", "reading": "拓展阅读", "animation": "分步动画演示"}
        preferred = max(resources, key=lambda item: int(item.progress_percent or 0))
        changed |= _apply_portrait_dimension_update(profile, "resource_preference", f"优先使用{type_labels.get(preferred.resource_type, '学习资源')}", "来自资源学习进度", 0.52, "resource")
    if path:
        changed |= _apply_portrait_dimension_update(profile, "goal_orientation", path.title or "完成当前学习路径", "来自当前学习路径阶段", 0.64, "learning_path")
    if tutor_messages:
        changed |= _apply_portrait_dimension_update(profile, "explanation_preference", "偏好结合 AI 问答逐步讲解", "来自 AI 辅导使用记录", 0.50, "ai_tutor")
    return changed


def _profile_recommendations(profile: StudentProfile) -> list[dict]:
    if not (profile.portrait_settings or {}).get("personalized_recommendations", True):
        return []
    dimensions = _portrait_dimensions(profile)
    return [
        {"label": "更新学习路径", "description": f"围绕「{dimensions['goal_orientation']['value']}」安排下一阶段", "path": "/learning-plan"},
        {"label": "生成学习资源", "description": f"优先准备{dimensions['resource_preference']['value']}", "path": "/resources"},
        {"label": "继续 AI 辅导", "description": f"采用{dimensions['explanation_preference']['value']}", "path": "/tutor"},
        {"label": "安排复盘", "description": "将易错知识点纳入复盘计划", "path": "/practice-center?tab=wrong"},
    ]


def _portrait_context_for_module(profile: StudentProfile | None) -> dict:
    """提供给既有模块的短画像摘要，避免把完整历史或英文枚举塞入模型上下文。"""
    if not profile:
        return {}
    dimensions = _portrait_dimensions(profile)
    return {
        "learning_portrait": {
            PORTRAIT_DIMENSIONS[key]["label"]: value.get("value", "待了解")
            for key, value in dimensions.items()
            if value.get("value") not in {None, "", "待了解"}
        }
    }


def _profile_payload(profile: StudentProfile) -> dict:
    dimensions = _portrait_dimensions(profile)
    complete = sum(1 for item in dimensions.values() if item.get("value") not in {None, "", "待了解"})
    profile.profile_completeness = round(complete / len(PORTRAIT_DIMENSIONS), 2)
    settings = {"auto_update": True, "personalized_recommendations": True, **(profile.portrait_settings or {})}
    return {
        "id": profile.id, "knowledge_base": profile.knowledge_base,
        "cognitive_style": profile.cognitive_style, "learning_pace": profile.learning_pace,
        "weak_points": profile.weak_points, "goal_orientation": profile.goal_orientation,
        "subject_interests": profile.subject_interests, "chat_history": profile.chat_history or [],
        "portrait_dimensions": dimensions, "portrait_history": profile.portrait_history or [],
        "portrait_settings": settings, "profile_completeness": profile.profile_completeness,
        "created_at": str(profile.created_at), "updated_at": str(profile.updated_at),
        "recommendations": _profile_recommendations(profile),
    }

@app.get("/api/profile/{user_id}")
def get_profile(user_id: int, db: Session = Depends(get_db)):
    profile = db.query(StudentProfile).filter(StudentProfile.user_id == user_id).first()
    if not profile:
        return {"exists": False, "profile": None}
    if (profile.portrait_settings or {}).get("auto_update", True):
        if _refresh_profile_from_learning_data(profile, user_id, db):
            profile.updated_at = datetime.utcnow()
            db.commit()
    payload = _profile_payload(profile)
    db.commit()
    return {"exists": True, "profile": payload}

@app.post("/api/profile/{user_id}/init")
async def init_profile(user_id: int, db: Session = Depends(get_db)):
    subjects_row = db.query(Question.subject).distinct().all()
    subjects = [s[0] for s in subjects_row]
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="用户不存在")
    result = await orchestrator.profile_agent.build_initial_profile(user.username, subjects)
    existing = db.query(StudentProfile).filter(StudentProfile.user_id == user_id).first()
    if existing:
        for key, value in result.get("updated_profile", {}).items():
            if key in PORTRAIT_DIMENSIONS and value:
                _apply_portrait_dimension_update(existing, key, value, "来自画像初始化对话", 0.42, "init")
        existing.subject_interests = result.get("updated_profile", {}).get("subject_interests", existing.subject_interests or [])
        existing.chat_history = [{"role": "assistant", "content": result.get("response", "")}]
        existing.updated_at = datetime.utcnow()
        db.commit()
        profile = existing
    else:
        upd = result.get("updated_profile", {})
        profile = StudentProfile(
            user_id=user_id,
            knowledge_base=upd.get("knowledge_base"), cognitive_style=upd.get("cognitive_style"),
            learning_pace=upd.get("learning_pace"), weak_points=upd.get("weak_points", []), goal_orientation=upd.get("goal_orientation"),
            subject_interests=upd.get("subject_interests", []),
            chat_history=[{"role": "assistant", "content": result.get("response", "")}],
            profile_completeness=0.1
        )
        db.add(profile)
        for key, value in upd.items():
            if key in PORTRAIT_DIMENSIONS and value:
                _apply_portrait_dimension_update(profile, key, value, "来自画像初始化对话", 0.42, "init")
        db.commit()
        db.refresh(profile)
    return {"profile_id": profile.id, "initial_message": result.get("response", ""),
            "next_questions": result.get("next_questions", [])[:1]}

@app.post("/api/profile/{user_id}/chat")
async def profile_chat(user_id: int, body: dict, db: Session = Depends(get_db)):
    message = body.get("message", "")
    profile = db.query(StudentProfile).filter(StudentProfile.user_id == user_id).first()
    current = {}
    if profile:
        current = {
            "knowledge_base": profile.knowledge_base,
            "cognitive_style": profile.cognitive_style,
            "learning_pace": profile.learning_pace,
            "weak_points": profile.weak_points or [],
            "goal_orientation": profile.goal_orientation,
            "subject_interests": profile.subject_interests or []
        }
    result = await orchestrator.handle_profile_chat(user_id, message, current,
                                                      [s[0] for s in db.query(Question.subject).distinct().all()])
    if not profile:
        profile = StudentProfile(user_id=user_id, chat_history=[], weak_points=[], subject_interests=[])
        db.add(profile)
    history = profile.chat_history or []
    history.append({"role": "user", "content": message})
    history.append({"role": "assistant", "content": result.get("response", "")})
    upd = result.get("updated_profile", {})
    for key, value in upd.items():
        if key in PORTRAIT_DIMENSIONS and value:
            _apply_portrait_dimension_update(profile, key, value, "来自本轮画像对话", 0.72, "chat")
    if upd.get("subject_interests"):
        profile.subject_interests = upd["subject_interests"]
    profile.chat_history = history[-20:]
    _refresh_profile_from_learning_data(profile, user_id, db)
    profile.profile_completeness = sum(1 for item in _portrait_dimensions(profile).values() if item.get("value") != "待了解") / len(PORTRAIT_DIMENSIONS)
    profile.updated_at = datetime.utcnow()
    db.commit()
    return {"response": result.get("response", ""), "updated_profile": _profile_payload(profile),
            "next_questions": result.get("next_questions", [])[:1],
            "completeness": profile.profile_completeness}


@app.put("/api/profile/{user_id}/dimensions/{dimension}")
def update_profile_dimension(user_id: int, dimension: str, body: dict, db: Session = Depends(get_db)):
    profile = db.query(StudentProfile).filter(StudentProfile.user_id == user_id).first()
    if not profile:
        raise HTTPException(status_code=404, detail="画像不存在，请先初始化")
    value = str(body.get("value", "")).strip()
    if not value:
        raise HTTPException(status_code=400, detail="请填写画像结论")
    try:
        _apply_portrait_dimension_update(profile, dimension, value, "用户主动填写或修改", 1.0, "manual", body.get("confirmed", False))
    except ValueError:
        raise HTTPException(status_code=400, detail="不支持的画像维度")
    profile.updated_at = datetime.utcnow()
    db.commit()
    return {"profile": _profile_payload(profile)}


@app.post("/api/profile/{user_id}/dimensions/{dimension}/confirm")
def confirm_profile_dimension(user_id: int, dimension: str, db: Session = Depends(get_db)):
    profile = db.query(StudentProfile).filter(StudentProfile.user_id == user_id).first()
    if not profile:
        raise HTTPException(status_code=404, detail="画像不存在")
    dimensions = _portrait_dimensions(profile)
    if dimension not in dimensions:
        raise HTTPException(status_code=400, detail="不支持的画像维度")
    dimensions[dimension]["confirmed"] = True
    dimensions[dimension]["updated_at"] = datetime.utcnow().isoformat()
    profile.portrait_dimensions = dimensions
    profile.portrait_history = list(profile.portrait_history or [])[-79:] + [{"at": datetime.utcnow().isoformat(), "dimension": dimension, "source": "manual", "reason": "用户确认画像结论", "applied": True}]
    profile.updated_at = datetime.utcnow()
    db.commit()
    return {"profile": _profile_payload(profile)}


@app.patch("/api/profile/{user_id}/settings")
def update_profile_settings(user_id: int, body: dict, db: Session = Depends(get_db)):
    profile = db.query(StudentProfile).filter(StudentProfile.user_id == user_id).first()
    if not profile:
        raise HTTPException(status_code=404, detail="画像不存在")
    settings = {"auto_update": True, "personalized_recommendations": True, **(profile.portrait_settings or {})}
    for key in ("auto_update", "personalized_recommendations"):
        if key in body:
            settings[key] = bool(body[key])
    profile.portrait_settings = settings
    profile.updated_at = datetime.utcnow()
    db.commit()
    return {"profile": _profile_payload(profile)}


@app.post("/api/profile/{user_id}/refresh")
def refresh_profile(user_id: int, db: Session = Depends(get_db)):
    profile = db.query(StudentProfile).filter(StudentProfile.user_id == user_id).first()
    if not profile:
        raise HTTPException(status_code=404, detail="画像不存在")
    _refresh_profile_from_learning_data(profile, user_id, db)
    profile.updated_at = datetime.utcnow()
    db.commit()
    return {"profile": _profile_payload(profile)}


@app.get("/api/profile/{user_id}/export")
def export_profile(user_id: int, db: Session = Depends(get_db)):
    profile = db.query(StudentProfile).filter(StudentProfile.user_id == user_id).first()
    if not profile:
        raise HTTPException(status_code=404, detail="画像不存在")
    return {"exported_at": datetime.utcnow().isoformat(), "profile": _profile_payload(profile)}


@app.post("/api/profile/{user_id}/reset")
def reset_profile(user_id: int, db: Session = Depends(get_db)):
    profile = db.query(StudentProfile).filter(StudentProfile.user_id == user_id).first()
    if not profile:
        raise HTTPException(status_code=404, detail="画像不存在")
    profile.knowledge_base = None
    profile.cognitive_style = None
    profile.learning_pace = None
    profile.weak_points = []
    profile.goal_orientation = None
    profile.subject_interests = []
    profile.chat_history = []
    profile.portrait_dimensions = _portrait_defaults()
    profile.portrait_history = [{"at": datetime.utcnow().isoformat(), "dimension": "all", "source": "manual", "reason": "用户重置画像", "applied": True}]
    # 重置后由用户主动决定是否重新开启行为推断，避免旧记录立即把刚清空的画像填回去。
    profile.portrait_settings = {"auto_update": False, "personalized_recommendations": True, **(profile.portrait_settings or {})}
    profile.portrait_settings["auto_update"] = False
    profile.profile_completeness = 0.0
    profile.updated_at = datetime.utcnow()
    db.commit()
    return {"profile": _profile_payload(profile)}


@app.post("/api/conversations/{user_id}/ensure")
def ensure_conversation(user_id: int, body: dict, db: Session = Depends(get_db)):
    scenario = body.get("scenario", "tutor")
    conversation_key = body.get("conversation_key")
    title = body.get("title")
    subject = body.get("subject")
    context_summary = body.get("context_summary")
    initial_messages = body.get("initial_messages", [])
    saved_messages = body.get("messages")
    extra = body.get("extra", {})
    conversation = get_or_create_conversation(
        db, user_id, scenario, conversation_key, title, subject, context_summary, initial_messages, extra
    )
    if isinstance(saved_messages, list):
        conversation.messages = normalize_chat_messages(saved_messages)[-40:]
    elif initial_messages and not (conversation.messages or []):
        conversation.messages = normalize_chat_messages(initial_messages)
    conversation.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(conversation)
    return {
        "id": conversation.id,
        "scenario": conversation.scenario,
        "conversation_key": conversation.conversation_key,
        "subject": conversation.subject,
        "title": conversation.title,
        "context_summary": conversation.context_summary,
        "messages": normalize_chat_messages(conversation.messages),
        "extra": conversation.extra or {},
        "updated_at": str(conversation.updated_at)
    }


@app.get("/api/conversations/{user_id}")
def get_conversations(user_id: int, scenario: str, conversation_key: Optional[str] = None,
                      db: Session = Depends(get_db)):
    query = db.query(ChatConversation).filter(
        ChatConversation.user_id == user_id,
        ChatConversation.scenario == scenario
    )
    if conversation_key is None:
        query = query.filter(ChatConversation.conversation_key.is_(None))
    else:
        query = query.filter(ChatConversation.conversation_key == conversation_key)
    conversation = query.order_by(ChatConversation.updated_at.desc()).first()
    if not conversation:
        return {"exists": False, "conversation": None}
    return {
        "exists": True,
        "conversation": {
            "id": conversation.id,
            "scenario": conversation.scenario,
            "conversation_key": conversation.conversation_key,
            "subject": conversation.subject,
            "title": conversation.title,
            "context_summary": conversation.context_summary,
            "messages": normalize_chat_messages(conversation.messages),
            "extra": conversation.extra or {},
            "updated_at": str(conversation.updated_at)
        }
    }


@app.get("/api/conversations/{user_id}/list")
def list_conversations(user_id: int, scenario: str = "tutor", db: Session = Depends(get_db)):
    conversations = db.query(ChatConversation).filter(
        ChatConversation.user_id == user_id,
        ChatConversation.scenario == scenario
    ).order_by(ChatConversation.updated_at.desc()).limit(30).all()
    return {"conversations": [{
        "id": item.id,
        "conversation_key": item.conversation_key,
        "title": item.title or "AI 辅导",
        "subject": item.subject,
        "preview": next((str(message.get("content") or "")[:60] for message in reversed(item.messages or []) if message.get("content")), ""),
        "updated_at": str(item.updated_at)
    } for item in conversations]}


@app.delete("/api/conversations/{user_id}")
def clear_conversation(user_id: int, scenario: str, conversation_key: Optional[str] = None,
                       db: Session = Depends(get_db)):
    query = db.query(ChatConversation).filter(
        ChatConversation.user_id == user_id,
        ChatConversation.scenario == scenario
    )
    if conversation_key is None:
        query = query.filter(ChatConversation.conversation_key.is_(None))
    else:
        query = query.filter(ChatConversation.conversation_key == conversation_key)
    conversation = query.order_by(ChatConversation.updated_at.desc()).first()
    if not conversation:
        return {"message": "会话不存在，无需清空"}
    conversation.messages = []
    conversation.updated_at = datetime.utcnow()
    db.commit()
    return {"message": "会话历史已清空"}


# --- 智能辅导（SSE流式） ---

def _tutor_auto_learning_context(db: Session, user_id: int | None, subject: str | None) -> str:
    if not user_id:
        return ""
    snapshot = get_resource_learning_context(user_id, subject, db)
    recent = db.query(WrongQuestion).filter(WrongQuestion.user_id == user_id).order_by(WrongQuestion.error_time.desc()).limit(3).all()
    portrait = db.query(StudentProfile).filter(StudentProfile.user_id == user_id).first()
    portrait_values = _portrait_context_for_module(portrait).get("learning_portrait", {})
    wrong = "、".join(item.knowledge_point or "" for item in recent if item.knowledge_point) or "暂无"
    stage = snapshot.get("current_stage") or {}
    return _compact_resource_text("\n".join([
        f"当前科目：{snapshot.get('subject') or subject or '综合'}",
        f"最近错题：{wrong}",
        f"薄弱知识点：{'、'.join(item.get('topic') or '' for item in snapshot.get('weak_points') or []) or '暂无'}",
        f"当前学习阶段：{stage.get('name') or '未设置'}",
        f"关联知识点：{'、'.join(stage.get('topics') or []) or '暂无'}",
        f"已确认学习画像：{'；'.join(f'{key}：{value}' for key, value in portrait_values.items()) or '暂无'}",
    ]), 900)

@app.post("/api/tutor/stream")
async def tutor_stream(body: dict, db: Session = Depends(get_db)):
    question = body.get("question", "")
    context = body.get("context", "")
    profile = body.get("profile")
    user_id = body.get("user_id")
    subject = body.get("subject")
    scenario = body.get("scenario", "tutor")
    conversation_key = body.get("conversation_key")
    conversation_title = body.get("title")
    history = normalize_chat_messages(body.get("history", []))
    attachment_ids = body.get("attachment_ids") or []
    workflow_id = f"wf_{uuid.uuid4().hex[:12]}"
    chunks = search_knowledge_chunks(db, user_id, f"{question}\n{context}", subject, limit=4)
    citations = serialize_citations(chunks)
    rag_context = build_rag_context(chunks)
    attachment_context, attachment_citations = _tutor_attachment_context(db, user_id, attachment_ids, question, subject) if user_id else ("", [])
    citations.extend(attachment_citations)
    auto_learning_context = _tutor_auto_learning_context(db, user_id, subject)
    merged_context = "\n\n".join(part for part in [auto_learning_context, context, rag_context, attachment_context] if part)
    chatdoc_file_ids = await get_chatdoc_ready_file_ids(db, user_id, subject)
    profile_fields = 0
    if isinstance(profile, dict):
        profile_fields = sum(1 for value in profile.values() if value not in (None, "", [], {}))

    add_workflow_log(
        db, workflow_id, user_id, "tutor", "画像分析", "ProfileAgent",
        input_summary=subject or "general",
        output_summary=f"识别当前科目 {subject or '综合'}，读取 {profile_fields} 项画像信息，补充上下文 {len(context or '')} 字"
    )
    add_workflow_log(db, workflow_id, user_id, "tutor", "资料检索", "KnowledgeRetriever",
                     input_summary=question,
                     output_summary=(f"命中 {len(citations)} 条本地资料，ChatDoc 可问答文档 {len(chatdoc_file_ids)} 份"),
                     citations=citations)
    add_workflow_log(db, workflow_id, user_id, "tutor", "智能辅导", "TutoringAgent",
                     input_summary=question, output_summary="流式生成个性化答疑")
    db.commit()

    async def generate():
        response_text = ""
        yield f"data: {json.dumps({'workflow_id': workflow_id, 'citations': citations}, ensure_ascii=False)}\n\n"
        if chatdoc_file_ids:
            try:
                document_messages = [
                    {"role": item["role"], "content": item["content"]}
                    for item in history[-6:]
                    if item.get("role") in {"user", "assistant"} and item.get("content")
                ]
                if not document_messages or document_messages[-1].get("content") != question:
                    document_messages.append({"role": "user", "content": question})
                async for event in ai_client.stream_document_chat(
                    document_messages, file_ids=chatdoc_file_ids, temperature=0.2
                ):
                    content = str(event.get("content") or "")
                    if content:
                        response_text += content
                        yield f"data: {json.dumps({'content': content}, ensure_ascii=False)}\n\n"
            except XFYunServiceError:
                response_text = ""
        if not response_text:
            try:
                async for chunk in orchestrator.tutoring_agent.tutor_stream(question, merged_context, profile):
                    response_text += chunk or ""
                    yield f"data: {json.dumps({'content': chunk}, ensure_ascii=False)}\n\n"
            except XFYunServiceError as exc:
                response_text = str(exc)
                yield f"data: {json.dumps({'error': response_text}, ensure_ascii=False)}\n\n"
        sanitized_response = safety_checker.sanitize_output(response_text)
        safety_result = await safety_checker.check_content_safety(sanitized_response)
        safety_summary = "安全检测通过，回答可直接展示"
        if not safety_result.get("is_safe", True):
            issues = "；".join(safety_result.get("issues", [])[:2]) or "检测到潜在风险"
            safety_summary = f"检测到需要关注的问题：{issues}"
        if user_id:
            local_db = SessionLocal()
            try:
                add_workflow_log(
                    local_db, workflow_id, user_id, "tutor", "安全校验", "SafetyAgent",
                    input_summary=question[:300],
                    output_summary=safety_summary,
                    citations=citations,
                    status="completed" if safety_result.get("is_safe", True) else "running"
                )
                default_titles = {
                    "tutor": "AI 智能辅导",
                    "practice_followup": "答题后复盘追问"
                }
                conversation = get_or_create_conversation(
                    local_db,
                    user_id=user_id,
                    scenario=scenario,
                    conversation_key=conversation_key,
                    title=conversation_title or default_titles.get(scenario, "AI 对话"),
                    subject=subject,
                    context_summary=context[:1000] if context else None,
                    extra={"workflow_id": workflow_id}
                )
                messages = normalize_chat_messages(conversation.messages)
                if history:
                    messages = history
                if not messages or messages[-1].get("role") != "user" or messages[-1].get("content") != question:
                    messages.append({"role": "user", "content": question, "citations": []})
                messages.append({
                    "role": "assistant",
                    "content": sanitized_response,
                    "citations": citations,
                    "workflow_id": workflow_id
                })
                conversation.messages = messages[-40:]
                conversation.updated_at = datetime.utcnow()
                local_db.commit()
            finally:
                local_db.close()
        yield "data: [DONE]\n\n"

    return StreamingResponse(generate(), media_type="text/event-stream",
                             headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})


# --- 知识探索树与分支卡片 ---

@app.get("/api/knowledge-trees/questions/{question_id}")
def get_knowledge_tree(question_id: int, user_id: int, db: Session = Depends(get_db)):
    tree = _get_user_tree(db, user_id, question_id)
    if not tree:
        return {"exists": False, "tree": None}
    return {"exists": True, "tree": _tree_payload(db, tree)}


@app.post("/api/knowledge-trees/cards")
def create_knowledge_card(body: dict, db: Session = Depends(get_db)):
    user_id = int(body.get("user_id") or 0)
    question_id = int(body.get("question_id") or 0)
    parent_id = body.get("parent_id")
    source_content = str(body.get("source_content") or "").strip()
    if not user_id or not question_id or not source_content:
        raise HTTPException(status_code=400, detail="请提供用户、题目和需要深入的知识内容")
    question = db.query(Question).filter(Question.id == question_id).first()
    if not question:
        raise HTTPException(status_code=404, detail="题目不存在")

    tree = _get_user_tree(db, user_id, question_id)
    root_messages = []
    if not tree:
        tree = KnowledgeTree(user_id=user_id, question_id=question_id)
        db.add(tree)
        db.flush()
        root_content = str(body.get("root_content") or source_content).strip()
        root_messages = _root_card_messages(body.get("root_messages"), root_content)
        root_meta = _knowledge_metadata(root_content, f"{question.title} · 知识详解")
        root = KnowledgeCard(
            tree_id=tree.id, question_id=question_id, user_id=user_id,
            title=root_meta["title"], summary=root_meta["summary"], keywords=root_meta["keywords"],
            source_content=root_content, depth=0, child_count=0, sort_order=0
        )
        db.add(root)
        db.flush()
        tree.root_node_id = root.id
        _save_root_card_messages(db, root.id, user_id, root_messages)
        db.flush()
        parent_id = parent_id or root.id
    elif isinstance(body.get("root_messages"), list):
        # 兼容旧树：根节点过去只保存一条详解时，在首次携带追问会话进入时补齐。
        root = _get_user_card(db, tree.root_node_id, user_id)
        existing = db.query(KnowledgeCardMessage).filter(
            KnowledgeCardMessage.card_id == root.id,
            KnowledgeCardMessage.user_id == user_id,
        ).order_by(KnowledgeCardMessage.sequence).all()
        root_messages = _root_card_messages(body.get("root_messages"), root.source_content or source_content)
        if len(existing) <= 1 and len(root_messages) > 1:
            db.query(KnowledgeCardMessage).filter(KnowledgeCardMessage.card_id == root.id).delete(synchronize_session=False)
            _save_root_card_messages(db, root.id, user_id, root_messages)
            db.flush()

    # 从原题复盘弹窗创建分支时没有显式父卡片；已有知识树则默认挂到根节点。
    if not parent_id:
        parent_id = tree.root_node_id

    parent = _get_user_card(db, int(parent_id or 0), user_id)
    if parent.tree_id != tree.id:
        raise HTTPException(status_code=400, detail="父卡片不属于当前题目知识树")

    child_count = db.query(KnowledgeCard).filter(
        KnowledgeCard.parent_id == parent.id,
        KnowledgeCard.deleted_at.is_(None)
    ).count()
    if child_count >= MAX_KNOWLEDGE_CARD_CHILDREN:
        db.rollback()
        raise HTTPException(status_code=409, detail="当前节点最多支持 5 个深入方向")
    metadata = _knowledge_metadata(source_content)
    card = KnowledgeCard(
        tree_id=tree.id, question_id=question_id, user_id=user_id, parent_id=parent.id,
        title=metadata["title"], summary=metadata["summary"], keywords=metadata["keywords"],
        source_content=source_content, source_message_id=body.get("source_message_id"),
        depth=(parent.depth or 0) + 1, child_count=0, sort_order=child_count + 1
    )
    db.add(card)
    db.flush()
    parent.child_count = child_count + 1
    tree.last_viewed_card_id = card.id
    tree.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(card)
    return {"card": _serialize_knowledge_card(card), "tree_id": tree.id, "root_node_id": tree.root_node_id}


@app.get("/api/knowledge-cards/{card_id}")
def get_knowledge_card(card_id: int, user_id: int, db: Session = Depends(get_db)):
    card = _get_user_card(db, card_id, user_id)
    tree = card.tree
    tree.last_viewed_card_id = card.id
    tree.updated_at = datetime.utcnow()
    db.commit()
    parent = _get_user_card(db, card.parent_id, user_id) if card.parent_id else None
    return {
        "card": _serialize_knowledge_card(card),
        "parent": _serialize_knowledge_card(parent) if parent else None,
        "is_root": card.id == tree.root_node_id,
        "max_children": MAX_KNOWLEDGE_CARD_CHILDREN
    }


@app.get("/api/knowledge-cards/{card_id}/messages")
def get_knowledge_card_messages(card_id: int, user_id: int, db: Session = Depends(get_db)):
    _get_user_card(db, card_id, user_id)
    messages = db.query(KnowledgeCardMessage).filter(
        KnowledgeCardMessage.card_id == card_id,
        KnowledgeCardMessage.user_id == user_id
    ).order_by(KnowledgeCardMessage.sequence).all()
    return {"messages": [{
        "id": item.id, "role": item.role, "content": item.content, "sequence": item.sequence,
        "context_snapshot": item.context_snapshot or "", "citations": item.citations or [],
        "status": item.status, "created_at": str(item.created_at)
    } for item in messages]}


@app.patch("/api/knowledge-cards/{card_id}")
def update_knowledge_card(card_id: int, body: dict, user_id: int, db: Session = Depends(get_db)):
    card = _get_user_card(db, card_id, user_id)
    title = str(body.get("title") or "").strip()
    if not title:
        raise HTTPException(status_code=400, detail="卡片标题不能为空")
    card.title = title[:48]
    card.updated_at = datetime.utcnow()
    db.commit()
    return {"card": _serialize_knowledge_card(card)}


@app.post("/api/knowledge-cards/{card_id}/summary")
async def refresh_knowledge_card_summary(card_id: int, user_id: int, db: Session = Depends(get_db)):
    card = _get_user_card(db, card_id, user_id)
    recent = db.query(KnowledgeCardMessage).filter(
        KnowledgeCardMessage.card_id == card.id
    ).order_by(KnowledgeCardMessage.sequence.desc()).limit(8).all()
    material = "\n".join(item.content or "" for item in reversed(recent)) or card.source_content
    fallback = _knowledge_metadata(material, card.title)
    try:
        prompt = (
            "请为学习知识卡片输出 JSON：title（不超过18字）、keywords（1-3个字符串）、summary（不超过80字）。"
            "只输出 JSON。内容：\n" + material[:4000]
        )
        result = await ai_client.chat("你是学习内容整理助手。", prompt, temperature=0.2)
        parsed = extract_json_payload(result) or {}
        if isinstance(parsed, dict):
            fallback["title"] = str(parsed.get("title") or fallback["title"])[:48]
            raw_keywords = parsed.get("keywords")
            if isinstance(raw_keywords, list):
                fallback["keywords"] = [str(item)[:20] for item in raw_keywords if str(item).strip()][:3] or fallback["keywords"]
            fallback["summary"] = str(parsed.get("summary") or fallback["summary"])[:180]
    except Exception:
        pass
    card.title, card.keywords, card.summary = fallback["title"], fallback["keywords"], fallback["summary"]
    card.updated_at = datetime.utcnow()
    db.commit()
    return {"card": _serialize_knowledge_card(card)}


@app.post("/api/knowledge-cards/{card_id}/messages")
async def ask_knowledge_card(card_id: int, body: dict, user_id: int, db: Session = Depends(get_db)):
    card = _get_user_card(db, card_id, user_id)
    question_text = str(body.get("question") or "").strip()
    if not question_text:
        raise HTTPException(status_code=400, detail="请输入要继续追问的问题")
    context = _build_card_context(db, card)
    user_message = KnowledgeCardMessage(
        card_id=card.id, user_id=user_id, role="user", content=question_text,
        sequence=_next_card_sequence(db, card.id), context_snapshot=context[:6000], status="completed"
    )
    db.add(user_message)
    card.updated_at = datetime.utcnow()
    card.tree.last_viewed_card_id = card.id
    db.commit()

    chunks = search_knowledge_chunks(db, user_id, f"{question_text}\n{context}", None, limit=3)
    citations = serialize_citations(chunks)
    rag_context = build_rag_context(chunks)
    merged_context = "\n\n".join(item for item in [context, rag_context] if item)
    question_subject = db.query(Question.subject).filter(Question.id == card.question_id).scalar()
    chatdoc_file_ids = await get_chatdoc_ready_file_ids(db, user_id, question_subject)

    async def generate():
        response_text = ""
        yield f"data: {json.dumps({'citations': citations}, ensure_ascii=False)}\n\n"
        try:
            if chatdoc_file_ids:
                try:
                    async for event in ai_client.stream_document_chat(
                        [{"role": "user", "content": question_text}],
                        file_ids=chatdoc_file_ids,
                        temperature=0.2,
                    ):
                        content = str(event.get("content") or "")
                        if content:
                            response_text += content
                            yield f"data: {json.dumps({'content': content}, ensure_ascii=False)}\n\n"
                except XFYunServiceError:
                    response_text = ""
            if not response_text:
                async for chunk in orchestrator.tutoring_agent.tutor_stream(question_text, merged_context, None):
                    response_text += chunk or ""
                    yield f"data: {json.dumps({'content': chunk}, ensure_ascii=False)}\n\n"
            sanitized = safety_checker.sanitize_output(response_text)
            local_db = SessionLocal()
            try:
                local_card = _get_user_card(local_db, card_id, user_id)
                local_db.add(KnowledgeCardMessage(
                    card_id=card_id, user_id=user_id, role="assistant", content=sanitized,
                    sequence=_next_card_sequence(local_db, card_id), context_snapshot=merged_context[:6000],
                    citations=citations, status="completed"
                ))
                metadata = _knowledge_metadata(f"{local_card.source_content}\n{sanitized}", local_card.title)
                local_card.summary = metadata["summary"]
                local_card.keywords = metadata["keywords"] or local_card.keywords
                local_card.updated_at = datetime.utcnow()
                local_db.commit()
            finally:
                local_db.close()
        except Exception as exc:
            local_db = SessionLocal()
            try:
                local_db.add(KnowledgeCardMessage(
                    card_id=card_id, user_id=user_id, role="assistant",
                    content="这轮回答暂时没有生成成功，请点击重新生成后再试。",
                    sequence=_next_card_sequence(local_db, card_id), context_snapshot=context[:6000], status="failed"
                ))
                local_db.commit()
            finally:
                local_db.close()
            yield f"data: {json.dumps({'error': 'AI 回复失败，可重新生成'}, ensure_ascii=False)}\n\n"
        yield "data: [DONE]\n\n"

    return StreamingResponse(generate(), media_type="text/event-stream",
                             headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})


@app.post("/api/knowledge-trees/questions/{question_id}/last-viewed")
def update_knowledge_tree_last_viewed(question_id: int, body: dict, user_id: int, db: Session = Depends(get_db)):
    tree = _get_user_tree(db, user_id, question_id)
    if not tree:
        raise HTTPException(status_code=404, detail="知识探索树不存在")
    card = _get_user_card(db, int(body.get("card_id") or 0), user_id)
    if card.tree_id != tree.id:
        raise HTTPException(status_code=400, detail="卡片不属于当前知识树")
    tree.last_viewed_card_id = card.id
    tree.updated_at = datetime.utcnow()
    db.commit()
    return {"last_viewed_card_id": card.id}


@app.delete("/api/knowledge-cards/{card_id}")
def delete_knowledge_card(card_id: int, user_id: int, db: Session = Depends(get_db)):
    card = _get_user_card(db, card_id, user_id)
    tree = card.tree
    if card.id == tree.root_node_id:
        raise HTTPException(status_code=400, detail="根节点不能删除")
    descendants = _card_descendants(db, card.id, user_id)
    deleting_ids = [card.id] + [item.id for item in descendants]
    parent = _get_user_card(db, card.parent_id, user_id) if card.parent_id else None
    db.query(KnowledgeCardMessage).filter(KnowledgeCardMessage.card_id.in_(deleting_ids)).delete(synchronize_session=False)
    db.query(KnowledgeCard).filter(KnowledgeCard.id.in_(deleting_ids)).delete(synchronize_session=False)
    if parent:
        parent.child_count = max(0, (parent.child_count or 1) - 1)
        parent.updated_at = datetime.utcnow()
    if tree.last_viewed_card_id in deleting_ids:
        tree.last_viewed_card_id = parent.id if parent else tree.root_node_id
    tree.updated_at = datetime.utcnow()
    db.commit()
    return {"deleted_count": len(deleting_ids), "return_card_id": parent.id if parent else tree.root_node_id}


# --- 学习资源工作台 ---

RESOURCE_WORKBENCH_TYPES = {
    "lecture_doc", "mind_map", "code_example", "reading_material", "animation_script", "presentation_deck",
}
PRESENTATION_TEMPLATES = {"classic", "mint", "dark", "warm"}
RESOURCE_GENERATION_CONTEXT_MAX_CHARS = 2600
RESOURCE_RAG_CONTEXT_MAX_CHARS = 900
RESOURCE_CHATDOC_CONTEXT_MAX_CHARS = 900
RESOURCE_CLIENT_CONTEXT_MAX_CHARS = 360


def _resource_unique_texts(values, limit: int = 10) -> list[str]:
    result = []
    for value in values:
        text_value = str(value or "").strip()
        if text_value and text_value not in result:
            result.append(text_value)
        if len(result) >= limit:
            break
    return result


def _compact_resource_text(value: object, limit: int) -> str:
    """Keep model context useful while leaving a safe Spark token budget for output."""
    text_value = str(value or "").strip()
    if len(text_value) <= limit:
        return text_value
    head = max(1, int(limit * 0.72))
    tail = max(1, limit - head - 16)
    return f"{text_value[:head]}\n…[上下文已压缩]…\n{text_value[-tail:]}"


def normalize_presentation_payload(content: object, topic: str, reference_titles: list[str] | None = None,
                                   template: str = "classic") -> dict:
    """Convert model output into a small, editable learning-deck outline."""
    value = content
    if isinstance(value, str):
        try:
            value = json.loads(value)
        except (TypeError, ValueError):
            value = {"slides": [{"title": f"{topic}核心要点", "bullets": [value]}]}
    if not isinstance(value, dict):
        value = {"slides": []}
    raw_slides = value.get("slides") or value.get("pages") or []
    slides = []
    for index, raw_slide in enumerate(raw_slides[:7], start=1):
        if not isinstance(raw_slide, dict):
            raw_slide = {"title": f"知识点 {index}", "bullets": [str(raw_slide)]}
        bullets = raw_slide.get("bullets") or raw_slide.get("points") or raw_slide.get("content") or []
        if isinstance(bullets, str):
            bullets = [line.lstrip("-• ").strip() for line in bullets.splitlines() if line.strip()]
        slides.append({
            "title": str(raw_slide.get("title") or f"{topic}知识点 {index}").strip(),
            "subtitle": str(raw_slide.get("subtitle") or "").strip(),
            "bullets": [str(item).strip() for item in bullets if str(item).strip()][:6],
            "note": str(raw_slide.get("note") or raw_slide.get("speaker_note") or "").strip(),
            "example": str(raw_slide.get("example") or "").strip(),
            "layout": "content",
        })
    cover = {
        "title": f"{topic}学习课件",
        "subtitle": "结合当前学习状态生成的可编辑学习材料",
        "bullets": _resource_unique_texts([topic, *(slides[0].get("bullets") if slides else [])], 3),
        "layout": "cover",
    }
    references = _resource_unique_texts(reference_titles or [], 5)
    reference_slide = {
        "title": "资料来源与延伸学习",
        "bullets": references or ["本课件依据当前学习状态与已保存的学习资料生成。"],
        "layout": "references",
    }
    selected_template = template if template in PRESENTATION_TEMPLATES else "classic"
    return {
        "title": cover["title"], "topic": topic, "template": selected_template,
        "slides": [cover, *slides, reference_slide],
    }


def export_resource_presentation(payload: dict, user_id: int, resource_id: int) -> str:
    """Generate an editable PPTX through the frontend's Node-based deck exporter."""
    node_binary = shutil.which("node")
    exporter = Path(__file__).parent.parent / "frontend" / "scripts" / "generate-resource-presentation.mjs"
    if not node_binary or not exporter.exists():
        raise RuntimeError("PPT 导出组件不可用")
    output_dir = Path(__file__).with_name("uploads") / "resources" / str(user_id)
    output_path = output_dir / f"resource_{resource_id}.pptx"
    with tempfile.NamedTemporaryFile(mode="w", suffix=".json", encoding="utf-8", delete=False) as handle:
        json.dump(payload, handle, ensure_ascii=False)
        input_path = Path(handle.name)
    try:
        result = subprocess.run(
            [node_binary, str(exporter), str(input_path), str(output_path)],
            cwd=str(exporter.parent.parent), capture_output=True, text=True, timeout=45, check=False,
        )
        if result.returncode != 0 or not output_path.exists():
            raise RuntimeError("PPT 文件生成失败")
    finally:
        input_path.unlink(missing_ok=True)
    return str(output_path.relative_to(Path(__file__).with_name("uploads"))).replace("\\", "/")


def _resource_stage(path: LearningPath | None) -> dict:
    if not path:
        return {"name": "", "topics": [], "resources": [], "path_id": None, "path_title": ""}
    stages = [normalize_stage(stage, index) for index, stage in enumerate(path.stages or [], start=1)]
    active_stage = next((stage for stage in stages if stage.get("status") == "active"), None)
    stage = active_stage or next((stage for stage in stages if stage.get("status") == "pending"), None) or (stages[0] if stages else {})
    return {
        "name": str(stage.get("name") or "当前阶段"),
        "topics": _resource_unique_texts(stage.get("topics") or [], 6),
        "resources": _resource_unique_texts(stage.get("resources") or [], 4),
        "path_id": path.id,
        "path_title": path.title or "学习路径",
    }


def _resource_path_label(stage: dict) -> str:
    if not stage.get("path_title"):
        return ""
    return " / ".join(item for item in [stage.get("path_title"), stage.get("name")] if item)


def _resource_question_bank_options(db: Session, user_id: int, subject: str = "") -> list[dict]:
    """Expose the existing system question set and only the current user's banks."""
    custom_nodes = db.query(QuestionBank).filter(
        QuestionBank.user_id == user_id,
        QuestionBank.deleted_at.is_(None),
        QuestionBank.node_type != "directory",
    ).order_by(QuestionBank.updated_at.desc(), QuestionBank.id.desc()).all()
    node_ids = [node.id for node in custom_nodes]
    counts = dict(db.query(Question.question_bank_id, func.count(Question.id)).filter(
        Question.question_bank_id.in_(node_ids) if node_ids else False,
        Question.deleted_at.is_(None),
    ).group_by(Question.question_bank_id).all()) if node_ids else {}
    official_query = db.query(func.count(Question.id)).filter(
        Question.question_bank_id.is_(None), Question.deleted_at.is_(None),
    )
    if subject:
        official_query = official_query.filter(Question.subject == subject)
    options = [{
        "id": "official",
        "scope": "official",
        "label": f"官方题库{f' · {subject}' if subject else ''}",
        "subject": subject,
        "question_count": int(official_query.scalar() or 0),
    }]
    options.extend({
        "id": node.id,
        "scope": "custom",
        "label": f"我的题库 · {node.name}",
        "subject": node.subject,
        "topic": node.topic or "",
        "question_count": int(counts.get(node.id, 0)),
    } for node in custom_nodes)
    return options


def _resource_selected_question_bank(db: Session, user_id: int, scope: str,
                                     bank_id: object = None) -> tuple[str, QuestionBank | None]:
    normalized_scope = str(scope or "all").strip().lower()
    if normalized_scope not in {"official", "custom", "all"}:
        normalized_scope = "all"
    if normalized_scope != "custom":
        return normalized_scope, None
    try:
        node_id = int(bank_id)
    except (TypeError, ValueError):
        raise HTTPException(status_code=400, detail="请选择要依据的我的题库")
    return normalized_scope, _active_user_bank(db, node_id, user_id)


def _resource_recent_tutor_summary(conversation: ChatConversation | None) -> str:
    if not conversation:
        return ""

    def plain_text(content: object) -> str:
        value = str(content or "")
        value = re.sub(r"```[\s\S]*?```", " ", value)
        value = re.sub(r"!?(?:\[([^\]]*)\])\([^)]*\)", r"\1", value)
        value = re.sub(r"[`*_#>~]", "", value)
        return re.sub(r"\s+", " ", value).strip()

    pieces = []
    for message in normalize_chat_messages(conversation.messages)[-4:]:
        label = "学生" if message.get("role") == "user" else "AI 导师"
        content = plain_text(message.get("content"))
        if content:
            pieces.append(f"{label}：{content[:72]}")
    return "；".join(pieces)[:220]


def get_resource_learning_context(user_id: int, subject: Optional[str] = None, db: Session = Depends(get_db),
                                  question_bank_scope: str = "all", question_bank_id: object = None):
    if not db.query(User.id).filter(User.id == user_id).first():
        raise HTTPException(status_code=404, detail="用户不存在")

    question_bank_scope, selected_bank = _resource_selected_question_bank(
        db, user_id, question_bank_scope, question_bank_id
    )

    latest_tutor = db.query(ChatConversation).filter(
        ChatConversation.user_id == user_id,
        ChatConversation.scenario == "tutor",
    ).order_by(ChatConversation.updated_at.desc()).first()
    path_query = db.query(LearningPath).filter(LearningPath.user_id == user_id)
    if subject:
        path_query = path_query.filter(LearningPath.subject == subject)
    path = path_query.order_by(LearningPath.updated_at.desc()).first()

    resolved_subject = str((selected_bank.subject if selected_bank else "") or subject or "").strip() or str((latest_tutor.subject if latest_tutor else "") or "").strip() or str((path.subject if path else "") or "").strip()
    if selected_bank:
        path = db.query(LearningPath).filter(
            LearningPath.user_id == user_id, LearningPath.subject == resolved_subject,
        ).order_by(LearningPath.updated_at.desc()).first() or path

    def apply_question_bank_scope(query):
        if question_bank_scope == "official":
            return query.filter(Question.question_bank_id.is_(None))
        if selected_bank:
            return query.filter(Question.question_bank_id.in_(
                _user_bank_descendant_ids(db, selected_bank.id, user_id)
            ))
        return query

    wrong_query = db.query(PracticeRecord, Question).join(Question, PracticeRecord.question_id == Question.id).filter(
        PracticeRecord.user_id == user_id,
        PracticeRecord.is_correct.is_(False),
        Question.deleted_at.is_(None),
    )
    wrong_query = apply_question_bank_scope(wrong_query)
    if resolved_subject:
        wrong_query = wrong_query.filter(Question.subject == resolved_subject)
    wrong_records = wrong_query.order_by(PracticeRecord.created_at.desc()).limit(6).all()
    if not resolved_subject and wrong_records:
        resolved_subject = wrong_records[0][1].subject or ""
        path = db.query(LearningPath).filter(
            LearningPath.user_id == user_id,
            LearningPath.subject == resolved_subject,
        ).order_by(LearningPath.updated_at.desc()).first() or path

    stage = _resource_stage(path)
    analytics = build_learning_analytics(db, user_id, "subject", "30d")
    weak_points = [
        item for item in analytics.get("weak_points") or []
        if not resolved_subject or not item.get("subject") or item.get("subject") == resolved_subject
    ][:5]
    wrong_questions = [{
        "id": question.id,
        "title": question.title or question.content[:40],
        "topic": question.category or question.source_topic or question.title,
        "subject": question.subject or "",
    } for _, question in wrong_records]
    bank_questions_query = apply_question_bank_scope(db.query(Question).filter(Question.deleted_at.is_(None)))
    if resolved_subject:
        bank_questions_query = bank_questions_query.filter(Question.subject == resolved_subject)
    bank_topics = [
        question.category or question.source_topic or question.title
        for question in bank_questions_query.order_by(Question.created_at.desc()).limit(24).all()
    ]
    reviews_query = db.query(ReviewTask).filter(ReviewTask.user_id == user_id, ReviewTask.status == "active")
    if resolved_subject:
        reviews_query = reviews_query.filter((ReviewTask.subject == resolved_subject) | (ReviewTask.subject.is_(None)))
    reviews = [{
        "id": task.id,
        "title": task.title,
        "subject": task.subject or "",
        "source_type": task.source_type,
    } for task in reviews_query.order_by(ReviewTask.next_review_at.asc()).limit(5).all()]
    materials_query = db.query(CourseMaterial).filter(CourseMaterial.user_id == user_id)
    if resolved_subject:
        materials_query = materials_query.filter(CourseMaterial.subject == resolved_subject)
    available_sources = [{
        "title": material.title,
        "subject": material.subject,
        "source": "ChatDoc" if material.chatdoc_file_id else "课程资料",
        "chatdoc_ready": str(material.chatdoc_status or "").lower() == "vectored",
    } for material in materials_query.order_by(CourseMaterial.updated_at.desc()).limit(6).all()]
    topic_candidates = [
        *bank_topics,
        *(([selected_bank.topic, selected_bank.name]) if selected_bank else []),
        *(item.get("topic") for item in wrong_questions),
    ]
    # Once a question bank is selected, its topic list must not leak unrelated
    # learning-path or review names into the generation target selector.
    if question_bank_scope == "all":
        topic_candidates.extend([
            *stage.get("topics", []),
            *(item.get("topic") for item in weak_points),
            *(task.get("title") for task in reviews),
        ])
    topic_options = _resource_unique_texts(topic_candidates)
    recent_tutor_summary = _resource_recent_tutor_summary(latest_tutor)
    question_bank_options = _resource_question_bank_options(db, user_id, resolved_subject)
    if question_bank_scope == "official":
        selected_bank_payload = next((item for item in question_bank_options if item["scope"] == "official"), {
            "id": "official", "scope": "official", "label": "官方题库", "subject": resolved_subject,
        })
        source_path = f"系统题库 / {resolved_subject or '全部科目'}"
    elif selected_bank:
        selected_bank_payload = next((item for item in question_bank_options if item["id"] == selected_bank.id), {
            "id": selected_bank.id, "scope": "custom", "label": f"我的题库 · {selected_bank.name}", "subject": selected_bank.subject,
        })
        source_path = f"我的题库 / {selected_bank.name}"
    else:
        selected_bank_payload = {"id": "all", "scope": "all", "label": "当前学习状态", "subject": resolved_subject}
        source_path = _resource_path_label(stage)
    return {
        "subject": resolved_subject,
        "current_stage": stage,
        "source_path": source_path,
        "question_bank": selected_bank_payload,
        "question_bank_options": question_bank_options,
        "weak_points": weak_points,
        "wrong_questions": wrong_questions,
        "reviews": reviews,
        "recent_tutor_summary": recent_tutor_summary,
        "topic_options": topic_options,
        "available_sources": available_sources,
    }


def _resource_generation_reason(context: dict, topic: str) -> str:
    weak_topics = {str(item.get("topic") or "") for item in context.get("weak_points") or []}
    wrong_topics = {str(item.get("topic") or "") for item in context.get("wrong_questions") or []}
    if topic in weak_topics:
        return f"「{topic}」是近期练习中的薄弱知识点，建议优先补足。"
    if topic in wrong_topics:
        return f"「{topic}」关联了最近错题，适合先梳理再练习。"
    if topic in set(context.get("current_stage", {}).get("topics") or []):
        return f"「{topic}」位于当前学习阶段，生成资源可帮助推进阶段目标。"
    return f"结合当前学习路径、复盘与最近辅导记录，建议围绕「{topic}」继续学习。"


def _resource_prompt_context(context: dict) -> str:
    stage = context.get("current_stage") or {}
    weak = "、".join(item.get("topic") or "" for item in context.get("weak_points") or []) or "暂无"
    wrong = "、".join(item.get("topic") or "" for item in context.get("wrong_questions") or []) or "暂无"
    reviews = "、".join(item.get("title") or "" for item in context.get("reviews") or []) or "暂无"
    question_bank = context.get("question_bank") or {}
    return _compact_resource_text("\n".join([
        f"当前科目：{context.get('subject') or '综合'}",
        f"生成依据题库：{question_bank.get('label') or '当前学习状态'}",
        f"当前阶段：{stage.get('name') or '未设置'}",
        f"阶段知识点：{'、'.join(stage.get('topics') or []) or '暂无'}",
        f"薄弱知识点：{weak}",
        f"最近错题：{wrong}",
        f"待复盘：{reviews}",
        f"最近 AI 辅导：{context.get('recent_tutor_summary') or '暂无'}",
    ]), 1100)


def _serialize_generated_resource(resource: GeneratedResource, include_content: bool = False) -> dict:
    payload = {
        "id": resource.id,
        "resource_type": resource.resource_type,
        "title": resource.title,
        "content_preview": (resource.content or "")[:200],
        "tags": resource.tags or [],
        "difficulty": resource.difficulty,
        "subject": resource.subject or "",
        "topic": resource.topic or "",
        "estimated_minutes": resource.estimated_minutes or 5,
        "safety_status": resource.safety_status,
        "source_agent": resource.source_agent,
        "citations": resource.citations or [],
        "workflow_id": resource.workflow_id,
        "generation_params": resource.generation_params or {},
        "related_knowledge_points": resource.related_knowledge_points or [],
        "generation_reason": resource.generation_reason or "",
        "source_path": resource.source_path or "",
        "is_favorited": bool(resource.is_favorited),
        "interaction_state": resource.interaction_state or {},
        "learning_status": resource.learning_status or "active",
        "progress_percent": resource.progress_percent or 0,
        "last_studied_at": str(resource.last_studied_at) if resource.last_studied_at else None,
        "completed_at": str(resource.completed_at) if resource.completed_at else None,
        "deleted_at": str(resource.deleted_at) if resource.deleted_at else None,
        "created_at": str(resource.created_at),
    }
    if include_content:
        payload["content"] = resource.content or ""
    return payload


@app.get("/api/resources/context/{user_id}")
def get_resource_context_api(user_id: int, subject: Optional[str] = None,
                             question_bank_scope: str = "all", question_bank_id: Optional[int] = None,
                             db: Session = Depends(get_db)):
    return get_resource_learning_context(user_id, subject, db, question_bank_scope, question_bank_id)


@app.post("/api/resources/generate")
async def generate_resource(body: dict, db: Session = Depends(get_db)):
    user_id = int(body.get("user_id") or 0)
    if not user_id:
        raise HTTPException(status_code=400, detail="请先登录后再生成资源")
    resource_type = str(body.get("resource_type") or "lecture_doc").strip()
    if resource_type not in RESOURCE_WORKBENCH_TYPES:
        raise HTTPException(status_code=400, detail="仅支持文档、导图、代码、阅读、动画和 PPT 资源")
    presentation_template = str(body.get("presentation_template") or "classic").strip().lower()
    if presentation_template not in PRESENTATION_TEMPLATES:
        presentation_template = "classic"
    difficulty = str(body.get("difficulty") or "medium").strip()
    if difficulty not in {"easy", "medium", "hard"}:
        difficulty = "medium"
    requested_scope = str(body.get("question_bank_scope") or "all").strip().lower()
    requested_bank_id = body.get("question_bank_id")
    context_snapshot = get_resource_learning_context(
        user_id, str(body.get("subject") or "").strip() or None, db,
        requested_scope, requested_bank_id,
    )
    subject = str(context_snapshot.get("subject") or body.get("subject") or "").strip() or None
    topic = str(body.get("topic") or "").strip() or (context_snapshot.get("topic_options") or [""])[0]
    if not topic:
        raise HTTPException(status_code=400, detail="请先选择或输入目标知识点")
    requested_minutes = int(body.get("expected_minutes") or 0)
    requested_minutes = max(3, min(90, requested_minutes)) if requested_minutes else 0
    related_topics = _resource_unique_texts([
        topic,
        *(body.get("related_knowledge_points") if isinstance(body.get("related_knowledge_points"), list) else []),
        *(context_snapshot.get("current_stage", {}).get("topics") or []),
        *(item.get("topic") for item in context_snapshot.get("weak_points") or []),
    ])
    source_path = str(context_snapshot.get("source_path") or body.get("source_path") or "").strip()
    generation_reason = _resource_generation_reason(context_snapshot, topic)
    related_question_id = next((
        item.get("id") for item in context_snapshot.get("wrong_questions") or []
        if any(
            candidate and (candidate in topic or topic in candidate)
            for candidate in (str(item.get("topic") or ""), str(item.get("title") or ""))
        )
    ), None)
    stored_profile = db.query(StudentProfile).filter(StudentProfile.user_id == user_id).first()
    if stored_profile and (stored_profile.portrait_settings or {}).get("auto_update", True):
        _refresh_profile_from_learning_data(stored_profile, user_id, db)
    profile = body.get("profile") if isinstance(body.get("profile"), dict) else {}
    profile = {**_portrait_context_for_module(stored_profile), **profile}
    workflow_id = f"wf_{uuid.uuid4().hex[:12]}"
    server_context = _resource_prompt_context(context_snapshot)
    if requested_minutes:
        server_context += f"\n资源预计学习时长：{requested_minutes} 分钟。请让内容规模与该时长相称。"
    chunks = search_knowledge_chunks(db, user_id, f"{topic}\n{server_context}", subject, limit=5)
    citations = serialize_citations(chunks)
    rag_context = _compact_resource_text(build_rag_context(chunks), RESOURCE_RAG_CONTEXT_MAX_CHARS)
    chatdoc_file_ids = await get_chatdoc_ready_file_ids(db, user_id, subject)
    chatdoc_context = ""
    if chatdoc_file_ids:
        try:
            reference_parts = []
            async for event in ai_client.stream_document_chat(
                [{"role": "user", "content": f"请概括与“{topic}”相关的课程资料要点，用于生成学习资源，并保留关键来源信息。"}],
                file_ids=chatdoc_file_ids,
                temperature=0.1,
            ):
                if event.get("content"):
                    remaining = RESOURCE_CHATDOC_CONTEXT_MAX_CHARS - sum(len(part) for part in reference_parts)
                    if remaining <= 0:
                        break
                    reference_parts.append(str(event["content"])[:remaining])
            chatdoc_context = _compact_resource_text("".join(reference_parts), RESOURCE_CHATDOC_CONTEXT_MAX_CHARS)
        except XFYunServiceError:
            chatdoc_context = ""
    if chatdoc_context:
        chatdoc_materials = db.query(CourseMaterial).filter(
            CourseMaterial.user_id == user_id,
            CourseMaterial.chatdoc_file_id.in_(chatdoc_file_ids),
        ).all()
        citations.extend({
            "chunk_id": f"chatdoc:{material.id}",
            "title": material.title,
            "chapter": "ChatDoc 课程资料",
            "subject": material.subject or "",
            "snippet": chatdoc_context[:320],
            "source": "ChatDoc",
        } for material in chatdoc_materials)
    merged_context = _compact_resource_text("\n\n".join(part for part in [
        server_context,
        _compact_resource_text(body.get("context"), RESOURCE_CLIENT_CONTEXT_MAX_CHARS),
        rag_context,
        chatdoc_context,
    ] if part), RESOURCE_GENERATION_CONTEXT_MAX_CHARS)

    add_workflow_log(db, workflow_id, user_id, "resource", "学习状态", "LearningContext",
                     input_summary=topic, output_summary=generation_reason)
    add_workflow_log(db, workflow_id, user_id, "resource", "资料检索", "KnowledgeRetriever",
                     input_summary=topic,
                     output_summary=f"命中 {len(citations)} 条资料引用，ChatDoc 可问答文档 {len(chatdoc_file_ids)} 份",
                     citations=citations)
    add_workflow_log(db, workflow_id, user_id, "resource", "资源生成", f"ResourceAgent-{resource_type}",
                     input_summary=topic, output_summary="按当前学习状态生成资源")
    resource = await orchestrator.generate_resources(resource_type, topic, profile, merged_context, difficulty)
    estimated_minutes = requested_minutes or max(3, min(90, int(resource.get("estimated_minutes") or 5)))
    add_workflow_log(db, workflow_id, user_id, "resource", "安全校验", "SafetyAgent",
                     input_summary=resource.get("title", topic), output_summary=f"状态：{resource.get('safety_status', 'passed')}",
                     citations=citations)
    generation_params = {
        "resource_type": resource_type,
        "topic": topic,
        "difficulty": difficulty,
        "expected_minutes": estimated_minutes,
        "current_stage": context_snapshot.get("current_stage", {}).get("name") or "",
        "question_id": related_question_id,
        "question_bank_scope": context_snapshot.get("question_bank", {}).get("scope") or "all",
        "question_bank_id": context_snapshot.get("question_bank", {}).get("id"),
        "question_bank_name": context_snapshot.get("question_bank", {}).get("label") or "",
        "presentation_mode": resource.get("presentation_mode") or ("animation_plan" if resource_type == "animation_script" else "pptx" if resource_type == "presentation_deck" else "standard"),
    }
    if resource_type == "presentation_deck":
        generation_params["presentation_template"] = presentation_template
    resource_content = str(resource.get("content", ""))
    presentation_payload = None
    if resource_type == "presentation_deck":
        presentation_payload = normalize_presentation_payload(
            resource.get("content"), topic,
            [item.get("title") or item.get("source") for item in citations if isinstance(item, dict)],
            presentation_template,
        )
        resource_content = json.dumps(presentation_payload, ensure_ascii=False)
    db_resource = GeneratedResource(
        user_id=user_id, resource_type=resource_type, title=resource.get("title", topic),
        content=resource_content, tags=resource.get("tags", []) or related_topics[:3],
        difficulty=difficulty, subject=subject, topic=topic, estimated_minutes=estimated_minutes,
        safety_status=resource.get("safety_status", "passed"), source_agent=f"ResourceAgent-{resource_type}",
        citations=citations, workflow_id=workflow_id, generation_params=generation_params,
        related_knowledge_points=related_topics, generation_reason=generation_reason, source_path=source_path or None,
        is_favorited=False, interaction_state={}, learning_status="active", progress_percent=0,
    )
    db.add(db_resource)
    db.flush()
    if presentation_payload:
        presentation_params = dict(generation_params)
        try:
            presentation_params["presentation_file"] = export_resource_presentation(presentation_payload, user_id, db_resource.id)
        except Exception:
            presentation_params["presentation_error"] = "课件文件生成失败，请重新生成后再下载。"
        db_resource.generation_params = presentation_params
    db.commit()
    db.refresh(db_resource)
    return _serialize_generated_resource(db_resource, include_content=True)


@app.get("/api/resources/{user_id}")
def get_user_resources(user_id: int, resource_type: Optional[str] = None,
                       subject: Optional[str] = None, difficulty: Optional[str] = None,
                       learning_status: Optional[str] = None, keyword: Optional[str] = None,
                       include_deleted: bool = False, limit: int = 80, db: Session = Depends(get_db)):
    query = db.query(GeneratedResource).filter(GeneratedResource.user_id == user_id)
    query = query.filter(GeneratedResource.deleted_at.isnot(None) if include_deleted else GeneratedResource.deleted_at.is_(None))
    if resource_type:
        query = query.filter(GeneratedResource.resource_type == resource_type)
    if subject:
        query = query.filter(GeneratedResource.subject == subject)
    if difficulty:
        query = query.filter(GeneratedResource.difficulty == difficulty)
    if learning_status:
        query = query.filter(GeneratedResource.learning_status == learning_status)
    if keyword:
        keyword_like = f"%{keyword}%"
        query = query.filter((GeneratedResource.title.like(keyword_like)) | (GeneratedResource.topic.like(keyword_like)) | (GeneratedResource.content.like(keyword_like)))
    resources = query.order_by(GeneratedResource.created_at.desc()).limit(min(limit, 200)).all()
    status_counts = {"active": 0, "in_progress": 0, "completed": 0}
    for resource in resources:
        status = resource.learning_status or "active"
        status_counts[status] = status_counts.get(status, 0) + 1
    return {"resources": [_serialize_generated_resource(resource) for resource in resources], "status_counts": status_counts}


@app.get("/api/resources/detail/{resource_id}")
def get_resource_detail(resource_id: int, user_id: int, db: Session = Depends(get_db)):
    resource = db.query(GeneratedResource).filter(GeneratedResource.id == resource_id, GeneratedResource.user_id == user_id, GeneratedResource.deleted_at.is_(None)).first()
    if not resource:
        raise HTTPException(status_code=404, detail="资源不存在")
    return _serialize_generated_resource(resource, include_content=True)


@app.get("/api/resources/{resource_id}/presentation")
def download_resource_presentation(resource_id: int, user_id: int, db: Session = Depends(get_db)):
    resource = db.query(GeneratedResource).filter(
        GeneratedResource.id == resource_id,
        GeneratedResource.user_id == user_id,
        GeneratedResource.resource_type == "presentation_deck",
        GeneratedResource.deleted_at.is_(None),
    ).first()
    if not resource:
        raise HTTPException(status_code=404, detail="课件资源不存在")
    relative_path = str((resource.generation_params or {}).get("presentation_file") or f"resources/{user_id}/resource_{resource_id}.pptx")
    upload_root = Path(__file__).with_name("uploads").resolve()
    target = (upload_root / relative_path).resolve()
    if not target or upload_root not in target.parents or not target.exists():
        raise HTTPException(status_code=409, detail="课件文件暂未生成，请重新生成资源")
    if not (resource.generation_params or {}).get("presentation_file"):
        recovered_params = dict(resource.generation_params or {})
        recovered_params["presentation_file"] = relative_path
        resource.generation_params = recovered_params
        db.commit()
    filename = f"{re.sub(r'[^\w\u4e00-\u9fff-]+', '_', resource.title or '学习课件')}.pptx"
    return FileResponse(str(target), media_type="application/vnd.openxmlformats-officedocument.presentationml.presentation", filename=filename)


@app.post("/api/resources/{resource_id}/progress")
def update_resource_progress(resource_id: int, body: dict, user_id: Optional[int] = None, db: Session = Depends(get_db)):
    payload = body or {}
    resolved_user_id = payload.get("user_id") or user_id
    resource = db.query(GeneratedResource).filter(GeneratedResource.id == resource_id, GeneratedResource.user_id == resolved_user_id, GeneratedResource.deleted_at.is_(None)).first()
    if not resource:
        raise HTTPException(status_code=404, detail="资源不存在")
    if "progress_percent" in payload:
        progress_percent = max(0, min(100, int(payload.get("progress_percent") or 0)))
        resource.progress_percent = progress_percent
        resource.learning_status = derive_resource_status(progress_percent)
        resource.last_studied_at = datetime.utcnow() if progress_percent > 0 else resource.last_studied_at
        resource.completed_at = datetime.utcnow() if progress_percent >= 100 else None
    if "is_favorited" in payload:
        resource.is_favorited = bool(payload.get("is_favorited"))
    if isinstance(payload.get("interaction_state"), dict):
        merged_state = dict(resource.interaction_state or {})
        merged_state.update(payload["interaction_state"])
        resource.interaction_state = merged_state
    db.commit()
    db.refresh(resource)
    return _serialize_generated_resource(resource)


@app.delete("/api/resources/{resource_id}")
def delete_resource(resource_id: int, user_id: int, db: Session = Depends(get_db)):
    resource = db.query(GeneratedResource).filter(GeneratedResource.id == resource_id, GeneratedResource.user_id == user_id, GeneratedResource.deleted_at.is_(None)).first()
    if not resource:
        raise HTTPException(status_code=404, detail="资源不存在")
    resource.deleted_at = datetime.utcnow()
    db.commit()
    return {"message": "资源已移入回收站", "resource": _serialize_generated_resource(resource)}


@app.post("/api/resources/{resource_id}/restore")
def restore_resource(resource_id: int, user_id: int, db: Session = Depends(get_db)):
    resource = db.query(GeneratedResource).filter(GeneratedResource.id == resource_id, GeneratedResource.user_id == user_id, GeneratedResource.deleted_at.isnot(None)).first()
    if not resource:
        raise HTTPException(status_code=404, detail="回收站中未找到该资源")
    resource.deleted_at = None
    db.commit()
    db.refresh(resource)
    return _serialize_generated_resource(resource)


@app.delete("/api/resources/{resource_id}/permanent")
def permanently_delete_resource(resource_id: int, user_id: int, db: Session = Depends(get_db)):
    resource = db.query(GeneratedResource).filter(GeneratedResource.id == resource_id, GeneratedResource.user_id == user_id, GeneratedResource.deleted_at.isnot(None)).first()
    if not resource:
        raise HTTPException(status_code=404, detail="回收站中未找到该资源")
    db.delete(resource)
    db.commit()
    return {"message": "资源已彻底删除"}


# --- 学习路径规划 ---

def _serialize_directory_path(path: LearningPath) -> dict:
    stages = [normalize_stage(stage, index) for index, stage in enumerate(path.stages or [], start=1)]
    active_indexes = [index for index, stage in enumerate(stages, start=1) if stage.get("status") == "active"]
    current_stage = active_indexes[0] if active_indexes else min(max(int(path.current_stage or 1), 1), max(len(stages), 1))
    return {
        "id": path.id,
        "user_id": path.user_id,
        "question_bank_id": path.question_bank_id,
        "subject": path.subject,
        "title": path.title or "学习路径",
        "description": path.description or "",
        "stages": stages,
        "total_estimated_hours": float(path.total_estimated_hours or 0),
        "current_stage": current_stage,
        "status": path.status or "active",
        "created_at": str(path.created_at) if path.created_at else None,
        "updated_at": str(path.updated_at) if path.updated_at else None,
    }


def _get_owned_path(db: Session, path_id: int, user_id: int) -> LearningPath:
    path = db.query(LearningPath).filter(
        LearningPath.id == path_id,
        LearningPath.user_id == user_id,
    ).first()
    if not path:
        raise HTTPException(status_code=404, detail="学习路径不存在或无权访问")
    return path


def _get_directory_path(db: Session, user_id: int, directory_id: int) -> LearningPath | None:
    return db.query(LearningPath).filter(
        LearningPath.user_id == user_id,
        LearningPath.question_bank_id == directory_id,
    ).order_by(LearningPath.updated_at.desc()).first()


def _load_directory_diagnosis(db: Session, user_id: int) -> dict:
    diagnosis = db.query(LearningDiagnosis).filter(
        LearningDiagnosis.user_id == user_id,
    ).order_by(LearningDiagnosis.created_at.desc()).first()
    if not diagnosis:
        return {}
    try:
        parsed = json.loads(diagnosis.diagnosis or "{}")
    except (TypeError, ValueError):
        parsed = {"content": diagnosis.diagnosis or ""}
    return {
        "dimension": diagnosis.dimension,
        "range_key": diagnosis.range_key,
        "generated_at": str(diagnosis.created_at),
        "result": parsed,
    }


def _build_directory_learning_snapshot(db: Session, user_id: int, directory_id: int, target_settings: dict | None) -> tuple[dict, bool]:
    """Return concrete child data or a recursive parent outline, always scoped to one user."""
    outline = build_directory_outline(db, user_id, directory_id)
    if outline.get("is_parent_outline"):
        return outline, True

    scope = build_direct_directory_scope(db, user_id, directory_id)
    question_ids = scope.get("question_ids", [])
    questions = db.query(Question).filter(Question.id.in_(question_ids)).all() if question_ids else []
    records = db.query(PracticeRecord).filter(
        PracticeRecord.user_id == user_id,
        PracticeRecord.question_id.in_(question_ids),
    ).order_by(PracticeRecord.created_at.desc()).all() if question_ids else []
    reviews = db.query(ReviewTask).filter(
        ReviewTask.user_id == user_id,
        ReviewTask.question_id.in_(question_ids),
    ).all() if question_ids else []
    wrong_count = sum(record.is_correct is False for record in records)
    snapshot = {
        **scope,
        "questions": [{
            "id": question.id,
            "title": question.title,
            "topic": question.source_topic or question.category or question.title,
            "question_type": question.question_type,
            "difficulty": question.difficulty,
        } for question in questions[:80]],
        "practice": {
            "attempt_count": len(records),
            "wrong_count": wrong_count,
            "average_duration_seconds": round(sum(record.time_spent or 0 for record in records) / len(records), 1) if records else 0,
            "recent_records": [{
                "question_id": record.question_id,
                "is_correct": record.is_correct,
                "duration": record.time_spent or 0,
                "created_at": str(record.created_at),
            } for record in records[:30]],
        },
        "review": {
            "active_count": sum(task.status == "active" for task in reviews),
            "overdue_count": sum(task.status == "active" and task.next_review_at <= datetime.utcnow() for task in reviews),
        },
        "target_settings": target_settings or {},
    }
    return snapshot, False


def _persist_directory_stages(path: LearningPath, stages: list[dict]) -> list[dict]:
    normalized = [normalize_stage(stage, index) for index, stage in enumerate(stages or [], start=1)]
    if normalized and not any(stage.get("status") == "active" for stage in normalized):
        first_pending = next((stage for stage in normalized if stage.get("status") != "completed"), None)
        if first_pending:
            first_pending["status"] = "active"
    path.stages = normalized
    active_index = next((index for index, stage in enumerate(normalized, start=1) if stage.get("status") == "active"), 1)
    path.current_stage = active_index
    return normalized


@app.post("/api/path/plan")
async def plan_path(body: dict, db: Session = Depends(get_db)):
    user_id = body.get("user_id")
    profile = body.get("profile", {})
    subject = body.get("subject")
    stats = body.get("progress_data", {})
    directory_id = body.get("directory_id")
    target_settings = body.get("target_settings") if isinstance(body.get("target_settings"), dict) else {}
    reevaluate = bool(body.get("reevaluate"))
    if user_id:
        stored_profile = db.query(StudentProfile).filter(StudentProfile.user_id == user_id).first()
        if stored_profile:
            if (stored_profile.portrait_settings or {}).get("auto_update", True):
                _refresh_profile_from_learning_data(stored_profile, user_id, db)
            profile = {**_portrait_context_for_module(stored_profile), **(profile if isinstance(profile, dict) else {})}

    if directory_id is not None:
        if not user_id:
            raise HTTPException(status_code=400, detail="生成目录学习路径需要用户标识")
        directory = get_owned_directory(db, user_id, int(directory_id))
        snapshot, is_parent_outline = _build_directory_learning_snapshot(db, user_id, directory.id, target_settings)
        existing = _get_directory_path(db, user_id, directory.id)
        if is_parent_outline:
            if not existing:
                existing = LearningPath(
                    user_id=user_id,
                    question_bank_id=directory.id,
                    subject=directory.subject,
                    title=f"{directory.name} 学习大纲",
                    description="父目录仅汇总子目录学习进度，请进入子目录查看详细路线。",
                    stages=[],
                    status="active",
                )
                db.add(existing)
                db.commit()
                db.refresh(existing)
            response = _serialize_directory_path(existing)
            response.update({
                "is_parent_outline": True,
                "directory": {"id": directory.id, "name": directory.name, "subject": directory.subject},
                "summary": snapshot.get("summary", {}),
                "children": snapshot.get("children", []),
                "question_bank_id": directory.id,
            })
            return response

        enriched_stats = dict(stats) if isinstance(stats, dict) else {}
        enriched_stats.update({
            "directory_learning_data": snapshot,
            "learning_diagnosis": _load_directory_diagnosis(db, user_id),
            "target_settings": target_settings,
        })
        workflow_id = f"wf_{uuid.uuid4().hex[:12]}"
        add_workflow_log(db, workflow_id, user_id, "path", "画像分析", "ProfileAgent",
                         input_summary=directory.name, output_summary="读取目录范围内的练习数据和学习目标")
        path_suggestion = await orchestrator.plan_learning_path(profile, enriched_stats, directory.subject or subject)
        path_meta = normalize_learning_path_payload(path_suggestion)
        suggested_stages = path_suggestion.get("stages", []) if isinstance(path_suggestion, dict) else []
        if not existing:
            existing = LearningPath(
                user_id=user_id,
                question_bank_id=directory.id,
                subject=directory.subject or subject or "general",
                title=path_meta.get("title", f"{directory.name} 学习路径"),
                description=path_meta.get("description", ""),
                total_estimated_hours=path_meta.get("total_estimated_hours", 0),
                status="active",
            )
            db.add(existing)
        else:
            existing.title = path_meta.get("title", existing.title)
            existing.description = path_meta.get("description", existing.description)
            existing.total_estimated_hours = path_meta.get("total_estimated_hours", existing.total_estimated_hours)
        stages_to_save = merge_unfinished_stages(existing.stages, suggested_stages) if reevaluate else suggested_stages
        _persist_directory_stages(existing, stages_to_save)
        existing.updated_at = datetime.utcnow()
        db.commit()
        db.refresh(existing)
        response = _serialize_directory_path(existing)
        response.update({
            "workflow_id": workflow_id,
            "is_parent_outline": False,
            "directory": {"id": directory.id, "name": directory.name, "subject": directory.subject},
            "summary": snapshot.get("summary", {}),
        })
        return response

    workflow_id = f"wf_{uuid.uuid4().hex[:12]}"
    add_workflow_log(db, workflow_id, user_id, "path", "画像分析", "ProfileAgent",
                     input_summary=subject or "general", output_summary="读取学生画像与学习偏好")
    add_workflow_log(db, workflow_id, user_id, "path", "路径规划", "PathAgent",
                     input_summary=json.dumps(stats, ensure_ascii=False)[:600],
                     output_summary="规划阶段式学习路径")
    path_data = normalize_learning_path_payload(await orchestrator.plan_learning_path(profile, stats, subject))
    if user_id:
        normalized_subject = subject or "general"
        existing = db.query(LearningPath).filter(
            LearningPath.user_id == user_id,
            LearningPath.subject == normalized_subject
        ).first()
        if existing:
            existing.stages = path_data.get("stages", [])
            existing.title = path_data.get("title", existing.title)
            existing.description = path_data.get("description", "")
            existing.total_estimated_hours = path_data.get("total_estimated_hours", 0)
            existing.updated_at = datetime.utcnow()
            db.commit()
            path_data["id"] = existing.id
        else:
            new_path = LearningPath(
                user_id=user_id, subject=normalized_subject, title=path_data.get("title", ""),
                description=path_data.get("description", ""),
                stages=path_data.get("stages", []),
                total_estimated_hours=path_data.get("total_estimated_hours", 0)
            )
            db.add(new_path)
            db.commit()
            db.refresh(new_path)
            path_data["id"] = new_path.id
    add_workflow_log(db, workflow_id, user_id, "path", "资源衔接", "ResourceAgent",
                     input_summary=subject or "general",
                     output_summary=f"路径包含 {len(path_data.get('stages', []))} 个阶段")
    db.commit()
    path_data["workflow_id"] = workflow_id
    return path_data


@app.get("/api/path/plan/{user_id}")
def get_directory_path_plan(user_id: int, directory_id: int, db: Session = Depends(get_db)):
    get_owned_directory(db, user_id, directory_id)
    path = _get_directory_path(db, user_id, directory_id)
    if not path:
        raise HTTPException(status_code=404, detail="当前目录尚未生成学习路径")
    response = _serialize_directory_path(path)
    response["question_bank_id"] = directory_id
    return response


@app.put("/api/path/plan/{path_id}/stages/reorder")
def reorder_path_stages(path_id: int, body: dict, db: Session = Depends(get_db)):
    path = _get_owned_path(db, path_id, body.get("user_id"))
    stages = _serialize_directory_path(path)["stages"]
    requested_ids = [str(stage_id) for stage_id in body.get("stage_ids", [])]
    existing_ids = [stage["id"] for stage in stages]
    if len(requested_ids) != len(existing_ids) or set(requested_ids) != set(existing_ids):
        raise HTTPException(status_code=400, detail="阶段顺序不完整")
    old_positions = {stage["id"]: index for index, stage in enumerate(stages)}
    for index, stage_id in enumerate(requested_ids):
        stage = next(stage for stage in stages if stage["id"] == stage_id)
        if stage.get("status") == "completed" and old_positions[stage_id] != index:
            raise HTTPException(status_code=400, detail="已完成阶段不可重排")
    by_id = {stage["id"]: stage for stage in stages}
    reordered = [by_id[stage_id] for stage_id in requested_ids]
    for index, stage in enumerate(reordered, start=1):
        stage["sort_order"] = index
    _persist_directory_stages(path, reordered)
    path.updated_at = datetime.utcnow()
    db.commit()
    return _serialize_directory_path(path)


def _get_mutable_stage(path: LearningPath, stage_id: str) -> tuple[list[dict], dict]:
    stages = _serialize_directory_path(path)["stages"]
    stage = next((item for item in stages if item["id"] == str(stage_id)), None)
    if not stage:
        raise HTTPException(status_code=404, detail="学习阶段不存在")
    if stage.get("status") == "completed":
        raise HTTPException(status_code=400, detail="已完成阶段不可修改任务")
    return stages, stage


@app.post("/api/path/plan/{path_id}/tasks")
def create_path_task(path_id: int, body: dict, db: Session = Depends(get_db)):
    path = _get_owned_path(db, path_id, body.get("user_id"))
    stages, stage = _get_mutable_stage(path, body.get("stage_id"))
    draft = normalize_stage({"tasks": [body]}, stage["sort_order"])["tasks"][0]
    stage["tasks"].append(draft)
    _persist_directory_stages(path, stages)
    path.updated_at = datetime.utcnow()
    db.commit()
    return draft


@app.put("/api/path/plan/{path_id}/tasks/{task_id}")
def update_path_task(path_id: int, task_id: str, body: dict, db: Session = Depends(get_db)):
    path = _get_owned_path(db, path_id, body.get("user_id"))
    stage_id = body.get("stage_id")
    stages = _serialize_directory_path(path)["stages"]
    candidates = [next((stage for stage in stages if stage["id"] == str(stage_id)), None)] if stage_id else stages
    for stage in candidates:
        if not stage:
            continue
        if stage.get("status") == "completed":
            continue
        task = next((item for item in stage.get("tasks", []) if item["id"] == str(task_id)), None)
        if task:
            for field in ("title", "target_count", "question_ids", "topic", "completed"):
                if field in body:
                    task[field] = body[field]
            updated = normalize_stage({"tasks": [task]}, stage["sort_order"])["tasks"][0]
            task_index = stage["tasks"].index(task)
            stage["tasks"][task_index] = updated
            _persist_directory_stages(path, stages)
            path.updated_at = datetime.utcnow()
            db.commit()
            return updated
    raise HTTPException(status_code=404, detail="学习任务不存在或不可修改")


@app.delete("/api/path/plan/{path_id}/tasks/{task_id}")
def delete_path_task(path_id: int, task_id: str, user_id: int, db: Session = Depends(get_db)):
    path = _get_owned_path(db, path_id, user_id)
    stages = _serialize_directory_path(path)["stages"]
    for stage in stages:
        if stage.get("status") == "completed":
            continue
        tasks = stage.get("tasks", [])
        kept = [task for task in tasks if task["id"] != str(task_id)]
        if len(kept) != len(tasks):
            stage["tasks"] = kept
            _persist_directory_stages(path, stages)
            path.updated_at = datetime.utcnow()
            db.commit()
            return {"deleted": True, "id": str(task_id)}
    raise HTTPException(status_code=404, detail="学习任务不存在或不可删除")

@app.get("/api/path/{user_id}")
def get_paths(user_id: int, db: Session = Depends(get_db)):
    paths = db.query(LearningPath).filter(LearningPath.user_id == user_id)\
        .order_by(LearningPath.updated_at.desc()).all()
    serialized_paths = []
    should_commit = False
    for p in paths:
        normalized = normalize_learning_path_payload({
            "id": p.id,
            "subject": p.subject,
            "title": p.title,
            "description": p.description,
            "stages": p.stages,
            "total_estimated_hours": p.total_estimated_hours,
            "current_stage": p.current_stage,
            "status": p.status,
        })

        if (
            p.title != normalized["title"]
            or p.description != normalized["description"]
            or p.stages != normalized["stages"]
            or float(p.total_estimated_hours or 0) != float(normalized["total_estimated_hours"] or 0)
            or int(p.current_stage or 1) != int(normalized["current_stage"] or 1)
            or (p.status or "active") != normalized["status"]
        ):
            p.title = normalized["title"]
            p.description = normalized["description"]
            p.stages = normalized["stages"]
            p.total_estimated_hours = normalized["total_estimated_hours"]
            p.current_stage = normalized["current_stage"]
            p.status = normalized["status"]
            should_commit = True

        serialized_paths.append({
            "id": p.id,
            "subject": p.subject,
            "title": normalized["title"],
            "description": normalized["description"],
            "stages": normalized["stages"],
            "total_estimated_hours": normalized["total_estimated_hours"],
            "current_stage": normalized["current_stage"],
            "status": normalized["status"],
            "created_at": str(p.created_at)
        })

    if should_commit:
        db.commit()
    return {"paths": serialized_paths}


@app.post("/api/path/{path_id}/advance")
async def advance_path(path_id: int, body: dict, db: Session = Depends(get_db)):
    user_id = body.get("user_id")
    event = body.get("event", {})
    path = db.query(LearningPath).filter(LearningPath.id == path_id, LearningPath.user_id == user_id).first()
    if not path:
        raise HTTPException(status_code=404, detail="学习路径不存在")
    stage_count = len(path.stages or [])
    if stage_count:
        path.current_stage = min((path.current_stage or 1) + 1, stage_count)
    path.updated_at = datetime.utcnow()
    workflow_id = f"wf_{uuid.uuid4().hex[:12]}"
    add_workflow_log(db, workflow_id, user_id, "path", "路径调整", "PathAgent",
                     input_summary=json.dumps(event, ensure_ascii=False),
                     output_summary=f"当前阶段调整为 {path.current_stage}/{stage_count or 1}")
    db.commit()
    return {"id": path.id, "current_stage": path.current_stage, "workflow_id": workflow_id}


# --- 学习效果评估 ---

@app.post("/api/evaluate")
async def evaluate_learning(body: dict, db: Session = Depends(get_db)):
    user_id = body.get("user_id")
    profile = body.get("profile", {})
    subject = body.get("subject")
    practice_history_raw = body.get("practice_history", [])
    if user_id and not practice_history_raw:
        query = db.query(PracticeRecord).join(Question).filter(PracticeRecord.user_id == user_id)
        if subject:
            query = query.filter(Question.subject == subject)
        records = query.order_by(PracticeRecord.created_at.desc()).limit(50).all()
        practice_history_raw = [{
            "question": record.question.title if record.question else "",
            "subject": record.question.subject if record.question else subject,
            "is_correct": record.is_correct,
            "time_spent": record.time_spent,
            "created_at": str(record.created_at)
        } for record in records]
    workflow_id = f"wf_{uuid.uuid4().hex[:12]}"
    add_workflow_log(db, workflow_id, user_id, "evaluate", "学习数据汇总", "EvaluatorAgent",
                     input_summary=subject or "general", output_summary=f"汇总 {len(practice_history_raw)} 条练习记录")
    evaluation = await orchestrator.evaluate_learning(practice_history_raw, profile, subject)
    quick = orchestrator.evaluator_agent.quick_evaluate(body.get("stats", {}))
    evaluation = normalize_evaluation_payload(evaluation, quick)
    evaluation["quick_stats"] = quick
    report = (
        f"# 学习效果评估报告\n\n"
        f"## 综合得分\n\n{evaluation.get('overall_score', 0)}\n\n"
        f"## 优势\n\n" + "\n".join(f"- {item}" for item in evaluation.get("strengths", [])) + "\n\n"
        f"## 待提升\n\n" + "\n".join(f"- {item}" for item in evaluation.get("weaknesses_to_address", [])) + "\n\n"
        f"## 个性化反馈\n\n{evaluation.get('specific_feedback', '')}\n\n"
        f"## 下一步建议\n\n" + "\n".join(f"- {item}" for item in evaluation.get("next_focus_recommendations", []))
    )
    adjusted_path_id = None
    if user_id and subject:
        path = db.query(LearningPath).filter(LearningPath.user_id == user_id, LearningPath.subject == subject).first()
        if path and evaluation.get("overall_score", 0) >= 75 and len(path.stages or []) > 0:
            path.current_stage = min((path.current_stage or 1) + 1, len(path.stages or []))
            path.updated_at = datetime.utcnow()
            adjusted_path_id = path.id
    if user_id:
        evaluation_row = LearningEvaluation(
            user_id=user_id,
            subject=subject,
            overall_score=float(evaluation.get("overall_score", quick.get("overall_score", 0)) or 0),
            dimensions=evaluation.get("dimensions", {}),
            strengths=evaluation.get("strengths", []),
            weaknesses_to_address=evaluation.get("weaknesses_to_address", []),
            specific_feedback=evaluation.get("specific_feedback", ""),
            next_focus_recommendations=evaluation.get("next_focus_recommendations", []),
            motivational_message=evaluation.get("motivational_message", ""),
            quick_stats=quick,
            report=report,
            adjusted_path_id=adjusted_path_id
        )
        db.add(evaluation_row)
        db.flush()
        evaluation["id"] = evaluation_row.id
    add_workflow_log(db, workflow_id, user_id, "evaluate", "路径与资源反馈", "PathAgent",
                     input_summary=str(evaluation.get("weaknesses_to_address", [])),
                     output_summary=f"调整路径：{'是' if adjusted_path_id else '否'}")
    db.commit()
    evaluation["report"] = report
    evaluation["adjusted_path_id"] = adjusted_path_id
    evaluation["workflow_id"] = workflow_id
    return evaluation


@app.get("/api/evaluations/{user_id}")
def get_evaluations(user_id: int, subject: Optional[str] = None, limit: int = 20,
                    db: Session = Depends(get_db)):
    query = db.query(LearningEvaluation).filter(LearningEvaluation.user_id == user_id)
    if subject:
        query = query.filter(LearningEvaluation.subject == subject)
    rows = query.order_by(LearningEvaluation.created_at.desc()).limit(min(limit, 100)).all()
    return {"evaluations": [{
        "id": row.id,
        "subject": row.subject,
        "overall_score": row.overall_score,
        "dimensions": row.dimensions,
        "strengths": row.strengths,
        "weaknesses_to_address": row.weaknesses_to_address,
        "specific_feedback": row.specific_feedback,
        "next_focus_recommendations": row.next_focus_recommendations,
        "motivational_message": row.motivational_message,
        "quick_stats": row.quick_stats,
        "report": row.report,
        "adjusted_path_id": row.adjusted_path_id,
        "created_at": str(row.created_at)
    } for row in rows]}


# ========== 课程知识库 ==========

TUTOR_ATTACHMENT_EXTENSIONS = {".png", ".jpg", ".jpeg", ".webp", ".pdf", ".docx", ".pptx", ".md", ".markdown", ".txt"}
TUTOR_ATTACHMENT_MAX_BYTES = 8 * 1024 * 1024
TUTOR_ATTACHMENT_MAX_COUNT = 3


def _serialize_tutor_attachment(item: TutorAttachment) -> dict:
    return {
        "id": item.id, "file_name": item.file_name, "file_type": item.file_type,
        "size_bytes": item.size_bytes, "status": item.status, "error_message": item.error_message,
        "material_id": item.material_id, "created_at": item.created_at.isoformat() if item.created_at else None,
    }


@app.post("/api/tutor/attachments")
async def upload_tutor_attachment(file: UploadFile = File(...), user_id: int = Form(...), subject: str = Form(""),
                                  db: Session = Depends(get_db)):
    if not file.filename:
        raise HTTPException(status_code=400, detail="请选择附件")
    suffix = Path(file.filename).suffix.lower()
    if suffix not in TUTOR_ATTACHMENT_EXTENSIONS:
        raise HTTPException(status_code=400, detail="附件仅支持图片、PDF、Word、PPT、Markdown 和文本文件")
    raw = await file.read()
    if not raw or len(raw) > TUTOR_ATTACHMENT_MAX_BYTES:
        raise HTTPException(status_code=400, detail="附件不能为空且单个文件不能超过 8MB")
    attachment = TutorAttachment(user_id=user_id, file_name=Path(file.filename).name[:160], file_type=suffix.lstrip("."),
                                 size_bytes=len(raw), status="processing")
    db.add(attachment)
    db.flush()
    upload_dir = Path(__file__).with_name("uploads") / "tutor" / str(user_id)
    upload_dir.mkdir(parents=True, exist_ok=True)
    storage_path = upload_dir / f"{attachment.id}_{uuid.uuid4().hex[:8]}{suffix}"
    storage_path.write_bytes(raw)
    attachment.storage_path = str(storage_path)
    try:
        if suffix in {".png", ".jpg", ".jpeg", ".webp"}:
            if ai_client.chatdoc_configured:
                uploaded = await ai_client.upload_document(file.filename, raw)
                chatdoc_file_id = str(uploaded.get("fileId") or "") or None
                material = CourseMaterial(user_id=user_id, title=attachment.file_name, subject=subject or "未分类",
                                          source_type="image", source_name=attachment.file_name, chapters=[],
                                          knowledge_points=[], content="图片由 ChatDoc 解析中。", chunk_count=0,
                                          chatdoc_file_id=chatdoc_file_id, chatdoc_status="uploaded" if chatdoc_file_id else "upload_failed")
                db.add(material)
                db.flush()
                attachment.material_id = material.id
                attachment.chatdoc_file_id = chatdoc_file_id
                attachment.status = "uploaded" if chatdoc_file_id else "failed"
                attachment.error_message = None if chatdoc_file_id else "讯飞文档解析未返回文件编号。"
            else:
                attachment.status = "ocr_unavailable"
                attachment.error_message = "图片已保存；当前未配置可用的讯飞 OCR 或文档解析，无法提取文字。"
            attachment.extracted_text = ""
        else:
            text_content, source_type = extract_upload_text(file.filename, raw)
            if len(text_content.strip()) < 5:
                raise HTTPException(status_code=400, detail="附件无法提取足够文本")
            chapters = extract_chapters(text_content)
            chunks = chunk_material_text(text_content, chapters)
            chatdoc_file_id, chatdoc_status = None, "not_configured"
            if ai_client.chatdoc_configured:
                try:
                    uploaded = await ai_client.upload_document(file.filename, raw)
                    chatdoc_file_id = str(uploaded.get("fileId") or "") or None
                    chatdoc_status = "uploaded" if chatdoc_file_id else "upload_failed"
                except XFYunServiceError:
                    chatdoc_status = "upload_failed"
            material = CourseMaterial(user_id=user_id, title=attachment.file_name, subject=subject or "未分类",
                                      source_type=source_type, source_name=attachment.file_name, chapters=chapters,
                                      knowledge_points=extract_keywords(text_content, 30), content=text_content,
                                      chunk_count=len(chunks), chatdoc_file_id=chatdoc_file_id, chatdoc_status=chatdoc_status)
            db.add(material)
            db.flush()
            for index, chunk in enumerate(chunks):
                db.add(KnowledgeChunk(material_id=material.id, user_id=user_id, subject=material.subject,
                                      chapter_title=chunk["chapter_title"], chunk_index=index,
                                      content=chunk["content"], keywords=chunk["keywords"], source_title=attachment.file_name))
            attachment.material_id = material.id
            attachment.chatdoc_file_id = chatdoc_file_id
            attachment.extracted_text = text_content[:2000]
            attachment.status = "uploaded" if chatdoc_file_id else "ready"
    except HTTPException as exc:
        attachment.status = "failed"
        attachment.error_message = str(exc.detail)
    except Exception:
        attachment.status = "failed"
        attachment.error_message = "附件解析失败，请更换文件后重试。"
    db.commit()
    db.refresh(attachment)
    return _serialize_tutor_attachment(attachment)


@app.get("/api/tutor/attachments/{user_id}")
def get_tutor_attachments(user_id: int, db: Session = Depends(get_db)):
    rows = db.query(TutorAttachment).filter(TutorAttachment.user_id == user_id).order_by(TutorAttachment.created_at.desc()).limit(30).all()
    return {"attachments": [_serialize_tutor_attachment(item) for item in rows]}


@app.delete("/api/tutor/attachments/{attachment_id}")
def delete_tutor_attachment(attachment_id: int, user_id: int, db: Session = Depends(get_db)):
    item = db.query(TutorAttachment).filter(TutorAttachment.id == attachment_id, TutorAttachment.user_id == user_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="附件不存在或无权访问")
    if item.storage_path:
        try:
            Path(item.storage_path).unlink(missing_ok=True)
        except OSError:
            pass
    db.delete(item)
    db.commit()
    return {"message": "附件已移除"}


def _tutor_attachment_context(db: Session, user_id: int, attachment_ids: object, question: str, subject: str | None) -> tuple[str, list[dict]]:
    raw_ids = attachment_ids or []
    if not isinstance(raw_ids, list) or len(raw_ids) > TUTOR_ATTACHMENT_MAX_COUNT:
        raise HTTPException(status_code=400, detail="每次辅导最多引用 3 个附件")
    ids = [int(value) for value in raw_ids if str(value).isdigit()]
    if not ids:
        return "", []
    items = db.query(TutorAttachment).filter(TutorAttachment.user_id == user_id, TutorAttachment.id.in_(ids)).all()
    if len(items) != len(set(ids)):
        raise HTTPException(status_code=404, detail="附件不存在或无权访问")
    material_ids = [item.material_id for item in items if item.material_id and item.status in {"ready", "uploaded"}]
    chunks = search_knowledge_chunks(db, user_id, question, subject, limit=8)
    chunks = [chunk for chunk in chunks if chunk.material_id in material_ids][:4]
    citations = serialize_citations(chunks)
    for item in items:
        citations.append({"chunk_id": f"attachment:{item.id}", "title": item.file_name, "chapter": "辅导附件", "source": "附件"})
    return _compact_resource_text(build_rag_context(chunks), 1400), citations

@app.post("/api/materials/import")
async def import_course_material(
    file: UploadFile = File(...),
    user_id: int = Form(...),
    subject: str = Form(...),
    title: str = Form(""),
    source_url: str = Form(""),
    db: Session = Depends(get_db)
):
    if not file.filename:
        raise HTTPException(status_code=400, detail="请选择课程资料文件")
    raw = await file.read()
    text_content, source_type = extract_upload_text(file.filename, raw)
    if len(text_content.strip()) < 20:
        raise HTTPException(status_code=400, detail="资料内容过短或无法解析")
    material_title = title.strip() or file.filename
    chapters = extract_chapters(text_content)
    knowledge_points = extract_keywords(text_content, 30)
    chunks = chunk_material_text(text_content, chapters)
    chatdoc_file_id = None
    chatdoc_status = "not_configured"
    if ai_client.chatdoc_configured:
        try:
            uploaded = await ai_client.upload_document(file.filename, raw)
            chatdoc_file_id = str(uploaded.get("fileId") or "") or None
            chatdoc_status = "uploaded" if chatdoc_file_id else "upload_failed"
        except XFYunServiceError:
            # Keep the existing local knowledge base available when ChatDoc is temporarily unavailable.
            chatdoc_status = "upload_failed"
    material = CourseMaterial(
        user_id=user_id,
        title=material_title,
        subject=subject,
        source_type=source_type,
        source_name=file.filename,
        source_url=source_url or None,
        chapters=chapters,
        knowledge_points=knowledge_points,
        content=text_content,
        chunk_count=len(chunks),
        chatdoc_file_id=chatdoc_file_id,
        chatdoc_status=chatdoc_status,
    )
    db.add(material)
    db.flush()
    for index, chunk in enumerate(chunks):
        db.add(KnowledgeChunk(
            material_id=material.id,
            user_id=user_id,
            subject=subject,
            chapter_title=chunk["chapter_title"],
            chunk_index=index,
            content=chunk["content"],
            keywords=chunk["keywords"],
            source_title=material_title
        ))
    db.add(ImportRecord(
        user_id=user_id,
        import_type="materials",
        source=f"{source_type}_file",
        file_name=file.filename,
        total_count=len(chunks),
        success_count=len(chunks),
        failed_count=0,
        subjects_covered=[subject],
        status="completed"
    ))
    db.commit()
    db.refresh(material)
    return {
        "id": material.id,
        "title": material.title,
        "subject": material.subject,
        "source_type": material.source_type,
        "chapters": material.chapters,
        "knowledge_points": material.knowledge_points,
        "chunk_count": material.chunk_count,
        "chatdoc_status": material.chatdoc_status,
        "message": f"课程资料已导入，生成 {material.chunk_count} 个知识片段"
    }


@app.get("/api/materials/{user_id}")
def get_materials(user_id: int, subject: Optional[str] = None, keyword: Optional[str] = None,
                  db: Session = Depends(get_db)):
    query = db.query(CourseMaterial).filter(CourseMaterial.user_id == user_id)
    if subject:
        query = query.filter(CourseMaterial.subject == subject)
    if keyword:
        like = f"%{keyword}%"
        query = query.filter((CourseMaterial.title.like(like)) | (CourseMaterial.content.like(like)))
    rows = query.order_by(CourseMaterial.updated_at.desc()).all()
    return {"materials": [{
        "id": row.id,
        "title": row.title,
        "subject": row.subject,
        "source_type": row.source_type,
        "source_name": row.source_name,
        "source_url": row.source_url,
        "chapters": row.chapters,
        "knowledge_points": row.knowledge_points,
        "chunk_count": row.chunk_count,
        "chatdoc_status": row.chatdoc_status,
        "created_at": str(row.created_at),
        "updated_at": str(row.updated_at)
    } for row in rows]}


@app.get("/api/materials/detail/{material_id}")
def get_material_detail(material_id: int, user_id: int, db: Session = Depends(get_db)):
    material = db.query(CourseMaterial).filter(CourseMaterial.id == material_id,
                                               CourseMaterial.user_id == user_id).first()
    if not material:
        raise HTTPException(status_code=404, detail="课程资料不存在")
    chunks = db.query(KnowledgeChunk).filter(KnowledgeChunk.material_id == material_id)\
        .order_by(KnowledgeChunk.chunk_index.asc()).limit(120).all()
    return {
        "id": material.id,
        "title": material.title,
        "subject": material.subject,
        "source_type": material.source_type,
        "source_name": material.source_name,
        "source_url": material.source_url,
        "chapters": material.chapters,
        "knowledge_points": material.knowledge_points,
        "content_preview": (material.content or "")[:3000],
        "chunk_count": material.chunk_count,
        "chatdoc_status": material.chatdoc_status,
        "chunks": [{
            "id": chunk.id,
            "chapter_title": chunk.chapter_title,
            "chunk_index": chunk.chunk_index,
            "content": chunk.content,
            "keywords": chunk.keywords
        } for chunk in chunks],
        "created_at": str(material.created_at)
    }


@app.delete("/api/materials/{material_id}")
def delete_material(material_id: int, user_id: int, db: Session = Depends(get_db)):
    material = db.query(CourseMaterial).filter(CourseMaterial.id == material_id,
                                               CourseMaterial.user_id == user_id).first()
    if not material:
        raise HTTPException(status_code=404, detail="课程资料不存在")
    db.query(KnowledgeChunk).filter(KnowledgeChunk.material_id == material_id).delete()
    db.delete(material)
    db.commit()
    return {"message": "课程资料已删除"}


@app.get("/api/knowledge/search")
def search_knowledge(user_id: int, q: str, subject: Optional[str] = None,
                     limit: int = 5, db: Session = Depends(get_db)):
    chunks = search_knowledge_chunks(db, user_id, q, subject, limit=min(limit, 10))
    return {"results": [{
        "chunk_id": chunk.id,
        "material_id": chunk.material_id,
        "title": chunk.source_title,
        "subject": chunk.subject,
        "chapter": chunk.chapter_title,
        "content": chunk.content,
        "keywords": chunk.keywords
    } for chunk in chunks]}


@app.get("/api/workflows/{workflow_id}")
def get_workflow_logs(workflow_id: str, user_id: Optional[int] = None, db: Session = Depends(get_db)):
    query = db.query(AgentWorkflowLog).filter(AgentWorkflowLog.workflow_id == workflow_id)
    if user_id:
        query = query.filter(AgentWorkflowLog.user_id == user_id)
    logs = query.order_by(AgentWorkflowLog.created_at.asc()).all()
    return {"workflow_id": workflow_id, "logs": [{
        "id": log.id,
        "scenario": log.scenario,
        "step_name": log.step_name,
        "agent_name": log.agent_name,
        "status": log.status,
        "input_summary": log.input_summary,
        "output_summary": log.output_summary,
        "citations": log.citations or [],
        "created_at": str(log.created_at)
    } for log in logs]}


# ========== 学习资料导入功能 ==========

@app.post("/api/import/questions")
def import_questions_json(body: dict, user_id: int, db: Session = Depends(get_db)):
    """批量导入题目（JSON格式）"""
    questions_data = body.get("questions", [])
    if not questions_data:
        raise HTTPException(status_code=400, detail="题目数据不能为空")
    if len(questions_data) > 200:
        raise HTTPException(status_code=400, detail="单次最多导入200道题")

    success_count = 0
    failed_items = []
    subjects_covered = set()

    for idx, q in enumerate(questions_data):
        try:
            required_fields = ["title", "content", "question_type", "difficulty", "subject", "correct_answer"]
            for f in required_fields:
                if not q.get(f):
                    raise ValueError(f"缺少必要字段: {f}")

            options_str = json.dumps(q["options"]) if q.get("options") else None
            question = Question(
                title=q["title"][:200],
                content=q["content"],
                question_type=normalize_question_type(q.get("question_type", "single_choice")),
                difficulty=q.get("difficulty", "medium"),
                subject=q.get("subject", "通用"),
                category=q.get("category") or infer_question_category(q.get("subject", "通用"), q["title"], q["content"]),
                options=options_str,
                type_config=json.dumps(q["type_config"], ensure_ascii=False) if isinstance(q.get("type_config"), dict) else q.get("type_config"),
                answer_config=json.dumps(q["answer_config"], ensure_ascii=False) if isinstance(q.get("answer_config"), dict) else q.get("answer_config"),
                correct_answer=str(q["correct_answer"]),
                explanation=q.get("explanation", "")
            )
            db.add(question)
            success_count += 1
            subjects_covered.add(q.get("subject", "通用"))
        except Exception as e:
            failed_items.append({"index": idx, "error": str(e)})

    db.commit()

    record = ImportRecord(
        user_id=user_id,
        import_type="questions",
        source="json_file",
        total_count=len(questions_data),
        success_count=success_count,
        failed_count=len(failed_items),
        subjects_covered=list(subjects_covered),
        status="completed",
        error_log=json.dumps(failed_items[:20], ensure_ascii=False) if failed_items else None
    )
    db.add(record)
    db.commit()

    return {
        "message": f"导入完成：成功 {success_count} 题，失败 {len(failed_items)} 题",
        "import_id": record.id,
        "success_count": success_count,
        "failed_count": len(failed_items),
        "subjects_covered": list(subjects_covered),
        "failed_details": failed_items[:10]
    }


@app.post("/api/import/file")
async def import_questions_file(file: UploadFile = File(...), user_id: int = 0,
                                 subject: str = "", difficulty: str = "",
                                 db: Session = Depends(get_db)):
    """通过文件上传导入题目（支持 JSON / CSV）"""
    if not file.filename:
        raise HTTPException(status_code=400, detail="请选择文件")

    filename = file.filename.lower()
    content = await file.read()
    text_content = content.decode("utf-8")

    questions_to_import = []
    failed_items = []
    subjects_covered = set()

    if filename.endswith(".json"):
        try:
            data = json.loads(text_content)
            if isinstance(data, list):
                questions_to_import = data
            elif isinstance(data, dict) and "questions" in data:
                questions_to_import = data["questions"]
            else:
                raise ValueError("JSON格式错误：需要数组或包含questions字段的对象")
        except json.JSONDecodeError as e:
            raise HTTPException(status_code=400, detail=f"JSON解析失败: {str(e)}")

    elif filename.endswith(".csv"):
        try:
            reader = csv.DictReader(io.StringIO(text_content))
            for row in reader:
                q = {
                    "title": row.get("title", row.get("题目标题", "")),
                    "content": row.get("content", row.get("题目内容", "")),
                    "question_type": row.get("question_type", row.get("题型", "single_choice")),
                    "difficulty": row.get("difficulty", row.get("难度", difficulty or "medium")),
                    "subject": row.get("subject", row.get("科目", subject or "通用")),
                    "options": _parse_csv_options(row.get("options", row.get("选项", ""))),
                    "type_config": row.get("type_config", row.get("题型配置", "")),
                    "answer_config": row.get("answer_config", row.get("答案配置", "")),
                    "correct_answer": row.get("correct_answer", row.get("正确答案", "")),
                    "explanation": row.get("explanation", row.get("解析", ""))
                }
                if q["title"] and q["content"] and q["correct_answer"]:
                    questions_to_import.append(q)
        except Exception as e:
            raise HTTPException(status_code=400, detail=f"CSV解析失败: {str(e)}")
    else:
        raise HTTPException(status_code=400, detail="仅支持 .json 和 .csv 格式文件")

    if not questions_to_import:
        raise HTTPException(status_code=400, detail="文件中没有有效的题目数据")

    if len(questions_to_import) > 500:
        raise HTTPException(status_code=400, detail="单次最多导入500道题")

    # 批量写入数据库
    success_count = 0
    for idx, q in enumerate(questions_to_import):
        try:
            options_str = json.dumps(q["options"]) if q.get("options") else None
            question = Question(
                title=q["title"][:200],
                content=q["content"],
                question_type=normalize_question_type(q.get("question_type", "single_choice")),
                difficulty=q.get("difficulty", "medium"),
                subject=q.get("subject", "通用"),
                category=q.get("category") or infer_question_category(q.get("subject", "通用"), q["title"], q["content"]),
                options=options_str,
                type_config=json.dumps(q["type_config"], ensure_ascii=False) if isinstance(q.get("type_config"), dict) else q.get("type_config"),
                answer_config=json.dumps(q["answer_config"], ensure_ascii=False) if isinstance(q.get("answer_config"), dict) else q.get("answer_config"),
                correct_answer=str(q["correct_answer"]),
                explanation=q.get("explanation", "")
            )
            db.add(question)
            success_count += 1
            subjects_covered.add(q.get("subject", "通用"))
        except Exception as e:
            failed_items.append({"index": idx, "title": q.get("title", ""), "error": str(e)})

    db.commit()

    record = ImportRecord(
        user_id=user_id,
        import_type="questions",
        source="json_file" if filename.endswith(".json") else "csv_file",
        file_name=file.filename,
        total_count=len(questions_to_import),
        success_count=success_count,
        failed_count=len(failed_items),
        subjects_covered=list(subjects_covered),
        status="completed",
        error_log=json.dumps(failed_items[:50], ensure_ascii=False) if failed_items else None
    )
    db.add(record)
    db.commit()

    return {
        "message": f"文件导入完成：成功 {success_count} 题，失败 {len(failed_items)} 题",
        "import_id": record.id,
        "filename": file.filename,
        "success_count": success_count,
        "failed_count": len(failed_items),
        "subjects_covered": list(subjects_covered)
    }


def _parse_csv_options(raw: str):
    """解析CSV中的选项字段，支持多种格式"""
    if not raw:
        return None
    raw = raw.strip()
    # 尝试JSON格式
    if raw.startswith("[") or raw.startswith("{"):
        try:
            return json.loads(raw)
        except:
            pass
    # 尝试分号/竖线分隔的选项列表
    for sep in [";", "|", "，"]:
        parts = [p.strip() for p in raw.split(sep)]
        if len(parts) >= 2 and all(p for p in parts):
            return parts
    return [raw]


@app.get("/api/import/history/{user_id}")
def get_import_history(user_id: int, skip: int = 0, limit: int = 20,
                       db: Session = Depends(get_db)):
    """获取导入历史记录"""
    records = db.query(ImportRecord).filter(ImportRecord.user_id == user_id)\
        .order_by(ImportRecord.created_at.desc()).offset(skip).limit(limit).all()
    return {"records": [{"id": r.id, "import_type": r.import_type, "file_name": r.file_name,
                         "source": r.source, "total_count": r.total_count,
                         "success_count": r.success_count, "failed_count": r.failed_count,
                         "subjects_covered": r.subjects_covered, "status": r.status,
                         "created_at": str(r.created_at)} for r in records]}


@app.delete("/api/import/{record_id}")
def delete_import_record(record_id: int, user_id: int, db: Session = Depends(get_db)):
    """删除导入记录（同时删除关联的题目）"""
    record = db.query(ImportRecord).filter(ImportRecord.id == record_id,
                                           ImportRecord.user_id == user_id).first()
    if not record:
        raise HTTPException(status_code=404, detail="记录不存在")
    db.delete(record)
    db.commit()
    return {"message": "已删除导入记录"}


@app.get("/api/import/template")
def get_import_template():
    """获取导入模板示例（JSON格式）"""
    template = {
        "description": "题目导入模板，支持JSON和CSV两种格式",
        "fields": {
            "title": "题目标题（必填）",
            "content": "题目内容（必填）",
            "question_type": "题型：single_choice / multiple_choice / true_false / fill_blank / short_answer（默认single_choice）",
            "difficulty": "难度：easy / medium / hard（默认medium）",
            "subject": "科目名称（必填）",
            "category": "专业方向/专题分类，如 Python基础、概率统计、树与图（可选，不填会自动推断）",
            "options": "选项列表，如 ['A. xxx', 'B. xxx', 'C. xxx', 'D. xxx']，填空题可不填",
            "type_config": "可选 JSON：填空题可配置 ignore_spaces、numeric_tolerance",
            "answer_config": "可选 JSON：填空题 blanks；简答题 reference_answer、rubric、total_score",
            "correct_answer": "正确答案（必填），多选题用逗号分隔如'A,C'",
            "explanation": "答案解析"
        },
        "example_questions": [
            {
                "title": "Python：变量命名规则",
                "content": "以下哪个是合法的Python变量名？",
                "question_type": "single_choice",
                "difficulty": "easy",
                "subject": "Python",
                "category": "Python基础",
                "options": ["A. 2name", "B. _name", "C. class", "D. my-name"],
                "correct_answer": "B",
                "explanation": "变量名可以下划线开头，但不能以数字开头，class是保留字，不能用连字符"
            },
            {
                "title": "数学：勾股定理",
                "content": "直角三角形两直角边为3和4，斜边长度是多少？",
                "question_type": "fill_blank",
                "difficulty": "easy",
                "subject": "数学",
                "category": "高等数学",
                "options": None,
                "correct_answer": "5",
                "explanation=": "a²+b²=c² → 9+16=25 → c=5"
            }
        ]
    }
    return template


# ========== 健康检查 & 元信息 ==========

@app.get("/")
def root():
    return {"message": "智能刷题学习平台API (多智能体版)", "version": "2.0.0", "status": "running",
            "agents": ["ProfileAgent", "ResourceAgent", "PathAgent", "TutoringAgent", "EvaluatorAgent", "SafetyAgent"]}

@app.get("/health")
def health_check():
    return {"status": "healthy", "version": "2.0.0"}
