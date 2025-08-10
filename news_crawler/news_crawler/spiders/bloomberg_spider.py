import json
import scrapy
import datetime
import math
import logging
import sys
import os
from news_crawler.items import NewsItem
from news_crawler.proxy_config import get_proxy_meta

# 添加项目根目录到系统路径，以便导入Bloomberg目录下的模块
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "../../../")))
from Bloomberg.bloomberg_content_fetcher import BloombergContentFetcher


class BloombergSpider(scrapy.Spider):
    name = "bloomberg_spider"
    allowed_domains = ["bloomberg.com"]
    
    def __init__(self, keyword=None, count=10, use_proxy=True, fetch_full_content=False, *args, **kwargs):
        super(BloombergSpider, self).__init__(*args, **kwargs)
        self.keyword = keyword
        self.count = int(count)
        self.items_per_page = 10  # Bloomberg每页10条新闻
        self.current_count = 0
        self.use_proxy = use_proxy
        self.fetch_full_content = str(fetch_full_content).lower() == "true"  # 转换为布尔值
        self.logger.setLevel(logging.INFO)
        self.logger.info(f"初始化Bloomberg爬虫，关键词: {keyword}, 数量: {count}, 使用代理: {use_proxy}, 获取完整内容: {self.fetch_full_content}")
        self.all_items = []  # 用于存储所有爬取的项目
        
        # 如果需要获取完整内容，初始化内容获取器
        if self.fetch_full_content:
            self.content_fetcher = BloombergContentFetcher(logger=self.logger)
    
    def start_requests(self):
        # 计算需要请求的页数
        self.total_pages = math.ceil(self.count / self.items_per_page)
        self.current_page = 1
        
        # 构建第一页URL
        api_url = f"https://www.bloomberg.com/markets2/api/search?query={self.keyword}&sort=relevance&page={self.current_page}"
        self.logger.info(f"开始请求: {api_url}")
        
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'application/json',
            'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
            'Referer': 'https://www.bloomberg.com/search',
            'Origin': 'https://www.bloomberg.com',
            'Sec-Fetch-Dest': 'empty',
            'Sec-Fetch-Mode': 'cors',
            'Sec-Fetch-Site': 'same-origin'
        }
        
        # 准备请求元数据
        meta = {
            'dont_redirect': True, 
            'handle_httpstatus_list': [302, 403, 404, 500]
        }
        
        # 如果启用代理，添加代理配置
        if self.use_proxy:
            proxy_meta = get_proxy_meta()
            self.logger.info(f"使用代理: {proxy_meta['proxy']}")
            meta.update(proxy_meta)
        
        yield scrapy.Request(
            url=api_url, 
            callback=self.parse,
            headers=headers,
            meta=meta,
            errback=self.errback_httpbin
        )
    
    def errback_httpbin(self, failure):
        self.logger.error(f"请求失败: {failure}")
    
    def parse(self, response):
        self.logger.info(f"收到响应: {response.status}")
        
        if response.status != 200:
            self.logger.error(f"响应状态码异常: {response.status}")
            self.logger.error(f"响应内容: {response.text[:200]}...")
            return
        
        try:
            data = json.loads(response.text)
            
            if 'results' not in data:
                self.logger.error(f"响应数据格式异常，缺少'results'字段: {response.text[:200]}...")
                return
                
            news_items = data.get('results', [])
            self.logger.info(f"获取到 {len(news_items)} 条新闻")
            
            for news in news_items:
                if self.current_count >= self.count:
                    break
                
                try:
                    # 创建新闻项
                    item = NewsItem()
                    item['platform'] = 'Bloomberg'
                    item['type'] = 'main_post'
                    item['title'] = news.get('headline', '')
                    item['summary'] = news.get('summary', '')
                    item['content'] = ''
                    item['likes_count'] = 0
                    item['comments_count'] = 0
                    item['reposts_count'] = 0
                    
                    # 处理时间
                    published_at = news.get('publishedAt', '')
                    if published_at:
                        # 格式通常为 "July 30, 2025"
                        try:
                            dt = datetime.datetime.strptime(published_at, '%B %d, %Y')
                            item['post_time'] = dt.strftime('%Y-%m-%d %H:%M:%S')
                        except Exception as e1:
                            try:
                                # 尝试另一种可能的格式
                                dt = datetime.datetime.strptime(published_at, '%b %d, %Y')
                                item['post_time'] = dt.strftime('%Y-%m-%d %H:%M:%S')
                            except Exception as e2:
                                self.logger.error(f"时间转换错误: {str(e1)}, {str(e2)}, 原始时间: {published_at}")
                                item['post_time'] = ''
                    else:
                        item['post_time'] = ''
                    
                    item['url'] = news.get('url', '')
                    item['created_at'] = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                    
                    # 如果需要获取完整内容，则调用内容获取器
                    if self.fetch_full_content and item['url']:
                        try:
                            self.logger.info(f"开始获取文章完整内容: {item['url']}")
                            content = self.content_fetcher.fetch_article_content(item['url'])
                            if content:
                                item['content'] = content
                                self.logger.info(f"成功获取文章完整内容，长度: {len(content)} 字符")
                            else:
                                self.logger.warning(f"未能获取文章完整内容: {item['url']}")
                        except Exception as e:
                            self.logger.error(f"获取文章完整内容时出错: {str(e)}")
                    
                    self.current_count += 1
                    self.logger.info(f"爬取到第 {self.current_count} 条新闻: {item['title']}")
                    self.all_items.append(dict(item))
                except Exception as e:
                    self.logger.error(f"处理新闻项时出错: {str(e)}")
            
            # 如果还需要更多数据且有下一页，则请求下一页
            if self.current_count < self.count and self.current_page < self.total_pages:
                self.current_page += 1
                next_url = f"https://www.bloomberg.com/markets2/api/search?query={self.keyword}&sort=relevance&page={self.current_page}"
                self.logger.info(f"请求下一页: {next_url}")
                
                # 准备下一页请求的元数据
                next_meta = {
                    'dont_redirect': True, 
                    'handle_httpstatus_list': [302, 403, 404, 500]
                }
                
                # 如果启用代理，添加代理配置
                if self.use_proxy:
                    proxy_meta = get_proxy_meta()
                    next_meta.update(proxy_meta)
                
                yield scrapy.Request(
                    url=next_url, 
                    callback=self.parse,
                    headers={
                        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
                        'Accept': 'application/json',
                        'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
                        'Referer': 'https://www.bloomberg.com/search',
                        'Origin': 'https://www.bloomberg.com'
                    },
                    meta=next_meta,
                    errback=self.errback_httpbin
                )
            else:
                # 所有页面都已爬取完毕，按日期排序并返回结果
                sorted_items = sorted(
                    self.all_items, 
                    key=lambda x: x['post_time'] if x['post_time'] else '0000-00-00', 
                    reverse=True
                )
                
                self.logger.info(f"所有页面爬取完成，共 {len(sorted_items)} 条新闻，开始按日期排序返回")
                for item in sorted_items:
                    yield item
                
        except json.JSONDecodeError:
            self.logger.error(f"JSON解析错误，响应内容: {response.text[:200]}...")
        except Exception as e:
            self.logger.error(f"解析Bloomberg数据时出错: {str(e)}")
