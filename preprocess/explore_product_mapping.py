"""
探索产品名称映射关系
分析 analysis_data 的 prod_title 与 wechat_articles 的 main_products 之间的对应关系
"""

import pandas as pd
from collections import defaultdict
import re
import sys
import io

# 设置输出编码
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

# 读取数据
print("=" * 60)
print("读取数据...")
print("=" * 60)

# 销售数据
sales_df = pd.read_csv('analysis_data.csv', encoding='utf-8')
print(f"销售数据: {len(sales_df)} 条记录")

# 文章数据
articles_df = pd.read_csv('wechat_articles_2025_03_06.csv', encoding='utf-8')
print(f"文章数据: {len(articles_df)} 篇文章")

# 文本特征评分
scores_df = pd.read_csv('text_features_scores_gpt5.1.csv', encoding='utf-8')
print(f"评分数据: {len(scores_df)} 条记录")

# ==========================================
# 1. 提取销售数据中的唯一产品
# ==========================================
print("\n" + "=" * 60)
print("1. 销售数据中的唯一产品")
print("=" * 60)

# 获取 prod_id 和 prod_title 的唯一对应
products_sales = sales_df[['prod_id', 'prod_title']].drop_duplicates()
print(f"唯一产品数: {len(products_sales)}")

print("\n产品ID和标题示例:")
for i, row in products_sales.head(20).iterrows():
    print(f"  {row['prod_id']}: {row['prod_title'][:60]}...")

# ==========================================
# 2. 提取文章中的所有产品名称
# ==========================================
print("\n" + "=" * 60)
print("2. 文章中的产品名称")
print("=" * 60)

# 收集所有主推产品名称
all_main_products = set()
all_side_products = set()

for _, row in articles_df.iterrows():
    if pd.notna(row['main_products']) and row['main_products']:
        for p in str(row['main_products']).split('; '):
            p = p.strip()
            if p:
                all_main_products.add(p)
    if pd.notna(row['side_products']) and row['side_products']:
        for p in str(row['side_products']).split('; '):
            p = p.strip()
            if p:
                all_side_products.add(p)

print(f"主推产品种类: {len(all_main_products)}")
print(f"附加产品种类: {len(all_side_products)}")
print(f"所有产品种类(去重): {len(all_main_products | all_side_products)}")

print("\n主推产品名称:")
for p in sorted(all_main_products):
    print(f"  - {p}")

# ==========================================
# 3. 尝试匹配
# ==========================================
print("\n" + "=" * 60)
print("3. 尝试匹配产品名称")
print("=" * 60)

def extract_keywords(text):
    """从产品标题中提取关键词"""
    if pd.isna(text):
        return ""
    text = str(text)
    # 移除常见的非产品关键词
    text = re.sub(r'【.*?】', '', text)  # 移除方括号内容
    text = re.sub(r'「.*?」', '', text)  # 移除方括号内容
    text = re.sub(r'\d+年', '', text)  # 移除年份
    text = re.sub(r'\d+斤|\d+克|\d+g|\d+枚|\d+个', '', text)  # 移除规格
    text = re.sub(r'顺丰|京东|包邮|发货|预售', '', text)  # 移除物流词
    text = text.replace('饱记·', '').replace('饱记', '')
    return text.strip()

def find_match(prod_title, article_products):
    """尝试匹配产品标题和文章产品名"""
    if pd.isna(prod_title):
        return []
    prod_title_clean = extract_keywords(prod_title).lower()
    if not prod_title_clean:
        return []

    matches = []
    for ap in article_products:
        ap_clean = ap.replace('饱记·', '').lower()

        # 方法1: 完全包含
        if ap_clean in prod_title_clean or prod_title_clean in ap_clean:
            matches.append((ap, 'contain'))
            continue

        # 方法2: 关键词匹配
        ap_keywords = set(re.findall(r'[\u4e00-\u9fa5]+', ap_clean))
        title_keywords = set(re.findall(r'[\u4e00-\u9fa5]+', prod_title_clean))

        common = ap_keywords & title_keywords
        if len(common) >= 2:  # 至少2个公共关键词
            matches.append((ap, f'keywords({len(common)}): {common}'))

    return matches

# 测试匹配
all_article_products = all_main_products | all_side_products

print("\n匹配结果:")
match_count = 0
no_match = []

for _, row in products_sales.iterrows():
    prod_id = row['prod_id']
    prod_title = row['prod_title']

    matches = find_match(prod_title, all_article_products)

    if matches:
        match_count += 1
        print(f"\n[OK] {prod_id}: {prod_title[:50]}...")
        for m, method in matches:
            print(f"    -> {m} [{method}]")
    else:
        no_match.append((prod_id, prod_title))

print(f"\n匹配成功: {match_count}/{len(products_sales)}")
print(f"未匹配: {len(no_match)}")

if no_match:
    print("\n未匹配的产品:")
    for pid, title in no_match[:20]:
        print(f"  {pid}: {title[:60]}...")

# ==========================================
# 4. 构建映射表
# ==========================================
print("\n" + "=" * 60)
print("4. 构建产品映射表")
print("=" * 60)

# 创建映射: prod_id -> article_product_name
product_mapping = {}

for _, row in products_sales.iterrows():
    prod_id = row['prod_id']
    prod_title = row['prod_title']

    matches = find_match(prod_title, all_article_products)

    if matches:
        # 取第一个匹配
        product_mapping[prod_id] = {
            'prod_title': prod_title,
            'article_product': matches[0][0],
            'match_method': matches[0][1]
        }

print(f"成功映射: {len(product_mapping)} 个产品")

# 保存映射表
mapping_df = pd.DataFrame([
    {
        'prod_id': k,
        'prod_title': v['prod_title'],
        'article_product_name': v['article_product'],
        'match_method': v['match_method']
    }
    for k, v in product_mapping.items()
])
mapping_df.to_csv('product_mapping.csv', index=False, encoding='utf-8-sig')
print("映射表已保存至: product_mapping.csv")

# ==========================================
# 5. 检查文章-产品-发布时间关系
# ==========================================
print("\n" + "=" * 60)
print("5. 文章-产品-发布时间关系")
print("=" * 60)

# 构建: 产品名 -> [(发布时间, filename, is_main), ...]
product_to_articles = defaultdict(list)

for _, row in articles_df.iterrows():
    publish_time = row['publish_time']
    filename = row['filename']

    if pd.notna(row['main_products']) and row['main_products']:
        for p in str(row['main_products']).split('; '):
            p = p.strip()
            if p:
                product_to_articles[p].append({
                    'publish_time': publish_time,
                    'filename': filename,
                    'is_main': True
                })

    if pd.notna(row['side_products']) and row['side_products']:
        for p in str(row['side_products']).split('; '):
            p = p.strip()
            if p:
                product_to_articles[p].append({
                    'publish_time': publish_time,
                    'filename': filename,
                    'is_main': False
                })

print("产品被推广次数统计:")
for p, articles in sorted(product_to_articles.items(), key=lambda x: -len(x[1]))[:15]:
    main_count = sum(1 for a in articles if a['is_main'])
    side_count = len(articles) - main_count
    print(f"  {p}: 共{len(articles)}次 (主推{main_count}, 附加{side_count})")

# 保存产品-文章关系表
product_articles_records = []
for product_name, articles in product_to_articles.items():
    for article in articles:
        product_articles_records.append({
            'article_product_name': product_name,
            'publish_time': article['publish_time'],
            'filename': article['filename'],
            'is_main': article['is_main']
        })

product_articles_df = pd.DataFrame(product_articles_records)
product_articles_df.to_csv('product_articles_mapping.csv', index=False, encoding='utf-8-sig')
print(f"\n产品-文章关系表已保存: product_articles_mapping.csv ({len(product_articles_df)} 条记录)")

print("\n" + "=" * 60)
print("探索完成!")
print("=" * 60)
