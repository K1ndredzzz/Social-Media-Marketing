"""
文本特征提取脚本 - 使用OpenAI API分析广告文本
"""

import os
import json
import pandas as pd
from openai import OpenAI
from pathlib import Path
import time
from typing import Dict, Optional
import re

# 配置OpenAI客户端
client = OpenAI(
    api_key='',
    base_url="https://yunwu.ai/v1" # 支持自定义base_url
)
model_chose='gpt-5.1'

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
    # 限制文章长度
    max_chars = 2500
    article_preview = article_text[:max_chars] if len(article_text) > max_chars else article_text

    prompt = f"""请分析以下微信公众号广告文章，对其营销文本特征进行评分。

【文章内容】
{article_preview}

【评分要求】
请对以下9个维度进行1-5分评分（仅返回JSON格式，无需解释）：

1. urgency_score: 紧迫性语言强度（1=无时间限制，3=一般时间提示，5=强烈紧迫感如"限时""马上下架""只剩X天"）
2. emotion_score: 情感化程度（1=客观平实，3=适度感性，5=强烈情感词汇、感叹号密集）
3. colloquial_score: 口语化程度（1=正式书面语，3=半口语化，5=强口语化如"呵呵""。。。"、网络用语）
4. objective_evidence_score: 客观证据强度（1=无客观证据，3=有产地品种，5=详实证据如获奖认证数据）
5. subjective_experience_score: 主观体验强度（1=无主观描述，3=适度体验描述，5=大量个人感受故事）
6. product_attribute_score: 产品属性强调（1=不强调，3=提及基本属性，5=详细强调品质产地工艺）
7. scarcity_score: 稀缺性强调（1=无稀缺性，3=一般应季提示，5=强调限量季节性"一年只能吃X天"）
8. social_interaction_score: 社交互动元素（1=无互动，3=少量互动，5=丰富互动如用户评论引用、对话式）
9. narrative_score: 叙事性（1=纯列表式，3=简单介绍+列表，5=故事化场景描绘）

【输出格式】
严格按以下JSON格式输出，不要添加任何其他文字：
{{
  "urgency_score": 分数,
  "emotion_score": 分数,
  "colloquial_score": 分数,
  "objective_evidence_score": 分数,
  "subjective_experience_score": 分数,
  "product_attribute_score": 分数,
  "scarcity_score": 分数,
  "social_interaction_score": 分数,
  "narrative_score": 分数
}}
"""
    return prompt

def extract_json_from_response(response_text: str) -> Optional[Dict]:
    """从响应中提取JSON"""
    try:
        # 尝试直接解析
        return json.loads(response_text)
    except:
        # 尝试提取JSON块（处理可能的markdown代码块）
        # 移除可能的 ```json 和 ``` 标记
        cleaned = response_text.strip()
        if cleaned.startswith('```'):
            lines = cleaned.split('\n')
            # 移除第一行的 ```json 或 ```
            lines = lines[1:]
            # 移除最后的 ```
            if lines and lines[-1].strip() == '```':
                lines = lines[:-1]
            cleaned = '\n'.join(lines)

        try:
            return json.loads(cleaned)
        except:
            # 尝试正则提取
            json_match = re.search(r'\{[^{}]*"urgency_score"[^{}]*\}', response_text, re.DOTALL)
            if json_match:
                try:
                    return json.loads(json_match.group())
                except:
                    pass
    return None

def score_article_with_openai(article_text: str, max_retries: int = 3, model: str = model_chose) -> Optional[Dict]:
    """使用OpenAI API对文章评分"""
    if not article_text or len(article_text.strip()) < 100:
        print("文章内容过短，跳过")
        return None

    prompt = create_scoring_prompt(article_text)

    for attempt in range(max_retries):
        try:
            response = client.chat.completions.create(
                model=model,
                messages=[
                    {"role": "system", "content": "你是一个专业的文本分析助手，擅长分析营销文本特征。"},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.1,
                max_tokens=500,
                response_format={"type": "json_object"}  # 强制JSON输出
            )

            response_text = response.choices[0].message.content

            # 提取JSON
            scores = extract_json_from_response(response_text)

            if scores and all(k in scores for k in [
                'urgency_score', 'emotion_score', 'colloquial_score',
                'objective_evidence_score', 'subjective_experience_score',
                'product_attribute_score', 'scarcity_score',
                'social_interaction_score', 'narrative_score'
            ]):
                return scores
            else:
                print(f"第{attempt+1}次尝试：JSON格式不完整，响应内容：{response_text[:200]}")
                time.sleep(2)

        except Exception as e:
            print(f"第{attempt+1}次尝试失败: {e}")
            time.sleep(3)

    print("达到最大重试次数，返回None")
    return None

def process_all_articles(
    text_dir: str = "wechat_article_texts",
    output_file: str = "text_features_scores.csv",
    save_interval: int = 5,
    model: str = model_chose
):
    """批量处理所有广告文本"""

    text_dir_path = Path(text_dir)

    if not text_dir_path.exists():
        print(f"错误：目录 {text_dir} 不存在")
        return pd.DataFrame()

    text_files = list(text_dir_path.glob("*.txt"))

    print(f"找到 {len(text_files)} 个文本文件")
    print(f"使用模型: {model}")

    results = []

    for idx, file_path in enumerate(text_files, 1):
        print(f"\n处理 [{idx}/{len(text_files)}]: {file_path.name}")

        # 读取文本
        article_text = read_article_text(file_path)

        if not article_text:
            print(f"跳过空文件: {file_path.name}")
            continue

        # 调用API评分
        scores = score_article_with_openai(article_text, model=model)

        if scores:
            result = {
                'filename': file_path.name,
                **scores
            }
            results.append(result)
            print(f"✓ 评分成功: urgency={scores['urgency_score']}, emotion={scores['emotion_score']}, colloquial={scores['colloquial_score']}")
        else:
            print(f"✗ 评分失败: {file_path.name}")
            # 记录失败的文件
            results.append({
                'filename': file_path.name,
                'urgency_score': None,
                'emotion_score': None,
                'colloquial_score': None,
                'objective_evidence_score': None,
                'subjective_experience_score': None,
                'product_attribute_score': None,
                'scarcity_score': None,
                'social_interaction_score': None,
                'narrative_score': None
            })

        # 定期保存中间结果
        if idx % save_interval == 0:
            df_temp = pd.DataFrame(results)
            df_temp.to_csv(f"{output_file}.temp", index=False, encoding='utf-8-sig')
            print(f"已保存中间结果 ({idx}/{len(text_files)})")

        # API调用间隔，避免超限
        time.sleep(0.5)

    # 保存最终结果
    df_final = pd.DataFrame(results)
    df_final.to_csv(output_file, index=False, encoding='utf-8-sig')
    print(f"\n所有文本处理完成！结果保存至: {output_file}")

    if not df_final.empty:
        print(f"成功: {df_final['urgency_score'].notna().sum()}/{len(df_final)}")

    return df_final

def main():
    """主函数"""
    print("="*60)
    print("文本特征提取 - OpenAI API")
    print("="*60)

    base_url = os.environ.get('OPENAI_BASE_URL')
    if base_url:
        print(f"使用自定义Base URL: {base_url}")
    else:
        print("使用默认OpenAI服务")

    # 选择模型（可以根据需要修改）
    model = model_chose  # 或 "gpt-4o", "gpt-3.5-turbo" 等

    # 处理所有文章
    df_scores = process_all_articles(
        text_dir="wechat_article_texts",
        output_file="text_features_scores.csv",
        save_interval=5,
        model=model
    )

    if not df_scores.empty:
        # 显示统计信息
        print("\n" + "="*60)
        print("评分统计摘要:")
        print("="*60)
        print(df_scores.describe())

        print("\n缺失值统计:")
        print(df_scores.isnull().sum())

        # 保存详细统计
        print("\n各维度均值:")
        numeric_cols = df_scores.select_dtypes(include=['float64', 'int64']).columns
        for col in numeric_cols:
            mean_val = df_scores[col].mean()
            print(f"  {col}: {mean_val:.2f}")

if __name__ == "__main__":
    main()
