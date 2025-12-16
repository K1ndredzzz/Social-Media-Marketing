"""
生成主推产品映射详细表
"""
import pandas as pd
import sys
import io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

# 读取数据
articles_df = pd.read_csv('wechat_articles_2025_03_06.csv', encoding='utf-8')
mapping_df = pd.read_csv('product_mapping_final.csv', encoding='utf-8-sig')

# 构建主推产品-文章关系
records = []

for _, article in articles_df.iterrows():
    if pd.notna(article['main_products']) and article['main_products']:
        publish_date = str(article['publish_time'])[:10]
        article_title = article['title']

        for product_name in str(article['main_products']).split('; '):
            product_name = product_name.strip()
            if not product_name:
                continue

            # 查找对应的prod_id和prod_title
            match = mapping_df[mapping_df['article_product_name'] == product_name]

            if len(match) > 0:
                prod_id = match.iloc[0]['prod_id']
                prod_title = match.iloc[0]['prod_title']
            else:
                prod_id = '未映射'
                prod_title = '未映射'

            records.append({
                'prod_id': prod_id,
                'article_product_name': product_name,
                'prod_title': prod_title,
                'publish_date': publish_date,
                'article_title': article_title
            })

# 转换为DataFrame
result_df = pd.DataFrame(records)

# 按产品名称和日期排序
result_df = result_df.sort_values(['article_product_name', 'publish_date'])

# 保存到CSV
result_df.to_csv('main_products_mapping_detail.csv', index=False, encoding='utf-8-sig')

# 打印结果
print('=' * 120)
print('主推产品映射详细表 (共 %d 条记录)' % len(result_df))
print('=' * 120)
print()

# 按产品分组显示
current_product = None
for _, row in result_df.iterrows():
    product = row['article_product_name']
    if product != current_product:
        current_product = product
        print()
        print('-' * 120)
        if row['prod_id'] != '未映射':
            print('[%s] -> prod_id: %s' % (current_product, row['prod_id']))
            prod_title_short = str(row['prod_title'])[:55] if pd.notna(row['prod_title']) else 'N/A'
            print('   prod_title: %s' % prod_title_short)
        else:
            print('[%s] -> 未映射' % current_product)
        print('-' * 120)

    print('   %s | %s' % (row['publish_date'], row['article_title'][:65]))

print()
print('=' * 120)
print('已保存到: main_products_mapping_detail.csv')
