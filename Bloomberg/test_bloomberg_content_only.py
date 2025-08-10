import sys
import os
import argparse
import logging
from bloomberg_content_fetcher import BloombergContentFetcher

# 设置日志级别
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(name)s] %(levelname)s: %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)
logger = logging.getLogger(__name__)

def main():
    # 创建命令行参数解析器
    parser = argparse.ArgumentParser(description='测试Bloomberg文章内容获取')
    parser.add_argument('--url', type=str, required=True, help='Bloomberg文章URL')
    parser.add_argument('--headless', action='store_true', help='是否使用无头模式')
    parser.add_argument('--output', type=str, help='输出文件路径')
    
    # 解析命令行参数
    args = parser.parse_args()
    
    logger.info(f"开始测试Bloomberg文章内容获取: {args.url}")
    
    # 创建内容获取器
    fetcher = BloombergContentFetcher(headless=args.headless)
    
    # 获取文章内容
    content = fetcher.fetch_article_content(args.url)
    
    if content:
        logger.info(f"成功获取文章内容，长度: {len(content)} 字符")
        logger.info(f"内容前200字符: {content[:200]}...")
        
        # 如果指定了输出文件，保存内容
        if args.output:
            try:
                with open(args.output, 'w', encoding='utf-8') as f:
                    f.write(content)
                logger.info(f"内容已保存到文件: {args.output}")
            except Exception as e:
                logger.error(f"保存内容到文件时出错: {str(e)}")
    else:
        logger.error("未能获取文章内容")

if __name__ == "__main__":
    main()