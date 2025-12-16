# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## 项目概述

社交媒体营销内容特征对转化率影响研究 - 分析微信公众号广告文本特征对电商产品销售的因果效应。

## 技术栈

- **文本特征提取**: Python + OpenAI API (gpt-5.1)
- **数据处理**: Python (pandas)
- **回归分析**: Stata

## 常用命令

### Python 文本特征提取
```bash
python extract_text_features_openai.py
```
输出: `text_features_scores.csv`

### Stata 数据准备
```stata
cd "D:\Code_new\Regression_with_Stata\paper\Empirical_Assignment_Data-1"
do master.do          # 运行完整流程
do 01_prepare_data.do # 仅数据准备
```
输出: `analysis_data.dta`, `analysis_data.csv`, `logs/01_prepare_data.log`

## 数据流架构

```
wechat_article_texts/*.txt (56个)
        ↓
extract_text_features_openai.py (OpenAI API评分)
        ↓
text_features_scores_gpt5.1.csv (9维度评分)
        ↓
    [待实现: 数据合并脚本]
        ↓
sales_with_ad_variables_batch1_filtered.csv (原始102,219条)
        ↓
01_prepare_data.do (筛选2025-03至2025-06)
        ↓
analysis_data.dta/csv (27,929条)
        ↓
    [待实现: 回归分析脚本]
```

## 核心数据关系

### 广告-产品映射 (多对多)
- `wechat_articles_2025_03_06.csv` 的 `filename` 字段 → 对应 `wechat_article_texts/*.txt`
- `main_products`: 主推产品（文章前3个）
- `side_products`: 附加产品（第4个及以后）
- 一篇文章可推广多个产品，一个产品可被多篇文章推广

### 面板数据构建规则
- 维度: `产品(prod_id) × 日期(pay_date)`
- 广告匹配: 每个日期取该产品**最近的一条广告**
- 时间窗口: 购买前N天内的广告曝光

## 文本特征评分维度 (9维度, 1-5分)

| 维度 | 变量名 | 含义 |
|------|--------|------|
| 紧迫性 | urgency_score | 1=无时间限制, 5="限时/只剩X天" |
| 情感化 | emotion_score | 1=客观平实, 5=强烈情感/感叹号密集 |
| 口语化 | colloquial_score | 1=书面语, 5="呵呵/。。。"/网络用语 |
| 客观证据 | objective_evidence_score | 1=无, 5=获奖/认证/数据 |
| 主观体验 | subjective_experience_score | 1=无, 5=大量个人感受 |
| 产品属性 | product_attribute_score | 1=不强调, 5=详细品质/产地/工艺 |
| 稀缺性 | scarcity_score | 1=无, 5="一年只能吃X天"/限量 |
| 社交互动 | social_interaction_score | 1=无, 5=用户评论/对话式 |
| 叙事性 | narrative_score | 1=列表式, 5=故事化场景 |

## 关键文件

| 文件 | 用途 |
|------|------|
| `analysis_data.csv` | 主分析数据集（已清洗，含时间特征） |
| `text_features_scores_gpt5.1.csv` | OpenAI评分结果（56篇文章×9维度） |
| `wechat_articles_2025_03_06.csv` | 文章元数据（产品列表、发布时间） |
| `wechat_article_texts/*.txt` | 广告原文（56个文件） |
| `text_feature_scoring_guide.md` | 评分标准详细说明 |
| `Empirical_report_description.pdf` | 作业要求说明 |

## 待完成工作

1. ~~**数据合并脚本** (Python): 将文本特征评分与销售数据按产品-日期匹配~~ ✓ 已完成
2. **回归分析脚本** (Stata `02_descriptive_analysis.do`, `03_empirical_analysis.do`): 面板回归、固定效应模型

## 已生成的数据文件

| 文件 | 说明 |
|------|------|
| `analysis_data_with_text_features.csv` | 合并后的完整分析数据 (27,929条, 50.7%匹配率) |
| `product_mapping_final.csv` | prod_id到文章产品名的映射表 (43个产品) |
| `product_articles_mapping.csv` | 产品-文章关系表 (739条) |

## 注意事项

- 广告变量基于"购买前N天"计算，注意时间边界效应
- `days_since_last_ad_main`: 从未被主推的产品为缺失值
- 主推产品与附加产品需分别处理权重
- 文本特征需与产品-日期对匹配，避免重复计算
