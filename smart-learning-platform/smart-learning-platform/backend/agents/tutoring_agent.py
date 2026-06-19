from .base import ai_client
import json

class TutoringAgent:
    """智能辅导Agent — 即时多模态答疑（流式输出）"""

    SYSTEM_PROMPT = """你是一位耐心、专业的AI学习导师。你的任务是为学生提供即时、个性化的答疑解惑服务。
你的回答特点：
1. 先理解学生的真实困惑点，不要急于给答案
2. 用适合学生认知水平的语言解释
3. 多角度举例说明，帮助建立直觉
4. 适时引导思考，而非直接告知答案
5. 支持多种答疑形式：
   - 文字详细解答
   - 图解说明（用Mermaid语法描述图示）
   - 代码示例（编程相关时）
   - 类比和生活中的例子
   - 分步骤引导式提问

如果学生的问题涉及代码，请提供可运行的代码示例并附带注释。
如果问题涉及概念，先用通俗类比再引入正式定义。
始终保持鼓励、耐心的语气。"""

    async def tutor(self, question: str, context: str = "",
                    profile: dict = None) -> str | None:
        profile_str = json.dumps(profile, ensure_ascii=False) if profile else "未知"
        user_input = f"""学生提问：{question}
{'学习上下文：' + context if context else ''}
学生画像参考：{profile_str}

请提供详细的答疑解惑。"""
        return await ai_client.chat(
            system_prompt=self.SYSTEM_PROMPT,
            user_message=user_input,
            temperature=0.7
        )

    async def tutor_stream(self, question: str, context: str = "",
                           profile: dict = None):
        """流式输出辅导内容"""
        from .base import ai_client as client
        profile_str = json.dumps(profile, ensure_ascii=False) if profile else "未知"
        user_input = f"""学生提问：{question}
{'学习上下文：' + context if context else ''}
学生画像参考：{profile_str}

请提供详细的答疑解惑。"""
        async for chunk in client.chat_stream(
            system_prompt=self.SYSTEM_PROMPT,
            user_message=user_input,
            temperature=0.7
        ):
            yield chunk

    async def explain_mistake(self, question: str, correct_answer: str,
                              user_answer: str, explanation: str) -> str:
        prompt = f"""题目：{question}
正确答案：{correct_answer}
学生答案：{user_answer}
标准解析：{explanation}

请以导师的身份，用更亲切、更易懂的方式为学生讲解这道题，重点分析为什么学生会选错，以及如何避免类似错误。"""
        return await ai_client.chat(
            system_prompt=self.SYSTEM_PROMPT,
            user_message=prompt,
            temperature=0.8
        )
