#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
提取带@Func注解的方法名脚本
功能：从Java代码中提取所有带@Func注解的方法名称

输出格式：
{
    "methods": [
        {
            "method_name": "incomeDistributionDate",
            "func_name": "收益分配基准日相关指标",
            "class_name": "DatasetFunc",
            "file_path": "xbrl-financeindex/.../DatasetFunc.java",
            "line_number": 123
        }
    ]
}
"""

import re
import json
import sys
from pathlib import Path
from typing import List, Dict, Optional
from collections import defaultdict


class MethodNameExtractor:
    """方法名提取器"""
    
    def __init__(self, project_root: Optional[str] = None):
        """
        初始化提取器
        
        Args:
            project_root: 项目根目录，默认为脚本所在目录的上级目录的上级目录
        """
        if project_root is None:
            script_dir = Path(__file__).parent
            # 从.cursor/skills/dataset-method-analyzer/scripts 到项目根目录
            # scripts -> dataset-method-analyzer -> skills -> .cursor -> 项目根目录
            project_root = script_dir.parent.parent.parent.parent
        self.project_root = Path(project_root)
        
        # @Func注解模式
        self.func_pattern = r'@Func\s*\([^)]*name\s*=\s*["\']([^"\']+)["\']'
        
        # 存储提取结果
        self.extracted_methods: List[Dict] = []
        
    def extract_method_info(self, file_path: Path, content: str, func_line_num: int) -> Optional[Dict]:
        """
        从@Func注解位置提取方法信息
        
        Args:
            file_path: 文件路径
            content: 文件内容
            func_line_num: @Func注解所在行号（1-based）
            
        Returns:
            方法信息字典，如果未找到方法则返回None
        """
        lines = content.split('\n')
        
        # 查找类定义
        class_name = None
        for i in range(func_line_num - 1, -1, -1):
            if i < len(lines):
                class_match = re.search(r'class\s+(\w+)', lines[i])
                if class_match:
                    class_name = class_match.group(1)
                    break
        
        # 从@Func注解行向下查找方法定义（最多向下查找50行）
        start_idx = func_line_num - 1  # 转换为0-based索引
        end_idx = min(len(lines), start_idx + 50)
        
        func_name = None
        method_name = None
        
        # 提取@Func的name属性
        func_line = lines[start_idx] if start_idx < len(lines) else ""
        func_match = re.search(self.func_pattern, func_line)
        if func_match:
            func_name = func_match.group(1)
        
        # Java关键字（不能作为方法名）
        java_keywords = {
            'if', 'for', 'while', 'switch', 'catch', 'try', 'else', 'return', 'new', 
            'this', 'super', 'class', 'interface', 'enum', 'extends', 'implements',
            'public', 'private', 'protected', 'static', 'final', 'abstract', 'void',
            'int', 'long', 'float', 'double', 'boolean', 'char', 'byte', 'short',
            'null', 'true', 'false', 'break', 'continue', 'default', 'case', 'throw',
            'throws', 'import', 'package', 'instanceof', 'synchronized', 'volatile',
            'transient', 'native', 'strictfp', 'do', 'goto', 'const'
        }
        
        # 从@Func注解行向下查找方法定义
        # 方法定义特征：访问修饰符 + 返回类型 + 方法名 + 参数列表 + {
        method_text_lines = []
        method_start_line = None
        
        for i in range(start_idx, end_idx):
            if i >= len(lines):
                break
            
            line = lines[i].rstrip()
            method_text_lines.append(line)
            
            # 检查是否是方法定义的结束：) { 或下一行是 {
            is_method_end = False
            method_end_line_idx = i
            
            # 检查当前行是否包含 ) 和 {
            if ')' in line and '{' in line:
                is_method_end = True
            # 或者当前行包含 )，下一行包含 {
            elif ')' in line and i + 1 < len(lines) and '{' in lines[i + 1].strip():
                is_method_end = True
                method_end_line_idx = i + 1
                if i + 1 < len(lines):
                    method_text_lines.append(lines[i + 1].rstrip())
            
            if is_method_end:
                # 合并方法定义的文本
                method_text = '\n'.join(method_text_lines)
                
                # 检查是否包含访问修饰符（确保这是方法定义而不是方法调用）
                has_access_modifier = bool(re.search(r'(?:public|protected|private)', method_text))
                has_override = bool(re.search(r'@Override', method_text))
                
                if has_access_modifier or has_override:
                    # 提取方法名
                    # 模式1: public/protected/private [static] [final] [abstract] 返回类型 方法名(
                    pattern1 = r'(?:public|protected|private)\s+(?:static\s+)?(?:final\s+)?(?:abstract\s+)?(?:[\w<>\[\]\.\s,]+?)\s+(\w+)\s*\('
                    match1 = re.search(pattern1, method_text)
                    if match1:
                        potential_name = match1.group(1)
                        if potential_name not in java_keywords and re.match(r'^[a-zA-Z_$][a-zA-Z0-9_$]*$', potential_name):
                            method_name = potential_name
                            method_start_line = method_end_line_idx + 1  # 转换为1-based
                            break
                    
                    # 模式2: @Override public 返回类型 方法名(
                    if not method_name:
                        pattern2 = r'@Override\s+(?:public|protected|private)\s+(?:static\s+)?(?:[\w<>\[\]\.\s,]+?)\s+(\w+)\s*\('
                        match2 = re.search(pattern2, method_text)
                        if match2:
                            potential_name = match2.group(1)
                            if potential_name not in java_keywords and re.match(r'^[a-zA-Z_$][a-zA-Z0-9_$]*$', potential_name):
                                method_name = potential_name
                                method_start_line = method_end_line_idx + 1
                                break
                    
                    # 模式3: 查找所有 标识符( 的模式，找到最后一个符合方法名特征的
                    if not method_name:
                        pattern3 = r'(\w+)\s*\('
                        matches = list(re.finditer(pattern3, method_text))
                        if matches:
                            # 从后向前查找，找到第一个不是关键字的标识符
                            for match in reversed(matches):
                                potential_name = match.group(1)
                                if (potential_name not in java_keywords and 
                                    re.match(r'^[a-zA-Z_$][a-zA-Z0-9_$]*$', potential_name) and
                                    len(potential_name) > 2):  # 方法名通常至少3个字符
                                    # 检查前面是否有返回类型的特征
                                    start_pos = match.start()
                                    before_match = method_text[max(0, start_pos - 100):start_pos]
                                    # 如果前面有类型特征（大写开头或void等），这可能是方法名
                                    if re.search(r'(?:^|\s)(?:[A-Z][\w<>\[\]\.]*|void|int|long|float|double|boolean|char|byte|short)\s+$', before_match):
                                        method_name = potential_name
                                        method_start_line = method_end_line_idx + 1
                                        break
                            if method_name:
                                break
                
                if method_name:
                    break
            
            # 如果遇到另一个@Func注解，停止查找（说明当前@Func没有对应的方法）
            if i > start_idx and '@Func' in line:
                break
        
        if method_name:
            return {
                "method_name": method_name,
                "func_name": func_name,
                "class_name": class_name,
                "file_path": str(file_path.relative_to(self.project_root)),
                "line_number": method_start_line or func_line_num
            }
        
        return None
    
    def scan_java_file(self, file_path: Path) -> List[Dict]:
        """
        扫描Java文件，提取带@Func注解的方法
        
        Args:
            file_path: Java文件路径
            
        Returns:
            提取到的方法信息列表
        """
        results = []
        
        try:
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                content = f.read()
                lines = content.split('\n')
        except Exception as e:
            print(f"警告：无法读取文件 {file_path}: {e}", file=sys.stderr)
            return results
        
        # 查找所有@Func注解
        for i, line in enumerate(lines, 1):
            if '@Func' in line:
                method_info = self.extract_method_info(file_path, content, i)
                if method_info:
                    results.append(method_info)
        
        return results
    
    def extract_all(self) -> List[Dict]:
        """
        提取所有带@Func注解的方法
        
        Returns:
            方法信息列表
        """
        print("正在扫描Java文件，查找带@Func注解的方法...")
        
        # 重点关注funclib目录下的文件
        funclib_dir = self.project_root / "xbrl-financeindex/xbrl-financeindex-service/src/main/java/com/hundsun/xbrl/financeindex/funclib"
        
        java_files = []
        
        # 优先扫描funclib目录
        if funclib_dir.exists():
            java_files.extend(funclib_dir.rglob("*.java"))
            print(f"在funclib目录找到 {len(java_files)} 个Java文件")
        
        # 也扫描其他目录（以防有遗漏）
        all_java_files = list(self.project_root.rglob("**/*.java"))
        all_java_files = [f for f in all_java_files if 'target' not in str(f) and '.git' not in str(f)]
        
        # 去重
        java_files_set = set(java_files)
        for f in all_java_files:
            if f not in java_files_set:
                java_files.append(f)
        
        print(f"总共找到 {len(java_files)} 个Java文件")
        
        for idx, java_file in enumerate(java_files, 1):
            if idx % 50 == 0:
                print(f"  已处理 {idx}/{len(java_files)} 个文件...")
            
            results = self.scan_java_file(java_file)
            self.extracted_methods.extend(results)
        
        print(f"\n✅ 找到 {len(self.extracted_methods)} 个带@Func注解的方法")
        
        return self.extracted_methods
    
    def save_results(self, output_file: Optional[str] = None):
        """
        保存提取结果到JSON文件
        
        Args:
            output_file: 输出文件路径，默认为脚本目录下的method_names.json
        """
        if output_file is None:
            script_dir = Path(__file__).parent
            output_file = script_dir.parent / "output" / "method_names.json"
        
        methods = self.extract_all()
        
        # 转换为列表格式，便于查看
        output_data = {
            "summary": {
                "total_methods": len(methods)
            },
            "methods": sorted(methods, key=lambda x: (x.get("class_name", ""), x.get("method_name", "")))
        }
        
        output_path = Path(output_file)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(output_data, f, ensure_ascii=False, indent=2)
        
        print(f"\n✅ 提取完成！结果已保存到: {output_path}")
        print(f"   共找到 {len(methods)} 个方法")


def main():
    """主函数"""
    import argparse
    
    parser = argparse.ArgumentParser(description='提取带@Func注解的方法名')
    parser.add_argument(
        '--project-root',
        type=str,
        help='项目根目录（默认自动检测）'
    )
    parser.add_argument(
        '--output',
        type=str,
        help='输出JSON文件路径（默认：method_names.json）'
    )
    
    args = parser.parse_args()
    
    extractor = MethodNameExtractor(project_root=args.project_root)
    extractor.save_results(output_file=args.output)


if __name__ == "__main__":
    main()
