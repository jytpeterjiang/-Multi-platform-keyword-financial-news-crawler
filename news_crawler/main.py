import os
import sys
import time
import requests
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

def check_platform_connectivity():
    """检查各平台连接性，返回可连接的平台列表"""
    platforms = {
        "Forbes": "https://www.forbes.com",
        "CNBC": "https://api.queryly.com/cnbc/json.aspx?queryly_key=31a35d40a9a64ab3&query=apple&endindex=1&batchsize=10",
        "Financial_Times": "https://www.ft.com/search?q=apple&page=1&sort=relevance",
        "The_Economist": "https://www.economist.com/search?q=apple&page=1",
        "Bloomberg": "https://www.bloomberg.com/markets2/api/search?query=apple&sort=relevance&page=1"
    }
    
    print("正在检测各平台连接性...")
    connected_platforms = {}
    failed_platforms = {}
    
    for name, url in platforms.items():
        try:
            response = requests.get(url, timeout=10)
            if response.status_code == 200 or response.status_code == 403:
                print(f"✅ {name} 连接正常")
                connected_platforms[name] = url
            else:
                print(f"❌ {name} 连接失败，状态码: {response.status_code}")
                failed_platforms[name] = url
        except Exception as e:
            print(f"❌ {name} 连接异常: {str(e)}")
            failed_platforms[name] = url
    
    print("连接检测完成\n")
    return connected_platforms, failed_platforms

def retry_connection(failed_platforms, max_retries=3, timeout=15):
    """重试连接失败的平台"""
    print(f"\n正在尝试重新连接失败的平台（最多 {max_retries} 次尝试，超时 {timeout} 秒）...")
    connected_platforms = {}
    still_failed = {}
    
    for name, url in failed_platforms.items():
        print(f"重新连接 {name}...")
        for attempt in range(1, max_retries + 1):
            try:
                print(f"  尝试 {attempt}/{max_retries}")
                response = requests.get(url, timeout=timeout)
                if response.status_code == 200 or response.status_code == 403:
                    print(f"  ✅ {name} 连接成功！")
                    connected_platforms[name] = url
                    break
                else:
                    print(f"  ❌ 尝试 {attempt}: 状态码 {response.status_code}")
            except Exception as e:
                print(f"  ❌ 尝试 {attempt}: {str(e)}")
            
            # 最后一次尝试失败
            if attempt == max_retries:
                still_failed[name] = url
            
            # 在尝试之间等待
            if attempt < max_retries:
                print(f"  等待 2 秒后重试...")
                time.sleep(2)
    
    return connected_platforms, still_failed

def get_platform_spiders():
    """获取平台爬虫映射"""
    return {
        "Forbes": ForbesSpider,
        "CNBC": CnbcSpider,
        "Financial_Times": FinancialTimesSpider,
        "The_Economist": TheEconomistSpider,
        "Bloomberg": BloombergSpider
    }

def ensure_data_directories(keywords):
    """确保数据目录存在"""
    # 尝试在项目根目录和news_crawler目录下创建data目录
    root_dirs = [
        os.path.abspath('.'),  # 当前目录
        os.path.abspath('..'),  # 上级目录
    ]
    
    data_dir = None
    for root_dir in root_dirs:
        test_data_dir = os.path.join(root_dir, 'data')
        if os.path.exists(test_data_dir) or os.access(os.path.dirname(test_data_dir), os.W_OK):
            data_dir = test_data_dir
            if not os.path.exists(data_dir):
                os.makedirs(data_dir)
                logger.info(f"创建data目录: {data_dir}")
            break
    
    if not data_dir:
        logger.error("无法创建data目录，请检查权限")
        return False
    
    # 为每个关键词创建目录
    for keyword in keywords:
        keyword_dir = os.path.join(data_dir, keyword)
        if not os.path.exists(keyword_dir):
            os.makedirs(keyword_dir)
            logger.info(f"创建关键词目录: {keyword_dir}")
    
    return True

def main():
    # 检查平台连接性
    connected_platforms, failed_platforms = check_platform_connectivity()
    
    # 如果有平台连接失败，询问用户是否要重试
    if failed_platforms:
        print(f"\n以下平台连接失败：{', '.join(failed_platforms.keys())}")
        retry_option = input("是否要尝试重新连接这些平台？(y/n): ").strip().lower()
        
        if retry_option == 'y':
            # 提供更多重试选项
            try:
                max_retries = int(input("请输入最大重试次数 [默认3]: ").strip() or "3")
                timeout = int(input("请输入连接超时时间(秒) [默认15]: ").strip() or "15")
            except ValueError:
                print("输入无效，使用默认值：最大重试3次，超时15秒")
                max_retries = 3
                timeout = 15
            
            # 重试连接
            newly_connected, still_failed = retry_connection(failed_platforms, max_retries, timeout)
            
            # 更新连接状态
            connected_platforms.update(newly_connected)
            failed_platforms = still_failed
    
    # 如果没有可连接的平台，退出程序
    if not connected_platforms:
        print("没有可连接的平台，程序退出")
        return
    
    # 获取用户输入
    keywords = input("\n请输入需要爬取的关键词，多个关键词用空格隔开：").strip().split()
    if not keywords:
        print("未输入关键词，程序退出")
        return
    
    # 显示可用平台（只显示可连接的平台）
    print("\n可用平台：")
    available_platforms = {}
    spider_classes = get_platform_spiders()
    
    for idx, (name, _) in enumerate(connected_platforms.items(), 1):
        available_platforms[str(idx)] = name
        print(f"{idx}. {name}" + (" (已连接)" if name in connected_platforms else ""))
    
    # 如果有失败的平台，显示为不可用
    if failed_platforms:
        print("\n不可用平台（连接失败）：")
        for name in failed_platforms.keys():
            print(f"- {name}")
    
    # 获取用户选择的平台
    selected_platforms = input("\n请输入需要爬取的平台序号，多个平台用空格隔开：").strip().split()
    if not selected_platforms:
        print("未选择平台，程序退出")
        return
    
    # 验证平台选择
    valid_platforms = []
    for platform_idx in selected_platforms:
        if platform_idx in available_platforms:
            valid_platforms.append(available_platforms[platform_idx])
        else:
            print(f"无效的平台序号: {platform_idx}")
    
    if not valid_platforms:
        print("没有有效的平台选择，程序退出")
        return
    
    # 获取每个关键词爬取的新闻数量
    try:
        news_count = int(input("\n请输入每个关键词需要爬取的新闻数量："))
        if news_count <= 0:
            print("新闻数量必须大于0，程序退出")
            return
    except ValueError:
        print("输入的新闻数量无效，程序退出")
        return
    
    # 询问是否使用代理
    use_proxy = input("\n是否使用代理爬取？(y/n) [默认y]: ").strip().lower() != 'n'
    print(f"{'使用' if use_proxy else '不使用'}代理爬取")
    
    # 询问是否获取文章的完整内容
    fetch_full_content = input("\n是否获取文章的完整内容？(y/n) [默认n]: ").strip().lower() == 'y'
    print(f"{'获取' if fetch_full_content else '不获取'}文章的完整内容")
    
    # 确保数据目录存在
    if not ensure_data_directories(keywords):
        print("创建数据目录失败，程序退出")
        return
    
    # 创建爬虫进程
    settings = get_project_settings()
    # 确保使用JsonWriterPipeline
    settings.set('ITEM_PIPELINES', {'news_crawler.pipelines.JsonWriterPipeline': 300})
    process = CrawlerProcess(settings)
    
    # 添加爬虫到进程
    for keyword in keywords:
        for platform_name in valid_platforms:
            spider_class = spider_classes[platform_name]
            
            # 构建爬虫参数
            spider_params = {
                'keyword': keyword,
                'count': news_count,
                'use_proxy': use_proxy
            }
            
            # 如果是Bloomberg、CNBC、Financial_Times、Forbes或The_Economist爬虫且用户选择获取完整内容，添加相应参数
            if platform_name in ["Bloomberg", "CNBC", "Financial_Times", "Forbes", "The_Economist"] and fetch_full_content:
                spider_params['fetch_full_content'] = True
                print(f"添加爬虫: {platform_name} - {keyword}" + (" (使用代理)" if use_proxy else "") + " (获取完整内容)")
            else:
                print(f"添加爬虫: {platform_name} - {keyword}" + (" (使用代理)" if use_proxy else ""))
            
            process.crawl(spider_class, **spider_params)
    
    # 启动爬虫
    print("\n开始爬取新闻...")
    start_time = time.time()
    process.start()
    end_time = time.time()
    
    print("\n爬取完成！")
    print(f"总耗时: {end_time - start_time:.2f} 秒")
    
    # 显示保存路径
    print("\n数据保存位置:")
    for keyword in keywords:
        # 尝试在多个可能的位置查找数据目录
        possible_paths = [
            os.path.abspath(os.path.join('.', 'data', keyword)),
            os.path.abspath(os.path.join('..', 'data', keyword)),
            os.path.abspath(os.path.join('.', 'news_crawler', 'data', keyword))
        ]
        
        for path in possible_paths:
            if os.path.exists(path):
                print(f"- {keyword}: {path}")
                # 列出目录中的文件
                files = os.listdir(path)
                if files:
                    for file in files:
                        print(f"  - {file}")
                else:
                    print("  (目录为空)")
                break
        else:
            print(f"- {keyword}: 未找到保存目录")

if __name__ == "__main__":
    main() 