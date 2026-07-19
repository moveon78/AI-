from .base import ai_client
import json
import re


# Spark X2 can reject a request near its 4k-token window.  These character
# budgets deliberately leave room for the system message and a useful JSON reply.
MAX_RESOURCE_USER_MESSAGE_CHARS = 1850
MAX_RESOURCE_PROFILE_CHARS = 320
MAX_RESOURCE_CONTEXT_CHARS = 900


def compact_for_resource_prompt(value, limit: int) -> str:
    text = str(value or "").strip()
    if len(text) <= limit:
        return text
    head = max(1, int(limit * 0.72))
    tail = max(1, limit - head - 16)
    return f"{text[:head]}\n…[上下文已压缩]…\n{text[-tail:]}"


def extract_json_object(text: str):
    if not text:
        return None
    fenced = re.search(r"```json\s*([\s\S]*?)```", text, re.IGNORECASE)
    candidates = [fenced.group(1).strip()] if fenced else []
    candidates.append(text.strip())

    decoder = json.JSONDecoder()
    for candidate in candidates:
        for index, char in enumerate(candidate):
            if char != "{":
                continue
            try:
                parsed, _ = decoder.raw_decode(candidate[index:])
                if isinstance(parsed, dict):
                    return parsed
            except Exception:
                continue
    return extract_relaxed_json_object(text)


def extract_relaxed_json_object(text: str):
    """Recover model JSON when a Markdown content field contains bare line breaks.

    Some providers return a JSON-looking object but place literal newlines in the
    ``content`` string. Strict JSON decoding correctly rejects it, while the
    resource consumer still needs the actual Markdown/Mermaid content rather
    than the outer JSON envelope.
    """
    source = str(text or "").strip()
    if not source.startswith("{"):
        return None

    content_match = re.search(
        r'"content"\s*:\s*"([\s\S]*?)(?<!\\)"\s*,\s*"(?:tags|difficulty|estimated_minutes|presentation_mode)"\s*:',
        source,
    )
    if not content_match:
        content_match = re.search(r'"content"\s*:\s*"([\s\S]*?)(?<!\\)"\s*}', source)
    if not content_match:
        return None

    def string_field(name: str, default: str = "") -> str:
        match = re.search(rf'"{re.escape(name)}"\s*:\s*"((?:\\.|[^"\\])*)"', source)
        if not match:
            return default
        try:
            return json.loads(f'"{match.group(1)}"')
        except Exception:
            return match.group(1).replace(r"\n", "\n").replace(r'\"', '"')

    content = content_match.group(1)
    try:
        content = json.loads(f'"{content}"')
    except Exception:
        content = content.replace(r"\n", "\n").replace(r'\"', '"')

    result = {
        "type": string_field("type"),
        "title": string_field("title"),
        "content": content.strip(),
    }
    tags_match = re.search(r'"tags"\s*:\s*(\[[\s\S]*?\])', source)
    if tags_match:
        try:
            result["tags"] = json.loads(tags_match.group(1))
        except Exception:
            pass
    for field in ("difficulty", "presentation_mode"):
        value = string_field(field)
        if value:
            result[field] = value
    minutes_match = re.search(r'"estimated_minutes"\s*:\s*(\d+)', source)
    if minutes_match:
        result["estimated_minutes"] = int(minutes_match.group(1))
    return result


def _animation_steps_to_markdown(steps) -> str:
    lines = []
    for index, step in enumerate(steps or [], start=1):
        if isinstance(step, dict):
            title = str(step.get("title") or step.get("name") or step.get("scene") or f"步骤 {index}").strip()
            body = step.get("content") or step.get("description") or step.get("action") or step.get("text") or ""
            if isinstance(body, (dict, list)):
                body = json.dumps(body, ensure_ascii=False, indent=2)
        else:
            title, body = f"步骤 {index}", step
        lines.append(f"## 步骤 {index}：{title}\n{str(body or '').strip()}")
    return "\n\n".join(line for line in lines if line.strip())


def normalize_animation_content(content) -> str:
    value = content
    if isinstance(value, str):
        text = value.strip().strip("`")
        try:
            value = json.loads(text)
        except (TypeError, ValueError):
            text = text.replace(r"\n", "\n").replace(r'\"', '"')
            text = re.sub(r"\\u([0-9a-fA-F]{4})", lambda match: chr(int(match.group(1), 16)), text)
            return text.replace("\x00", "").strip()
    if isinstance(value, dict):
        steps = value.get("steps") or value.get("scenes") or value.get("frames")
        if isinstance(steps, list):
            return _animation_steps_to_markdown(steps)
        nested_content = value.get("content") or value.get("description")
        if nested_content is not None:
            return normalize_animation_content(nested_content)
    if isinstance(value, list):
        return _animation_steps_to_markdown(value)
    return str(value or "").replace("\x00", "").strip()


def normalize_resource_content(resource_type: str, content):
    if resource_type == "presentation_deck":
        return normalize_presentation_content(content)
    if resource_type == "animation_script":
        return normalize_animation_content(content)
    if isinstance(content, str):
        return content.strip()
    if isinstance(content, (dict, list)):
        return json.dumps(content, ensure_ascii=False, indent=2)
    return str(content or "")


def normalize_presentation_content(content) -> str:
    value = content
    if isinstance(value, str):
        try:
            value = json.loads(value)
        except (TypeError, ValueError):
            value = {"slides": [{"title": "学习要点", "bullets": [value]}]}
    if isinstance(value, list):
        value = {"slides": value}
    if not isinstance(value, dict):
        value = {"slides": []}
    slides = value.get("slides") or value.get("pages") or []
    normalized = []
    for index, slide in enumerate(slides[:8], start=1):
        if not isinstance(slide, dict):
            slide = {"title": f"知识点 {index}", "bullets": [str(slide)]}
        bullets = slide.get("bullets") or slide.get("points") or slide.get("content") or []
        if isinstance(bullets, str):
            bullets = [line.lstrip("-• ").strip() for line in bullets.splitlines() if line.strip()]
        normalized.append({
            "title": str(slide.get("title") or f"知识点 {index}").strip(),
            "subtitle": str(slide.get("subtitle") or "").strip(),
            "bullets": [str(item).strip() for item in bullets if str(item).strip()][:6],
            "note": str(slide.get("note") or slide.get("speaker_note") or "").strip(),
            "example": str(slide.get("example") or "").strip(),
        })
    return json.dumps({"slides": normalized}, ensure_ascii=False)

class ResourceAgent:
    """多智能体协同的资源生成 Agent：文档、导图、代码、阅读、动画与 PPT 课件。"""

    SYSTEM_PROMPT = """你是一位资深的教育资源设计师和课程开发专家。请根据学生的画像、学习状态和给定资料，生成高质量、个性化的学习资源。

当前资源类型只有以下五种：
1. lecture_doc - 结构化讲义、知识点总结、公式清单、复习提纲或阶段学习材料。
2. mind_map - 输出 Mermaid mindmap 或 graph TD 的可分层知识结构。
3. code_example - 面向 Python、数据结构和算法的最小可运行示例。
4. reading_material - 短篇拓展材料、案例分析或有明确来源的相关资料。
5. animation_script - 动画演示方案和图文分镜，不是视频文件，绝不能声称已经生成视频。
6. presentation_deck - 可编辑 PPT 学习课件，包含封面、知识讲解、例题或练习、总结与资料来源页。

输出格式必须是严格 JSON：
{"type":"资源类型","title":"标题","content":"内容（Markdown/Mermaid/PPT JSON 等）","tags":["标签1","标签2"],"difficulty":"easy|medium|hard","estimated_minutes":数字,"presentation_mode":"animation_script 时为 animation_plan，presentation_deck 时为 pptx"}

思维导图的 content 必须是可解析的 Mermaid 层级结构。
代码示例必须包含“最小可运行示例”“运行说明”“输入输出示例”“常见错误”小节，并给出关键注释。
阅读材料必须明确预计阅读时间、推荐原因和资料来源；引用资料时只能如实引用。
动画脚本的标题和内容必须明确标识为“动画演示方案”，按步骤描述分镜、状态变化和交互演示。"""

    TYPE_INSTRUCTIONS = {
        "lecture_doc": "生成结构化讲义，可包含知识点总结、公式或规则清单、复习提纲和阶段学习建议。",
        "mind_map": "生成可展开的层级知识结构；content 请直接使用 Mermaid 的 mindmap 或 graph TD 语法，并保持节点名称简短。",
        "code_example": "主要面向 Python、数据结构和算法。必须给出最小可运行示例、关键注释、运行说明、输入输出示例和常见错误。",
        "reading_material": "生成短篇拓展材料或案例分析，明确展示预计阅读时间、推荐原因和资料来源；没有可靠资料时如实说明为 AI 生成的拓展阅读。",
        "animation_script": "只生成动画演示方案或图文步骤，不生成或声称生成视频；必须按 Markdown 的“## 步骤 N：标题”输出分镜、状态变化和交互演示。content 不能再包裹 JSON、代码块或转义字符。",
        "presentation_deck": "生成 5-8 页可编辑学习课件。content 必须是 JSON 对象：{\"slides\":[{\"title\":\"页标题\",\"subtitle\":\"可选副标题\",\"bullets\":[\"要点\"],\"note\":\"学习提示\",\"example\":\"示例\"}]}。第 1 页为封面，第 2-6 页讲解与例题，最后一页概括资料来源或延伸学习；不要输出 Markdown、代码块或图片 URL。",
    }

    async def generate(self, resource_type: str, topic: str, profile: dict,
                       context: str = "", difficulty: str = "medium") -> dict:
        profile_str = compact_for_resource_prompt(
            json.dumps(profile, ensure_ascii=False, separators=(",", ":")) if profile else "{}",
            MAX_RESOURCE_PROFILE_CHARS,
        )
        context_str = compact_for_resource_prompt(context, MAX_RESOURCE_CONTEXT_CHARS) or "无"
        topic = compact_for_resource_prompt(topic, 120) or "当前知识点"
        type_instruction = self.TYPE_INSTRUCTIONS.get(
            resource_type,
            self.TYPE_INSTRUCTIONS["lecture_doc"],
        )
        user_input = f"""请生成以下类型的学习资源：
- 资源类型：{resource_type}
- 主题/知识点：{topic}
- 学生画像参考：{profile_str}
- 难度要求：{difficulty}
- 补充上下文：{context_str}

该资源类型的硬性要求：{type_instruction}

请生成高质量、针对性的{resource_type}资源。为保证单次 Spark 请求稳定，content 内容控制在 700 个汉字以内；导图不超过 28 个节点，代码不超过 60 行。"""
        user_input = compact_for_resource_prompt(user_input, MAX_RESOURCE_USER_MESSAGE_CHARS)
        result = await ai_client.chat(
            system_prompt=self.SYSTEM_PROMPT,
            user_message=user_input,
            temperature=0.7
        )
        try:
            parsed = extract_json_object(result)
            if parsed:
                parsed.setdefault("type", resource_type)
                parsed.setdefault("title", topic)
                parsed.setdefault("difficulty", difficulty)
                parsed.setdefault("tags", [topic])
                parsed.setdefault("estimated_minutes", 5)
                parsed["content"] = normalize_resource_content(resource_type, parsed.get("content", ""))
                if resource_type == "animation_script":
                    parsed["presentation_mode"] = "animation_plan"
                    if "动画演示方案" not in parsed.get("title", ""):
                        parsed["title"] = f"{topic}动画演示方案"
                if resource_type == "presentation_deck":
                    parsed["presentation_mode"] = "pptx"
                    if "课件" not in parsed.get("title", ""):
                        parsed["title"] = f"{topic}学习课件"
                return parsed
        except:
            pass
        fallback = {
            "type": resource_type,
            "title": topic,
            "content": normalize_resource_content(resource_type, result),
            "tags": [topic],
            "difficulty": difficulty,
            "estimated_minutes": 5
        }
        if resource_type == "animation_script":
            fallback["title"] = f"{topic}动画演示方案"
            fallback["presentation_mode"] = "animation_plan"
        if resource_type == "presentation_deck":
            fallback["title"] = f"{topic}学习课件"
            fallback["presentation_mode"] = "pptx"
        return fallback

    async def generate_resource_pack(self, subject: str, weak_points: list,
                                     profile: dict) -> list:
        """为薄弱点生成资源包（文档、导图与拓展阅读）。"""
        resources = []
        types_to_generate = ["lecture_doc", "mind_map", "reading_material"]
        for point in weak_points[:3]:
            for rtype in types_to_generate:
                resource = await self.generate(
                    resource_type=rtype,
                    topic=point,
                    profile=profile,
                    context=f"科目:{subject}",
                    difficulty="medium"
                )
                resources.append(resource)
        return resources
