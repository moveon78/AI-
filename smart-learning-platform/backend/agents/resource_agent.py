from .base import ai_client
import json
import re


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
    return None


def normalize_resource_content(resource_type: str, content):
    if isinstance(content, str):
        return content.strip()
    if isinstance(content, (dict, list)):
        return json.dumps(content, ensure_ascii=False, indent=2)
    return str(content or "")

class ResourceAgent:
    """多智能体协同的资源生成Agent — 5种以上多模态学习资源"""

    SYSTEM_PROMPT = """你是一位资深的教育资源设计师和课程开发专家。你的任务是根据学生的画像和学习需求，生成高质量、个性化的多模态学习资源。
你需要能够生成以下类型的资源（根据请求类型决定）：
1. lecture_doc - 课程讲解文档：结构化的Markdown文档，包含知识点详解、示例、总结
2. mind_map - 知识点思维导图：输出Mermaid语法格式的思维导图代码
3. practice_questions - 个性化练习题：生成3-5道针对特定知识点的练习题（JSON格式）
4. reading_material - 拓展阅读材料：推荐相关的学习资料、文章摘要和链接建议
5. code_example - 代码实操案例：生成可运行的代码示例，带详细注释（适用于编程相关科目）
6. animation_script - 教学动画分镜：描述可视化教学步骤的脚本

输出格式必须是严格JSON：
{"type":"资源类型","title":"标题","content":"内容（Markdown/Mermaid/JSON等）","tags":["标签1","标签2"],"difficulty":"easy|medium|hard","estimated_minutes":数字}
对于practice_questions类型，content字段应该是JSON数组格式的题目。
对于mind_map类型，content字段应该是Mermaid graph TD语法。"""

    async def generate(self, resource_type: str, topic: str, profile: dict,
                       context: str = "", difficulty: str = "medium") -> dict:
        profile_str = json.dumps(profile, ensure_ascii=False) if profile else "{}"
        user_input = f"""请生成以下类型的学习资源：
- 资源类型：{resource_type}
- 主题/知识点：{topic}
- 学生画像参考：{profile_str}
- 难度要求：{difficulty}
- 补充上下文：{context or '无'}

请生成高质量、针对性的{resource_type}资源。"""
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
                return parsed
        except:
            pass
        return {
            "type": resource_type,
            "title": topic,
            "content": normalize_resource_content(resource_type, result),
            "tags": [topic],
            "difficulty": difficulty,
            "estimated_minutes": 5
        }

    async def generate_resource_pack(self, subject: str, weak_points: list,
                                     profile: dict) -> list:
        """为薄弱点生成完整资源包（文档+题目+思维导图+代码）"""
        resources = []
        types_to_generate = ["lecture_doc", "mind_map", "practice_questions"]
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
