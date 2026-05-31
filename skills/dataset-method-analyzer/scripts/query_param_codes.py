#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
参数代码查询脚本（推荐版本 - 使用上下文管理器）
功能：从MySQL数据库中查询参数代码前缀，用于后续代码分析

推荐理由：
- 使用上下文管理器自动管理数据库连接，确保资源正确释放
- 符合Python最佳实践（PEP 343）
- 异常安全，不会出现连接泄漏
- 代码简洁，易于维护

配置文件：.cursor/skills/dataset-method-analyzer/scripts/db_config.json
"""

import json
import sys
from pathlib import Path
from typing import List, Dict, Optional
from contextlib import contextmanager
import pymysql
from pymysql import Error


class ParamCodeQuery:
    """参数代码查询类（使用上下文管理器）"""
    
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
        """
        数据库连接上下文管理器
        自动处理连接的创建和关闭，确保资源正确释放
        
        Usage:
            with self._get_connection() as connection:
                # 使用connection进行数据库操作
        """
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
    
    def query_param_codes(self) -> List[str]:
        """
        查询参数代码前缀列表
        
        Returns:
            参数代码前缀列表，例如: ['PTSZ_SFJ', 'JYQS_YHJ', ...]
        
        SQL查询逻辑：
        1. 从TS_PARAMMOULD表中提取PARAM_CODE的前8个字符作为subParamCode
        2. 排除 'KHDM', 'DJXT', 'JJSFFJ' 这三个代码
        3. 返回去重后的结果列表
        """
        sql = """
        SELECT DISTINCT *
        FROM (
            SELECT SUBSTR(t.PARAM_CODE, 1, 8) AS subParamCode
            FROM TS_PARAMMOULD t
            ORDER BY t.PARAM_CODE
        ) t
        WHERE t.subParamCode NOT IN ('KHDM', 'DJXT', 'JJSFFJ')
        """
        
        try:
            with self._get_connection() as connection:
                with connection.cursor() as cursor:
                    cursor.execute(sql)
                    results = cursor.fetchall()
                    
                    # 提取subParamCode字段的值
                    param_codes = [row['subParamCode'] for row in results]
                    return param_codes
                    
        except Error as e:
            raise RuntimeError(f"查询执行失败: {e}")
    
    def query_param_codes_with_context(self) -> List[Dict[str, any]]:
        """
        查询参数代码前缀列表（带上下文信息）
        
        Returns:
            包含参数代码和统计信息的字典列表
            每个字典包含 'subParamCode' 字段
        """
        sql = """
        SELECT DISTINCT *
        FROM (
            SELECT SUBSTR(t.PARAM_CODE, 1, 8) AS subParamCode
            FROM TS_PARAMMOULD t
            ORDER BY t.PARAM_CODE
        ) t
        WHERE t.subParamCode NOT IN ('KHDM', 'DJXT', 'JJSFFJ')
        """
        
        try:
            with self._get_connection() as connection:
                with connection.cursor() as cursor:
                    cursor.execute(sql)
                    results = cursor.fetchall()
                    return results
                    
        except Error as e:
            raise RuntimeError(f"查询执行失败: {e}")


def main():
    """
    主函数
    
    Returns:
        List[str]: 参数代码前缀列表，可用于后续代码分析
        
    Example:
        >>> result = main()
        >>> # 结果可用于后续处理，例如传递给analyze_module_params.py
        >>> print(f"找到 {len(result)} 个参数代码前缀")
    """
    print("正在查询参数代码前缀...")
    
    try:
        # 创建查询实例（使用默认配置文件）
        query = ParamCodeQuery()
        
        # 执行查询
        param_codes = query.query_param_codes()
        
        # 输出结果
        print(f"\n查询成功，共找到 {len(param_codes)} 个参数代码前缀：")
        print("-" * 60)
        for idx, code in enumerate(param_codes, 1):
            print(f"{idx:3d}. {code}")
        print("-" * 60)
        
        # 返回结果供后续使用
        return param_codes
        
    except FileNotFoundError as e:
        print(f"\n❌ 配置文件错误: {e}", file=sys.stderr)
        sys.exit(1)
    except ValueError as e:
        print(f"\n❌ 配置格式错误: {e}", file=sys.stderr)
        sys.exit(1)
    except ConnectionError as e:
        print(f"\n❌ 数据库连接失败: {e}", file=sys.stderr)
        print("\n提示：请检查：", file=sys.stderr)
        print("  1. 数据库服务器是否可访问", file=sys.stderr)
        print("  2. 用户名和密码是否正确", file=sys.stderr)
        print("  3. 网络连接是否正常", file=sys.stderr)
        sys.exit(1)
    except RuntimeError as e:
        print(f"\n❌ 查询执行失败: {e}", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ 未知错误: {e}", file=sys.stderr)
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    result = main()
    # 结果已存储在result变量中，可用于后续处理
    # 例如：传递给analyze_module_params.py进行代码分析
    # 或者用于过滤TARGET_MODULES列表
