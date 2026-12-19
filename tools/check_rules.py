#!/usr/bin/env python3
"""校验 Shadowrocket 规则：重复、跨表冲突、无效写法、skip-proxy 与代理/拦截表冲突。父域名覆盖仅警告（可能是有意例外）。"""
import ipaddress
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
LISTS = ["direct.list", "proxy.list", "reject.list"]
errors, warnings = [], []

def parse(name):
    rows = []
    path = ROOT / "Shadowrocket" / name
    for i, line in enumerate(path.read_text(errors="replace").splitlines(), 1):
        if line != line.rstrip():
            errors.append(f"{name}:{i} 行尾空格")
        s = line.strip()
        if not s or s.startswith("#"):
            continue
        if s.startswith("["):
            errors.append(f"{name}:{i} list 内不应有段头: {s}")
            continue
        rows.append((i, s))
    return rows

parsed = {n: parse(n) for n in LISTS}
for name, rows in parsed.items():
    seen = {}
    for i, s in rows:
        key = s.lower()
        if key in seen:
            errors.append(f"{name}:{i} 与第 {seen[key]} 行重复: {s}")
        seen[key] = i
        p = [x.strip() for x in s.split(",")]
        if len(p) >= 2 and p[0] in ("DOMAIN", "DOMAIN-SUFFIX") and "://" in p[1]:
            errors.append(f"{name}:{i} 域名带 scheme: {s}")
        if len(p) >= 3 and p[2] in ("DIRECT", "PROXY", "REJECT"):
            errors.append(f"{name}:{i} list 内不应带策略（由 RULE-SET 指定）: {s}")
        if p[0] == "IP-CIDR" and len(p) >= 2:
            try:
                ipaddress.ip_network(p[1], strict=True)
            except ValueError:
                errors.append(f"{name}:{i} CIDR 无效或主机位未清零: {s}")

# 跨表同类型同值 = 冲突（错误）；父域名覆盖 = 警告
key_owner = {}
for name, rows in parsed.items():
    for i, s in rows:
        p = [x.strip() for x in s.split(",")]
        if len(p) >= 2:
            k = (p[0], p[1].lower())
            if k in key_owner and key_owner[k][0] != name:
                errors.append(f"跨表冲突 {s} 同时在 {key_owner[k][0]}:{key_owner[k][1]} 与 {name}:{i}")
            key_owner.setdefault(k, (name, i))

suffix = {n: {s.split(",")[1].strip().lower() for _, s in rows
              if s.startswith("DOMAIN-SUFFIX,") and len(s.split(",")) == 2}
          for n, rows in parsed.items()}
for name, rows in parsed.items():
    for i, s in rows:
        p = [x.strip() for x in s.split(",")]
        if len(p) != 2 or p[0] not in ("DOMAIN", "DOMAIN-SUFFIX"):
            continue
        parts = p[1].lower().lstrip("*.").split(".")
        for other in LISTS:
            if other == name:
                continue
            for j in range(len(parts) - 1):
                parent = ".".join(parts[j:])
                if parent in suffix[other] and parent != p[1].lower():
                    warnings.append(f"{name}:{i} {s} 被 {other} 的 {parent} 覆盖（顺序决定胜负）")
                    break

conf = (ROOT / "Shadowrocket" / "Shadowrocket.conf").read_text(errors="replace")
for needle in ("GEOIP,CN,DIRECT", "FINAL,DIRECT"):
    if needle not in conf:
        errors.append(f"Shadowrocket.conf 缺少 {needle}")
if conf.index("GEOIP,CN,DIRECT") > conf.index("FINAL,DIRECT"):
    errors.append("GEOIP 应在 FINAL 之前")

# skip-proxy 是系统代理层例外，流量可能在进入 [Rule] 前就被绕过；
# 其中域名若同时在 proxy/reject 表，规则永远轮不到，属于真冲突（2026-12-19 guzzoni.apple.com 漏检教训）
for line in conf.splitlines():
    if line.strip().startswith("skip-proxy"):
        for entry in line.split("=", 1)[1].split(","):
            entry = entry.strip().lower()
            if not entry or "/" in entry or entry in ("localhost", "*.local"):
                continue
            base = entry[2:] if entry.startswith("*.") else entry
            for name in ("proxy.list", "reject.list"):
                for i, row in parsed[name]:
                    parts = [x.strip().lower() for x in row.split(",")]
                    if len(parts) != 2 or parts[0] not in ("domain", "domain-suffix"):
                        continue
                    val = parts[1]
                    if base == val or base.endswith("." + val) or val.endswith("." + base):
                        errors.append(
                            f"skip-proxy 的 {entry} 与 {name}:{i} {row} 冲突（skip-proxy 先绕过，规则不生效）")

for w in warnings:
    print("WARN", w)
for e in errors:
    print("ERROR", e)
print(f"{len(errors)} errors, {len(warnings)} warnings")
sys.exit(1 if errors else 0)
