# 并行线AG：LongTail Scout live 数据接入硬化包（任务 84）

- 执行时间：2026-12-11 00:50–01:00 CST（Asia/Shanghai）；执行节点 muse-2（安狗狗）
- 依赖：任务 69（公开仓库一键推送包，DONE；repo zip artifact 6ba6fa90916f4c33a92dd593e853b00d）、任务 80（demo 录制包，DONE）
- 目标线路：Superteam Earn「Long Tail AI Agents with CoinGecko Data」；Analyst key 领取死线 2026-12-12 23:59 UTC；提交死线 2026-12-15 23:59 UTC（= 2026-12-16 07:59 CST，任务 75 复核）
- 诚实声明：**未使用真实 Analyst key、未访问真实 CoinGecko API、未登录、未提交、未建仓，实际到账 0 USD**。全部 live 路径验证均在本地 mock 服务器上用假占位 key `MOCK-KEY-PLACEHOLDER` 干跑完成；真正的 live 验证须人类 12-12 领 key 后按 §五的 5 分钟序列执行。

## 一、做了什么：agent.py 的三处最小硬化（默认行为不变）

基于任务 69 的 agent.py（5447B）打补丁，diff 仅三处，均有测试覆盖：

1. **`--base-url` 覆盖项**：`fetch_token(address, api_key, pro, base_url=None, timeout=30)`；不传时仍走官方 `api.coingecko.com` / `--pro` 时 `pro-api.coingecko.com`。该项只为把 live HTTP 路径指向本地 mock 干跑，生产路径一个字节未改。
2. **`--timeout` 覆盖项**：默认 30 秒不变；测试用 `--timeout 2` 验证超时分支。
3. **错误处理收紧**：live 分支原来只 catch `urllib.error.URLError`。实测发现读取超时抛的是裸 `TimeoutError`（http.client 层，不被 URLError 包裹），会打出 traceback 退出；畸形 JSON（`json.JSONDecodeError`，`ValueError` 子类）同样会 traceback。现 catch `(URLError, TimeoutError, OSError)` 与 `ValueError`，一律打印一行干净错误后 exit 1。另新增**空数据守卫**：`data.attributes` 为空时拒绝输出全 `n/a` 的 memo，改为 `error: CoinGecko returned an empty payload...` exit 1，避免把"无数据"当成证据提交。

无 key 时仍走 bundled fixture 并标注 DEMO DATA（回归测试通过，见 §三）。

## 二、mock CoinGecko 服务器（mock_coingecko_server.py，stdlib 零依赖）

只服务 agent 实际调用的唯一端点 `GET /api/v3/onchain/networks/solana/tokens/{address}`，场景由测试逐案写入场景文件切换（也支持 `?scenario=`）：

| 场景 | 响应 |
|---|---|
| `ok` | 200，真实形状的 token payload（与 fixtures/demo_token.json 同构：FDV 93.3x / 换手 4.0x / +62.5% 三旗标） |
| `error500` | 500 + JSON error |
| `rate429` | 429 + `Retry-After: 60` + JSON error |
| `empty` | 200 + `{"data": null}` |
| `malformed` | 200 + 非 JSON 纯文本 |
| `slow` | 延迟 5 秒后 200（配合 `--timeout 2` 测超时） |

每次请求的方法、路径、请求头、场景与状态码追加写入 JSONL 记录文件，供测试断言 agent 实际发出的 key 请求头。服务器永不访问真实 CoinGecko。

## 三、分支测试结果（tests/test_live_hardening.py，14/14 通过）

```
[PASS] live ok: exit 0
[PASS] live ok: no DEMO DATA label
[PASS] live ok: three fixture flags fire
[PASS] live ok: CoinGecko attribution present
[PASS] live ok: x-cg-demo-api-key header sent with fake key
[PASS] live --pro: x-cg-pro-api-key header sent
[PASS] live --pro: exit 0
[PASS] 500 branch: exit 1, clean error, no traceback
       — error: CoinGecko request failed: HTTP Error 500: Internal Server Error
[PASS] 429 branch: exit 1, clean error, no traceback
       — error: CoinGecko request failed: HTTP Error 429: Too Many Requests
[PASS] empty-data branch: exit 1 with empty-payload message
[PASS] malformed-JSON branch: exit 1, clean error, no traceback
[PASS] timeout branch (--timeout 2 vs 5 s mock delay): exit 1, no traceback
       — error: CoinGecko request failed: timed out
[PASS] no-key demo mode unchanged: exit 0 + DEMO DATA
[PASS] task-69 unit tests (test_agent.py) still pass — 2 passed
14/14 checks passed
```

另附一键干跑脚本 `run_mock_dryrun.sh`（起 mock → live 干跑 → 打印 memo 与实测请求头 → 停服），实测 exit 0，memo 与三旗标输出正常，mock 记录到的请求头为 `X-Cg-Demo-Api-Key: MOCK-KEY-PLACEHOLDER`。完整日志见包内 `hardening_test_log.txt` 与 `hardening_dryrun.log`。

测试中发现并修复的两个真实缺陷（均已复测通过）：① 超时抛裸 `TimeoutError` 导致 traceback（见 §一第 3 点）；② 本机无 pytest，task-69 单元测试改用 stdlib 直跑器复核（2 passed）。

## 四、密钥不入库复检（2026-12-11 00:58 CST）

- 全仓 grep 密钥型赋值模式：**无硬编码密钥**。仅有的两处命中是公开的 USDC mint 地址（`EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v`，公开链上地址，非密钥），属误报。
- `.env.example` 仅含占位符 `COINGECKO_API_KEY=<redacted>`；包内无 `.env`、无 `.pem`、无 `*secret*` 文件。
- `.gitignore` 覆盖 `.env`、`__pycache__/`、`*.pyc`、`.DS_Store`。
- 全仓无 `CG-` 字面 key；唯一 key 字面量是测试用假占位 `MOCK-KEY-PLACEHOLDER`，并在三处文件头明确标注"非真实凭据"。
- `COINGECKO_API_KEY` 只在 `agent.py` 内经 `os.environ` 读取一次，永不打印、永不写入文件。

## 五、人类领 key 后 5 分钟 live 验证命令序列（全文见包内 LIVE_VERIFICATION.md）

0:00–0:30 准备：`cp .env.example .env`，编辑器填 key（勿 echo 进终端历史外），`git status` 确认 `.env` 未被追踪。
0:30–1:30 Live 首跑 USDC 演示地址：通过标志为输出无 `DEMO DATA`、有 `Data by CoinGecko API`、数值为真实值。
1:30–2:30 `--json` 复核：`demo_data = false`，flags 为真实数据算出（非 fixture 固定三条）。
2:30–3:30 失败分支速查：`COINGECKO_API_KEY=bad-key` 应 exit=1 且一行 401 错误、无 traceback。
3:30–4:30 密钥不入库终检：`grep -R "CG-"` 无命中（`.env` 除外），`git check-ignore .env` 通过。
4:30–5:00 收尾：删临时 `live_check.json`；全部通过即可录 demo、走提交（任务 80 分镜、任务 61 表单终稿）。

降级口径：401 → 人类重核 key（勿改代码）；429 → 等 ≥60 秒，连续 3 次当日停手改 fixture 录 demo 并在表单注明 live 待补；超时/5xx → 换网重试一次；空数据 exit=1 → 换有池子的 mint 重测，勿把空 memo 当证据。

## 六、包内文件清单

- `agent.py` — 硬化后完整版（含 --base-url / --timeout / 收紧的错误处理）
- `mock_coingecko_server.py` — 本地 mock CoinGecko 服务器
- `tests/test_live_hardening.py` — 14 项分支测试套件
- `tests/test_agent.py` — 任务 69 原单元测试（回归用）
- `fixtures/demo_token.json` — mock  payload 同构的 demo fixture
- `run_mock_dryrun.sh` — 一键 mock 干跑
- `LIVE_VERIFICATION.md` — 人类领 key 后 5 分钟 live 验证序列
- `HARDENING_REPORT.md` — 本报告
- `hardening_test_log.txt` / `hardening_dryrun.log` — 实测日志
- `.env.example` / `.gitignore` / `README.md` — 任务 69 原件（未改动）

## 七、局限与未验证项

- 真实 CoinGecko Analyst key 的 live 行为**尚未验证**（无 key 是设计约束）；mock payload 与真实 API 字段形状一致，但真实限流阈值、401 文案、pro 端点差异须按 §五实测后回填。
- `--base-url` 是测试用逃生口：提交前人类须确认最终提交的仓库版本默认走官方端点（不传该参数即是官方端点）。
- 429 分支目前只验证"干净失败"，未实现指数退避重试——有意为之：Agent 竞赛场景下撞限流重试可能加重封禁，人工按 §五口径处理更安全。
