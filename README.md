# Rules

个人 Shadowrocket（小火箭）配置与规则，GitHub 为事实源，手机端只拉取更新。

## 文件

| 文件 | 用途 |
|---|---|
| `Shadowrocket/Shadowrocket.conf` | 主配置（`update-url` 指向自身 raw 地址） |
| `Shadowrocket/direct.list` | 个人直连规则，RULE-SET 策略 DIRECT |
| `Shadowrocket/reject.list` | 个人拦截规则，RULE-SET 策略 REJECT |
| `Shadowrocket/proxy.list` | 个人代理规则，RULE-SET 策略 PROXY |
| `tools/check_rules.py` | 规则校验（重复/跨表冲突/无效写法），Actions 自动运行 |

## 规则顺序

内联规则 → 个人三表（直连例外 → 拦截 → 代理）→ 外部规则集（直连 → 拦截 → 代理，服务类走对应策略组）→ `GEOIP,CN,DIRECT` → `FINAL,DIRECT`（未命中走直连）。

list 文件内只写规则本身、不带策略，策略由主配置的 RULE-SET 行指定。

## 更新地址

- 主配置：https://raw.githubusercontent.com/wensley/Rules/main/Shadowrocket/Shadowrocket.conf
- 直连：https://raw.githubusercontent.com/wensley/Rules/main/Shadowrocket/direct.list
- 拦截：https://raw.githubusercontent.com/wensley/Rules/main/Shadowrocket/reject.list
- 代理：https://raw.githubusercontent.com/wensley/Rules/main/Shadowrocket/proxy.list

## 加规则

把域名和类型（直连/代理/拦截）发给馒头，由馒头查重复与冲突后推送；推送后在小火箭里更新配置/规则即可。本机直接改配置会在更新时被覆盖，不要在本机维护规则。
