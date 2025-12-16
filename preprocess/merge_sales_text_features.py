"""
数据合并脚本
将销售数据与文本特征评分合并，为每条销售记录匹配最近的主推广告特征
"""

import pandas as pd
from collections import defaultdict
import re
from datetime import datetime, timedelta
import sys
import io

# 设置输出编码
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

print("=" * 70)
print("数据合并脚本 - 销售数据 + 文本特征评分")
print("=" * 70)

# ============================================================
# 1. 读取所有数据
# ============================================================
print("\n【步骤1】读取数据...")

# 销售数据
sales_df = pd.read_csv('analysis_data.csv', encoding='utf-8')
print(f"  销售数据: {len(sales_df)} 条记录, {sales_df['prod_id'].nunique()} 个产品")

# 文章数据
articles_df = pd.read_csv('wechat_articles_2025_03_06.csv', encoding='utf-8')
articles_df['publish_time'] = pd.to_datetime(articles_df['publish_time'])
print(f"  文章数据: {len(articles_df)} 篇文章")

# 文本特征评分
scores_df = pd.read_csv('text_features_scores_gpt5.1.csv', encoding='utf-8')
print(f"  评分数据: {len(scores_df)} 条记录")

# ============================================================
# 2. 改进的产品名称匹配算法
# ============================================================
print("\n【步骤2】构建产品映射表...")

# 手动映射规则 (prod_title关键词 -> article_product_name)
# 注意：更具体的规则放在前面，避免被通用规则覆盖
MANUAL_MAPPING_RULES = {
    '云南高原蓝莓': '饱记·云南高原蓝莓',
    '花香脆甜蓝莓': '饱记·花香脆甜蓝莓',
    '金山五彩小番茄': '饱记·金山五彩小番茄',
    '粽子': '饱记·湖州大粽',
    '青团': '饱记·妈妈牌青团',
    '木瓜': '饱记·湛江雷州木瓜',
    '芭乐': '饱记·广西芭乐',
    '西红柿': '饱记·云南西红柿',
    '泰国金柚': '饱记·多汁泰国金柚',
    '瓢鸡': '饱记·云南稀有品种瓢鸡',
    '青蟹': '饱记·湛江红膏青蟹',
    '红膏青蟹': '饱记·湛江红膏青蟹',
    '玫瑰露酒腊肉': '饱记·玫瑰露酒腊肉',
    '腊肉': '饱记·玫瑰露酒腊肉',
    '翡翠冰淇淋甜瓜': '饱记·翡翠冰淇淋甜瓜',
    '冰淇淋甜瓜': '饱记·翡翠冰淇淋甜瓜',
    '冰激凌甜瓜': '饱记·翡翠冰淇淋甜瓜',
    '甜瓜': '饱记·翡翠冰淇淋甜瓜',
    '鸭蛋': '饱记·富硒白鹜鸭蛋',
    '白鹜鸭蛋': '饱记·富硒白鹜鸭蛋',
    '梅家坞西湖龙井': '饱记·梅家坞龙井',
    '梅家坞': '饱记·梅家坞龙井',
    '酸梅汤': '饱记·免煮酸梅汤',
    '海鲜礼盒':'饱记·舟山野生海鲜盲盒',
}

def normalize_product_name(text):
    """标准化产品名称用于匹配"""
    if pd.isna(text):
        return ""
    text = str(text).lower()
    # 移除各种修饰
    text = re.sub(r'【.*?】', '', text)
    text = re.sub(r'「.*?」', '', text)
    text = re.sub(r'\（.*?\）', '', text)
    text = re.sub(r'\(.*?\)', '', text)
    # 移除数字和规格
    text = re.sub(r'\d+年', '', text)
    text = re.sub(r'\d+斤|\d+克|\d+g|\d+kg|\d+枚|\d+个|\d+盒|\d+罐', '', text)
    # 移除物流/营销词
    text = re.sub(r'顺丰|京东|包邮|发货|预售|组合|精品|正宗|新鲜', '', text)
    text = re.sub(r'艾格吃饱了|饱记·|饱记-|饱记|饱记&', '', text)
    # 统一空白
    text = re.sub(r'\s+', '', text)
    return text.strip()

def match_product(prod_title, article_products):
    """改进的产品匹配"""
    if pd.isna(prod_title):
        return None

    prod_title_str = str(prod_title)

    # 方法0: 手动映射规则 (优先)
    # 按关键词长度降序排列，确保更具体的规则优先匹配
    sorted_rules = sorted(MANUAL_MAPPING_RULES.items(), key=lambda x: -len(x[0]))
    for keyword, mapped_product in sorted_rules:
        if keyword in prod_title_str:
            if mapped_product in article_products:
                return mapped_product

    prod_norm = normalize_product_name(prod_title)
    if not prod_norm:
        return None

    best_match = None
    best_score = 0

    for ap in article_products:
        ap_norm = normalize_product_name(ap)

        # 方法1: 完全包含
        if ap_norm in prod_norm or prod_norm in ap_norm:
            score = len(ap_norm) / max(len(prod_norm), 1)  # 越长匹配得分越高
            if score > best_score:
                best_score = score
                best_match = ap
            continue

        # 方法2: 核心关键词匹配
        # 提取中文词
        ap_words = set(re.findall(r'[\u4e00-\u9fa5]{2,}', ap_norm))
        prod_words = set(re.findall(r'[\u4e00-\u9fa5]{2,}', prod_norm))

        # 计算相似度
        if ap_words and prod_words:
            common = ap_words & prod_words
            if common:
                # 重要产品关键词
                important_words = {'芒果', '蓝莓', '枇杷', '樱桃', '草莓', '西瓜', '木瓜',
                                   '芭乐', '凤梨', '柚子', '金柚', '沃柑', '橙子', '红橙',
                                   '荔枝', '龙井', '甘露', '乌龙', '茉莉', '花茶', '红茶',
                                   '青团', '粽子', '大粽', '雷笋', '春笋', '番茄', '西红柿',
                                   '鸡', '鸭', '腊肠', '腊肉', '腊排骨', '蟹', '梭子蟹',
                                   '鲳鱼', '青蟹', '鸭蛋', '瓢鸡', '凤梨酥', '蛋卷'}
                important_common = common & important_words

                if important_common:
                    score = len(important_common) * 2 + len(common) * 0.5
                    if score > best_score:
                        best_score = score
                        best_match = ap

    return best_match

# 收集所有文章中的产品名称
all_article_products = set()
for _, row in articles_df.iterrows():
    if pd.notna(row['main_products']) and row['main_products']:
        for p in str(row['main_products']).split('; '):
            if p.strip():
                all_article_products.add(p.strip())
    if pd.notna(row['side_products']) and row['side_products']:
        for p in str(row['side_products']).split('; '):
            if p.strip():
                all_article_products.add(p.strip())

print(f"  文章中产品种类: {len(all_article_products)}")

# 构建 prod_id -> article_product_name 映射
products_sales = sales_df[['prod_id', 'prod_title']].drop_duplicates()
product_mapping = {}

for _, row in products_sales.iterrows():
    prod_id = row['prod_id']
    prod_title = row['prod_title']
    match = match_product(prod_title, all_article_products)
    if match:
        product_mapping[prod_id] = match

print(f"  成功映射: {len(product_mapping)}/{len(products_sales)} 个产品")

# 保存映射表
mapping_records = [
    {'prod_id': k, 'article_product_name': v,
     'prod_title': products_sales[products_sales['prod_id']==k]['prod_title'].values[0] if len(products_sales[products_sales['prod_id']==k]) > 0 else ''}
    for k, v in product_mapping.items()
]
pd.DataFrame(mapping_records).to_csv('product_mapping_final.csv', index=False, encoding='utf-8-sig')

# ============================================================
# 3. 构建产品-文章-评分关系表
# ============================================================
print("\n【步骤3】构建产品-文章-评分关系表...")

# 合并文章和评分数据
articles_with_scores = articles_df.merge(scores_df, on='filename', how='left')
print(f"  文章评分合并: {len(articles_with_scores)} 条")

# 构建: article_product_name -> [(publish_time, filename, is_main, scores...), ...]
product_articles = defaultdict(list)

score_cols = ['urgency_score', 'emotion_score', 'colloquial_score',
              'objective_evidence_score', 'subjective_experience_score',
              'product_attribute_score', 'scarcity_score',
              'social_interaction_score', 'narrative_score']

for _, row in articles_with_scores.iterrows():
    publish_time = row['publish_time']
    filename = row['filename']
    scores = {col: row[col] for col in score_cols}

    # 主推产品
    if pd.notna(row['main_products']) and row['main_products']:
        for p in str(row['main_products']).split('; '):
            p = p.strip()
            if p:
                product_articles[p].append({
                    'publish_time': publish_time,
                    'filename': filename,
                    'is_main': True,
                    **scores
                })

    # 附加产品
    if pd.notna(row['side_products']) and row['side_products']:
        for p in str(row['side_products']).split('; '):
            p = p.strip()
            if p:
                product_articles[p].append({
                    'publish_time': publish_time,
                    'filename': filename,
                    'is_main': False,
                    **scores
                })

# 为每个产品的文章列表按时间排序
for p in product_articles:
    product_articles[p].sort(key=lambda x: x['publish_time'])

print(f"  产品-文章关系: {sum(len(v) for v in product_articles.values())} 条")

# ============================================================
# 4. 为每条销售记录匹配最近的主推广告
# ============================================================
print("\n【步骤4】为销售记录匹配最近主推广告特征...")

# 转换销售日期
sales_df['pay_date_dt'] = pd.to_datetime(sales_df['pay_date'])

def find_latest_main_ad(prod_id, pay_date):
    """
    找到购买日期之前最近一条主推广告（无时间窗口限制）
    返回该广告的文本特征评分
    """
    # 获取产品对应的文章产品名
    article_product = product_mapping.get(prod_id)
    if not article_product:
        return None

    # 获取该产品的所有广告
    ads = product_articles.get(article_product, [])
    if not ads:
        return None

    # 找购买日期之前最近的主推广告
    latest_main = None

    for ad in ads:
        ad_time = ad['publish_time']
        # 广告必须在购买之前（含当天）- 只比较日期部分，忽略时间
        ad_date = ad_time.date() if hasattr(ad_time, 'date') else pd.to_datetime(ad_time).date()
        pay_date_only = pay_date.date() if hasattr(pay_date, 'date') else pd.to_datetime(pay_date).date()
        if ad_date <= pay_date_only:
            # 只考虑主推广告
            if ad['is_main']:
                if latest_main is None or ad_time > latest_main['publish_time']:
                    latest_main = ad

    return latest_main

# 新增特征列
new_cols = ['matched_article_product', 'matched_ad_time', 'matched_is_main', 'days_since_ad'] + score_cols
for col in new_cols:
    sales_df[col] = None

# 批量处理
print("  处理中...")
matched_count = 0
total = len(sales_df)

for idx, row in sales_df.iterrows():
    prod_id = row['prod_id']
    pay_date = row['pay_date_dt']

    ad_info = find_latest_main_ad(prod_id, pay_date)

    if ad_info:
        matched_count += 1
        sales_df.at[idx, 'matched_article_product'] = product_mapping.get(prod_id)
        sales_df.at[idx, 'matched_ad_time'] = ad_info['publish_time']
        sales_df.at[idx, 'matched_is_main'] = ad_info['is_main']
        # 计算广告到购买的天数（只用日期部分）
        pay_date_only = pay_date.date() if hasattr(pay_date, 'date') else pd.to_datetime(pay_date).date()
        ad_date_only = ad_info['publish_time'].date() if hasattr(ad_info['publish_time'], 'date') else pd.to_datetime(ad_info['publish_time']).date()
        days_diff = (pay_date_only - ad_date_only).days
        sales_df.at[idx, 'days_since_ad'] = days_diff
        for col in score_cols:
            sales_df.at[idx, col] = ad_info[col]

    if (idx + 1) % 5000 == 0:
        print(f"    已处理: {idx+1}/{total} ({(idx+1)/total*100:.1f}%)")

print(f"  匹配完成: {matched_count}/{total} ({matched_count/total*100:.1f}%)")

# ============================================================
# 5. 保存结果
# ============================================================
print("\n【步骤5】保存结果...")

# 删除中间列
output_df = sales_df.drop(columns=['pay_date_dt'], errors='ignore')

# 保存
output_df.to_csv('analysis_data_with_text_features.csv', index=False, encoding='utf-8-sig')
print(f"  已保存: analysis_data_with_text_features.csv")

# 统计信息
print("\n" + "=" * 70)
print("合并结果统计")
print("=" * 70)

print(f"\n总记录数: {len(output_df)}")
print(f"有文本特征的记录: {matched_count} ({matched_count/len(output_df)*100:.1f}%)")
print(f"无文本特征的记录: {len(output_df)-matched_count} ({(len(output_df)-matched_count)/len(output_df)*100:.1f}%)")

# 各评分列的统计
print("\n文本特征评分统计 (仅匹配记录):")
for col in score_cols:
    valid = output_df[col].dropna()
    if len(valid) > 0:
        print(f"  {col}: mean={valid.mean():.2f}, std={valid.std():.2f}, min={valid.min():.0f}, max={valid.max():.0f}")

# 广告时间间隔统计
print("\n广告到购买的时间间隔 (days_since_ad):")
days_valid = output_df['days_since_ad'].dropna()
if len(days_valid) > 0:
    print(f"  mean={days_valid.mean():.1f}天, std={days_valid.std():.1f}, min={days_valid.min():.0f}, max={days_valid.max():.0f}")
    print(f"  7天内: {(days_valid <= 7).sum()} 条 ({(days_valid <= 7).sum()/len(days_valid)*100:.1f}%)")
    print(f"  30天内: {(days_valid <= 30).sum()} 条 ({(days_valid <= 30).sum()/len(days_valid)*100:.1f}%)")

# 按产品统计
print("\n按产品匹配统计 (前15):")
prod_match_stats = output_df.groupby('prod_id').agg({
    'matched_article_product': lambda x: x.notna().sum(),
    'prod_title': 'first'
}).reset_index()
prod_match_stats.columns = ['prod_id', 'matched_count', 'prod_title']
prod_match_stats = prod_match_stats.sort_values('matched_count', ascending=False)

for _, row in prod_match_stats.head(15).iterrows():
    title_short = str(row['prod_title'])[:30] if pd.notna(row['prod_title']) else 'N/A'
    print(f"  {row['prod_id']}: {row['matched_count']} 条 - {title_short}...")

print("\n" + "=" * 70)
print("数据合并完成!")
print("=" * 70)
