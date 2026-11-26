#!/usr/bin/env python3
"""提交前业务脚本门禁：SQL 五库/编码/幂等/全量、ETL XML 单语句/事务边界，以及未跟踪业务文件提示。

由 pre-commit-biz-guard.sh 在 git commit 前调用。
退出码 0 通过；1 存在阻断问题。
"""
import os
import re
import subprocess
import sys

FIVE_DBS = ['oracle', 'oboracle', 'gaussdbopengauss', 'dm', 'goldendb']


def sh(args):
    return subprocess.run(args, capture_output=True, text=True).stdout


def main():
    root = sh(['git', 'rev-parse', '--show-toplevel']).strip()
    if not root:
        return 0
    staged = [f for f in sh(['git', 'diff', '--cached', '--name-only', '--diff-filter=ACMR']).splitlines() if f]
    added = set()
    for line in sh(['git', 'diff', '--cached', '--name-status', '--diff-filter=A']).splitlines():
        parts = line.split('\t', 1)
        if len(parts) == 2:
            added.add(parts[1])

    errors = []
    warns = []

    for f in staged:
        path = os.path.join(root, f)
        if not os.path.isfile(path):
            continue
        low = f.lower()

        # ---------- SQL ----------
        if low.endswith('.sql') and '/deploy/sqls/' in f:
            db = f.split('/deploy/sqls/', 1)[1].split('/', 1)[0]
            data = open(path, 'rb').read()
            if re.search(rb'(?im)^\s*exit\s*;?\s*$', data):
                errors.append(f"{f}: 含客户端命令 exit;")
            if db == 'dm':
                try:
                    data.decode('gbk')
                except UnicodeDecodeError:
                    errors.append(f"{f}: DM 脚本非 GBK 编码")
            else:
                try:
                    data.decode('utf-8')
                except UnicodeDecodeError:
                    errors.append(f"{f}: 非 UTF-8 编码")
            crlf = data.count(b'\r\n')
            lf = data.count(b'\n')
            if crlf > 0 and crlf < lf:
                errors.append(f"{f}: 行尾混合（CRLF {crlf} / LF {lf}）")
            if re.search(r'_v0[2-9]\.sql$|_v[1-9]\d+\.sql$', f):
                if not re.search(rb'(?i)user_tab_columns|user_tab_cols|information_schema\.columns', data):
                    errors.append(f"{f}: 增量脚本缺少列存在性判断")
            if f in added:
                for db2 in FIVE_DBS:
                    alt = f.replace(f'/deploy/sqls/{db}/', f'/deploy/sqls/{db2}/', 1)
                    if not os.path.isfile(os.path.join(root, alt)):
                        errors.append(f"{f}: 缺少 {db2} 库的同名脚本")
                if 'goldendb' not in f and '/deploy/sqls/' in f:
                    pass

        # ---------- atom XML ----------
        if low.endswith('.xml') and ('dataservice' in low or '/atom/' in low):
            try:
                txt = open(path, encoding='gbk').read()
            except UnicodeDecodeError:
                try:
                    txt = open(path, encoding='utf-8').read()
                except UnicodeDecodeError:
                    errors.append(f"{f}: 编码无法识别（非 GBK/UTF-8）")
                    continue
            for idx, m in enumerate(re.finditer(r'<!\[CDATA\[(.*?)\]\]>', txt, re.S), 1):
                body = re.sub(r'(?m)^\s*--.*$', '', m.group(1))
                body = re.sub(r'/\*.*?\*/', '', body, flags=re.S)
                stmts = [s for s in body.split(';') if s.strip()]
                if len(stmts) > 1:
                    errors.append(f"{f}: 第 {idx} 个 CDATA 含多条 SQL")
            for proc in re.finditer(r'<Proc\b.*?</Proc>', txt, re.S):
                p = proc.group(0)
                b = p.find('Type="Trans" Value="Begin"')
                if b < 0:
                    continue
                m = re.search(r'Type="Trans"[^>]*Value="(Commit|Rollback)"', p[b + 1:])
                if not m:
                    continue
                seg = p[b:b + 1 + m.start()]
                if re.search(r'(?i)\b(create|drop)\s+table\b', seg):
                    errors.append(f"{f}: 事务 Begin/Commit 之间存在 DDL（会隐式提交）")
            if 'DBType="MYSQL"' in txt and os.environ.get('AEGIS_ETL_ALLOW_MYSQL', '') != '1':
                warns.append(f"{f}: 存在 DBType=MYSQL 节点，请确认目标库是否需要")

    # ---------- untracked 业务文件提示 ----------
    untracked = [u for u in sh(['git', 'ls-files', '--others', '--exclude-standard']).splitlines()
                 if u.startswith('isms6-system-apps/') and re.search(r'\.(java|sql|xml)$', u)]
    if untracked:
        warns.append("存在未跟踪的业务文件：" + "，".join(untracked[:5]))

    for w in warns:
        print(f"[BIZ-GUARD] WARN: {w}")
    if errors:
        print("[BIZ-GUARD] 提交前业务门禁未通过：")
        for e in errors:
            print(f"[BIZ-GUARD]  - {e}")
        print("[BIZ-GUARD] 修复后重新暂存并提交；确需豁免时人工确认后加 AEGIS_BIZ_GUARD_SKIP=1。")
        return 1
    return 0


if __name__ == '__main__':
    if os.environ.get('AEGIS_BIZ_GUARD_SKIP') == '1':
        sys.exit(0)
    sys.exit(main())
