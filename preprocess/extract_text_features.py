"""
文本特征提取脚本 - 使用 OpenAI 通用 API 协议
适用于: OpenAI 官方, DeepSeek, Moonshot, OneAPI 等支持 OpenAI SDK 的服务
"""

import os
import json
import time
import re
from pathlib import Path
from typing import Dict, Optional
import pandas as pd
from openai import OpenAI

# ================= 配置区域 =================
# 1. 设置 API Key (建议设置在系统环境变量中，或者在此处直接替换字符串)
API_KEY = ''

# 2. 设置 Base URL (如果你用中转/代理，请修改这里)
# 官方默认: "https://api.openai.com/v1"
# 国内中转示例: "https://api.f2api.com/v1" 或 "https://api.deepseek.com" 等
BASE_URL = 'https://api-slb.packyapi.com/v1'

# 3. 设置模型名称
# 示例: "gpt-3.5-turbo", "gpt-4o-mini", "deepseek-chat"
MODEL_NAME = "gpt-5" 
# ===========================================

# 初始化客户端
client = OpenAI(
    api_key=API_KEY,
    base_url=BASE_URL
)

def read_article_text(file_path: str) -> str:
    """读取广告文本文件"""
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
        return content
    except Exception as e:
        print(f"读取文件失败 {file_path}: {e}")
        return ""

def create_scoring_prompt(article_text: str) -> str:
    """构建评分提示词"""
    prompt = f"""你是一个专业的营销文本分析师。请分析以下微信公众号广告文章，对其营销文本特征进行评分。

【文章内容】
{article_text[:4000]} 

【评分要求】
请对以下9个维度进行1-5分评分（必须返回纯JSON格式）：

1. urgency_score: 紧迫性语言强度（1=无时间限制，5=强烈紧迫感如"限时""马上下架"）
2. emotion_score: 情感化程度（1=客观平实，5=强烈情感词汇、感叹号密集）
3. colloquial_score: 口语化程度（1=正式书面语，5=强口语化、网络用语）
4. objective_evidence_score: 客观证据强度（1=无客观证据，5=详实证据如获奖认证数据）
5. subjective_experience_score: 主观体验强度（1=无主观描述，5=大量个人感受故事）
6. product_attribute_score: 产品属性强调（1=不强调，5=详细强调品质产地工艺）
7. scarcity_score: 稀缺性强调（1=无稀缺性，5=强调限量季节性）
8. social_interaction_score: 社交互动元素（1=无互动，5=丰富互动如用户评论引用）
9. narrative_score: 叙事性（1=纯列表式，5=故事化场景描绘）

【输出格式】
Strict JSON format only. Do not include markdown backticks (```json).
Example:
{{
  "urgency_score": 3,
  "emotion_score": 4,
  ...
}}
"""
    return prompt

def extract_json_from_response(response_text: str) -> Optional[Dict]:
    """从响应中提取JSON"""
    try:
        # 尝试直接解析
        return json.loads(response_text)
    except:
        # 尝试提取JSON块
        json_match = re.search(r'\{.*\}', response_text, re.DOTALL)
        if json_match:
            try:
                return json.loads(json_match.group())
            except:
                pass
    return None

def score_article_with_openai(article_text: str, max_retries: int = 3) -> Optional[Dict]:
    """使用 OpenAI API 对文章评分"""
    if not article_text or len(article_text.strip()) < 50:
        print("文章内容过短，跳过")
        return None

    prompt = create_scoring_prompt(article_text)

    for attempt in range(max_retries):
        try:
            # 调用 OpenAI 兼容接口
            response = client.chat.completions.create(
                model=MODEL_NAME,
                messages=[
                    {"role": "system", "content": "You are a helpful assistant that outputs valid JSON data."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.1, # 降低随机性
                # 如果你的模型支持 json_object 模式（如 gpt-4o, gpt-3.5-turbo-1106+），取消下面这行的注释
                # response_format={"type": "json_object"} 
            )
            
            content = response.choices[0].message.content
            
            if not content:
                print(f"第{attempt+1}次尝试：返回内容为空")
                continue

            # 提取JSON
            scores = extract_json_from_response(content)

            # 验证字段完整性
            required_keys = [
                'urgency_score', 'emotion_score', 'colloquial_score',
                'objective_evidence_score', 'subjective_experience_score',
                'product_attribute_score', 'scarcity_score',
                'social_interaction_score', 'narrative_score'
            ]

            if scores and all(k in scores for k in required_keys):
                return scores
            else:
                print(f"第{attempt+1}次尝试：JSON字段缺失或解析失败，重试...")
                time.sleep(1)

        except Exception as e:
            print(f"第{attempt+1}次尝试失败: {e}")
            time.sleep(2)

    print("达到最大重试次数，返回None")
    return None

def process_all_articles(
    text_dir: str = "wechat_article_texts",
    output_file: str = "text_features_scores.csv",
    save_interval: int = 5
):
    """批量处理所有广告文本"""
    text_dir_path = Path(text_dir)
    
    if not text_dir_path.exists():
        print(f"错误：找不到目录 {text_dir}")
        return pd.DataFrame()

    text_files = list(text_dir_path.glob("*.txt"))
    print(f"找到 {len(text_files)} 个文本文件")

    results = []

    for idx, file_path in enumerate(text_files, 1):
        print(f"\n处理 [{idx}/{len(text_files)}]: {file_path.name}")

        # 读取文本
        article_text = read_article_text(file_path)

        if not article_text:
            print(f"跳过空文件: {file_path.name}")
            continue

        # 调用API评分
        scores = score_article_with_openai(article_text)

        if scores:
            result = {
                'filename': file_path.name,
                **scores
            }
            results.append(result)
            print(f"✓ 评分成功")
        else:
            print(f"✗ 评分失败: {file_path.name}")
            # 填充空结果以保持对齐
            failed_result = {'filename': file_path.name}
            for key in ['urgency_score', 'emotion_score', 'colloquial_score',
                        'objective_evidence_score', 'subjective_experience_score',
                        'product_attribute_score', 'scarcity_score',
                        'social_interaction_score', 'narrative_score']:
                failed_result[key] = None
            results.append(failed_result)

        # 定期保存中间结果
        if idx % save_interval == 0:
            df_temp = pd.DataFrame(results)
            df_temp.to_csv(f"{output_file}.temp", index=False, encoding='utf-8-sig')
            print(f"已保存中间结果 ({idx}/{len(text_files)})")

        # 避免并发过高（根据你的API限速调整）
        time.sleep(0.2)

    # 保存最终结果
    if results:
        df_final = pd.DataFrame(results)
        df_final.to_csv(output_file, index=False, encoding='utf-8-sig')
        print(f"\n所有文本处理完成！结果保存至: {output_file}")
        return df_final
    else:
        return pd.DataFrame()

def main():
    print("="*60)
    print(f"营销文本特征提取 - 通用 OpenAI 协议 ({MODEL_NAME})")
    print("="*60)
    
    # 简单的检查
    if "xxx" in API_KEY:
        print("[警告] 你似乎没有修改 API_KEY，脚本可能无法运行。")

    df_scores = process_all_articles(
        text_dir="wechat_article_texts",
        output_file="text_features_scores.csv",
        save_interval=5
    )

    if not df_scores.empty:
        print("\n" + "="*60)
        print("评分统计摘要:")
        numeric_cols = df_scores.select_dtypes(include=['number']).columns
        print(df_scores[numeric_cols].describe().round(2))

if __name__ == "__main__":
    main()
