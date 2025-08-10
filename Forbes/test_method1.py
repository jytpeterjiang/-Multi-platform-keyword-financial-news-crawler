import sys
import os
import logging
from forbes_content_fetcher import ForbesContentFetcher

# 设置日志级别
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def test_content_fetcher():
    """测试Forbes内容获取功能 - 方法一"""
    # 方法一的测试URL
    test_url = "https://www.forbes.com/sites/zakdoffman/2025/07/18/ios-26-apples-iphone-upgrade-may-be-bad-news-for-google/"
    
    # 创建内容获取器
    fetcher = ForbesContentFetcher(headless=False, logger=logger)
    
    # 获取文章内容
    logger.info(f"开始测试方法一获取文章内容: {test_url}")
    content = fetcher.fetch_article_content(test_url)
    
    # 检查结果
    if content:
        logger.info(f"成功获取文章内容，长度: {len(content)} 字符")
        logger.info(f"内容前200字符: {content[:200]}...")
        
        # 保存内容到文件
        with open("test_method1_content.txt", "w", encoding="utf-8") as f:
            f.write(content)
        logger.info("内容已保存到 test_method1_content.txt")
    else:
        logger.error("未能获取文章内容")

if __name__ == "__main__":
    test_content_fetcher() 