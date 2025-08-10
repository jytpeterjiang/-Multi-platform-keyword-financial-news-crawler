import scrapy
import json
import datetime
import math
import re
import logging
import sys
import os
from news_crawler.items import NewsItem
from news_crawler.proxy_config import get_proxy_meta

# 添加项目根目录到系统路径，以便导入The_Economist目录下的模块
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "../../../")))
from The_Economist.economist_content_fetcher import EconomistContentFetcher


class TheEconomistSpider(scrapy.Spider):
    name = "the_economist_spider"
    allowed_domains = ["economist.com"]
    
    def __init__(self, keyword=None, count=10, use_proxy=True, fetch_full_content=False, *args, **kwargs):
        super(TheEconomistSpider, self).__init__(*args, **kwargs)
        self.keyword = keyword
        self.count = int(count)
        self.items_per_page = 10  # 每页10条新闻
        self.current_count = 0
        self.use_proxy = use_proxy
        self.fetch_full_content = str(fetch_full_content).lower() == "true"  # 转换为布尔值
        self.logger.setLevel(logging.INFO)
        self.logger.info(f"初始化The Economist爬虫，关键词: {keyword}, 数量: {count}, 使用代理: {use_proxy}, 获取完整内容: {self.fetch_full_content}")
        
        # 如果需要获取完整内容，初始化内容获取器
        if self.fetch_full_content:
            self.content_fetcher = EconomistContentFetcher(logger=self.logger)
            self.logger.info("初始化内容获取器")
    
    def start_requests(self):
        # 计算需要请求的页数
        self.total_pages = math.ceil(self.count / self.items_per_page)
        self.current_page = 1
        
        # 构建第一页URL
        url = f"https://www.economist.com/search?q={self.keyword}&page=1"
        self.logger.info(f"开始请求: {url}")
        
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7',
            'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
            'Referer': 'https://www.economist.com/',
            'Sec-Fetch-Dest': 'document',
            'Sec-Fetch-Mode': 'navigate',
            'Sec-Fetch-Site': 'same-origin',
            'Sec-Fetch-User': '?1',
            'Upgrade-Insecure-Requests': '1'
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
            url=url, 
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
            # 查找包含搜索结果的JSON数据
            script_content = response.xpath('//script[contains(text(), "searchResults")]/text()').get()
            if not script_content:
                self.logger.error("未找到包含searchResults的脚本内容")
                # 尝试查看页面源码，了解问题
                self.logger.error(f"页面源码片段: {response.text[:500]}...")
                return
                
            self.logger.info("找到包含searchResults的脚本内容")
            
            # 使用正则表达式提取JSON数据
            json_match = re.search(r'"searchResults"\s*:\s*(\[.*?\])', script_content, re.DOTALL)
            if not json_match:
                self.logger.error("正则表达式未能匹配到searchResults数据")
                self.logger.error(f"脚本内容片段: {script_content[:500]}...")
                return
                
            json_str = json_match.group(1)
            self.logger.info(f"提取到JSON数据片段: {json_str[:100]}...")
            
            # 尝试解析JSON
            try:
                news_items = json.loads(json_str)
                self.logger.info(f"成功解析JSON数据，获取到 {len(news_items)} 条新闻")
                
                # 解析新闻项并按日期排序
                parsed_items = []
                
                for news in news_items:
                    if self.current_count >= self.count:
                        break
                    
                    try:
                        # 创建新闻项
                        item = NewsItem()
                        item['platform'] = 'The_Economist'
                        item['type'] = 'main_post'
                        item['title'] = news.get('headline', '')
                        
                        # 处理摘要，去除日期部分
                        rubric = news.get('rubric', '')
                        if rubric:
                            # 尝试分离日期和摘要
                            parts = rubric.split('...')
                            if len(parts) > 1:
                                item['summary'] = parts[1].strip()
                                
                                # 处理日期
                                date_str = parts[0].strip()
                                try:
                                    # 格式通常为 "Jul 21, 2025"
                                    dt = datetime.datetime.strptime(date_str, '%b %d, %Y')
                                    item['post_time'] = dt.strftime('%Y-%m-%d')
                                except Exception as e:
                                    self.logger.error(f"时间转换错误: {str(e)}, 原始时间: {date_str}")
                                    item['post_time'] = ''
                            else:
                                item['summary'] = rubric
                                item['post_time'] = ''
                        else:
                            item['summary'] = ''
                            item['post_time'] = ''
                        
                        item['content'] = ''
                        item['likes_count'] = 0
                        item['comments_count'] = 0
                        item['reposts_count'] = 0
                        # 注意：修改了字段顺序，post_time已在上面设置，url放在post_time之后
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
                        
                        parsed_items.append(dict(item))
                        self.current_count += 1
                        self.logger.info(f"爬取到第 {self.current_count} 条新闻: {item['title']}")
                        
                    except Exception as e:
                        self.logger.error(f"处理新闻项时出错: {str(e)}")
                        continue
                
                # 按post_time从新到旧排序
                sorted_items = sorted(
                    parsed_items, 
                    key=lambda x: x['post_time'] if x['post_time'] else '0000-00-00', 
                    reverse=True
                )
                
                # 返回排序后的结果
                for item in sorted_items:
                    yield item
                    
            except json.JSONDecodeError as e:
                self.logger.error(f"JSON解析错误: {str(e)}")
                self.logger.error(f"JSON字符串: {json_str[:200]}...")
            
            # 如果还需要更多数据且有下一页，则请求下一页
            if self.current_count < self.count and self.current_page < self.total_pages:
                self.current_page += 1
                next_url = f"https://www.economist.com/search?q={self.keyword}&page={self.current_page}"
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
                        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7',
                        'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
                        'Referer': 'https://www.economist.com/search',
                    },
                    meta=next_meta,
                    errback=self.errback_httpbin
                )
                
        except Exception as e:
            self.logger.error(f"解析The Economist数据时出错: {str(e)}")
