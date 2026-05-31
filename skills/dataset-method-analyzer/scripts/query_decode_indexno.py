#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
查询indexno_id脚本
功能：根据方法名查询对应的indexno_id

核心查询逻辑：
SELECT DISTINCT a.indexno_id 
FROM tsi_dataset t, txbrl_element_dataset a 
WHERE t.dataset_id = a.dataset_id 
AND t.select_sql LIKE '%方法名%'

直接使用方法名匹配select_sql字段，简单可靠。
"""

import json
import sys
from pathlib import Path
from typing import List, Dict, Optional
from contextlib import contextmanager
import pymysql
from pymysql import Error


class DecodeIndexnoQuery:
    """查询indexno_id类"""
    
    def __init__(self, config_path: Optional[str] = None):
        """
        初始化查询类
        
        Args:
            config_path: 配置文件路径，默认为脚本目录下的db_config.json
        """
        if config_path is None:
            script_dir = Path(__file__).parent
            config_path = script_dir / "db_config.json"
        
        self.config_path = Path(config_path)
        self.config = self._load_config()
    
    def _load_config(self) -> Dict:
        """加载数据库配置"""
        try:
            with open(self.config_path, 'r', encoding='utf-8') as f:
                config = json.load(f)
            
            if 'mysql' not in config:
                raise ValueError("配置文件中缺少 'mysql' 配置项")
            
            return config['mysql']
        except FileNotFoundError:
            raise FileNotFoundError(f"配置文件不存在: {self.config_path}")
        except json.JSONDecodeError as e:
            raise ValueError(f"配置文件JSON格式错误: {e}")
    
    @contextmanager
    def _get_connection(self):
        """数据库连接上下文管理器"""
        connection = None
        try:
            connection = pymysql.connect(
                host=self.config['host'],
                port=self.config['port'],
                user=self.config['user'],
                password=self.config['password'],
                database=self.config['database'],
                charset='utf8mb4',
                cursorclass=pymysql.cursors.DictCursor,
                connect_timeout=10
            )
            yield connection
        except Error as e:
            raise ConnectionError(f"数据库连接失败: {e}")
        finally:
            if connection:
                connection.close()
    
    def query_indexno_by_method_names(self, method_names: List[str], 
                                      method_func_map: Optional[Dict[str, str]] = None,
                                      like_pattern: str = '%decode%', 
                                      case_sensitive: bool = False) -> Dict[str, List[int]]:
        """
        根据方法名列表查询对应的indexno_id
        
        直接使用方法名匹配 select_sql 字段
        
        Args:
            method_names: 方法名列表
            method_func_map: 保留参数以兼容旧代码，不再使用
            like_pattern: 保留参数以兼容旧代码，不再使用
            case_sensitive: 是否区分大小写，默认False
        
        Returns:
            字典：方法名 -> indexno_id列表
        """
        if not method_names:
            return {}
        
        method_indexno_map = {method: [] for method in method_names}
        
        try:
            with self._get_connection() as connection:
                with connection.cursor() as cursor:
                    for method_name in method_names:
                        if case_sensitive:
                            sql = """
                            SELECT DISTINCT a.indexno_id 
                            FROM tsi_dataset t, txbrl_element_dataset a 
                            WHERE t.dataset_id = a.dataset_id 
                            AND t.select_sql LIKE %s
                            """
                        else:
                            sql = """
                            SELECT DISTINCT a.indexno_id 
                            FROM tsi_dataset t, txbrl_element_dataset a 
                            WHERE t.dataset_id = a.dataset_id 
                            AND LOWER(t.select_sql) LIKE LOWER(%s)
                            """
                        
                        like_param = f'%{method_name}%'
                        cursor.execute(sql, (like_param,))
                        results = cursor.fetchall()
                        
                        for row in results:
                            method_indexno_map[method_name].append(row['indexno_id'])
                        
                        method_indexno_map[method_name] = sorted(list(set(method_indexno_map[method_name])))
                    
                    return method_indexno_map
                    
        except Error as e:
            print(f"数据库查询失败: {e}", file=sys.stderr)
            return method_indexno_map

    def query_indexno_by_method_names_from_mapping(self, mapping_file: Optional[str] = None,
                                                  like_pattern: str = '%decode%', 
                                                  case_sensitive: bool = False) -> Dict[str, List[int]]:
        """
        从method_param_mapping.md读取方法名，然后查询对应的indexno_id
        """
        method_names = self.load_method_names_from_mapping(mapping_file)
        if not method_names:
            print("警告：未找到任何方法名", file=sys.stderr)
            return {}
        
        print(f"从映射文件中读取到 {len(method_names)} 个方法名")
        return self.query_indexno_by_method_names(method_names, case_sensitive=case_sensitive)

    def load_method_names_from_mapping(self, mapping_file: Optional[str] = None) -> List[str]:
        """从method_param_mapping.md文件中提取方法名列表"""
        import re
        
        if mapping_file is None:
            script_dir = Path(__file__).parent
            mapping_file = script_dir.parent / "output" / "method_param_mapping.md"
        
        mapping_path = Path(mapping_file)
        if not mapping_path.exists():
            print(f"警告：映射文件不存在: {mapping_path}", file=sys.stderr)
            return []
        
        try:
            with open(mapping_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            method_names = []
            pattern = r'^\|\s*[^|]+\s*\|\s*([^|]+)\s*\|'
            
            for line in content.split('\n'):
                line = line.strip()
                if line.startswith('|') and '方法名称' not in line and '---' not in line:
                    match = re.match(pattern, line)
                    if match:
                        method_name = match.group(1).strip()
                        if method_name and method_name != '方法名称':
                            method_names.append(method_name)
            
            return list(set(method_names))
            
        except Exception as e:
            print(f"警告：无法读取映射文件: {e}", file=sys.stderr)
            return []


def main():
    """主函数"""
    import argparse
    
    parser = argparse.ArgumentParser(
        description='根据方法名查询对应的indexno_id',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例用法:
  # 根据指定方法名查询
  python query_decode_indexno.py --method-names compare costOfFundSecurity
  
  # 从映射文件读取方法名并查询
  python query_decode_indexno.py --from-mapping
        """
    )
    parser.add_argument(
        '--method-names',
        nargs='+',
        help='指定方法名列表'
    )
    parser.add_argument(
        '--from-mapping',
        action='store_true',
        help='从method_param_mapping.md读取方法名'
    )
    parser.add_argument(
        '--mapping-file',
        type=str,
        help='映射文件路径'
    )
    parser.add_argument(
        '--case-sensitive',
        action='store_true',
        help='是否区分大小写'
    )
    
    args = parser.parse_args()
    
    if not args.from_mapping and not args.method_names:
        parser.print_help()
        return
    
    print("正在查询indexno_id...")
    
    try:
        query = DecodeIndexnoQuery()
        
        if args.from_mapping:
            method_indexno_map = query.query_indexno_by_method_names_from_mapping(
                args.mapping_file, case_sensitive=args.case_sensitive
            )
        else:
            method_indexno_map = query.query_indexno_by_method_names(
                args.method_names, case_sensitive=args.case_sensitive
            )
        
        if method_indexno_map:
            matched = sum(1 for v in method_indexno_map.values() if v)
            total_ids = set()
            for ids in method_indexno_map.values():
                total_ids.update(ids)
            
            print(f"\n查询成功：{matched} 个方法找到 indexno_id，共 {len(total_ids)} 个唯一值")
            print("-" * 60)
            
            for method_name, indexno_ids in sorted(method_indexno_map.items()):
                if indexno_ids:
                    ids_str = ", ".join(str(idx) for idx in indexno_ids[:5])
                    if len(indexno_ids) > 5:
                        ids_str += f" ... (共{len(indexno_ids)}个)"
                    print(f"{method_name}: {ids_str}")
            
            print("-" * 60)
            return method_indexno_map
        else:
            print("未找到任何匹配")
            return {}
            
    except Exception as e:
        print(f"查询失败: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
