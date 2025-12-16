"""
创建面板数据
将交易级数据按产品ID和日期聚合成面板数据
只保留主推产品
"""

import pandas as pd
import sys
import io

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

print("=" * 70)
print("创建面板数据 - 产品 × 日期")
print("=" * 70)

# 读取数据
df = pd.read_csv('analysis_data_with_text_features.csv', encoding='utf-8-sig')
print(f"\n原始数据: {len(df)} 条交易记录")

# 只保留主推产品（有匹配的文本特征）
df_main = df[df['matched_article_product'].notna()].copy()
print(f"主推产品记录: {len(df_main)} 条 ({len(df_main)/len(df)*100:.1f}%)")
print(f"涉及产品数: {df_main['prod_id'].nunique()}")
print(f"涉及日期数: {df_main['pay_date'].nunique()}")

# 定义聚合规则
agg_rules = {
    # 销售指标 - 求和
    'purchase_quantity': 'sum',

    # 订单数 - 计数
    'alias': 'count',

    # 产品属性 - 取第一个（每天相同）
    'prod_title': 'first',
    'prod_praise_count': 'first',
    'prod_min_price': 'first',
    'prod_max_price': 'first',
    'prod_sku_count': 'first',
    'postage_min': 'first',
    'postage_max': 'first',
    'is_most_sold': 'first',
    'most_sold_current_price': 'first',
    'most_sold_original_price': 'first',
    'most_sold_total_sold': 'first',
    'hot_rank': 'first',
    'is_hot_product': 'first',

    # 广告变量 - 取第一个（每天相同）
    'ad_main_within_3days': 'first',
    'ad_main_within_7days': 'first',
    'ad_side_within_7days': 'first',
    'ad_any_within_7days': 'first',
    'ad_total_count_7days': 'first',
    'article_count_7days': 'first',
    'days_since_last_ad_main': 'first',
    'latest_discount_rate': 'first',
    'has_discount_7days': 'first',
    'ad_lifecycle_stage': 'first',

    # 时间变量 - 取第一个
    'year': 'first',
    'month': 'first',
    'day': 'first',
    'year_month': 'first',
    'weekday': 'first',
    'weekend': 'first',
    'week': 'first',

    # 匹配的广告信息 - 取第一个
    'matched_article_product': 'first',
    'matched_ad_time': 'first',
    'matched_is_main': 'first',
    'days_since_ad': 'first',

    # 文本特征评分 - 取第一个（每天同一产品应相同）
    'urgency_score': 'first',
    'emotion_score': 'first',
    'colloquial_score': 'first',
    'objective_evidence_score': 'first',
    'subjective_experience_score': 'first',
    'product_attribute_score': 'first',
    'scarcity_score': 'first',
    'social_interaction_score': 'first',
    'narrative_score': 'first',
}

# 按产品ID和日期聚合
print("\n正在聚合数据...")
panel_df = df_main.groupby(['prod_id', 'pay_date']).agg(agg_rules).reset_index()

# 重命名订单数列
panel_df = panel_df.rename(columns={'alias': 'order_count'})

# 计算销售额（优先使用 most_sold_current_price，否则用 prod_min_price）
panel_df['price'] = panel_df['most_sold_current_price'].fillna(panel_df['prod_min_price'])

# 对于仍然缺失价格的记录，用同产品其他日期的平均价格填充
for prod_id in panel_df[panel_df['price'].isna()]['prod_id'].unique():
    avg_price = panel_df[(panel_df['prod_id'] == prod_id) & (panel_df['price'].notna())]['price'].mean()
    if pd.notna(avg_price):
        panel_df.loc[(panel_df['prod_id'] == prod_id) & (panel_df['price'].isna()), 'price'] = avg_price

panel_df['sales_amount'] = panel_df['purchase_quantity'] * panel_df['price']

# 排序
panel_df = panel_df.sort_values(['prod_id', 'pay_date'])

print(f"\n面板数据: {len(panel_df)} 条记录")
print(f"产品数: {panel_df['prod_id'].nunique()}")
print(f"日期数: {panel_df['pay_date'].nunique()}")

# 保存
panel_df.to_csv('panel_data_main_products.csv', index=False, encoding='utf-8-sig')
print(f"\n已保存: panel_data_main_products.csv")

# 统计信息
print("\n" + "=" * 70)
print("面板数据统计")
print("=" * 70)

print("\n【销售指标】")
print(f"  日均订单数: {panel_df['order_count'].mean():.2f}")
print(f"  日均销量: {panel_df['purchase_quantity'].mean():.2f}")
print(f"  日均销售额: {panel_df['sales_amount'].mean():.2f}")

print("\n【文本特征评分均值】")
score_cols = ['urgency_score', 'emotion_score', 'colloquial_score',
              'objective_evidence_score', 'subjective_experience_score',
              'product_attribute_score', 'scarcity_score',
              'social_interaction_score', 'narrative_score']
for col in score_cols:
    print(f"  {col}: {panel_df[col].mean():.2f}")

print("\n【广告时间间隔】")
print(f"  平均间隔: {panel_df['days_since_ad'].mean():.1f} 天")
print(f"  7天内: {(panel_df['days_since_ad'] <= 7).sum()} 条 ({(panel_df['days_since_ad'] <= 7).sum()/len(panel_df)*100:.1f}%)")

print("\n【按产品统计 - 前10】")
prod_stats = panel_df.groupby('prod_id').agg({
    'order_count': 'sum',
    'purchase_quantity': 'sum',
    'sales_amount': 'sum',
    'prod_title': 'first',
    'matched_article_product': 'first'
}).reset_index()
prod_stats = prod_stats.sort_values('sales_amount', ascending=False)

for _, row in prod_stats.head(10).iterrows():
    title = str(row['matched_article_product'])[:25] if pd.notna(row['matched_article_product']) else 'N/A'
    print(f"  {row['prod_id']}: 订单{row['order_count']:>4}, 销量{row['purchase_quantity']:>5}, 销售额{row['sales_amount']:>10.0f} | {title}")

print("\n" + "=" * 70)
print("面板数据创建完成!")
print("=" * 70)
