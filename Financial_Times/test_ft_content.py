import sys
import os
import logging
from ft_content_fetcher import FinancialTimesContentFetcher

# 设置日志级别
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def test_content_fetcher():
    """测试Financial Times内容获取功能"""
    # 测试URL - 使用article_prompt.txt中提供的示例
    test_url = "https://www.ft.com/content/12ac8b9a-9e77-431e-8b4b-9b19eb24d7b3"
    
    # 创建内容获取器，使用headless模式
    fetcher = FinancialTimesContentFetcher(headless=False, logger=logger)  # 设置为False以便查看浏览器操作
    
    # 获取文章内容
    logger.info(f"开始测试获取文章内容: {test_url}")
    content = fetcher.fetch_article_content(test_url)
    
    # 检查结果
    if content:
        logger.info(f"成功获取文章内容，长度: {len(content)} 字符")
        logger.info(f"内容前200字符: {content[:200]}...")
        
        # 保存内容到文件
        with open("test_ft_content.txt", "w", encoding="utf-8") as f:
            f.write(content)
        logger.info("内容已保存到 test_ft_content.txt")
    else:
        logger.error("未能获取文章内容")

if __name__ == "__main__":
    test_content_fetcher() 