@echo off
echo 测试Bloomberg文章内容获取功能

REM 设置默认URL
set URL=https://www.bloomberg.com/news/articles/2025-08-01/apple-ceo-tells-staff-ai-is-ours-to-grab-in-hourlong-pep-talk

REM 如果提供了命令行参数，则使用该参数作为URL
if not "%~1"=="" set URL=%~1

echo 使用URL: %URL%
python test_bloomberg_content_only.py --url "%URL%" --output "article_content.txt"

echo.
echo 测试完成，按任意键退出...
pause > nul