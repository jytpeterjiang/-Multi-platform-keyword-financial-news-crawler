# Multi-platform Keyword Financial News Crawler

## Project Overview

This project is a news crawler system based on the Python Scrapy framework that can crawl news content from multiple well-known financial media platforms and save the results as JSON format files. The project supports keyword search, multi-platform crawling, and fetching complete article content.

## Supported News Platforms

1. Forbes
2. CNBC (Consumer News and Business Channel)
3. Financial Times
4. The Economist
5. Bloomberg

## Data Format

```json
[
  {
    "platform": "Platform Name",
    "type": "main_post",
    "title": "Article Title",
    "summary": "Article Summary",
    "content": "Full Article Content (optional)",
    "likes_count": 0,
    "comments_count": 0,
    "reposts_count": 0,
    "post_time": "Publish Time",
    "url": "Article Link",
    "created_at": "Data Creation Time"
  }
]
```

## Technical Features

- Efficient crawling using the Scrapy framework
- Bypassing paywalls to get full news content using https://archive.is web archives
- Automatic retry mechanism to handle network instability
- Detailed logging for debugging and monitoring
- JSON format output for easy subsequent data processing

## Environment Requirements

### Required Environment

- Python 3.6 or higher
- Chrome browser
- ChromeDriver (must match the Chrome browser version)
- Stable internet connection (requires proxy/vpn)

### Optional Environment

- Proxy server (recommended to avoid IP blocking)

## Installation Guide

### 1. Clone the Project

```bash
git clone <repository-url>
cd news_crawler
```

### 2. Install Dependencies

```bash
pip install -r requirements.txt
```

### 3. Install ChromeDriver

Make sure Chrome browser is installed on your system and download ChromeDriver that matches your Chrome version.

ChromeDriver download address: https://chromedriver.chromium.org/

Add ChromeDriver to your system PATH environment variable or place it in the project directory.

## Usage

### 1. Start the Crawler

Run from the project root directory news_crawler:

```bash
python main.py
```

### 2. Operation Process

After the program runs, it will operate in the following steps:

1. **Platform Connection Detection**: Automatically detect the connectivity of each news platform
2. **Retry Mechanism**: For platforms that fail to connect, you can choose to retry
3. **Keyword Input**: Enter the keywords to search for (separate multiple keywords with spaces)
4. **Platform Selection**: Select the platforms to crawl from the connected platforms
5. **Quantity Setting**: Set the number of news articles to crawl for each keyword
6. **Proxy Setting**: Choose whether to use a proxy server
7. **Content Extraction**: Choose whether to get the full content of the articles
8. **Start Crawling**: The program starts crawling and saving data

### 3. Output Files

The crawled data will be saved in the `data` directory, stored by keyword classification:

```
data/
├── keyword1/
│   ├── Forbes_keyword1_count_time.json
│   ├── CNBC_keyword1_count_time.json
│   └── ...
├── keyword2/
│   ├── Forbes_keyword2_count_time.json
│   ├── CNBC_keyword2_count_time.json
│   └── ...
└── ...
```

## Configuration Instructions

### Scrapy Configuration (news_crawler/settings.py)

Main configuration items include:

- USER_AGENT: User agent settings
- DOWNLOAD_DELAY: Download delay
- CONCURRENT_REQUESTS: Number of concurrent requests
- AUTOTHROTTLE_ENABLED: Auto-throttling switch
- RETRY_ENABLED: Retry mechanism switch

### Proxy Configuration (news_crawler/proxy_config.py)

To use a proxy, you need to configure the proxy server information in proxy_config.py.

## Troubleshooting

### Common Issues

1. **Crawler returns empty results or no platform data**
   - Solution: Check if the keywords are correct, if the platform is accessible, and if archive.is has indexed the webpage (the full content of the latest news from certain platforms may not be indexed and needs to be manually uploaded for indexing)

2. **Taking too long or no response**
   - Solution: Try reducing the crawling quantity and platforms, modify scrapy configuration

3. **Selenium-related errors**
   - Solution: Check if the ChromeDriver version matches the Chrome browser

4. **JSON parsing errors**
   - Solution: Check if the returned data format is correct

5. **Platform connection failure**
   - Solution: Use the retry mechanism or check network connection, enable or disable proxy

6. **Data not saved to data directory**
   - Solution: Check directory permissions to ensure the program has write permissions

7. **Proxy connection error**
   - Solution: Check if the proxy configuration is correct

### Debugging Tips

1. Add `--loglevel=DEBUG` parameter when running to get detailed logs
2. Check network connection and firewall settings
3. Confirm ChromeDriver version matches Chrome browser
4. View specific platform test scripts for individual testing
5. Prompts for each platform have been written to assist AI in completing the code, which can be referenced

## Development Guide

### Project Structure

```
news_crawler/
├── Bloomberg/                             # Bloomberg platform related files
│   ├── article_example.html               # Article example HTML
│   ├── article_prompt.txt                 # Article extraction prompt
│   ├── bloomberg_content_fetcher.py       # Bloomberg content extractor
│   ├── prompt.txt                         # Prompt file
│   ├── request_headers.txt                # Request headers information
│   ├── response_example.json              # Response example
│   ├── response_headers.txt               # Response headers information
│   ├── test_bloomberg_content_only.py     # Content extraction test script
│   └── test_content.bat                   # Content test batch script
├── CNBC/                                  # CNBC platform related files
│   ├── article_example.html               # Article example HTML
│   ├── article_prompt.txt                 # Article extraction prompt
│   ├── cnbc_content_fetcher.py            # CNBC content extractor
│   ├── prompt.txt                         # Prompt file
│   ├── request_headers.txt                # Request headers information
│   ├── response_example.json              # Response example
│   ├── response_headers.txt               # Response headers information
│   ├── run_test.bat                       # Run test batch script
│   ├── test_cnbc_content.py               # Content extraction test script
│   └── test_cnbc_content.txt              # Content extraction test result
├── Financial_Times/                       # Financial Times platform related files
│   ├── article_prompt.txt                 # Article extraction prompt
│   ├── ft_content_fetcher.py              # Financial Times content extractor
│   ├── prompt.txt                         # Prompt file
│   ├── request.py                         # Request script
│   ├── request_headers.txt                # Request headers information
│   ├── response_example.html              # Response example
│   ├── response_headers.txt               # Response headers information
│   ├── run_test.bat                       # Run test batch script
│   ├── test_ft_content.py                 # Content extraction test script
│   └── test_ft_content.txt                # Content extraction test result
├── Forbes/                                # Forbes platform related files
│   ├── article_prompt.txt                 # Article extraction prompt
│   ├── forbes_content_fetcher.py          # Forbes content extractor
│   ├── prompt.txt                         # Prompt file
│   ├── request_headers.txt                # Request headers information
│   ├── response_example.json              # Response example
│   ├── response_headers.txt               # Response headers information
│   ├── test_both_methods.bat              # Both methods test batch script
│   ├── test_method1.py                    # Method 1 test script
│   ├── test_method1_content.txt           # Method 1 test result
│   ├── test_method2.py                    # Method 2 test script
│   └── test_method2_content.txt           # Method 2 test result
├── The_Economist/                         # The Economist platform related files
│   ├── article_prompt.txt                 # Article extraction prompt
│   ├── economist_content_fetcher.py       # The Economist content extractor
│   ├── prompt.txt                         # Prompt file
│   ├── request_headers.txt                # Request headers information
│   ├── response_example.html              # Response example
│   ├── response_headers.txt               # Response headers information
│   ├── run_test.bat                       # Run test batch script
│   ├── test_economist_content.py          # Content extraction test script
│   └── test_economist_content.txt         # Content extraction test result
├── news_crawler/                          # Scrapy project main directory
│   ├── __init__.py                        # Python package initialization file
│   ├── items.py                           # Data model definition
│   ├── middlewares.py                     # Middleware definition
│   ├── pipelines.py                       # Data processing pipeline
│   ├── proxy_config.py                    # Proxy configuration
│   ├── settings.py                        # Scrapy configuration
│   └── spiders/                           # Crawler module
│       ├── __init__.py                    # Python package initialization file
│       ├── bloomberg_spider.py            # Bloomberg crawler
│       ├── cnbc_spider.py                 # CNBC crawler
│       ├── financial_times_spider.py      # Financial Times crawler
│       ├── forbes_spider.py               # Forbes crawler
│       └── the_economist_spider.py        # The Economist crawler
├── main.py                                # Main program entry
├── scrapy.cfg                             # Scrapy configuration file
├── requirements.txt                       # Project dependencies
├── test_all_spiders.bat                   # Test all crawlers batch script
├── test_bloomberg.bat                     # Test Bloomberg crawler batch script
├── test_cnbc.bat                          # Test CNBC crawler batch script
├── test_economist.bat                     # Test The Economist crawler batch script
├── test_forbes.bat                        # Test Forbes crawler batch script
├── test_ft.bat                            # Test Financial Times crawler batch script
└── test_spider.py                         # Crawler test script
```

### Adding New Platforms

1. Create a new crawler file in the news_crawler/spiders/ directory
2. Inherit the scrapy.Spider class and implement the corresponding methods
3. Import and register the new crawler in main.py
4. If content extraction functionality is needed, create the corresponding content_fetcher.py file

### Extending Functionality

1. **Add new data fields**: Modify items.py and the corresponding crawler files
2. **Support new output formats**: Modify pipelines.py to add new output formats
3. **Enhance proxy functionality**: Modify proxy_config.py and related middleware

## Performance Optimization Recommendations

1. Set DOWNLOAD_DELAY appropriately to avoid putting too much pressure on target websites
2. Adjust CONCURRENT_REQUESTS parameter according to network conditions
3. Use proxy servers to distribute requests and reduce the risk of single IP blocking
4. Regularly update ChromeDriver to ensure compatibility
5. For large data crawling, consider batching

## Notes

1. Please comply with the robots.txt protocol and terms of use of each website
2. Reasonably control crawling frequency to avoid putting too much pressure on target websites
3. It is recommended to use proxy servers for crawling to avoid IP blocking
4. Crawled data is for learning and research purposes only, please comply with relevant laws and regulations
5. Regularly check and update ChromeDriver version to ensure compatibility with Chrome browser

## License

This project is for learning and research purposes only. Please use it while complying with relevant laws and regulations.

## Contribution

Issues and Pull Requests are welcome to improve this project.

## Contact

If you have any questions, please submit an Issue or contact the project maintainer by email.