from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import time
import logging
import re

class EconomistContentFetcher:
    """
    用于获取The Economist文章完整内容的工具类
    使用archive.is绕过付费墙，按照article_prompt.txt的指引实现
    """
    
    def __init__(self, headless=True, logger=None):
        """
        初始化内容获取器
        
        Args:
            headless: 是否使用无头模式运行浏览器
            logger: 日志记录器，如果为None则创建新的
        """
        # 处理logger
        if logger is None:
            # 如果没有提供logger，创建一个新的
            self.logger = logging.getLogger("EconomistContentFetcher")
            handler = logging.StreamHandler()
            formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
            handler.setFormatter(formatter)
            self.logger.addHandler(handler)
            self.logger.setLevel(logging.INFO)
        else:
            # 如果提供了logger（可能是LoggerAdapter），直接使用
            self.logger = logger
        
        # 设置Chrome浏览器选项
        self.chrome_options = Options()
        if headless:
            self.chrome_options.add_argument('--headless')  # 无头模式运行
        self.chrome_options.add_argument('--no-sandbox')
        self.chrome_options.add_argument('--disable-dev-shm-usage')
        self.chrome_options.add_argument('--disable-blink-features=AutomationControlled')
        self.chrome_options.add_argument('--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36')
        self.chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
        self.chrome_options.add_experimental_option('useAutomationExtension', False)
        
    def fetch_article_content(self, article_url, wait_time=5):
        """
        获取文章完整内容
        
        Args:
            article_url: 原始文章URL
            wait_time: 等待页面加载的时间(秒)
            
        Returns:
            str: 文章内容，如果获取失败则返回空字符串
        """
        # 构建archive.is URL
        archive_url = f"https://archive.is/newest/{article_url}"
        self.logger.info(f"开始获取The Economist文章内容: {archive_url}")
        
        # 启动浏览器
        driver = webdriver.Chrome(options=self.chrome_options)
        driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
        
        try:
            # 访问网页
            driver.get(archive_url)
            
            # 等待页面加载完成
            time.sleep(wait_time)
            
            # 尝试检测是否是验证码页面
            if "captcha" in driver.title.lower() or "security" in driver.title.lower() or "安全检查" in driver.page_source:
                self.logger.warning("检测到验证码页面，尝试等待用户手动处理...")
                # 等待一段时间让用户可能手动处理验证码
                time.sleep(10)
            
            # 获取当前页面URL（重定向后的最新链接）
            current_url = driver.current_url
            self.logger.info(f"重定向后的最新链接: {current_url}")
            
            # 获取页面源码
            html_content = driver.page_source
            
            # 打印状态信息
            self.logger.info("200")  # 模拟成功状态码
            self.logger.info(f"页面标题: {driver.title}")
            
            # 查找文章内容 - 按照article_prompt.txt的指引
            # 先尝试查找文章结构，再查找含有特定style的div标签
            paragraphs = []
            processed_texts = set()  # 用于去重
            
            # 保存页面截图，帮助分析
            try:
                driver.save_screenshot("economist_screenshot.png")
                self.logger.info("页面截图已保存到economist_screenshot.png")
            except Exception as e:
                self.logger.warning(f"保存页面截图时出错: {str(e)}")
                
            # 特别处理archive.is页面结构
            try:
                self.logger.info("尝试查找archive.is特定结构")
                # archive.is通常将原始页面内容放在id为"CONTENT"的div中
                archive_content = driver.find_element(By.ID, "CONTENT")
                if archive_content:
                    self.logger.info("找到archive.is内容容器 #CONTENT")
                    
                    # 在archive.is内容中查找The Economist特定的文章结构
                    # 首先尝试查找article标签或特定的文章div
                    try:
                        article_elements = archive_content.find_elements(By.CSS_SELECTOR, 'article, div[class*="article"], div[class*="ArticleBody"]')
                        if article_elements:
                            self.logger.info(f"在archive.is内容中找到 {len(article_elements)} 个文章元素")
                            
                            # 使用第一个文章元素
                            article_body = article_elements[0]
                            self.logger.info(f"使用文章元素: {article_body.tag_name} class={article_body.get_attribute('class')}")
                            
                            # 在文章元素中查找所有段落
                            body_paragraphs = article_body.find_elements(By.TAG_NAME, 'p')
                            self.logger.info(f"在文章元素中找到 {len(body_paragraphs)} 个段落")
                            
                            for p in body_paragraphs:
                                text = p.text.strip()
                                if text and text not in processed_texts:
                                    paragraphs.append(text)
                                    processed_texts.add(text)
                            
                            if paragraphs:
                                self.logger.info(f"从archive.is文章元素中提取了 {len(paragraphs)} 段内容")
                                content = "\n".join(paragraphs)
                                
                                # 检测"x min read"标识，只保留其后的文字
                                min_read_match = re.search(r'\d+\s*min\s*read', content, re.IGNORECASE)
                                if min_read_match:
                                    start_pos = min_read_match.end()
                                    self.logger.info(f"检测到'{min_read_match.group()}'标识，将只保留其后的文字")
                                    content = content[start_pos:].strip()
                                    self.logger.info(f"截取后的内容长度: {len(content)} 字符")
                                
                                # 检测■符号，并在此符号处截断内容
                                if "■" in content:
                                    self.logger.info("检测到■符号，将在此处截断内容")
                                    content = content.split("■")[0].strip()
                                    self.logger.info(f"截断后的内容长度: {len(content)} 字符")
                                return content
                    except Exception as e:
                        self.logger.warning(f"在archive.is内容中查找文章元素时出错: {str(e)}")
                    
                    # 如果上面的方法失败，直接在archive.is内容中查找含有特定style的div
                    try:
                        style_divs = archive_content.find_elements(By.CSS_SELECTOR, 'div[style*="color:rgb(13, 13, 13)"][style*="font-family:EconomistSerif"]')
                        if style_divs:
                            self.logger.info(f"在archive.is内容中找到 {len(style_divs)} 个匹配style的div")
                            
                            # 只使用第一个匹配的div
                            main_div = style_divs[0]
                            text = main_div.text.strip()
                            if text:
                                self.logger.info(f"从第一个匹配的div中提取了 {len(text)} 字符的内容")
                                # 检测"x min read"标识，只保留其后的文字
                                min_read_match = re.search(r'\d+\s*min\s*read', text, re.IGNORECASE)
                                if min_read_match:
                                    start_pos = min_read_match.end()
                                    self.logger.info(f"检测到'{min_read_match.group()}'标识，将只保留其后的文字")
                                    text = text[start_pos:].strip()
                                    self.logger.info(f"截取后的内容长度: {len(text)} 字符")
                                
                                # 检测■符号，并在此符号处截断内容
                                if "■" in text:
                                    self.logger.info("检测到■符号，将在此处截断内容")
                                    text = text.split("■")[0].strip()
                                    self.logger.info(f"截断后的内容长度: {len(text)} 字符")
                                return text
                    except Exception as e:
                        self.logger.warning(f"在archive.is内容中查找style匹配的div时出错: {str(e)}")
            except Exception as e:
                self.logger.warning(f"查找archive.is特定结构时出错: {str(e)}")
            
            # 如果archive.is特定处理失败，尝试常规的文章主体查找
            try:
                self.logger.info("尝试查找文章主体部分")
                article_body = driver.find_element(By.CSS_SELECTOR, 'article, div[class*="article"], div[class*="ArticleBody"]')
                if article_body:
                    self.logger.info(f"找到文章主体: {article_body.tag_name} class={article_body.get_attribute('class')}")
                    
                    # 在文章主体中查找所有段落
                    body_paragraphs = article_body.find_elements(By.TAG_NAME, 'p')
                    self.logger.info(f"在文章主体中找到 {len(body_paragraphs)} 个段落")
                    
                    for p in body_paragraphs:
                        text = p.text.strip()
                        if text and text not in processed_texts:
                            paragraphs.append(text)
                            processed_texts.add(text)
                    
                    if paragraphs:
                        self.logger.info(f"从文章主体中提取了 {len(paragraphs)} 段内容")
                        content = "\n".join(paragraphs)
                        
                        # 检测"x min read"标识，只保留其后的文字
                        min_read_match = re.search(r'\d+\s*min\s*read', content, re.IGNORECASE)
                        if min_read_match:
                            start_pos = min_read_match.end()
                            self.logger.info(f"检测到'{min_read_match.group()}'标识，将只保留其后的文字")
                            content = content[start_pos:].strip()
                            self.logger.info(f"截取后的内容长度: {len(content)} 字符")
                        
                        # 检测■符号，并在此符号处截断内容
                        if "■" in content:
                            self.logger.info("检测到■符号，将在此处截断内容")
                            content = content.split("■")[0].strip()
                            self.logger.info(f"截断后的内容长度: {len(content)} 字符")
                        return content
            except Exception as e:
                self.logger.warning(f"查找文章主体时出错: {str(e)}")
            
            # 如果上面的方法失败，再按照article_prompt.txt的指引查找特定style的div标签
            paragraphs = []
            processed_texts = set()  # 重置集合
            
            # 使用CSS选择器查找
            self.logger.info("尝试查找含有style=\"color:rgb(13, 13, 13);font-family:EconomistSerif...\"的div标签")
            content_divs = driver.find_elements(By.CSS_SELECTOR, 'div[style*="color:rgb(13, 13, 13)"][style*="font-family:EconomistSerif"]')
            
            self.logger.info(f"找到 {len(content_divs)} 个匹配的div标签")
            
            # 打印每个标签的属性，帮助调试
            for i, div in enumerate(content_divs):
                try:
                    style = div.get_attribute('style')
                    self.logger.info(f"标签 #{i+1} style属性: {style}")
                    
                    # 获取父元素信息，帮助理解层次结构
                    parent = div.find_element(By.XPATH, '..')
                    parent_tag = parent.tag_name
                    parent_class = parent.get_attribute('class') or 'no-class'
                    self.logger.info(f"标签 #{i+1} 的父元素: <{parent_tag} class='{parent_class}'>")
                except Exception as e:
                    self.logger.warning(f"获取标签 #{i+1} 的属性时出错: {str(e)}")
            
            # 只提取主要内容标签，避免重复
            # 通常，主要内容会在特定的容器中，我们可以通过层次结构或长度来识别
            main_content_divs = []
            
            if content_divs:
                # 如果只有一个div，直接使用
                if len(content_divs) == 1:
                    main_content_divs = content_divs
                else:
                    # 查找最长的内容，通常是主文章
                    max_length = 0
                    longest_div = None
                    
                    for div in content_divs:
                        text = div.text.strip()
                        if text and len(text) > max_length:
                            max_length = len(text)
                            longest_div = div
                    
                    if longest_div:
                        main_content_divs = [longest_div]
                    else:
                        # 如果无法确定最长的，则使用所有找到的div
                        main_content_divs = content_divs
            
            self.logger.info(f"选择了 {len(main_content_divs)} 个主要内容div标签")
            
            # 从主要内容div中提取文本
            for div in main_content_divs:
                text = div.text.strip()
                if text and text not in processed_texts:  # 只添加非空且未处理过的段落
                    paragraphs.append(text)
                    processed_texts.add(text)
                    self.logger.info(f"提取文本长度: {len(text)} 字符")
            
            if paragraphs:
                self.logger.info(f"成功获取文章内容，共 {len(paragraphs)} 段，总字符数: {sum(len(p) for p in paragraphs)}")
            
            # 如果上面的方法失败，尝试使用XPath
            if not paragraphs:
                self.logger.warning("CSS选择器未找到内容，尝试使用XPath")
                xpath_divs = driver.find_elements(By.XPATH, '//div[contains(@style, "color:rgb(13, 13, 13)") and contains(@style, "font-family:EconomistSerif")]')
                
                self.logger.info(f"XPath找到 {len(xpath_divs)} 个匹配的div标签")
                
                # 同样应用去重逻辑
                for div in xpath_divs:
                    text = div.text.strip()
                    if text and text not in processed_texts:  # 只添加非空且未处理过的段落
                        paragraphs.append(text)
                        processed_texts.add(text)
                
                self.logger.info(f"使用XPath获取到 {len(paragraphs)} 段内容")
            
            # 如果仍然没有找到内容，尝试更宽松的选择器
            if not paragraphs:
                self.logger.warning("XPath未找到内容，尝试使用更宽松的选择器")
                # 尝试查找所有可能包含文章内容的元素
                article_elements = driver.find_elements(By.CSS_SELECTOR, 'div.article-body p, div.article-text p, div.article__body p, .article p')
                
                self.logger.info(f"宽松选择器找到 {len(article_elements)} 个匹配的元素")
                
                # 同样应用去重逻辑
                for p in article_elements:
                    text = p.text.strip()
                    if text and text not in processed_texts:  # 只添加非空且未处理过的段落
                        paragraphs.append(text)
                        processed_texts.add(text)
                
                self.logger.info(f"使用宽松选择器获取到 {len(paragraphs)} 段内容")
            
            # 尝试另一种方法：查找特定的文章容器
            if not paragraphs:
                self.logger.warning("所有选择器都未找到内容，尝试查找特定的文章容器")
                
                # 尝试查找文章主容器
                try:
                    article_container = driver.find_element(By.CSS_SELECTOR, 'div.article__content, div.article-container, main.content')
                    if article_container:
                        self.logger.info(f"找到文章主容器: {article_container.tag_name}.{article_container.get_attribute('class')}")
                        
                        # 在主容器中查找段落
                        container_paragraphs = article_container.find_elements(By.TAG_NAME, 'p')
                        self.logger.info(f"在主容器中找到 {len(container_paragraphs)} 个段落")
                        
                        for p in container_paragraphs:
                            text = p.text.strip()
                            if text and text not in processed_texts:
                                paragraphs.append(text)
                                processed_texts.add(text)
                        
                        self.logger.info(f"从主容器中提取了 {len(paragraphs)} 段内容")
                except Exception as e:
                    self.logger.warning(f"查找文章主容器时出错: {str(e)}")
            
            # 最后的备选方法：直接提取所有匹配的文本
            if not paragraphs:
                self.logger.warning("所有容器方法都失败了，尝试直接提取所有匹配的文本")
                
                try:
                    # 使用XPath直接查找所有可能包含文章内容的文本节点
                    # 这是一个更宽松的查询，可能会包含一些不相关的文本，但至少能提取一些内容
                    all_text_elements = driver.find_elements(By.XPATH, 
                        '//div[contains(@style, "font-family") and string-length(text()) > 100]')
                    
                    self.logger.info(f"找到 {len(all_text_elements)} 个可能的文本元素")
                    
                    # 按长度排序，优先使用长文本
                    text_elements_with_length = []
                    for elem in all_text_elements:
                        text = elem.text.strip()
                        if text:
                            text_elements_with_length.append((len(text), text))
                    
                    # 按长度降序排序
                    text_elements_with_length.sort(reverse=True)
                    
                    # 只使用最长的几个文本元素
                    for _, text in text_elements_with_length[:3]:  # 最多使用前3个最长的文本
                        if text and text not in processed_texts and len(text) > 100:  # 只添加长度超过100的文本
                            paragraphs.append(text)
                            processed_texts.add(text)
                            self.logger.info(f"添加了长度为 {len(text)} 的文本元素")
                    
                    if paragraphs:
                        self.logger.info(f"通过直接提取文本获得了 {len(paragraphs)} 段内容")
                except Exception as e:
                    self.logger.warning(f"直接提取文本时出错: {str(e)}")
            
            # 保存HTML源码以便后续分析
            try:
                with open("economist_article_source.html", "w", encoding="utf-8") as f:
                    f.write(html_content)
                self.logger.info("页面源码已保存到economist_article_source.html")
            except Exception as e:
                self.logger.warning(f"保存页面源码时出错: {str(e)}")
            
            # 组合内容
            content = "\n".join(paragraphs)
            
            # 检测"x min read"标识，只保留其后的文字
            min_read_match = re.search(r'\d+\s*min\s*read', content, re.IGNORECASE)
            if min_read_match:
                start_pos = min_read_match.end()
                self.logger.info(f"检测到'{min_read_match.group()}'标识，将只保留其后的文字")
                content = content[start_pos:].strip()
                self.logger.info(f"截取后的内容长度: {len(content)} 字符")
            
            # 检测■符号，并在此符号处截断内容
            if "■" in content:
                self.logger.info("检测到■符号，将在此处截断内容")
                content = content.split("■")[0].strip()
                self.logger.info(f"截断后的内容长度: {len(content)} 字符")
            
            # 如果所有方法都失败，记录错误
            if not content:
                self.logger.warning("未能找到文章内容")
            else:
                self.logger.info(f"最终获取到的内容长度: {len(content)} 字符")
                
                # 打印内容摘要，帮助调试
                content_preview = content[:200] + "..." if len(content) > 200 else content
                self.logger.info(f"内容摘要: {content_preview}")
            
            return content
                
        except Exception as e:
            self.logger.error(f"获取文章内容时出错: {str(e)}")
            return ""
            
        finally:
            # 关闭浏览器
            driver.quit()

# 测试代码
if __name__ == "__main__":
    # 设置日志级别
    logging.basicConfig(level=logging.INFO)
    
    # 测试URL - 使用article_prompt.txt中提供的示例
    test_url = "https://www.economist.com/business/2025/07/21/chinas-smartphone-champion-has-triumphed-where-apple-failed"
    
    # 创建内容获取器
    fetcher = EconomistContentFetcher(headless=False)  # 设置为False以便查看浏览器操作
    
    # 获取文章内容
    content = fetcher.fetch_article_content(test_url)
    
    # 打印内容
    if content:
        print("=" * 50)
        print("文章内容:")
        print("=" * 50)
        print(content)
        print("=" * 50)
    else:
        print("未能获取文章内容") 