#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
将方法参数映射表转换为SQL脚本
功能：读取method_param_mapping.md文件，生成SQL INSERT语句
"""

import re
from pathlib import Path
from typing import List, Dict, Tuple


def parse_markdown_table(md_file: Path) -> List[Dict]:
    """
    解析Markdown表格，提取映射关系
    
    Returns:
        映射关系列表，每个元素包含：indexno_ids, method_name, param_codes
    """
    mappings = []
    
    with open(md_file, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # 匹配表格行（跳过表头）
    table_pattern = r'^\|\s*([^|]+)\s*\|\s*([^|]+)\s*\|\s*([^|]+)\s*\|'
    lines = content.split('\n')
    
    skip_header = True
    for line in lines:
        # 跳过表头分隔符和空行
        if line.strip().startswith('|---'):
            skip_header = False
            continue
        if not line.strip() or line.strip().startswith('#'):
            continue
        
        # 跳过表头行（包含"指标集"、"方法名称"等中文）
        if skip_header:
            if '指标集' in line or '方法名称' in line or '参数代码' in line:
                continue
            skip_header = False
        
        match = re.match(table_pattern, line)
        if match:
            indexno_str = match.group(1).strip()
            method_name = match.group(2).strip()
            param_codes_str = match.group(3).strip()
            
            # 跳过表头行
            if indexno_str == '指标集（indexno_id）' or method_name == '方法名称' or param_codes_str == '参数代码':
                continue
            
            # 解析indexno_id列表（处理 "-" 情况）
            if indexno_str == '-' or not indexno_str:
                indexno_ids = []
            else:
                indexno_ids = [id.strip() for id in indexno_str.split(',') if id.strip()]
            
            # 解析参数代码列表
            param_codes = [code.strip() for code in param_codes_str.split(',') if code.strip()]
            
            mappings.append({
                'indexno_ids': indexno_ids,
                'method_name': method_name,
                'param_codes': param_codes
            })
    
    return mappings


def generate_sql(mappings: List[Dict], output_file: Path):
    """
    生成SQL脚本
    
    生成两种格式：
    1. 如果indexno_id存在，生成：indexno_id, method_name, param_code 的映射
    2. 如果indexno_id不存在，生成：method_name, param_code 的映射
    """
    sql_lines = []
    
    # SQL文件头部注释
    sql_lines.append("-- =============================================")
    sql_lines.append("-- XBRL 指标集方法参数映射表 SQL 脚本")
    sql_lines.append("-- 生成时间: " + str(Path(__file__).stat().st_mtime))
    sql_lines.append("-- =============================================")
    sql_lines.append("")
    sql_lines.append("-- 说明：")
    sql_lines.append("-- 1. indexno_id: 指标集编号")
    sql_lines.append("-- 2. method_name: 方法名称（带@Func注解的方法）")
    sql_lines.append("-- 3. param_code: 系统参数代码")
    sql_lines.append("")
    
    # 方案1：生成详细的映射表（每个indexno_id + method_name + param_code组合一行）
    sql_lines.append("-- =============================================")
    sql_lines.append("-- 方案1：详细映射表（推荐）")
    sql_lines.append("-- 格式：每个指标集-方法-参数组合一条记录")
    sql_lines.append("-- =============================================")
    sql_lines.append("")
    sql_lines.append("-- CREATE TABLE IF NOT EXISTS xbrl_method_param_mapping (")
    sql_lines.append("--     id BIGINT AUTO_INCREMENT PRIMARY KEY,")
    sql_lines.append("--     indexno_id VARCHAR(50),")
    sql_lines.append("--     method_name VARCHAR(200) NOT NULL,")
    sql_lines.append("--     param_code VARCHAR(100) NOT NULL,")
    sql_lines.append("--     create_time DATETIME DEFAULT CURRENT_TIMESTAMP,")
    sql_lines.append("--     INDEX idx_indexno_id (indexno_id),")
    sql_lines.append("--     INDEX idx_method_name (method_name),")
    sql_lines.append("--     INDEX idx_param_code (param_code)")
    sql_lines.append("-- ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='XBRL方法参数映射表';")
    sql_lines.append("")
    sql_lines.append("-- 插入数据（详细映射）")
    sql_lines.append("INSERT INTO xbrl_method_param_mapping (indexno_id, method_name, param_code) VALUES")
    
    insert_values = []
    for mapping in mappings:
        method_name = mapping['method_name']
        param_codes = mapping['param_codes']
        indexno_ids = mapping['indexno_ids']
        
        if indexno_ids:
            # 如果有indexno_id，为每个indexno_id和每个param_code组合生成一条记录
            for indexno_id in indexno_ids:
                for param_code in param_codes:
                    insert_values.append(f"('{indexno_id}', '{method_name}', '{param_code}')")
        else:
            # 如果没有indexno_id，只生成method_name和param_code的组合
            for param_code in param_codes:
                insert_values.append(f"(NULL, '{method_name}', '{param_code}')")
    
    # 生成INSERT语句
    for i, value in enumerate(insert_values):
        if i == len(insert_values) - 1:
            sql_lines.append(f"    {value};")
        else:
            sql_lines.append(f"    {value},")
    
    sql_lines.append("")
    sql_lines.append("")
    
    # 方案2：生成汇总表（每个方法一行，包含所有indexno_id和param_code）
    sql_lines.append("-- =============================================")
    sql_lines.append("-- 方案2：汇总映射表")
    sql_lines.append("-- 格式：每个方法一行，indexno_ids和param_codes以逗号分隔")
    sql_lines.append("-- =============================================")
    sql_lines.append("")
    sql_lines.append("-- CREATE TABLE IF NOT EXISTS xbrl_method_param_summary (")
    sql_lines.append("--     id BIGINT AUTO_INCREMENT PRIMARY KEY,")
    sql_lines.append("--     method_name VARCHAR(200) NOT NULL UNIQUE,")
    sql_lines.append("--     indexno_ids TEXT COMMENT '指标集ID列表，逗号分隔',")
    sql_lines.append("--     param_codes TEXT NOT NULL COMMENT '参数代码列表，逗号分隔',")
    sql_lines.append("--     create_time DATETIME DEFAULT CURRENT_TIMESTAMP,")
    sql_lines.append("--     INDEX idx_method_name (method_name)")
    sql_lines.append("-- ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='XBRL方法参数汇总表';")
    sql_lines.append("")
    sql_lines.append("-- 插入数据（汇总映射）")
    sql_lines.append("INSERT INTO xbrl_method_param_summary (method_name, indexno_ids, param_codes) VALUES")
    
    summary_values = []
    for mapping in mappings:
        method_name = mapping['method_name']
        param_codes = mapping['param_codes']
        indexno_ids = mapping['indexno_ids']
        
        indexno_ids_str = ','.join(indexno_ids) if indexno_ids else 'NULL'
        param_codes_str = ','.join(param_codes)
        
        summary_values.append(f"('{method_name}', '{indexno_ids_str}', '{param_codes_str}')")
    
    for i, value in enumerate(summary_values):
        if i == len(summary_values) - 1:
            sql_lines.append(f"    {value};")
        else:
            sql_lines.append(f"    {value},")
    
    sql_lines.append("")
    sql_lines.append("")
    
    # 查询示例
    sql_lines.append("-- =============================================")
    sql_lines.append("-- 查询示例")
    sql_lines.append("-- =============================================")
    sql_lines.append("")
    sql_lines.append("-- 1. 根据方法名查询所有参数")
    sql_lines.append("-- SELECT param_code FROM xbrl_method_param_mapping WHERE method_name = 'indexPenetrateCalc';")
    sql_lines.append("")
    sql_lines.append("-- 2. 根据指标集ID查询所有方法和参数")
    sql_lines.append("-- SELECT method_name, param_code FROM xbrl_method_param_mapping WHERE indexno_id = '1539';")
    sql_lines.append("")
    sql_lines.append("-- 3. 根据参数代码查询所有使用该参数的方法和指标集")
    sql_lines.append("-- SELECT indexno_id, method_name FROM xbrl_method_param_mapping WHERE param_code = 'BU_REP_XBRL_YJLXGRFS';")
    sql_lines.append("")
    sql_lines.append("-- 4. 统计每个方法使用的参数数量")
    sql_lines.append("-- SELECT method_name, COUNT(DISTINCT param_code) as param_count")
    sql_lines.append("-- FROM xbrl_method_param_mapping")
    sql_lines.append("-- GROUP BY method_name")
    sql_lines.append("-- ORDER BY param_count DESC;")
    sql_lines.append("")
    
    # 写入文件
    with open(output_file, 'w', encoding='utf-8') as f:
        f.write('\n'.join(sql_lines))
    
    print(f"✅ SQL脚本生成完成！")
    print(f"   输出文件: {output_file}")
    print(f"   共生成 {len(insert_values)} 条详细映射记录")
    print(f"   共生成 {len(summary_values)} 条汇总映射记录")


def main():
    """主函数"""
    script_dir = Path(__file__).parent
    output_dir = script_dir.parent / "output"
    md_file = output_dir / "method_param_mapping.md"
    sql_file = output_dir / "mapping.sql"
    
    if not md_file.exists():
        print(f"❌ 错误：找不到映射文件 {md_file}")
        return
    
    print(f"正在读取映射文件: {md_file}")
    mappings = parse_markdown_table(md_file)
    print(f"   解析到 {len(mappings)} 条映射记录")
    
    print(f"\n正在生成SQL脚本...")
    generate_sql(mappings, sql_file)


if __name__ == "__main__":
    main()
