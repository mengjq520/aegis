#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
生成方法名与参数映射文件
功能：根据method_names.json和extracted_params.json生成Markdown表格格式的映射文件
同时集成query_decode_indexno.py查询结果，将指标集（indexno_id）添加到表格第一列

输出格式（简洁3列）：
| 指标集（indexno_id） | 方法名称 | 参数代码 |
|-------------------|---------|---------|
| 1539, 1540, 1541 | methodName | BU_REP_XBRL_XXX, BU_REP_XBRL_YYY |
"""

import json
import sys
import importlib.util
from pathlib import Path
from typing import List, Dict, Optional
from collections import defaultdict


class MethodParamMappingGenerator:
    """方法参数映射生成器"""
    
    def __init__(self, project_root: Optional[str] = None):
        """
        初始化生成器
        
        Args:
            project_root: 项目根目录，默认为脚本所在目录的上级目录的上级目录
        """
        if project_root is None:
            script_dir = Path(__file__).parent
            # 从.cursor/skills/dataset-method-analyzer/scripts 到项目根目录
            # scripts -> dataset-method-analyzer -> skills -> .cursor -> 项目根目录
            project_root = script_dir.parent.parent.parent.parent
        self.project_root = Path(project_root)
        self.script_dir = Path(__file__).parent
        
        # 方法名列表（从method_names.json加载）
        self.methods: List[Dict] = []
        
        # 参数使用情况（从extracted_params.json加载）
        self.params: Dict[str, List[Dict]] = {}
        
        # 方法名到参数的映射
        self.method_param_mapping: Dict[str, List[Dict]] = defaultdict(list)
        
        # 方法名到指标集的映射（indexno_id列表）
        self.method_indexno_map: Dict[str, List[int]] = {}
    
    def load_method_names(self) -> List[Dict]:
        """
        加载方法名列表
        
        Returns:
            方法信息列表
        """
        method_file = self.script_dir.parent / "output" / "method_names.json"
        
        if not method_file.exists():
            print(f"警告：方法名文件不存在: {method_file}", file=sys.stderr)
            return []
        
        try:
            with open(method_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
                return data.get("methods", [])
        except Exception as e:
            print(f"警告：无法读取方法名文件: {e}", file=sys.stderr)
            return []
    
    def load_extracted_params(self) -> Dict[str, List[Dict]]:
        """
        加载参数提取结果
        
        Returns:
            参数字典：param_code -> List[LocationInfo]
        """
        param_file = self.script_dir.parent / "output" / "extracted_params.json"
        
        if not param_file.exists():
            print(f"警告：参数提取文件不存在: {param_file}", file=sys.stderr)
            return {}
        
        try:
            with open(param_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
                params_dict = {}
                
                for param_info in data.get("params", []):
                    param_code = param_info.get("param_code")
                    locations = param_info.get("locations", [])
                    if param_code:
                        params_dict[param_code] = locations
                
                return params_dict
        except Exception as e:
            print(f"警告：无法读取参数提取文件: {e}", file=sys.stderr)
            return {}
    
    def load_indexno_ids_by_methods(self) -> Dict[str, List[int]]:
        """
        调用query_decode_indexno.py根据方法名查询对应的indexno_id列表
        
        Returns:
            字典：方法名 -> indexno_id列表
        """
        try:
            # 动态导入query_decode_indexno模块
            query_decode_path = self.script_dir / "query_decode_indexno.py"
            if not query_decode_path.exists():
                print(f"警告：query_decode_indexno.py文件不存在: {query_decode_path}", file=sys.stderr)
                return {}
            
            spec = importlib.util.spec_from_file_location("query_decode_indexno", query_decode_path)
            if spec is None or spec.loader is None:
                print(f"警告：无法加载query_decode_indexno模块", file=sys.stderr)
                return {}
            
            query_module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(query_module)
            
            # 创建查询实例
            query_instance = query_module.DecodeIndexnoQuery()
            
            # 获取所有方法名
            method_names = list(self.method_param_mapping.keys())
            if not method_names:
                print("警告：没有找到任何方法名", file=sys.stderr)
                return {}
            
            # 根据方法名查询对应的indexno_id（直接用方法名匹配select_sql字段）
            method_indexno_map = query_instance.query_indexno_by_method_names(method_names)
            
            return method_indexno_map
        except Exception as e:
            print(f"警告：查询indexno_id失败: {e}", file=sys.stderr)
            import traceback
            traceback.print_exc()
            return {}
    
    def build_mapping(self):
        """
        构建方法名到参数的映射关系
        """
        print("正在构建方法名与参数的映射关系...")
        
        # 创建方法名到方法信息的映射（用于快速查找）
        method_map = {}
        for method in self.methods:
            method_name = method.get("method_name")
            if method_name:
                # 使用完整路径和方法名作为key，避免重名
                file_path = method.get("file_path", "")
                key = f"{file_path}::{method_name}"
                if key not in method_map:
                    method_map[key] = []
                method_map[key].append(method)
        
        # 创建方法名到方法信息的映射（仅通过方法名，用于备用匹配）
        method_name_map = {}
        for method in self.methods:
            method_name = method.get("method_name")
            if method_name:
                if method_name not in method_name_map:
                    method_name_map[method_name] = []
                method_name_map[method_name].append(method)
        
        # 遍历所有参数使用情况，找到对应的方法
        matched_count = 0
        unmatched_params = []
        
        for param_code, locations in self.params.items():
            for location in locations:
                method_name = location.get("method_name")
                file_path = location.get("file_path", "")
                
                if method_name:
                    # 首先尝试精确匹配（文件路径+方法名）
                    key = f"{file_path}::{method_name}"
                    matched = False
                    
                    if key in method_map:
                        # 找到精确匹配的方法
                        for method_info in method_map[key]:
                            mapping_entry = {
                                "method_name": method_name,
                                "param_code": param_code,
                                "file_path": file_path,
                                "line_number": location.get("line_number"),
                                "code_snippet": location.get("code_snippet", ""),
                                "location_type": location.get("location_type", ""),
                                "func_name": method_info.get("func_name"),
                                "class_name": method_info.get("class_name")
                            }
                            self.method_param_mapping[method_name].append(mapping_entry)
                            matched_count += 1
                            matched = True
                    elif method_name in method_name_map:
                        # 如果精确匹配失败，尝试仅通过方法名匹配（用于处理实现类中的方法调用）
                        # 优先选择 funclib 目录下的方法（带 @Func 注解的方法）
                        funclib_method = None
                        for method_info in method_name_map[method_name]:
                            if 'funclib' in method_info.get("file_path", ""):
                                funclib_method = method_info
                                break
                        
                        # 如果找到 funclib 中的方法，使用它；否则使用第一个匹配的方法
                        method_info = funclib_method if funclib_method else method_name_map[method_name][0]
                        
                        mapping_entry = {
                            "method_name": method_name,
                            "param_code": param_code,
                            "file_path": file_path,  # 保留原始文件路径（实际使用位置）
                            "line_number": location.get("line_number"),
                            "code_snippet": location.get("code_snippet", ""),
                            "location_type": location.get("location_type", ""),
                            "func_name": method_info.get("func_name"),
                            "class_name": method_info.get("class_name")
                        }
                        self.method_param_mapping[method_name].append(mapping_entry)
                        matched_count += 1
                        matched = True
                    
                    if not matched:
                        # 未找到匹配的方法，但记录参数信息
                        unmatched_params.append({
                            "param_code": param_code,
                            "method_name": method_name,
                            "file_path": file_path,
                            "line_number": location.get("line_number")
                        })
        
        print(f"  匹配到 {matched_count} 个方法-参数关系")
        if unmatched_params:
            print(f"  警告：有 {len(unmatched_params)} 个参数使用未找到对应的@Func方法")
    
    def generate_markdown_table(self) -> str:
        """
        生成Markdown表格格式的映射文件（简洁3列格式）
        
        Returns:
            Markdown表格内容
        """
        lines = []
        
        # 标题
        lines.append("# 方法参数映射详情")
        lines.append("")
        
        # 统计信息
        total_methods = len(self.method_param_mapping)
        unique_indexno_ids = set()
        for ids in self.method_indexno_map.values():
            unique_indexno_ids.update(ids)
        
        lines.append(f"**统计信息：**")
        lines.append(f"- 共有 {total_methods} 个方法使用了系统参数")
        if self.method_indexno_map:
            lines.append(f"- 查询到 {len(unique_indexno_ids)} 个唯一的指标集（indexno_id）")
        lines.append("")
        
        # 表格标题（简洁3列）
        lines.append("| 指标集（indexno_id） | 方法名称 | 参数代码 |")
        lines.append("|-------------------|---------|---------|")
        
        # 按方法名排序
        sorted_methods = sorted(self.method_param_mapping.items())
        
        for method_name, params in sorted_methods:
            # 按参数代码去重并排序
            unique_params = set()
            for param_info in params:
                param_code = param_info.get("param_code", "")
                if param_code:
                    unique_params.add(param_code)
            
            # 按参数代码排序并合并
            param_codes_sorted = sorted(unique_params)
            param_codes_merged = ", ".join(param_codes_sorted)
            
            # 转义Markdown特殊字符
            method_name_escaped = method_name.replace("|", "\\|")
            param_codes_escaped = param_codes_merged.replace("|", "\\|")
            
            # 格式化指标集（indexno_id）列 - 根据方法名获取对应的indexno_id
            if method_name in self.method_indexno_map and self.method_indexno_map[method_name]:
                indexno_ids = self.method_indexno_map[method_name]
                # 将indexno_id列表转换为字符串，用逗号分隔
                indexno_ids_str = ", ".join(str(idx) for idx in sorted(indexno_ids))
            else:
                indexno_ids_str = "-"
            
            lines.append(f"| {indexno_ids_str} | {method_name_escaped} | {param_codes_escaped} |")
        
        return "\n".join(lines)
    
    def generate(self, output_file: Optional[str] = None):
        """
        生成映射文件
        
        Args:
            output_file: 输出文件路径，默认为脚本目录下的method_param_mapping.md
        """
        print("正在加载方法名列表...")
        self.methods = self.load_method_names()
        print(f"  加载了 {len(self.methods)} 个方法")
        
        print("\n正在加载参数提取结果...")
        self.params = self.load_extracted_params()
        total_params = len(self.params)
        total_locations = sum(len(locs) for locs in self.params.values())
        print(f"  加载了 {total_params} 个参数，{total_locations} 处使用")
        
        print("\n正在构建映射关系...")
        self.build_mapping()
        
        print("\n正在根据方法名查询对应的指标集（indexno_id）...")
        self.method_indexno_map = self.load_indexno_ids_by_methods()
        if self.method_indexno_map:
            total_indexno_ids = sum(len(ids) for ids in self.method_indexno_map.values())
            unique_indexno_ids = set()
            for ids in self.method_indexno_map.values():
                unique_indexno_ids.update(ids)
            print(f"  查询到 {len(self.method_indexno_map)} 个方法的indexno_id映射")
            print(f"  共 {len(unique_indexno_ids)} 个唯一的indexno_id")
        else:
            print("  警告：未查询到任何indexno_id映射")
        
        print("\n正在生成Markdown表格...")
        markdown_content = self.generate_markdown_table()
        
        if output_file is None:
            output_file = self.script_dir.parent / "output" / "method_param_mapping.md"
        
        output_path = Path(output_file)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(markdown_content)
        
        print(f"\n✅ 映射文件生成完成！结果已保存到: {output_path}")


def main():
    """主函数"""
    import argparse
    
    parser = argparse.ArgumentParser(description='生成方法名与参数映射文件')
    parser.add_argument(
        '--project-root',
        type=str,
        help='项目根目录（默认自动检测）'
    )
    parser.add_argument(
        '--output',
        type=str,
        help='输出Markdown文件路径（默认：method_param_mapping.md）'
    )
    
    args = parser.parse_args()
    
    generator = MethodParamMappingGenerator(project_root=args.project_root)
    generator.generate(output_file=args.output)


if __name__ == "__main__":
    main()
