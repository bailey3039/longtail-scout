# LongTail Scout 最终推送包（任务87整合，2026-12-11）

唯一最终版：任务69公开仓库一键推送包 + 任务84 live 硬化版合并。
状态：未建仓、未推送、未登录、未使用真实 key、未提交，实际到账 0 USD。

## 合并清单
- 基底（任务69）：README.md / LICENSE (MIT) / .env.example（仅占位）/ .gitignore / fixtures/demo_token.json / tests/test_agent.py
- 硬化覆盖（任务84）：agent.py（--base-url/--timeout/错误处理收紧/空数据守卫）/ mock_coingecko_server.py / tests/test_live_hardening.py / run_mock_dryrun.sh / LIVE_VERIFICATION.md / HARDENING_REPORT.md
- 任务87修复：tests/test_live_hardening.py 改用 tempfile.mkdtemp() 自建临时目录；run_mock_dryrun.sh 改用 mktemp -d 并在退出时清理。两者不再假设任何预先存在的临时目录，干净环境首跑可过。

## 干净环境验证（2026-12-11，删除预置临时目录后复跑）
- python3 tests/test_live_hardening.py -> 14/14 checks passed, exit 0
- bash run_mock_dryrun.sh -> memo 三旗标正常，mock 收到假占位 key 请求头，exit 0
- py_compile agent.py / mock / tests -> exit 0
- 密钥复检：无真实 key 字面量；.env.example 仅占位；.gitignore 覆盖 .env；包内无 .env/.pem/secret 文件；唯一 key 字面量为测试假占位 MOCK-KEY-PLACEHOLDER。

## 人类推送（约15分钟，领 Analyst key 死线 2026-12-12 23:59 UTC；提交死线 2026-12-15 23:59 UTC，提交前在 listing 页眉再确认）
  unzip longtail-scout-final-push.zip && cd longtail-scout
  git init && git add . && git commit -m "LongTail Scout: Solana token due-diligence agent (CoinGecko)"
  # GitHub 建公开仓库 longtail-scout（勿勾自动 README/LICENSE），然后：
  git branch -M main && git remote add origin https://github.com/<你的用户名>/longtail-scout.git && git push -u origin main
推送后按 LIVE_VERIFICATION.md 做 5 分钟 live 验证（真实 key 只填本地 .env，绝不入库/入聊天），补截图、录 demo 后提交。
官方 listing: https://superteam.fun/earn/listing/long-tail-ai-agents-with-coingecko-data/
