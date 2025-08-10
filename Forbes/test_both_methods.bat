@echo off
echo 测试Forbes文章内容获取功能 - 两种方法

echo.
echo 测试方法一：含有style="font-family:Georgia, Cambria"的div标签
echo URL: https://www.forbes.com/sites/zakdoffman/2025/07/18/ios-26-apples-iphone-upgrade-may-be-bad-news-for-google/
python test_method1.py

echo.
echo 测试方法二：article-body-container中的段落
echo URL: https://www.forbes.com/sites/forbes-personal-shopper/2025/07/11/best-prime-day-apple-deals/
python test_method2.py

echo.
echo 测试完成，按任意键退出...
pause > nul 