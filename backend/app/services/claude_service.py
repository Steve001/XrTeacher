import anthropic
import os
import json
from dotenv import load_dotenv

load_dotenv()

MIMO_API_KEY = os.getenv("MIMO_API_KEY", os.getenv("ANTHROPIC_API_KEY", ""))
MIMO_API_URL = os.getenv("MIMO_API_URL", "https://token-plan-cn.xiaomimimo.com/anthropic")
MIMO_MODEL = os.getenv("MIMO_MODEL", "mimo")

client = anthropic.AsyncAnthropic(api_key=MIMO_API_KEY, base_url=MIMO_API_URL)


async def generate_course_outline(topic_name: str, topic_desc: str, scene_name: str, scene_prompt: str) -> list[dict]:
    """Generate course outline nodes based on topic and scene."""
    prompt = f"""你是一位专业的课程设计师。请根据以下课题和场景，生成一个沉浸式课程的大纲。

课题：{topic_name}
课题描述：{topic_desc}
场景：{scene_name}
场景风格：{scene_prompt}

请生成 4-6 个主要节点，每个节点可以有 1-3 个子节点。每个节点代表视频中的一个段落/展区。

返回严格的 JSON 格式（不要包含 markdown 代码块标记）：
[
  {{
    "title": "节点标题",
    "content": "该节点的详细讲解内容（100-200字）",
    "video_prompt": "用于生成该节点视频画面的英文prompt描述（50-100词，描述第一人称视角的画面）",
    "children": [
      {{
        "title": "子节点标题",
        "content": "子节点讲解内容",
        "video_prompt": "子节点视频prompt"
      }}
    ]
  }}
]

要求：
1. 内容要准确、有教育意义
2. 视频prompt要描述第一人称视角在{scene_name}中的移动和观看体验
3. 内容由浅入深，有逻辑顺序
4. video_prompt 必须是英文"""

    message = await client.messages.create(
        model=MIMO_MODEL,
        max_tokens=4096,
        messages=[{"role": "user", "content": prompt}],
    )

    response_text = message.content[0].text
    response_text = response_text.strip()
    if response_text.startswith("```"):
        response_text = response_text.split("\n", 1)[1]
    if response_text.endswith("```"):
        response_text = response_text.rsplit("```", 1)[0]
    response_text = response_text.strip()

    return json.loads(response_text)


async def generate_node_content(topic_name: str, scene_name: str, node_title: str, custom_instructions: str = None) -> dict:
    """Generate detailed content for a single node."""
    extra = f"\n额外要求：{custom_instructions}" if custom_instructions else ""

    prompt = f"""你是一位专业的课程内容创作者。请为以下课程节点生成详细内容。

课题：{topic_name}
场景：{scene_name}
节点标题：{node_title}{extra}

请返回严格的 JSON 格式（不要包含 markdown 代码块标记）：
{{
  "content": "详细的讲解内容（150-300字），适合教师朗读或展示",
  "video_prompt": "用于生成视频画面的英文prompt描述（50-100词，描述第一人称视角在{scene_name}中的画面，与节点内容相关）"
}}

要求：
1. 内容准确、有教育意义、语言流畅
2. video_prompt 必须是英文，描述沉浸式的第一人称视角体验
3. 内容适合课堂使用"""

    message = await client.messages.create(
        model=MIMO_MODEL,
        max_tokens=2048,
        messages=[{"role": "user", "content": prompt}],
    )

    response_text = message.content[0].text.strip()
    if response_text.startswith("```"):
        response_text = response_text.split("\n", 1)[1]
    if response_text.endswith("```"):
        response_text = response_text.rsplit("```", 1)[0]
    response_text = response_text.strip()

    return json.loads(response_text)


async def generate_video_prompt_for_node(scene_name: str, scene_prompt: str, node_title: str, node_content: str) -> str:
    """Generate an English video generation prompt for a node."""
    prompt = f"""Generate a detailed English prompt for AI video generation. The video should be a first-person perspective walkthrough.

Scene: {scene_name}
Scene style: {scene_prompt}
Current section: {node_title}
Section content: {node_content}

Requirements:
- First-person camera perspective moving through the scene
- Describe specific visual elements, lighting, camera movement
- 50-100 words
- Professional cinematic quality description
- Output ONLY the prompt text, no additional commentary"""

    message = await client.messages.create(
        model=MIMO_MODEL,
        max_tokens=512,
        messages=[{"role": "user", "content": prompt}],
    )

    return message.content[0].text.strip()
