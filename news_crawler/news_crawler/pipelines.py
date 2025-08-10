# Define your item pipelines here
#
# Don't forget to add your pipeline to the ITEM_PIPELINES setting
# See: https://docs.scrapy.org/en/latest/topics/item-pipeline.html


# useful for handling different item types with a single interface
import json
import os
from datetime import datetime
from itemadapter import ItemAdapter
from collections import OrderedDict


class JsonWriterPipeline:
    def __init__(self):
        self.items = {}
        # 定义字段顺序
        self.field_order = [
            'platform',
            'type',
            'title',
            'summary',
            'content',
            'likes_count',
            'comments_count',
            'reposts_count',
            'post_time',  # 确保 post_time 在 url 之前
            'url',
            'created_at'
        ]

    def open_spider(self, spider):
        self.start_time = datetime.now()
        self.item_count = 0

    def process_item(self, item, spider):
        adapter = ItemAdapter(item)
        keyword = spider.keyword
        platform = adapter.get('platform')
        
        # 确保每个关键词有一个列表
        if keyword not in self.items:
            self.items[keyword] = {}
        
        # 确保每个平台有一个列表
        if platform not in self.items[keyword]:
            self.items[keyword][platform] = []
        
        # 添加项目到对应平台和关键词的列表
        self.items[keyword][platform].append(dict(item))
        self.item_count += 1
        return item

    def close_spider(self, spider):
        end_time = datetime.now()
        total_time = (end_time - self.start_time).total_seconds()
        avg_time = total_time / self.item_count if self.item_count > 0 else 0
        
        for keyword, platforms in self.items.items():
            for platform, items in platforms.items():
                # 创建保存路径 - 确保使用正确的路径
                # 首先尝试在项目根目录创建data目录
                root_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
                save_dir = os.path.join(root_dir, 'data', keyword)
                
                # 如果根目录下的data不存在，则在news_crawler目录下创建
                if not os.path.exists(os.path.join(root_dir, 'data')):
                    root_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
                    save_dir = os.path.join(root_dir, 'data', keyword)
                
                os.makedirs(save_dir, exist_ok=True)
                
                # 生成文件名 - 使用平台名称而不是平台对象
                platform_name = platform
                current_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                filename = f"{platform_name}_{keyword}_{len(items)}_{current_time.replace(':', '-')}.json"
                filepath = os.path.join(save_dir, filename)
                
                # 按照指定顺序重新排列字段
                ordered_items = []
                for item in items:
                    ordered_item = OrderedDict()
                    for field in self.field_order:
                        if field in item:
                            ordered_item[field] = item[field]
                    ordered_items.append(ordered_item)
                
                # 保存数据
                with open(filepath, 'w', encoding='utf-8') as f:
                    json.dump(ordered_items, f, ensure_ascii=False, indent=4)
                
                print(f"已保存 {len(items)} 条 {platform_name} 平台关于 {keyword} 的新闻到 {filepath}")
        
        print(f"总共爬取了 {self.item_count} 条新闻")
        print(f"总耗时: {total_time:.2f} 秒")
        print(f"平均每条新闻爬取时间: {avg_time:.2f} 秒")
