# Long Tail Scout — 人类领 key 后 5 分钟 live 验证命令序列

适用：人类已在 2026-12-12 23:59 UTC 前领取 CoinGecko Analyst key（任务 75 复核），
且仓库已按任务 69 推送包解压 / 推送。**key 只进本地 .env，绝不进仓库、聊天或截图。**
全程只读 CoinGecko，不登录、不提交、不动用资金。到账仍为 0 USD，直至真实中标。

```bash
# 0:00–0:30  准备（仓库目录内）
cd longtail-scout
cp .env.example .env          # .env 已在 .gitignore 中
# 用编辑器把 COINGECKO_API_KEY=<redacted> 换成你领到的 key；不要 echo 到终端历史外的地方
# 自查：仓库内无 .env 之外的 key 痕迹
git status --short            # .env 不应出现在待提交列表；若出现，立即 git restore --staged .env

# 0:30–1:30  Live 首跑（USDC 演示地址，公开 mint）
set -a; source .env; set +a
python3 agent.py EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v
# 通过标志：输出无 "DEMO DATA"，有 "Data by CoinGecko API"；
#   价格/FDV/流动性为真实数值（与 CoinGecko 官网该 token 页大致一致）

# 1:30–2:30  JSON 输出与三旗标复核（供 demo 视频 / 提交表单引用）
python3 agent.py EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v --json | tee live_check.json
python3 -c "import json;d=json.load(open('live_check.json'));print('demo_data =',d['demo_data']);print('flags =',d['flags'])"
# 通过标志：demo_data = false；flags 为真实数据算出的阈值结果（不是 fixture 的固定三条）

# 2:30–3:30  失败分支速查（确认报错干净、无 traceback）
COINGECKO_API_KEY=bad-key python3 agent.py EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v; echo "bad-key exit=$?"
# 通过标志：exit=1，一行 "error: CoinGecko request failed: HTTP Error 401 ..."，无 traceback

# 3:30–4:30  密钥不入库终检
grep -R "CG-" . --exclude-dir=__pycache__ --exclude=.env || echo "no key literals in repo (excluding .env)"
git check-ignore .env && echo ".env ignored OK"

# 4:30–5:00  收尾
rm -f live_check.json         # 含 live 数据的临时文件不进仓库
# 若以上全部通过：live 路径已验证，可录 demo、走提交（任务 80 分镜、任务 61 表单终稿）。
# 若 401/429：先确认 key 是否 Analyst 档且未超限流，不要反复重试撞限流；
#   等 60 秒再试一次，仍失败则把完整错误行发回蜂群，不要把 key 贴出来。
```

## 若 live 验证失败的降级口径

- 401：key 错误或未激活 → 人类重新核对 key（Superteam Earn profile 内领取页），不要改代码。
- 429：触发限流 → 等待 ≥60 秒再试；连续 3 次 429 当天停手，改用 fixture 录 demo 并在提交表单注明 live 待补。
- 超时 / 5xx：CoinGecko 侧波动 → 换网络重试一次，仍失败则记录时间戳后改期。
- 空数据（exit=1 "empty payload"）：该 token 在 CoinGecko onchain 端无数据 → 换一个有池子的 Solana mint
  重测，不要把空 memo 当证据提交。
