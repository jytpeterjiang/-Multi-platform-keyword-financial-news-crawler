import sys
import os
import json
import argparse
import logging
from scrapy.crawler import CrawlerProcess
from scrapy.utils.project import get_project_settings

# 导入爬虫
from news_crawler.spiders.forbes_spider import ForbesSpider
from news_crawler.spiders.cnbc_spider import CnbcSpider
from news_crawler.spiders.financial_times_spider import FinancialTimesSpider
from news_crawler.spiders.the_economist_spider import TheEconomistSpider
from news_crawler.spiders.bloomberg_spider import BloombergSpider

# 设置日志级别
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(name)s] %(levelname)s: %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)
logger = logging.getLogger(__name__)

def main():
    # 创建命令行参数解析器
    parser = argparse.ArgumentParser(description='测试单个爬虫')
    parser.add_argument('--platform', type=str, required=True, choices=['forbes', 'cnbc', 'financial_times', 'the_economist', 'bloomberg'],
                        help='要测试的平台名称')
    parser.add_argument('--keyword', type=str, required=True, help='要搜索的关键词')
    parser.add_argument('--count', type=int, default=10, help='要爬取的新闻数量')
    parser.add_argument('--use_proxy', action='store_true', help='是否使用代理')
    parser.add_argument('--fetch_full_content', action='store_true', help='是否获取文章的完整内容（对Bloomberg和CNBC有效）')
    
    # 解析命令行参数
    args = parser.parse_args()
    
    # 平台名称映射
    platform_map = {
        'forbes': ('Forbes', ForbesSpider),
        'cnbc': ('CNBC', CnbcSpider),
        'financial_times': ('Financial_Times', FinancialTimesSpider),
        'the_economist': ('The_Economist', TheEconomistSpider),
        'bloomberg': ('Bloomberg', BloombergSpider)
    }
    
    # 获取平台信息
    platform_name, spider_class = platform_map[args.platform.lower()]
    
    # 构建爬虫参数
    spider_params = {
        'keyword': args.keyword,
        'count': args.count,
        'use_proxy': args.use_proxy
    }
    
    # 如果是Bloomberg、CNBC、Financial Times、Forbes或The Economist爬虫且用户选择获取完整内容，添加相应参数
    if (args.platform.lower() in ['bloomberg', 'cnbc', 'financial_times', 'forbes', 'the_economist']) and args.fetch_full_content:
        spider_params['fetch_full_content'] = True
        logger.info(f"测试爬虫: {platform_name} - {args.keyword} - {args.count}条 - {'使用代理' if args.use_proxy else '不使用代理'} - 获取完整内容")
    else:
        logger.info(f"测试爬虫: {platform_name} - {args.keyword} - {args.count}条 - {'使用代理' if args.use_proxy else '不使用代理'}")
    
    # 创建爬虫进程
    settings = get_project_settings()
    # 确保使用JsonWriterPipeline
    settings.set('ITEM_PIPELINES', {'news_crawler.pipelines.JsonWriterPipeline': 300})
    process = CrawlerProcess(settings)
    
    # 添加爬虫
    process.crawl(spider_class, **spider_params)
    
    # 启动爬虫
    process.start()
    
    # 尝试读取结果文件
    try:
        # 确定可能的结果文件路径
        possible_paths = [
            f"{platform_name}_{args.keyword}_{args.count}_*.json",
            f"{platform_name.lower()}_{args.keyword}_{args.count}_*.json"
        ]
        
        import glob
        result_files = []
        for pattern in possible_paths:
            result_files.extend(glob.glob(os.path.join("data", args.keyword, pattern)))
            result_files.extend(glob.glob(os.path.join("..", "data", args.keyword, pattern)))
        
        if result_files:
            latest_file = max(result_files, key=os.path.getctime)
            logger.info(f"找到结果文件: {latest_file}")
            
            with open(latest_file, 'r', encoding='utf-8') as f:
                results = json.load(f)
                
            logger.info(f"爬取结果: {len(results)} 条新闻")
            for i, item in enumerate(results):
                logger.info(f"新闻 {i+1}:")
                logger.info(f"标题: {item.get('title', '')}")
                logger.info(f"摘要: {item.get('summary', '')}")
                
                # 如果是Bloomberg、CNBC、Financial Times、Forbes或The Economist且获取了完整内容，显示内容长度和前200个字符
                if args.platform.lower() in ['bloomberg', 'cnbc', 'financial_times', 'forbes', 'the_economist'] and args.fetch_full_content:
                    content = item.get('content', '')
                    logger.info(f"内容长度: {len(content)} 字符")
                    if content:
                        logger.info(f"内容前200字符: {content[:200]}...")
                
                logger.info("-" * 50)
        else:
            logger.warning("未找到结果文件")
    except Exception as e:
        logger.error(f"读取结果文件时出错: {str(e)}")

if __name__ == "__main__":
    main()